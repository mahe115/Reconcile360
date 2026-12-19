"""Generate synthetic fixtures and keep answer columns outside the matcher."""

import csv
import json
import random
import shutil
import tempfile
import uuid
from pathlib import Path

from recon.datagen import Family, GenConfig, generate, write_dataset

from .db import ROOT

PROFILES = {
    "dev": (500, 42, "development"),
    "primary": (500, 20260905, "primary"),
    "stress": (500, 101, "stress"),
    "medium": (2000, 6001, "primary"),
    "holdout": (2000, 93017, "stress"),
    "large": (10000, 9041, "primary"),
}


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def write(path, records):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def prepare(profile="dev", seed=None, size=None, base=ROOT / "data"):
    count, default, family = PROFILES[profile]
    seed = default if seed is None else seed
    n = count if size is None else size
    batch = f"{profile}_{seed}_{n}"
    target = base / batch
    if target.exists():
        return target
    base.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        folder = Path(tmp) / batch
        source = folder / "sources"
        truth = folder / "truth"
        truth.mkdir(parents=True)
        write_dataset(generate(GenConfig(n_records=n, seed=seed, family=Family(family))), truth)
        for p in truth.glob("*.csv"):
            if not p.name.startswith("answer_"):
                p.rename(source_path(source, p.name))
        fields = ("case_id", "settlement_ids", "bank_row_ids", "event_ids")
        write(
            source / "answer_key_cases.csv",
            [{k: r[k] for k in fields} for r in rows(truth / "answer_key_cases.csv")],
        )
        rng = random.Random(seed + 811)
        payments = [r for r in rows(source / "gateway_ledger.csv") if r["event_type"] == "PAYMENT"]
        rng.shuffle(payments)
        orders = []
        supplements = []
        labels = []
        for i, p in enumerate(payments):
            eligible = p["status"] in ("PROCESSED", "CAPTURED")
            oid = p["order_id"]
            order = dict(
                order_id=oid,
                merchant="M" + str(rng.randint(1, 12)),
                customer="C" + str(rng.randint(1, n // 2)),
                ordered_on=p["created_at"][:10],
                amount=int(p["amount_paise"]),
                status="Delivered" if eligible else "Pending",
                invoice="INV-" + oid if eligible else "",
                units=1,
                moved=int(eligible),
            )
            orders.append(order)
            # Each block samples one fault. Additional captures are an independent processor feed.
            fault = i % 100
            if not eligible and fault == 3:
                order.update(status="Delivered", invoice="INV-" + oid, moved=1)
                labels.append((oid, "REC-003"))
            if not eligible:
                continue
            if fault in (1, 2, 7):
                supplements.append(
                    dict(
                        event_id="aux_" + p["event_id"],
                        order_id=oid,
                        txn_id="" if fault == 7 else p["txn_id"],
                        event_type="REFUND" if fault == 2 else "PAYMENT",
                        amount_paise=order["amount"] + 500 if fault == 2 else order["amount"],
                        created_at=p["created_at"],
                        method=p["method"],
                        status="PROCESSED" if fault != 7 else "FAILED",
                    )
                )
            elif fault == 4:
                order["invoice"] = ""
            elif fault == 10:
                order["moved"] = 0
            elif fault == 11:
                order.update(status="Cancelled", moved=0)
            else:
                continue
            labels.append((oid, f"REC-{fault:03}"))
        if not any(rule == "REC-003" for _, rule in labels):
            pending = next((o for o in orders if o["status"] == "Pending"), None)
            if pending:
                pending.update(status="Delivered", invoice="INV-" + pending["order_id"], moved=1)
                labels.append((pending["order_id"], "REC-003"))
        write(source / "orders.csv", orders)
        if supplements:
            write(source / "secondary.csv", supplements)
        write(
            source / "unlinked.csv",
            [
                dict(
                    bank_row_id="wire_1",
                    utr="unlinked_" + batch,
                    posted_at=payments[0]["created_at"],
                    credit_amount_paise=rng.randint(500, 50000),
                )
            ],
        )
        labels.append(("wire_1", "REC-009"))
        (truth / "extensions.json").write_text(json.dumps(labels))
        stage = base / (".staging-" + uuid.uuid4().hex)
        shutil.copytree(folder, stage)
        stage.rename(target)
    return target


def source_path(folder, name):
    folder.mkdir(exist_ok=True)
    return folder / name
