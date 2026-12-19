"""Opt-in integration test. All writes roll back on the dedicated test connection."""

import os
from contextlib import contextmanager

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from src import api, db
from src.pipeline import load, prepare


@pytest.mark.skipif(os.getenv("R360_TEST_SQL") != "1", reason="requires provisioned LocalDB")
def test_sql_transaction(monkeypatch, tmp_path):
    engine = db.connect()
    assert engine.dialect.name == "mssql"
    with engine.connect() as con:
        trans = con.begin()

        class Bound:
            @contextmanager
            def begin(self):
                with con.begin_nested():
                    yield con

            @contextmanager
            def connect(self):
                yield con

        try:
            assert con.exec_driver_sql("SELECT DB_NAME()").scalar() == "Reconcile360DW"
            p = prepare("dev", seed=812322, base=tmp_path)
            assert load(Bound(), p)
            assert not load(Bound(), p)
            monkeypatch.setattr(api, "engine", lambda: Bound())
            client = TestClient(api.app)
            for endpoint in [
                "health",
                "transactions",
                "exceptions",
                "pipeline/status",
                "analytics/sla",
                "analytics/data-quality",
                "analytics/exposure",
                "reconciliation/summary",
            ]:
                assert client.get("/" + endpoint).status_code == 200
            case_id = con.scalar(sa.select(db.cases.c.id).where(db.cases.c.batch == p.name))
            api.move(case_id, "Classified", "local-test")
            assert api.case(case_id)["state"] == "Classified"
            assert len(api.history(case_id)) == 2
        finally:
            trans.rollback()
        assert con.scalar(sa.select(db.runs.c.batch).where(db.runs.c.batch == p.name)) is None
