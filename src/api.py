"""Local operations API. An unset write key disables mutations."""

import json
import os
import secrets
import uuid
from functools import lru_cache
from typing import Annotated, Literal

import sqlalchemy as sa
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from . import db
from .pipeline import now

app = FastAPI(title="Reconcile360", version="1.0")


@lru_cache
def engine():
    return db.connect()


def auth(authorization: str = Header(default="")):
    key = os.getenv("R360_WRITE_KEY")
    if not key or not secrets.compare_digest(authorization.encode(), ("Bearer " + key).encode()):
        raise HTTPException(403, "Write access denied")


def fetch(query):
    with engine().connect() as con:
        return [dict(r) for r in con.execute(query).mappings()]


def one(t, id):
    result = fetch(t.select().where(t.c.id == id))
    if not result:
        raise HTTPException(404, "Unknown identifier")
    return result[0]


def page(t, batch, limit, offset, **filters):
    query = t.select()
    if batch:
        query = query.where(t.c.batch == batch)
    for k, v in filters.items():
        if v:
            query = query.where(t.c[k] == v)
    return fetch(query.order_by(t.c.id).limit(limit).offset(offset))


Limit = Annotated[int, Query(ge=1, le=500)]
Offset = Annotated[int, Query(ge=0)]


@app.get("/health")
def health():
    return {"database": bool(fetch(sa.select(sa.literal(1).label("ok"))))}


@app.get("/transactions")
def transactions(
    batch: str | None = None, kind: str | None = None, limit: Limit = 50, offset: Offset = 0
):
    return page(db.events, batch, limit, offset, kind=kind)


@app.get("/transactions/{id}")
def transaction(id: str):
    return one(db.events, id)


@app.get("/exceptions")
def cases(
    batch: str | None = None,
    state: str | None = None,
    department: str | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
):
    return page(db.cases, batch, limit, offset, state=state, department=department)


@app.get("/exceptions/{id}")
def case(id: str):
    return one(db.cases, id)


@app.get("/exceptions/{id}/history")
def history(id: str):
    case(id)
    return fetch(db.history.select().where(db.history.c.case_key == id).order_by(db.history.c.stamp))


@app.get("/reconciliation/summary")
def summary():
    d = db.decisions.c
    return fetch(
        sa.select(
            d.batch,
            d.outcome,
            sa.func.count().label("cases"),
            sa.func.sum(d.amount).label("amount_paise"),
        ).group_by(d.batch, d.outcome)
    )


@app.get("/analytics/exposure")
def exposure():
    c = db.cases.c
    return fetch(
        sa.select(
            c.batch,
            c.state,
            *[sa.func.sum(c[k]).label(k) for k in ["exposure", "unallocated", "loss", "recovered"]],
        ).group_by(c.batch, c.state)
    )


@app.get("/analytics/sla")
def sla():
    c = db.cases.c
    late = sa.case((sa.func.coalesce(c.resolved, now()) > c.deadline, 1), else_=0)
    return fetch(
        sa.select(
            c.department, sa.func.count().label("cases"), sa.func.sum(late).label("breaches")
        ).group_by(c.department)
    )


@app.get("/analytics/data-quality")
def quality():
    return fetch(db.quality.select())


@app.get("/pipeline/status")
def status():
    return dict(success=fetch(db.runs.select()), failed=fetch(db.failures.select()))


NEXT = {
    "Detected": {"Classified"},
    "Classified": {"Assigned"},
    "Assigned": {"Investigating"},
    "Investigating": {"Resolved", "False Positive"},
    "Resolved": {"Verified"},
    "False Positive": {"Verified"},
    "Verified": {"Closed"},
}
Name = Annotated[str, Field(min_length=1, max_length=100)]


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    actor: Name


class Assignment(Action):
    owner: Name


class Resolution(Action):
    cause: Name
    notes: str = Field(min_length=1, max_length=500)
    loss: int = Field(default=0, ge=0, le=2**63 - 1, strict=True)
    recovered: int = Field(default=0, ge=0, le=2**63 - 1, strict=True)
    false_positive: bool = False


class Step(Action):
    target: Literal["Classified", "Investigating", "Verified", "Closed"]


def move(id, target, actor, **changes):
    t = db.cases
    with engine().begin() as con:
        state = con.scalar(sa.select(t.c.state).where(t.c.id == id))
        if state is None:
            raise HTTPException(404, "Unknown identifier")
        if target not in NEXT.get(state, set()):
            raise HTTPException(409, "Invalid transition")
        stamp = now()
        updated = con.execute(
            t.update().where(t.c.id == id, t.c.state == state).values(state=target, **changes)
        )
        if updated.rowcount != 1:
            raise HTTPException(409, "Concurrent modification")
        con.execute(
            db.history.insert().values(
                id=uuid.uuid4().hex,
                case_key=id,
                state=target,
                actor=actor,
                stamp=stamp,
                snapshot=json.dumps(changes),
            )
        )
    return {"id": id, "state": target}


@app.post("/exceptions/{id}/transition", dependencies=[Depends(auth)])
def transition(id: str, data: Step):
    return move(id, data.target, data.actor)


@app.post("/exceptions/{id}/assign", dependencies=[Depends(auth)])
def assign(id: str, data: Assignment):
    return move(id, "Assigned", data.actor, owner=data.owner)


@app.post("/exceptions/{id}/resolve", dependencies=[Depends(auth)])
def resolve(id: str, data: Resolution):
    if data.recovered > data.loss or (data.false_positive and data.loss):
        raise HTTPException(422, "Invalid recovery or loss")
    return move(
        id,
        "False Positive" if data.false_positive else "Resolved",
        data.actor,
        cause=data.cause,
        notes=data.notes,
        loss=data.loss,
        recovered=data.recovered,
        resolved=now(),
    )
