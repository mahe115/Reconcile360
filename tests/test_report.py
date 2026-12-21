"""Check committed report wiring without needing a Desktop process or a network."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BI = ROOT / "powerbi"
REPORT = BI / "Reconcile360.Report/definition"
MODEL = json.loads((BI / "Reconcile360.SemanticModel/model.bim").read_bytes())["model"]
PAGES = json.loads((REPORT / "pages/pages.json").read_bytes())["pageOrder"]


def visuals(page):
    return {
        v["name"]: v["visual"]
        for v in (
            json.loads(p.read_bytes())
            for p in (REPORT / "pages" / page / "visuals").glob("*/visual.json")
        )
    }


def test_reset_buttons_clear_the_synced_batch_slicer():
    for page in PAGES[:5]:
        items = visuals(page)
        (slicer,) = [k for k, v in items.items() if v["visualType"] == "slicer"]
        assert items[slicer]["syncGroup"]["filterChanges"]
        assert items[slicer]["syncGroup"]["groupName"] == "Batch"
        (button,) = [v for v in items.values() if v["visualType"] == "actionButton"]
        link = button["visualContainerObjects"]["visualLink"][0]["properties"]
        assert link["show"]["expr"]["Literal"]["Value"] == "true"
        assert link["type"]["expr"]["Literal"]["Value"] == "'ClearAllSlicers'"


def test_drill_targets_and_measures():
    fields = set()
    for t in MODEL["tables"]:
        fields.update(t["name"] + "." + i["name"] for i in t["columns"] + t["measures"])
    tables = set()
    for page in PAGES:
        for v in visuals(page).values():
            for role in v.get("query", {}).get("queryState", {}).values():
                for ref in role["projections"]:
                    assert ref["queryRef"] in fields
                    if page in PAGES[:5] and v["visualType"] == "tableEx":
                        tables.add(ref["queryRef"])
    assert len(PAGES) == 8
    for page in PAGES[5:]:
        meta = json.loads((REPORT / "pages" / page / "page.json").read_bytes())
        binding = meta["pageBinding"]
        assert binding["type"] == "Drillthrough"
        (param,) = binding["parameters"]
        (target,) = meta["filterConfig"]["filters"]
        assert param["boundFilter"] == target["name"]
        assert param["fieldExpr"] == target["field"]
        col = target["field"]["Column"]
        assert col["Expression"]["SourceRef"]["Entity"] + "." + col["Property"] in tables
        (link,) = [
            v["visualContainerObjects"]["visualLink"]
            for v in visuals(page).values()
            if v["visualType"] == "actionButton"
        ]
        assert link[0]["properties"]["type"]["expr"]["Literal"]["Value"] == "'Back'"


def test_roles_cover_queue_and_deny_other_facts():
    with (ROOT / "config/rules.csv").open(encoding="utf-8-sig", newline="") as f:
        departments = {r["department"] for r in csv.DictReader(f)}
    assert {r["name"] for r in MODEL["roles"]} == {"Operations - " + d for d in departments}
    for role in MODEL["roles"]:
        assert role["modelPermission"] == "read"
        conditions = {r["name"]: r["filterExpression"] for r in role["tablePermissions"]}
        assert set(conditions) == {t["name"] for t in MODEL["tables"]} - {"Batches"}
        dept = role["name"].removeprefix("Operations - ")
        assert conditions.pop("Issues") == f'Issues[department] = "{dept}"'
        assert set(conditions.values()) == {"FALSE()"}
    for t in MODEL["tables"]:
        m = t["partitions"][0]["source"]["expression"]
        assert 'Sql.Database("(localdb)\\Reconcile360", "Reconcile360DW")' in m
        assert "Query=" not in m and "Table.SelectColumns" in m
