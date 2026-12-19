"""Incremental, immutable batch loader. No label reads in this module."""

import hashlib
import json
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from recon.match.audit import AuditLog
from recon.match.controller import reconcile
from recon.match.journal import write_journal

from . import db
from .fixtures import PROFILES, prepare, rows


def now():
    return datetime.now(UTC).replace(tzinfo=None).isoformat(timespec="milliseconds")


def fingerprint(folder):
    h = hashlib.sha256()
    for f in sorted(folder.glob("*.csv")) + [db.ROOT / "config/rules.csv"]:
        h.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def order_checks(order, entries, limits):
    paid = [
        e["amount"]
        for e in entries
        if e["kind"] == "PAYMENT" and e["status"] in ("CAPTURED", "PROCESSED")
    ]
    total = sum(paid)
    refunds = sum(e["amount"] for e in entries if e["kind"] == "REFUND" and e["status"] == "PROCESSED")
    if len(paid) > 1 and total - order["amount"] > limits[1]:
        yield 1, total - order["amount"], "Captures exceed order value"
    if refunds - total > limits[2]:
        yield 2, refunds - total, "Refunds exceed eligible captures"
    if order["status"] == "Delivered":
        if not paid:
            yield 3, order["amount"], "No eligible payment"
        if not order["invoice"]:
            yield 4, 0, "No invoice identifier"
        if abs(order["units"] - order["moved"]) > limits[10]:
            yield 10, 0, "Dispatch quantity differs"
    if any(not e["txn"].strip() for e in entries):
        yield 7, 0, "Blank processor reference"
    if order["status"] == "Cancelled" and total > refunds:
        yield 11, total - refunds, "Cancellation has outstanding payment"


def insert(con, table, records):
    if records:
        con.execute(table.insert(), records)


def load(engine, path):
    start = time.perf_counter()
    batch = path.name
    folder = path / "sources"
    stamp = now()
    try:
        digest = fingerprint(folder)
        with engine.begin() as con:
            old = con.scalar(sa.select(db.runs.c.digest).where(db.runs.c.batch == batch))
            if old:
                if old != digest:
                    raise ValueError("Batch changed. Use a new batch ID")
                return False
            result = reconcile(folder)
            b = result.batch
            journal = path / ("journal-" + uuid.uuid4().hex + ".jsonl")
            write_journal(result, journal)
            head = AuditLog.read(journal).head_hash
            con.execute(
                db.runs.insert().values(
                    batch=batch,
                    started=stamp,
                    digest=digest,
                    events=len(b.events),
                    elapsed_ms=0,
                    journal_head=head,
                )
            )

            def key(v):
                return batch + "_" + v

            def save(table, records):
                insert(con, table, [dict(batch=batch, **r) for r in records])

            def dimension(table, ids):
                missing = set(ids) - set(con.scalars(sa.select(table.c.id)))
                insert(con, table, [dict(id=v, label=v) for v in sorted(missing)])

            for file in sorted(folder.glob("*.csv")):
                source = file.stem
                data = rows(file)
                if not data or any(None in r or None in r.values() for r in data):
                    raise ValueError("Invalid export " + source)
                save(
                    db.raw,
                    [
                        dict(id=key(source + str(i)), source=source, payload=json.dumps(r))
                        for i, r in enumerate(data)
                    ],
                )
                repeats = b.duplicate_line_total if source == "settlement_detail" else 0
                save(
                    db.quality,
                    [
                        dict(
                            id=key(source),
                            source=source,
                            received=len(data),
                            accepted=len(data) - repeats,
                            repeats=repeats,
                            rejected=0,
                        )
                    ],
                )
            rules = {}
            for r in rows(db.ROOT / "config/rules.csv"):
                for field in ("threshold", "hours", "active"):
                    r[field] = int(r[field])
                rules[int(r["id"][4:])] = r
            dimension(db.depts, [r["department"] for r in rules.values()])
            existing = {r["id"]: r for r in con.execute(db.rules.select()).mappings()}
            for r in rules.values():
                if r["id"] not in existing:
                    insert(con, db.rules, [r])
                elif existing[r["id"]] != r:
                    raise ValueError("Rule definitions changed. Version the warehouse before loading")
            limits = {k: r["threshold"] for k, r in rules.items()}
            orders = {}
            for o in rows(folder / "orders.csv"):
                for field in ("units", "moved", "amount"):
                    o[field] = int(o[field])
                o["invoice"] = o["invoice"] or None
                o["id"] = key(o["order_id"])
                if (
                    o["id"] in orders
                    or o["amount"] <= 0
                    or o["status"] not in ("Pending", "Delivered", "Cancelled")
                ):
                    raise ValueError("Invalid order " + o["id"])
                orders[o["id"]] = o
            for dim, field in [
                (db.dates, "ordered_on"),
                (db.merchants, "merchant"),
                (db.customers, "customer"),
            ]:
                dimension(dim, [o[field] for o in orders.values()])
            save(db.orders, orders.values())
            entries = defaultdict(list)
            events = []
            for source in ["gateway_ledger", "secondary"]:
                p = folder / (source + ".csv")
                if not p.exists():
                    continue
                for r in rows(p):
                    if r["event_type"] not in ("PAYMENT", "REFUND") or r["status"] not in (
                        "CAPTURED",
                        "PROCESSED",
                        "CREATED",
                        "FAILED",
                    ):
                        raise ValueError("Unknown event")
                    datetime.fromisoformat(r["created_at"])
                    e = dict(
                        id=key(r["event_id"]),
                        order_key=key(r["order_id"]),
                        kind=r["event_type"],
                        txn=r["txn_id"],
                        amount=int(r["amount_paise"]),
                        status=r["status"],
                        channel=r["method"],
                        occurred=r["created_at"],
                        origin=source,
                    )
                    entries[e["order_key"]].append(e)
                    events.append(e)
            dimension(db.channels, [e["channel"] for e in events])
            save(db.events, events)
            save(
                db.settlements,
                [
                    dict(
                        id=key(s.settlement_id),
                        utr=s.utr,
                        settled=str(s.settlement_date),
                        gross=s.gross_payment_paise,
                        refund=s.refund_paise,
                        fee=s.fee_paise,
                        tax=s.tax_paise,
                        net=s.net_amount_paise,
                    )
                    for s in b.settlements.values()
                ],
            )
            credits = rows(folder / "bank_statement.csv") + rows(folder / "unlinked.csv")
            save(
                db.bank,
                [
                    dict(
                        id=key(c["bank_row_id"]),
                        utr=c["utr"],
                        posted=c["posted_at"],
                        credit=int(c["credit_amount_paise"]),
                    )
                    for c in credits
                ],
            )
            decisions = []
            links = []
            queue = []

            def flag(num, ref, value, evidence, merchant=None, unallocated=0):
                rule = rules[num]
                if not rule["active"]:
                    return
                deadline = datetime.fromisoformat(stamp) + timedelta(hours=rule["hours"])
                queue.append(
                    dict(
                        id=key(str(num) + "_" + ref),
                        source_key=key(ref),
                        rule_id=rule["id"],
                        department=rule["department"],
                        merchant=merchant,
                        severity=rule["severity"],
                        exposure=value,
                        unallocated=unallocated,
                        evidence=evidence,
                        created=stamp,
                        deadline=deadline.isoformat(),
                        state="Detected",
                        loss=0,
                        recovered=0,
                    )
                )

            for o in orders.values():
                for num, value, reason in order_checks(o, entries[o["id"]], limits):
                    flag(num, o["order_id"], value, reason, o["merchant"])
            mapping = {r["category"]: k for k, r in rules.items()}
            for v in result.verdicts:
                reason = " | ".join(v.reasons)
                decisions.append(
                    dict(
                        id=key(v.case_id),
                        outcome=v.outcome,
                        category=v.category,
                        confidence=v.confidence,
                        amount=v.exposure_paise,
                        reason=reason,
                    )
                )
                for eid, sid in sorted(v.allocations):
                    links.append(
                        dict(
                            id=key(eid),
                            event_key=key(eid),
                            settlement_key=key(sid),
                            decision_key=key(v.case_id),
                        )
                    )
                    event = b.events[eid]
                    days = (b.settlements[sid].settlement_date - event.created_at.date()).days
                    if days > limits[5] and event.event_type == "PAYMENT":
                        flag(5, eid, 0, f"{days} calendar days", orders[key(event.order_id)]["merchant"])
                if v.outcome == "EXCEPTION" and v.category != "BANK_AMOUNT_MISMATCH":
                    flag(mapping[v.category], v.case_id, v.exposure_paise, reason)
                if v.outcome == "ABSTAIN":
                    flag(15, v.case_id, 0, reason, unallocated=v.exposure_paise)
            by_utr = defaultdict(list)
            for c in credits:
                by_utr[c["utr"]].append(c)
            for s in b.settlements.values():
                group = by_utr.pop(s.utr, [])
                if len(group) == 1:
                    delta = int(group[0]["credit_amount_paise"]) - s.net_amount_paise
                    if abs(delta) > limits[8]:
                        flag(8, s.settlement_id, abs(delta), f"Bank delta {delta} paise")
            for group in by_utr.values():
                for c in group:
                    flag(
                        9,
                        c["bank_row_id"],
                        0,
                        "No summary UTR",
                        unallocated=int(c["credit_amount_paise"]),
                    )
            save(db.decisions, decisions)
            save(db.alloc, links)
            save(db.cases, queue)
            insert(
                con,
                db.history,
                [
                    dict(
                        id=uuid.uuid4().hex,
                        case_key=x["id"],
                        state="Detected",
                        stamp=stamp,
                        actor="pipeline",
                        snapshot=json.dumps(x),
                    )
                    for x in queue
                ],
            )
            if digest != fingerprint(folder):
                raise ValueError("Input changed during load")
            con.execute(
                db.runs.update()
                .where(db.runs.c.batch == batch)
                .values(elapsed_ms=int((time.perf_counter() - start) * 1000))
            )
        return True
    except Exception as exc:
        with engine.begin() as con:
            failure = uuid.uuid4().hex
            detail = (type(exc).__name__ + ": " + str(exc).splitlines()[0])[:495]
            insert(con, db.failures, [dict(id=failure, batch=batch, started=stamp, reason=detail)])
            insert(con, db.rejects, [dict(id=uuid.uuid4().hex, failure_id=failure, reason=detail)])
        raise


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--size", type=int)
    args = parser.parse_args()
    engine = db.connect()
    db.initialize(engine)
    path = prepare(args.profile, args.seed, args.size)
    print(path.name, "loaded" if load(engine, path) else "unchanged")
