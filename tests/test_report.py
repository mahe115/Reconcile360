"""Check committed report wiring without needing a Desktop process or a network."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BI = ROOT / "powerbi"
REPORT = BI / "Reconcile360.Report/definition"
MODEL = json.loads((BI / "Reconcile360.SemanticModel/model.bim").read_bytes())["model"]
PAGE_INDEX = json.loads((REPORT / "pages/pages.json").read_bytes())
PAGES = PAGE_INDEX["pageOrder"]


def test_desktop_entry_point_opens_the_local_model_and_overview():
    project = json.loads((BI / "Reconcile360.pbip").read_bytes())
    (artifact,) = project["artifacts"]
    report_path = Path(artifact["report"]["path"])
    assert not report_path.is_absolute()
    report = BI / report_path
    assert (report / "definition").resolve() == REPORT
    definition = json.loads((report / "definition.pbir").read_bytes())
    model_path = Path(definition["datasetReference"]["byPath"]["path"])
    assert not model_path.is_absolute()
    model = (report / model_path).resolve()
    assert model == BI / "Reconcile360.SemanticModel"
    assert json.loads((model / "definition.pbism").read_bytes())["version"]
    assert (model / "model.bim").is_file()
    assert PAGE_INDEX["activePageName"] == PAGES[0]
    overview = json.loads((REPORT / "pages" / PAGES[0] / "page.json").read_bytes())
    assert overview["displayName"] == "Executive Overview"
    assert overview.get("visibility") != "HiddenInViewMode"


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
        for settings in items[slicer]["objects"].get("general", []):
            assert "filter" not in settings["properties"]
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


def test_headlines_ranked_tables_and_record_details():
    measures = {m["name"]: m["expression"] for t in MODEL["tables"] for m in t["measures"]}
    headlines = (
        "Overview insight",
        "Payment insight",
        "Revenue insight",
        "Queue insight",
        "Quality insight",
    )
    for page, headline in zip(PAGES[:5], headlines, strict=True):
        items = list(visuals(page).values())
        assert "TOPN(" in measures[headline]
        assert any(
            ref["queryRef"].endswith("." + headline)
            for v in items
            if v["visualType"] == "card"
            for ref in v["query"]["queryState"]["Values"]["projections"]
        )
        for v in items:
            if v["visualType"] == "tableEx":
                assert v["query"]["sortDefinition"]["sort"][0]["direction"] == "Descending"
                assert len(v["objects"]["columnWidth"]) == len(
                    v["query"]["queryState"]["Values"]["projections"]
                )
    for page, expected in zip(
        PAGES[5:],
        [
            {"Payment label", "Order label", "Link label", "Payment action label"},
            {"Case label", "Deadline label", "Source label", "Action label", "Recovery label"},
            {"Merchant label", "Success rate", "Unlinked", "Attempted INR"},
        ],
        strict=True,
    ):
        metrics = {
            ref["field"]["Measure"]["Property"]
            for v in visuals(page).values()
            if v["visualType"] == "card"
            for ref in v["query"]["queryState"]["Values"]["projections"]
        }
        assert expected <= metrics


def test_visual_layout_and_labels():
    for page in PAGES:
        boxes = []
        for path in (REPORT / "pages" / page / "visuals").glob("*/visual.json"):
            item = json.loads(path.read_bytes())
            pos = item["position"]
            x, y = pos["x"], pos["y"]
            end_x, end_y = x + pos["width"], y + pos["height"]
            assert 0 <= x < end_x <= 1280 and 0 <= y < end_y <= 720
            for left, top, right, bottom in boxes:
                assert end_x <= left or x >= right or end_y <= top or y >= bottom, path
            boxes.append((x, y, end_x, end_y))
            objects = item["visual"]["visualContainerObjects"]
            label = objects["general"][0]["properties"]["altText"]["expr"]["Literal"]["Value"]
            assert label.strip("'") and "?" not in label
