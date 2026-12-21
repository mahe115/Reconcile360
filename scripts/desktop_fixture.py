"""Build an ignored test-only PBIP with embedded synthetic rows from Reconcile360DW."""

import base64
import json
import os
import re
import shutil
import tempfile
import zlib
from pathlib import Path

from src import db


def create_fixture():
    if os.getenv("R360_SQLITE"):
        raise ValueError("This test requires the dedicated synthetic LocalDB warehouse")
    source = db.ROOT / "powerbi"
    artifacts = db.ROOT / "artifacts"
    artifacts.mkdir(exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix="desktop-fixture-", dir=artifacts))
    for folder in ("Reconcile360.Report", "Reconcile360.SemanticModel"):
        shutil.copytree(source / folder, target / folder, ignore=shutil.ignore_patterns(".pbi"))
    pbip = target / "Reconcile360 Fixture.pbip"
    shutil.copyfile(source / "Reconcile360.pbip", pbip)
    path = target / "Reconcile360.SemanticModel/model.bim"
    model = json.loads(path.read_bytes())
    engine = db.connect()
    with engine.connect() as con:
        for table in model["model"]["tables"]:
            partition = table["partitions"][0]["source"]
            expr = partition["expression"]
            schema, name = re.search(r'Schema="(\w+)", Item="(\w+)"', expr).groups()
            columns = [
                c["sourceColumn"]
                for c in table["columns"]
                if c["name"] not in {"control_label", "resolution_period", "reason_group"}
            ]
            if not all(re.fullmatch(r"\w+", col) for col in columns):
                raise ValueError("Invalid source column")
            fields = ", ".join(f"[{c}]" for c in columns)
            rows = con.exec_driver_sql(f"SELECT {fields} FROM [{schema}].[{name}]")
            data = json.dumps([list(row) for row in rows], separators=(",", ":")).encode()
            binary = base64.b64encode(zlib.compress(data, wbits=-15)).decode()
            # Only replace the connector. Keep the production M transformations and DAX.
            suffix = expr[expr.index("    Projected =") :]
            partition["expression"] = (
                f'let\n    Raw = Binary.FromText("{binary}", BinaryEncoding.Base64),\n'
                "    Rows = Json.Document(Binary.Decompress(Raw, Compression.Deflate)),\n"
                f"    Source = Table.FromRows(Rows, {{{json.dumps(columns)[1:-1]}}}),\n" + suffix
            )
    engine.dispose()
    path.write_text(json.dumps(model, indent=2), encoding="utf-8")
    return pbip


if __name__ == "__main__":
    print(create_fixture())
