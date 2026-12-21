"""Generate PBIP/TMSL/PBIR and validate every report file against Microsoft schemas."""

import csv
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
        "batch id source_key category severity department merchant exposure* unallocated* state created deadline loss* recovered* age_hours* breach* cause resolved owner action reason_group",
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
        "VAR CurrentValue = [Exposure INR] RETURN DIVIDE(SUMX(FILTER(ALLSELECTED(Issues[reason_group]),[Exposure INR]>=CurrentValue),[Exposure INR]),CALCULATE([Exposure INR],ALLSELECTED(Issues[reason_group])))",
    ),
    "Recovery rate": ("Issues", "DIVIDE([Recovered INR],[Loss INR])"),
    "SLA met": ("Issues", "DIVIDE([Issue count]-[Breaches],[Issue count])"),
    "Severity color": (
        "Issues",
        """SWITCH(SELECTEDVALUE(Issues[severity]),"Critical","#B91C1C","High","#92400E","Review","#1D4ED8","#334155")""",
    ),
    "SLA color": ("Issues", """IF([Breaches]>0,"#B91C1C","#166534")"""),
    "Resolution count": ("Issues", "CALCULATE([Issue count],NOT ISBLANK(Issues[resolved]))"),
    "Refund flags": ("Issues", 'CALCULATE([Issue count],Issues[category]="EXCESS_REFUND")'),
    "Period label": (
        "Batches",
        'SWITCH(TRUE(),NOT ISFILTERED(Batches[batch]),"All batches",HASONEVALUE(Batches[batch]),SELECTEDVALUE(Batches[batch]),FORMAT(COUNTROWS(VALUES(Batches[batch])),"0") & " batches")',
    ),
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
    schema, item = source.split(".")
    selected = ", ".join(json.dumps(col) for col in names if col != "reason_group")
    steps = [
        r'Database = Sql.Database("(localdb)\Reconcile360", "Reconcile360DW")',
        f'Source = Database{{[Schema="{schema}", Item="{item}"]}}[Data]',
        f"Projected = Table.SelectColumns(Source, {{{selected}}})",
    ]
    if name in ("Payments", "Issues"):
        date = "occurred" if name == "Payments" else "resolved"
        steps.append(
            'Monthly = Table.TransformColumns(Projected, {{"'
            + date
            + '", each Text.Start(_, 7), type nullable text}})'
        )
    if name == "Issues":
        steps.append(
            'Grouped = Table.AddColumn(Monthly, "reason_group", each if [cause] = null or [cause] = "" then [category] else [cause], type text)'
        )
    previous = steps[-1].split(" = ")[0]
    types = ", ".join(
        '{"' + col["name"] + '", ' + ("Int64.Type" if col["dataType"] == "int64" else "type text") + "}"
        for col in columns
    )
    steps.append(f'Typed = Table.TransformColumnTypes({previous}, {{{types}}}, "en-US")')
    m = "let\n    " + ",\n    ".join(steps) + "\nin\n    Typed"
    items = []
    for title, (entity, expr) in measures.items():
        if entity == name:
            fmt = (
                "0.00%"
                if title.endswith(("share", "rate", "success", "met"))
                else "#,0.00"
                if title.endswith(("INR", "hours"))
                else "#,0"
            )
            items.append(
                dict(
                    name=title,
                    expression=expr,
                    **(
                        {}
                        if title == "Period label" or title.endswith(" color")
                        else dict(formatString=fmt)
                    ),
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
# Departments see their own queue and shared batch metadata. Unrelated fact tables
# have no department key, so explicitly deny rows instead of leaking totals.
with Path("config/rules.csv").open(encoding="utf-8-sig", newline="") as source:
    departments = sorted({r["department"] for r in csv.DictReader(source)})
roles = [
    dict(
        name="Operations - " + dept,
        modelPermission="read",
        tablePermissions=[
            dict(
                name=name,
                filterExpression=(
                    'Issues[department] = "' + dept.replace('"', '""') + '"'
                    if name == "Issues"
                    else "FALSE()"
                ),
            )
            for name in sources
            if name != "Batches"
        ],
    )
    for dept in departments
]
write(
    model / "model.bim",
    dict(
        name="Reconcile360",
        compatibilityLevel=1600,
        model=dict(
            culture="en-US",
            tables=tables,
            relationships=rels,
            roles=roles,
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
            ("Cumulative share by exposure rank", "Issues.reason_group", "Pareto share"),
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
            "Issues.owner",
            "Issues.source_key",
            "Issues.action",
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


def color(hex_code):
    return {"solid": {"color": literal(f"'{hex_code}'")}}


def button(page_id, text, target, order):
    name = uuid5(NAMESPACE_URL, page_id + text).hex[:20]
    link = dict(show=literal("true"), type=literal(f"'{target}'"))

    def styled(**props):
        return [
            dict(properties=dict(show=literal("true"))),
            dict(properties=props, selector=dict(id="default")),
        ]

    vis = dict(
        visualType="actionButton",
        objects=dict(
            text=styled(
                text=literal(f"'{text}'"),
                fontSize=literal("11D"),
                fontColor=color("#FFFFFF"),
                horizontalAlignment=literal("'center'"),
            ),
            fill=styled(fillColor=color("#1D4ED8")),
            icon=[dict(properties=dict(show=literal("false")))],
            outline=[dict(properties=dict(show=literal("false")))],
        ),
        visualContainerObjects=dict(visualLink=[dict(properties=link)]),
    )
    pos = dict(x=1110, y=26, width=150, height=48, z=order, tabOrder=order)
    write(
        definition / "pages" / page_id / "visuals" / name / "visual.json",
        dict(name=name, position=pos, visual=vis),
        prefix + "visualContainer/2.1.0",
    )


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
    header = roles.get("Values") == ["Period label"]
    props = dict(
        show=literal("true"),
        text=literal("'" + title + "'"),
        fontSize=literal("16D" if header else "11D"),
        fontColor=color("#FFFFFF" if header else "#142B49"),
        bold=literal("true"),
    )
    if "Y" in roles:
        metric = roles["Y"][0]
        extra = {
            "Pareto share": "Exposure INR",
            "Open issues": "SLA met",
            "Linked": "Unlinked",
            "Exposure INR": "Issue count",
            "Attempted INR": "Success rate",
            "Average hours": "Breaches",
        }
        state["Tooltips"] = dict(
            projections=[
                dict(field=field(k), queryRef=measures[k][0] + "." + k)
                for k in [extra.get(metric, "Period label")]
            ]
        )
    vis = dict(
        visualType=kind,
        query=dict(queryState=state),
        visualContainerObjects=dict(title=[dict(properties=props)]),
    )
    if kind == "slicer":
        vis["syncGroup"] = dict(groupName="Batch", fieldChanges=True, filterChanges=True)
        vis["objects"] = dict(data=[dict(properties=dict(mode=literal("'Dropdown'")))])
    if kind == "card":
        label_color = color("#DBEAFE" if header else "#142B49")
        if title == "Breaches":
            label_color = {"solid": {"color": {"expr": field("SLA color")}}}
        vis["objects"] = dict(
            categoryLabels=[dict(properties=dict(show=literal("false")))],
            labels=[
                dict(properties=dict(fontSize=literal("15D" if header else "21D"), color=label_color))
            ],
        )
    if kind == "tableEx" and "Issues.severity" in roles["Values"]:
        vis["objects"] = dict(
            values=[
                dict(
                    properties=dict(fontColor={"solid": {"color": {"expr": field("Severity color")}}}),
                    selector=dict(
                        metadata="Issues.severity", data=[dict(dataViewWildcard=dict(matchingOption=1))]
                    ),
                )
            ]
        )
    if kind in ("lineChart", "clusteredBarChart"):
        order_by = roles["Category"][0] if kind == "lineChart" else metric
        if metric == "Pareto share":
            order_by = "Exposure INR"
        vis["query"]["sortDefinition"] = dict(
            sort=[
                dict(
                    field=field(order_by), direction="Ascending" if kind == "lineChart" else "Descending"
                )
            ]
        )
    vis["visualContainerObjects"]["background"] = [
        dict(
            properties=dict(
                show=literal("true"),
                color=color("#142B49" if header else "#FFFFFF"),
                transparency=literal("0D"),
            )
        )
    ]
    obj = dict(
        name=name, position=dict(x=x, y=y, z=serial, width=w, height=h, tabOrder=serial), visual=vis
    )
    write(folder / "visuals" / name / "visual.json", obj, prefix + "visualContainer/2.1.0")
    return name


serial = 0
for i, (name, *rest) in enumerate(pages + details):
    folder = definition / "pages" / ids[i]
    page = dict(
        name=ids[i],
        displayName=name,
        displayOption="FitToPage",
        width=1280,
        height=720,
        objects=dict(
            background=[dict(properties=dict(color=color("#F4F6F9"), transparency=literal("0D")))]
        ),
    )
    if i < len(pages):
        cards, plots = rest
        visual("card", name, {"Values": ["Period label"]}, 20, 12, 704, 93)
        visual("slicer", "Batch", {"Values": ["Batches.batch"]}, 740, 12, 350, 93)
        button(ids[i], "Reset batch", "ClearAllSlicers", 90 + i)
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
        dims = [
            details[2][1],
            details[0][1],
            [
                "Issues.id",
                "Issues.reason_group",
                "Issues.severity",
                "Exposure INR",
                "Loss INR",
                "Recovered INR",
                "Recovery rate",
            ],
            [
                "Issues.id",
                "Issues.department",
                "Issues.severity",
                "Issues.state",
                "Average hours",
                "Breaches",
                "SLA met",
            ],
            ["Batches.batch", "Successful loads", "Failed loads", "Load ms", "Accepted rate"],
        ][i]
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
        button(ids[i], "Back", "Back", 90 + i)
        visual("tableEx", name, {"Values": dims}, 20, 90, 1240, 610)
    write(folder / "page.json", page, prefix + "page/2.0.0")
serial += len(ids)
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
