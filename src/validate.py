"""Verify SQL facts against source files and labels after the load."""

import json
import statistics
import time

from recon.match.audit import AuditLog
from recon.match.controller import reconcile
from recon.metrics.score import AnswerKey, score

from . import db
from .fixtures import rows


def validate():
    if not __debug__:
        raise RuntimeError("Validation requires assertions enabled")
    (db.ROOT / "artifacts").mkdir(exist_ok=True)
    result = {}
    with db.connect().connect() as c:

        def read(q, *args):
            return c.exec_driver_sql(q, args).all()

        for batch, n, head in read("SELECT batch,events,journal_head FROM audit.PipelineRuns"):
            p = db.ROOT / "data" / batch
            source = p / "sources"
            assert any(AuditLog.read(f).head_hash == head for f in p.glob("journal-*.jsonl"))
            r = reconcile(source)
            s = score(r.to_agent_output(), AnswerKey.load(p / "truth")).to_dict()
            if (
                batch.split("_")[0] in ("dev", "primary", "stress")
                and n == 500
                and batch in ("dev_42_500", "primary_20260905_500", "stress_101_500")
            ):
                assert (
                    s
                    == json.loads((db.ROOT / "docs/baseline/summary.json").read_text())[
                        batch.split("_")[0]
                    ]["score"]
                )
            actual = read("SELECT id,outcome,amount FROM gold.FactReconciliation WHERE batch=?", batch)
            assert set(actual) == {
                (batch + "_" + v.case_id, v.outcome, v.exposure_paise) for v in r.verdicts
            }
            assert set(
                read("SELECT event_key,settlement_key FROM gold.Allocations WHERE batch=?", batch)
            ) == {(batch + "_" + e, batch + "_" + a) for v in r.verdicts for e, a in v.allocations}
            for query, fns, field in [
                ("amount FROM silver.GatewayEvents", ["gateway_ledger", "secondary"], "amount_paise"),
                (
                    "credit FROM gold.FactBankTransactions",
                    ["bank_statement", "unlinked"],
                    "credit_amount_paise",
                ),
                ("net FROM gold.FactSettlements", ["settlement_summary"], "net_amount_paise"),
                ("amount FROM gold.FactOrders", ["orders"], "amount"),
            ]:
                k, table = query.split(" FROM ")
                vals = [
                    int(t[field])
                    for name in fns
                    if (source / (name + ".csv")).exists()
                    for t in rows(source / (name + ".csv"))
                ]
                assert read(f"SELECT COUNT(*),SUM({k}) FROM {table} WHERE batch=?", batch)[0] == (
                    len(vals),
                    sum(vals),
                )
            for name, received, accepted, repeats, rejected in read(
                "SELECT source,received,accepted,repeats,rejected FROM audit.DataQualityResults WHERE batch=?",
                batch,
            ):
                assert received == accepted + repeats + rejected == len(rows(source / (name + ".csv")))
                assert (
                    received
                    == read(
                        "SELECT COUNT(*) FROM bronze.RawRecords WHERE batch=? AND source=?", batch, name
                    )[0][0]
                )
            labels = set(map(tuple, json.loads((p / "truth/extensions.json").read_text())))
            checks = read("SELECT source_key,rule_id FROM gold.ExceptionCases WHERE batch=?", batch)
            found = {
                (i[len(batch) + 1 :], code)
                for i, code in checks
                if int(code[-3:]) in (1, 2, 3, 4, 7, 9, 10, 11)
            }
            tp = len(labels & found)
            assert labels == found, (batch, labels - found, found - labels)
            assert n == len(r.batch.events)
            assert s["allocations"]["false_positives"] == 0
            result[batch] = dict(
                events=n,
                correct=s["correct_cases"],
                allocation=s["allocations"],
                extension_tp=tp,
                extension_fp=len(found - labels),
                extension_fn=len(labels - found),
                exceptions=len(checks),
            )
            print(batch, result[batch])
        result["analysis_rows"] = [
            len(read(q))
            for q in (db.ROOT / "database/analysis.sql").read_text(encoding="utf-8-sig").split("\nGO\n")
            if q.strip()
        ]
        result["metrics"] = {}
        for k, q in {
            "attempts": "COUNT(*) FROM analytics.Payments",
            "attempt_paise": "SUM(amount) FROM analytics.Payments",
            "exposure": "SUM(exposure) FROM analytics.Operations",
            "unallocated": "SUM(unallocated) FROM analytics.Operations",
            "loss": "SUM(loss) FROM analytics.Operations",
            "recovered": "SUM(recovered) FROM analytics.Operations",
            "cases": "COUNT(*) FROM gold.FactReconciliation",
            "reconciled": "COUNT(*) FROM gold.FactReconciliation WHERE outcome='RECONCILED'",
        }.items():
            result["metrics"][k] = read("SELECT " + q)[0][0]
        for name, predicate in [
            ("date_function", "LEFT(deadline,10)='2026-12-20'"),
            ("range", "deadline>='2026-12-20' AND deadline<'2026-12-21'"),
        ]:
            q = (
                "SELECT COUNT(*) FROM gold.ExceptionCases WHERE state='Detected' AND department='Payments' AND "
                + predicate
            )
            times = []
            for _ in range(21):
                t = time.perf_counter()
                count = read(q)[0][0]
                times.append((time.perf_counter() - t) * 1000)
            result[name] = dict(count=count, median_ms=statistics.median(times[1:]))
            c.exec_driver_sql("SET SHOWPLAN_XML ON")
            try:
                plan = read(q)[0][0]
                (db.ROOT / "artifacts" / (name + ".sqlplan")).write_text(plan, encoding="utf8")
                result[name]["seek"] = "Index Seek" in plan
            finally:
                c.exec_driver_sql("SET SHOWPLAN_XML OFF")
        assert result["range"]["count"] == result["date_function"]["count"]
        print(result["metrics"])
        (db.ROOT / "docs/warehouse_results.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    validate()
