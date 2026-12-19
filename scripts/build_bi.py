"""Generate PBIP/TMSL/PBIR and validate every report file against Microsoft schemas."""

import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from jsonschema import Draft7Validator
from referencing import Registry, Resource

base = Path("powerbi")
report = base / "Reconcile360.Report"
model = base / "Reconcile360.SemanticModel"
definition = report / "definition"
root = "https://developer.microsoft.com/json-schemas/fabric/"
schemas = [json.loads(p.read_bytes()) for p in Path("artifacts/schemas").glob("*.json")]
registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
registry = registry.with_resources(
    (s["$id"].replace("schema.embedded", "schema-embedded"), Resource.from_contents(s)) for s in schemas
)
count = 0


def write(p, obj, schema=None):
    global count
    if schema:
        url = root + schema + "/schema.json"
        obj = {"$schema": url, **obj}
        js = registry.contents(url)
        Draft7Validator(js, registry=registry).validate(obj)
        count += 1
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")


write(
    base / "Reconcile360.pbip",
    dict(
        version="1.0",
        artifacts=[dict(report=dict(path=report.name))],
        settings=dict(enableAutoRecovery=True),
    ),
    "pbip/pbipProperties/1.0.0",
)
write(
    model / "definition.pbism",
    dict(version="1.0", settings={}),
    "item/semanticModel/definitionProperties/1.0.0",
)
write(
    report / "definition.pbir",
    dict(version="4.0", datasetReference=dict(byPath=dict(path="../" + model.name))),
    "item/report/definitionProperties/2.0.0",
)
prefix = "item/report/definition/"
write(definition / "version.json", dict(version="2.0.0"), prefix + "versionMetadata/1.0.0")
write(
    definition / "report.json",
    dict(
        themeCollection=dict(
            customTheme=dict(
                name="FinanceTheme.json", type="RegisteredResources", reportVersionAtImport="5.55"
            )
        ),
        resourcePackages=[
            dict(
                name="RegisteredResources",
                type="RegisteredResources",
                items=[dict(name="FinanceTheme.json", path="FinanceTheme.json", type="CustomTheme")],
            )
        ],
    ),
    prefix + "report/2.1.0",
)
write(
    base / "FinanceTheme.json",
    dict(
        name="Reconcile360",
        dataColors=["#2563EB", "#142B49", "#15803D", "#D97706", "#DC2626", "#64748B"],
        background="#F4F6F9",
        foreground="#142B49",
        tableAccent="#2563EB",
    ),
)

write(
    report / "StaticResources/RegisteredResources/FinanceTheme.json",
    json.loads((base / "FinanceTheme.json").read_text(encoding="utf8")),
)
# Table contract. Asterisk marks an integer column in SQL.
sources = {
    "Batches": ("audit.PipelineRuns", "batch started events* elapsed_ms*"),
    "Payments": (
        "analytics.Payments",
        "batch id order_key occurred channel merchant amount* status matched*",
    ),
    "Cases": ("gold.FactReconciliation", "batch id outcome category amount*"),
    "Issues": (
        "analytics.Operations",
        "batch id category severity department merchant exposure* unallocated* state created deadline loss* recovered* age_hours* breach* cause resolved",
    ),
    "BankControl": ("analytics.SettlementControl", "batch id settled net* delta* credits*"),
    "Refunds": ("analytics.Refunds", "batch id amount* occurred"),
    "Quality": ("audit.DataQualityResults", "batch source received* accepted* repeats* rejected*"),
    "Failures": ("audit.FailedLoads", "batch started reason"),
}
measures = {
    "Attempted INR": ("Payments", "DIVIDE(SUM(Payments[amount]),100)"),
    "Attempts": ("Payments", "COUNTROWS(Payments)"),
    "Linked": ("Payments", "SUM(Payments[matched])"),
    "Unlinked": ("Payments", "[Attempts] - [Linked]"),
    "Success rate": (
        "Payments",
        'DIVIDE(CALCULATE([Attempts],Payments[status] IN {"CAPTURED","PROCESSED"}),[Attempts])',
    ),
    "Case count": ("Cases", "COUNTROWS('Cases')"),
    "Reconciled share": (
        "Cases",
        """DIVIDE(CALCULATE([Case count],'Cases'[outcome]="RECONCILED"),[Case count])""",
    ),
    "Settlement delta INR": ("BankControl", "DIVIDE(SUMX(BankControl,ABS(BankControl[delta])),100)"),
    "Exposure INR": ("Issues", "DIVIDE(SUM(Issues[exposure]),100)"),
    "Loss INR": ("Issues", "DIVIDE(SUM(Issues[loss]),100)"),
    "Recovered INR": ("Issues", "DIVIDE(SUM(Issues[recovered]),100)"),
    "Unallocated INR": ("Issues", "DIVIDE(SUM(Issues[unallocated]),100)"),
    "Refund INR": ("Refunds", "DIVIDE(SUM(Refunds[amount]),100)"),
    "Issue count": ("Issues", "COUNTROWS(Issues)"),
    "Open issues": ("Issues", "CALCULATE([Issue count],ISBLANK(Issues[resolved]))"),
    "Average hours": ("Issues", "AVERAGE(Issues[age_hours])"),
    "Breaches": ("Issues", "SUM(Issues[breach])"),
    "Accepted rate": ("Quality", "DIVIDE(SUM(Quality[accepted]),SUM(Quality[received]))"),
    "Duplicate rows": ("Quality", "SUM(Quality[repeats])"),
    "Rejected rows": ("Quality", "SUM(Quality[rejected])"),
    "Load ms": ("Batches", "SUM(Batches[elapsed_ms])"),
    "Successful loads": ("Batches", "COUNTROWS(Batches)"),
    "Failed loads": (
        "Failures",
        "COALESCE(IF(ISFILTERED(Batches[batch]),CALCULATE(COUNTROWS(Failures),TREATAS(VALUES(Batches[batch]),Failures[batch])),COUNTROWS(Failures)),0)",
    ),
    "Pipeline success": ("Batches", "DIVIDE([Successful loads],[Successful loads]+[Failed loads])"),
    "Pareto share": (
        "Issues",
        "VAR CurrentValue = [Exposure INR] RETURN DIVIDE(SUMX(FILTER(ALLSELECTED(Issues[category]),[Exposure INR]>=CurrentValue),[Exposure INR]),CALCULATE([Exposure INR],ALLSELECTED(Issues[category])))",
    ),
    "Resolution count": ("Issues", "CALCULATE([Issue count],NOT ISBLANK(Issues[resolved]))"),
    "Refund flags": ("Issues", 'CALCULATE([Issue count],Issues[category]="EXCESS_REFUND")'),
    "Period label": ("Batches", '"Reconcile360 | " & SELECTEDVALUE(Batches[batch],"All batches")'),
}
tables = []
rels = []
for name, (source, fields) in sources.items():
    columns = [
        dict(
            name=k.rstrip("*"),
            sourceColumn=k.rstrip("*"),
            dataType="int64" if k.endswith("*") else "string",
            summarizeBy="none",
        )
        for k in fields.split()
    ]
    names = [c["name"] for c in columns]
    sql = "SELECT " + ",".join("[" + col + "]" for col in names) + " FROM " + source
    if name == "Payments":
        sql = sql.replace("[occurred]", "LEFT([occurred],7) AS [occurred]")
    if name == "Issues":
        sql = sql.replace("[resolved]", "LEFT([resolved],7) AS [resolved]")
    m = 'Sql.Database("(localdb)\\Reconcile360","Reconcile360DW",[Query="' + sql + '"])'
    items = []
    for title, (entity, expr) in measures.items():
        if entity == name:
            fmt = (
                "0.00%"
                if title.endswith(("share", "rate", "success"))
                else "#,0.00"
                if title.endswith(("INR", "hours"))
                else "#,0"
            )
            items.append(
                dict(
                    name=title,
                    expression=expr,
                    **({} if title == "Period label" else dict(formatString=fmt)),
                )
            )
    tables.append(
        dict(
            name=name,
            columns=columns,
            measures=items,
            partitions=[dict(name=name, mode="import", source=dict(type="m", expression=m))],
        )
    )
    if name not in ("Batches", "Failures"):
        rels.append(
            dict(
                name=str(uuid5(NAMESPACE_URL, name)),
                fromTable=name,
                fromColumn="batch",
                toTable="Batches",
                toColumn="batch",
            )
        )
write(
    model / "model.bim",
    dict(
        name="Reconcile360",
        compatibilityLevel=1600,
        model=dict(
            culture="en-US",
            tables=tables,
            relationships=rels,
            defaultPowerBIDataSourceVersion="powerBI_V3",
        ),
    ),
)
pages = [
    (
        "Executive Overview",
        ["Attempted INR", "Reconciled share", "Exposure INR", "Loss INR", "Recovered INR"],
        [
            ("Monthly payment value", "Payments.occurred", "Attempted INR"),
            ("Exposure by team", "Issues.department", "Exposure INR"),
            ("Decision mix", "Cases.outcome", "Case count"),
        ],
    ),
    (
        "Transaction Reconciliation",
        ["Attempts", "Linked", "Unlinked", "Settlement delta INR"],
        [
            ("Linked payments by channel", "Payments.channel", "Linked"),
            ("Payment attempts by status", "Payments.status", "Attempts"),
            ("Absolute settlement differences", "BankControl.settled", "Settlement delta INR"),
        ],
    ),
    (
        "Revenue Assurance",
        ["Exposure INR", "Loss INR", "Recovered INR", "Refund INR", "Refund flags"],
        [
            ("Suspected exposure by category", "Issues.category", "Exposure INR"),
            ("Cumulative share by exposure rank", "Issues.category", "Pareto share"),
            ("Review value by category", "Issues.category", "Unallocated INR"),
        ],
    ),
    (
        "Exception Operations",
        ["Open issues", "Breaches", "Average hours", "Issue count"],
        [
            ("Team workload", "Issues.department", "Open issues"),
            ("Age by severity", "Issues.severity", "Average hours"),
            ("Resolution month", "Issues.resolved", "Resolution count"),
        ],
    ),
    (
        "Data Quality and Pipeline Monitoring",
        ["Accepted rate", "Duplicate rows", "Rejected rows", "Load ms", "Pipeline success"],
        [
            ("Duration by batch", "Batches.batch", "Load ms"),
            ("Duplicate exports by source", "Quality.source", "Duplicate rows"),
            ("Accepted rows by source", "Quality.source", "Accepted rate"),
        ],
    ),
]
details = [
    (
        "Transaction detail",
        ["Payments.id", "Payments.order_key", "Payments.channel", "Payments.status", "Attempted INR"],
    ),
    (
        "Exception detail",
        [
            "Issues.id",
            "Issues.category",
            "Issues.state",
            "Issues.severity",
            "Issues.department",
            "Exposure INR",
            "Unallocated INR",
        ],
    ),
    (
        "Merchant performance",
        ["Payments.merchant", "Attempts", "Linked", "Success rate", "Attempted INR"],
    ),
]
ids = [uuid5(NAMESPACE_URL, p[0]).hex[:20] for p in pages + details]
write(
    definition / "pages/pages.json",
    dict(pageOrder=ids, activePageName=ids[0]),
    prefix + "pagesMetadata/1.0.0",
)


def field(ref):
    measure = ref in measures
    table, prop = (measures[ref][0], ref) if measure else ref.split(".")
    assert measure or prop in sources[table][1].replace("*", "").split()
    return {
        "Measure" if measure else "Column": dict(
            Expression=dict(SourceRef=dict(Entity=table)), Property=prop
        )
    }


def literal(v):
    return dict(expr=dict(Literal=dict(Value=v)))


def visual(kind, title, roles, x, y, w, h):
    global serial
    serial += 1
    name = uuid5(NAMESPACE_URL, str(serial) + title).hex[:20]
    state = {
        role: dict(
            projections=[
                dict(field=field(r), queryRef=(measures[r][0] + "." + r if r in measures else r))
                for r in refs
            ]
        )
        for role, refs in roles.items()
    }
    props = dict(
        show=literal("true"),
        text=literal("'" + title + "'"),
        fontSize=literal("12D"),
        bold=literal("true"),
    )
    if "Y" in roles:
        state["Tooltips"] = dict(
            projections=[dict(field=field("Period label"), queryRef="Batches.Period label")]
        )
    vis = dict(
        visualType=kind,
        query=dict(queryState=state),
        visualContainerObjects=dict(title=[dict(properties=props)]),
    )
    if kind == "slicer":
        vis["syncGroup"] = dict(groupName="Batch", fieldChanges=True, filterChanges=True)
    obj = dict(
        name=name, position=dict(x=x, y=y, z=serial, width=w, height=h, tabOrder=serial), visual=vis
    )
    write(folder / "visuals" / name / "visual.json", obj, prefix + "visualContainer/2.1.0")


serial = 0
for i, (name, *rest) in enumerate(pages + details):
    folder = definition / "pages" / ids[i]
    page = dict(name=ids[i], displayName=name, displayOption="FitToPage", width=1280, height=720)
    if i < len(pages):
        cards, plots = rest
        visual("card", name, {"Values": ["Period label"]}, 20, 12, 815, 93)
        visual("slicer", "Batch", {"Values": ["Batches.batch"]}, 850, 12, 410, 93)
        width = 1240 // len(cards)
        for j, metric in enumerate(cards):
            visual("card", metric, {"Values": [metric]}, 20 + j * width, 116, width - 8, 108)
        for j, (title, axis, metric) in enumerate(plots):
            kind = (
                "lineChart"
                if axis.endswith(("occurred", "settled", "resolved"))
                else "clusteredBarChart"
            )
            visual(kind, title, {"Category": [axis], "Y": [metric]}, 20 + j * 416, 240, 405, 300)
        dims = (
            details[{0: 2, 1: 0, 2: 1, 3: 1}[i]][1]
            if i != 4
            else ["Batches.batch", "Successful loads", "Load ms"]
        )
        visual("tableEx", "Detail   /   select a row to inspect", {"Values": dims}, 20, 555, 1240, 150)
    else:
        dims = rest[0]
        page.update(
            visibility="HiddenInViewMode",
            pageBinding=dict(
                name=ids[i] + "bind",
                type="Drillthrough",
                parameters=[dict(name="detail", boundFilter="focus", fieldExpr=field(dims[0]))],
            ),
            filterConfig=dict(
                filters=[
                    dict(
                        name="focus", field=field(dims[0]), type="Categorical", howCreated="Drillthrough"
                    )
                ]
            ),
        )
        visual("tableEx", name, {"Values": dims}, 20, 20, 1240, 680)
    write(folder / "page.json", page, prefix + "page/2.0.0")
print(count, "validated project files,", serial, "visuals")
files = list((definition / "pages").glob("*/visuals/*/visual.json"))
assert len(files) == serial, (
    "Stale visual files. Preserve the existing report outside powerbi and regenerate."
)
for page in ids:
    boxes = []
    for p in (definition / "pages" / page / "visuals").glob("*/visual.json"):
        pos = json.loads(p.read_text(encoding="utf8"))["position"]
        x, y = pos["x"], pos["y"]
        right, bottom = x + pos["width"], y + pos["height"]
        assert 0 <= x < right <= 1280 and 0 <= y < bottom <= 720
        for a, b, c, d in boxes:
            assert right <= a or c <= x or bottom <= b or d <= y, p
        boxes.append((x, y, right, bottom))
