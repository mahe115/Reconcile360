import json
import uuid

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from recon.match.controller import reconcile
from recon.metrics.score import AnswerKey, score

from src import api, db
from src.fixtures import rows, write
from src.pipeline import load, order_checks, prepare


@pytest.fixture
def loaded(tmp_path):
    e = db.connect(tmp_path / "test.db")
    db.initialize(e)
    p = prepare(base=tmp_path)
    assert load(e, p)
    yield e, p
    e.dispose()


def test_idempotent(loaded):
    e, p = loaded
    assert not load(e, p)
    with e.connect() as c:
        assert c.scalar(sa.select(sa.func.count()).select_from(db.orders)) == len(
            rows(p / "sources/orders.csv")
        )
        assert not c.exec_driver_sql("PRAGMA foreign_key_check").all()
        assert (
            c.scalar(
                sa.select(sa.func.sum(db.cases.c.unallocated)).where(db.cases.c.rule_id == "REC-015")
            )
            == 400022122
        )
        assert (
            c.scalar(
                sa.select(sa.func.sum(db.decisions.c.amount)).where(
                    db.decisions.c.outcome == "EXCEPTION"
                )
            )
            == 31056723
        )
        actual = {
            (r.source_key[len(p.name) + 1 :], r.rule_id)
            for r in c.execute(db.cases.select())
            if r.rule_id
            in {"REC-001", "REC-002", "REC-003", "REC-004", "REC-007", "REC-009", "REC-010", "REC-011"}
        }
        assert actual == set(map(tuple, json.loads((p / "truth/extensions.json").read_text())))
    f = p / "sources/orders.csv"
    f.write_text("different")
    with pytest.raises(ValueError, match="changed"):
        load(e, p)


def test_rollback_and_resume(loaded):
    e, p = loaded
    new = prepare("primary", base=p.parent)
    f = new / "sources/orders.csv"
    raw = f.read_bytes()
    corrupted = rows(f)
    corrupted[-1]["amount"] = "-1"
    write(f, corrupted)
    with pytest.raises(ValueError, match="Invalid order"):
        load(e, new)
    with e.connect() as con:
        assert not con.scalar(sa.select(db.raw.c.id).where(db.raw.c.batch == new.name))
        assert con.scalar(sa.select(db.failures.c.id))
        assert not con.scalar(sa.select(db.runs.c.batch).where(db.runs.c.batch == new.name))
    f.write_bytes(raw)
    assert load(e, new)


@pytest.mark.parametrize("profile", ["dev", "primary", "stress"])
def test_reference(tmp_path, profile):
    p = prepare(profile, base=tmp_path)
    assert set(rows(p / "sources/answer_key_cases.csv")[0]) == {
        "case_id",
        "settlement_ids",
        "event_ids",
        "bank_row_ids",
    }
    r = reconcile(p / "sources")
    reference = json.loads((db.ROOT / "docs/baseline/summary.json").read_text())[profile]
    assert score(r.to_agent_output(), AnswerKey.load(p / "truth")).to_dict() == reference["score"]


def test_partial_and_split():
    order = dict(amount=100, status="Delivered", invoice="i", units=1, moved=1)
    entries = [dict(kind="PAYMENT", amount=50, txn=str(i), status="CAPTURED") for i in range(2)]
    entries += [dict(kind="REFUND", amount=50, txn="1", status="PROCESSED")] * 2
    assert not list(order_checks(order, entries, {1: 0, 2: 0, 10: 0}))
    assert list(order_checks(order, entries + entries[-1:], {1: 0, 2: 0, 10: 0}))[0][:2] == (2, 50)


def test_api(loaded, monkeypatch):
    e, p = loaded
    monkeypatch.setattr(api, "engine", lambda: e)
    key = uuid.uuid4().hex
    monkeypatch.setenv("R360_WRITE_KEY", key)
    client = TestClient(api.app)
    for url in [
        "health",
        "exceptions",
        "transactions",
        "reconciliation/summary",
        "analytics/exposure",
        "analytics/sla",
        "analytics/data-quality",
        "pipeline/status",
    ]:
        assert client.get("/" + url).status_code == 200
    assert client.get("/transactions?limit=0").status_code == 422
    assert client.get("/exceptions/notfound").status_code == 404
    assert len(client.get("/transactions?limit=2&offset=3&kind=REFUND").json()) == 2
    url = "/exceptions/" + client.get("/exceptions").json()[0]["id"]

    def post(action, expected=200, **fields):
        response = client.post(url + "/" + action, json=dict(actor="qa", **fields))
        assert response.status_code == expected, response.text

    post("assign", 403, owner="qa")
    client.headers["Authorization"] = "Bearer " + key
    post("assign", 409, owner="qa")
    post("transition", target="Classified")
    post("assign", owner="qa")
    post("transition", target="Investigating")
    post("resolve", 422, cause="test", notes="invalid", loss=100, recovered=101)
    post("resolve", cause="test", notes="fixture only", loss=100, recovered=50)
    post("transition", target="Verified")
    post("transition", target="Closed")
    post("transition", 409, target="Verified")
    assert len(client.get(url + "/history").json()) == 7
    url = "/exceptions/" + client.get("/exceptions").json()[1]["id"]
    post("transition", target="Classified")
    post("assign", owner="qa")
    post("transition", target="Investigating")
    post("resolve", 422, cause="test", notes="invalid", loss=1, false_positive=True)
    post("resolve", cause="test", notes="cleared", false_positive=True)
    assert client.get(url).json()["state"] == "False Positive"
