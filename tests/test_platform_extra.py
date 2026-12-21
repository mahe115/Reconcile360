"""Isolate arithmetic breaks and compare SQL model projections to stored facts."""

import json
import os
import re

import pytest
import sqlalchemy as sa

from src import db
from src.fixtures import rows, write
from src.pipeline import load, prepare


def test_one_credit_short(tmp_path):
    p = prepare(base=tmp_path)
    f = p / "sources/bank_statement.csv"
    bank = rows(f)
    straight = next(
        c for c in rows(p / "truth/answer_key_cases.csv") if c["scenario"] == "STRAIGHT_THROUGH"
    )
    row = next(r for r in bank if r["bank_row_id"] == straight["bank_row_ids"])
    row["credit_amount_paise"] = str(int(row["credit_amount_paise"]) - 5)
    write(f, bank)
    engine = db.connect(tmp_path / "queue.db")
    db.initialize(engine)
    load(engine, p)
    with engine.connect() as c:
        assert c.scalars(
            sa.select(db.cases.c.exposure).where(db.cases.c.rule_id == "REC-008")
        ).all() == [5]
    engine.dispose()


@pytest.mark.skipif(os.getenv("R360_TEST_SQL") != "1", reason="requires provisioned LocalDB")
def test_bi_import_contract():
    model = json.loads((db.ROOT / "powerbi/Reconcile360.SemanticModel/model.bim").read_text())["model"]
    with db.connect().connect() as c:
        result = {}
        for t in model["tables"]:
            expr = t["partitions"][0]["source"]["expression"]
            assert "Query=" not in expr
            schema, table = re.search(r'Schema="(\w+)", Item="(\w+)"', expr).groups()
            cols = [col["sourceColumn"] for col in t["columns"]]
            assert all(re.fullmatch(r"\w+", col) for col in cols)
            projection = ", ".join(json.dumps(col) for col in cols if col != "reason_group")
            assert f"Table.SelectColumns(Source, {{{projection}}})" in expr
            query = (
                "SELECT "
                + ",".join(
                    "COALESCE(NULLIF(cause,''),category) AS reason_group"
                    if col == "reason_group"
                    else f"[{col}]"
                    for col in cols
                )
                + f" FROM [{schema}].[{table}]"
            )
            dataset = c.exec_driver_sql(query)
            assert list(dataset.keys()) == [col["sourceColumn"] for col in t["columns"]]
            result[t["name"]] = dataset.mappings().all()
        for r in model["relationships"]:
            keys = [row[r["toColumn"]] for row in result[r["toTable"]]]
            assert len(keys) == len(set(keys))
            assert set(row[r["fromColumn"]] for row in result[r["fromTable"]]) <= set(keys)
        assert (
            sum(r["amount"] for r in result["Payments"])
            == c.exec_driver_sql(
                "SELECT SUM(amount) FROM silver.GatewayEvents WHERE kind='PAYMENT'"
            ).scalar()
        )
        assert (
            sum(r["exposure"] for r in result["Issues"])
            == c.exec_driver_sql("SELECT SUM(exposure) FROM gold.ExceptionCases").scalar()
        )
