"""The same relational contract targets LocalDB and disposable SQLite tests."""

import os
import re
import subprocess
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy import BigInteger as I
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as F
from sqlalchemy import String as S

ROOT = Path(__file__).resolve().parents[1]
meta = sa.MetaData()
schemas = ("bronze", "silver", "gold", "audit", "analytics", "security")
key = S(110)


def pk(name):
    return C(name, key, primary_key=True)


def col(name, t=key, ref=None, nullable=False):
    return C(name, t, *([F(ref)] if ref else []), nullable=nullable)


def table(schema, name, *cols):
    return sa.Table(name, meta, *cols, schema=schema)


runs = table(
    "audit",
    "PipelineRuns",
    pk("batch"),
    col("started"),
    col("events", I),
    col("elapsed_ms", I),
    col("digest"),
    col("journal_head"),
)


def fact(name, *fields, schema="gold"):
    return table(schema, name, pk("id"), col("batch", ref="audit.PipelineRuns.batch"), *fields)


raw = fact("RawRecords", col("source"), col("payload", sa.Text), schema="bronze")
quality = fact(
    "DataQualityResults",
    col("source"),
    col("received", I),
    col("accepted", I),
    col("repeats", I),
    col("rejected", I),
    schema="audit",
)
failures = table("audit", "FailedLoads", pk("id"), col("batch"), col("started"), col("reason", S(500)))
rejects = table(
    "audit",
    "RejectedRecords",
    pk("id"),
    col("failure_id", ref="audit.FailedLoads.id"),
    col("reason", S(500)),
)


def dim(name):
    return table("gold", "Dim" + name, pk("id"), col("label"))


merchants = dim("Merchant")
customers = dim("Customer")
channels = dim("PaymentMethod")
dates = dim("Date")
depts = dim("Department")
rules = table(
    "audit",
    "BusinessRules",
    pk("id"),
    col("category"),
    col("severity"),
    col("department", ref="gold.DimDepartment.id"),
    col("hours", I),
    col("threshold", I),
    col("source"),
    col("action", S(300)),
    col("active", I),
)
orders = fact(
    "FactOrders",
    col("order_id"),
    col("merchant", ref="gold.DimMerchant.id"),
    col("customer", ref="gold.DimCustomer.id"),
    col("ordered_on", ref="gold.DimDate.id"),
    col("amount", I),
    col("status"),
    col("invoice", nullable=True),
    col("units", I),
    col("moved", I),
)
events = fact(
    "GatewayEvents",
    col("order_key", ref="gold.FactOrders.id"),
    col("kind"),
    col("txn"),
    col("amount", I),
    col("status"),
    col("channel", ref="gold.DimPaymentMethod.id"),
    col("occurred"),
    col("origin"),
    sa.CheckConstraint("amount>0"),
    schema="silver",
)
settlements = fact(
    "FactSettlements",
    col("utr"),
    col("settled"),
    col("gross", I),
    col("refund", I),
    col("fee", I),
    col("tax", I),
    col("net", I),
    sa.CheckConstraint("net=gross-refund-fee-tax"),
)
bank = fact("FactBankTransactions", col("utr"), col("posted"), col("credit", I))
decisions = fact(
    "FactReconciliation",
    col("outcome"),
    col("category", nullable=True),
    col("confidence", sa.Float),
    col("amount", I),
    col("reason", sa.Text),
)
alloc = fact(
    "Allocations",
    col("event_key", ref="silver.GatewayEvents.id"),
    col("settlement_key", ref="gold.FactSettlements.id"),
    col("decision_key", ref="gold.FactReconciliation.id"),
    sa.UniqueConstraint("event_key"),
)
cases = fact(
    "ExceptionCases",
    col("source_key"),
    col("rule_id", ref="audit.BusinessRules.id"),
    col("department", ref="gold.DimDepartment.id"),
    col("merchant", ref="gold.DimMerchant.id", nullable=True),
    col("severity"),
    col("exposure", I),
    col("unallocated", I),
    col("evidence", sa.Text),
    col("created"),
    col("deadline"),
    col("state"),
    col("owner", nullable=True),
    col("cause", nullable=True),
    col("notes", S(500), nullable=True),
    col("loss", I),
    col("recovered", I),
    col("resolved", nullable=True),
    sa.CheckConstraint("exposure>=0 AND unallocated>=0 AND loss>=recovered AND recovered>=0"),
)
history = table(
    "audit",
    "ExceptionHistory",
    pk("id"),
    col("case_key", ref="gold.ExceptionCases.id"),
    col("state"),
    col("stamp"),
    col("actor"),
    col("snapshot", sa.Text),
)
sa.Index("ix_queue", cases.c.state, cases.c.department, cases.c.deadline)
sa.Index("ix_order_events", events.c.order_key, events.c.kind)
sa.Index("ix_bank_utr", bank.c.batch, bank.c.utr)
sa.Index("ix_case_history", history.c.case_key, history.c.stamp)


def desktop_pipe(instance):
    """Read only the dedicated instance's local pipe if Desktop started it first."""
    with (instance / "error.log").open(encoding="utf-16") as log:
        for line in log:
            match = re.search(r"\\\\\.\\pipe\\LOCALDB#[0-9a-fA-F]+\\tsql\\query(?=\s)", line)
            if match:
                return match.group()
    raise RuntimeError("Dedicated LocalDB pipe unavailable")


def connect(local=None):
    if local is None:
        local = os.getenv("R360_SQLITE")
    if local:
        engine = sa.create_engine(
            "sqlite:///" + str(local),
            execution_options={"schema_translate_map": {s: None for s in schemas}},
        )

        @sa.event.listens_for(engine, "connect")
        def foreign_keys(db, record):
            db.execute("PRAGMA foreign_keys=ON")

        return engine
    import pyodbc

    def current_pipe():
        info = subprocess.check_output(["sqllocaldb", "info", "Reconcile360"], text=True)
        return info.partition("np:")[2].strip()

    pipe = current_pipe()
    if not pipe:
        subprocess.run(["sqllocaldb", "start", "Reconcile360"], capture_output=True)
        pipe = current_pipe()
    desktop_started = not pipe
    if desktop_started:
        instance = (
            Path(os.environ["LOCALAPPDATA"])
            / "Microsoft/Microsoft SQL Server Local DB/Instances/Reconcile360"
        )
        pipe = desktop_pipe(instance)
    if not re.fullmatch(r"\\\\\.\\pipe\\LOCALDB#[0-9a-fA-F]+\\tsql\\query", pipe):
        raise RuntimeError("Unexpected LocalDB pipe")

    def open_db(db, auto=False):
        return pyodbc.connect(
            "DRIVER={SQL Server};Network=dbnmpntw;SERVER="
            + pipe
            + ";Trusted_Connection=yes;DATABASE="
            + db,
            autocommit=auto,
            timeout=15,
        )

    admin = open_db("master", True)
    try:
        if desktop_started:
            master = admin.execute(
                "SELECT physical_name FROM sys.master_files WHERE database_id=1 AND file_id=1"
            ).fetchval()
            if Path(master) != instance / "master.mdf":
                raise RuntimeError("Unexpected LocalDB instance")
        if admin.execute("SELECT DB_ID('Reconcile360DW')").fetchval() is None:
            admin.execute("CREATE DATABASE Reconcile360DW")
    finally:
        admin.close()
    return sa.create_engine(
        "mssql+pyodbc://",
        creator=lambda: open_db("Reconcile360DW"),
        use_insertmanyvalues=False,
        use_setinputsizes=False,
    )


def initialize(engine):
    with engine.begin() as con:
        if engine.dialect.name == "mssql":
            for schema in schemas:
                con.exec_driver_sql(f"IF SCHEMA_ID('{schema}') IS NULL EXEC('CREATE SCHEMA [{schema}]')")
        meta.create_all(con)
        if engine.dialect.name == "mssql":
            for sql in (ROOT / "database/warehouse.sql").read_text(encoding="utf-8-sig").split("\nGO\n"):
                if sql.strip():
                    con.exec_driver_sql(sql)
