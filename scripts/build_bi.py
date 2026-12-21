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
        dataColors=["#2663D9", "#008477", "#C25C27", "#536D91", "#AC3841", "#6878B7"],
        background="#FFFFFF",
        foreground="#102E4C",
        tableAccent="#007D74",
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
        "batch id source_key category severity department merchant exposure* unallocated* state created deadline loss* recovered* age_hours* breach* cause resolved owner action reason_group control_label resolution_period",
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
    "Pipeline success": (
        "Batches",
        "IF(NOT ISBLANK([Received rows]),DIVIDE([Successful loads],[Successful loads]+[Failed loads]))",
    ),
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
    "SLA color": ("Issues", """IF([Open overdue]>0,"#AD313D","#006B60")"""),
    "Resolution count": ("Issues", "CALCULATE([Issue count],NOT ISBLANK(Issues[resolved]))"),
    "Refund flags": ("Issues", 'CALCULATE([Issue count],KEEPFILTERS(Issues[category]="EXCESS_REFUND"))'),
    "Link rate": ("Payments", "DIVIDE([Linked],[Attempts])"),
    "Received rows": ("Quality", "SUM(Quality[received])"),
    "Accepted rows": ("Quality", "SUM(Quality[accepted])"),
    "Repeat rate": ("Quality", "DIVIDE([Duplicate rows],[Received rows])"),
    "Open overdue": ("Issues", "COALESCE(CALCULATE([Open issues],KEEPFILTERS(Issues[breach]=1)),0)"),
    "Open overdue INR": (
        "Issues",
        "COALESCE(CALCULATE([Exposure INR],ISBLANK(Issues[resolved]),KEEPFILTERS(Issues[breach]=1)),0)",
    ),
    "Overdue share": ("Issues", "DIVIDE([Open overdue],[Open issues])"),
    "Exposure share": (
        "Issues",
        "DIVIDE([Exposure INR],CALCULATE([Exposure INR],ALLSELECTED(Issues[department])))",
    ),
    "Overview insight": (
        "Issues",
        """
VAR Teams = TOPN(1, VALUES(Issues[department]), [Exposure INR], DESC, Issues[department], ASC)
RETURN IF([Exposure INR]>0,
    MAXX(Teams, Issues[department]) & " holds " &
    FORMAT(DIVIDE(MAXX(Teams,[Exposure INR]),[Exposure INR]), "0.0%") & " of gross exposure",
    "No positive exposure in this selection") & "     /     " &
    FORMAT(COALESCE([Open issues],0),"#,0") & " open issues"
""",
    ),
    "Payment insight": (
        "Payments",
        """
VAR Channels = TOPN(1, VALUES(Payments[channel]), [Unlinked], DESC, Payments[channel], ASC)
RETURN SWITCH(TRUE(), ISBLANK([Attempts]), "No payments in this selection",
    [Unlinked]=0, "All attempts are linked",
    UPPER(MAXX(Channels,Payments[channel])) & " accounts for " &
    FORMAT(MAXX(Channels,[Unlinked]),"#,0") & " of " & FORMAT([Unlinked],"#,0") &
    " unlinked attempts")
""",
    ),
    "Revenue insight": (
        "Issues",
        """
VAR Causes = TOPN(1,VALUES(Issues[control_label]),[Exposure INR],DESC,Issues[control_label],ASC)
RETURN IF([Exposure INR]>0,
    MAXX(Causes,Issues[control_label]) & " accounts for " &
    FORMAT(DIVIDE(MAXX(Causes,[Exposure INR]),[Exposure INR]),"0.0%") & " of gross exposure",
    "No positive exposure in this selection")
""",
    ),
    "Queue insight": (
        "Issues",
        """
VAR Teams = TOPN(1,VALUES(Issues[department]),[Open overdue],DESC,Issues[department],ASC)
RETURN IF([Open overdue]=0,"No open cases past deadline",
    MAXX(Teams,Issues[department]) & " has " & FORMAT(MAXX(Teams,[Open overdue]),"#,0") &
    " of " & FORMAT([Open overdue],"#,0") & " overdue cases") &
    "     /     " & FORMAT(COALESCE([Resolution count],0),"#,0") & " resolved"
""",
    ),
    "Quality insight": (
        "Quality",
        """
VAR Sources = TOPN(1,VALUES(Quality[source]),[Duplicate rows],DESC,Quality[source],ASC)
RETURN IF(ISBLANK([Received rows]),"No quality records in this selection",
    IF([Duplicate rows]>0,SUBSTITUTE(MAXX(Sources,Quality[source]),"_"," ") & " accounts for " &
    FORMAT(DIVIDE(MAXX(Sources,[Duplicate rows]),[Duplicate rows]),"0.0%") & " of repeated rows",
    "No repeated rows") & "     /     " & FORMAT([Failed loads],"#,0") & IF([Failed loads]=1," failed load"," failed loads"))
""",
    ),
    "Attribution insight": (
        "Issues",
        """
VAR Drivers = TOPN(1,VALUES(Issues[control_label]),[Unallocated INR],DESC,Issues[control_label],ASC)
VAR Remaining = ROUND([Unallocated INR]-MAXX(Drivers,[Unallocated INR]),2)
RETURN IF([Unallocated INR]>0,
  MAXX(Drivers,Issues[control_label]) &
  IF(Remaining>0, " leads   /   INR " & FORMAT(Remaining,"#,0.00") & " in other controls",
    " accounts for the entire balance"),
  "No value awaiting attribution")
""",
    ),
    "Batch label": ("Payments", 'SELECTEDVALUE(Payments[batch],"Multiple batches")'),
    "Payment label": ("Payments", 'SELECTEDVALUE(Payments[id],"Select one payment")'),
    "Order label": ("Payments", 'SELECTEDVALUE(Payments[order_key],"No single order")'),
    "Channel label": ("Payments", 'UPPER(SELECTEDVALUE(Payments[channel],"Multiple channels"))'),
    "Merchant label": ("Payments", 'SELECTEDVALUE(Payments[merchant],"All merchants")'),
    "Status label": ("Payments", 'SELECTEDVALUE(Payments[status],"Multiple statuses")'),
    "Month label": ("Payments", 'SELECTEDVALUE(Payments[occurred],"Multiple months")'),
    "Link label": (
        "Payments",
        'SWITCH(TRUE(),NOT HASONEVALUE(Payments[id]),"Select a payment",[Linked]=1,"Linked","Unlinked")',
    ),
    "Payment action label": (
        "Payments",
        """
        SWITCH(TRUE(), NOT HASONEVALUE(Payments[id]),"Drill through from a payment ID",
        [Linked]=1,"Allocation found. Check bank credit separately.",
        SELECTEDVALUE(Payments[status]) IN {"CAPTURED","PROCESSED"},
        "Check settlement records against the payment reference.",
        "Check gateway status before investigating settlement.")
    """,
    ),
    "Case label": ("Issues", 'SELECTEDVALUE(Issues[id],"Select one case")'),
    "Control label": ("Issues", 'SELECTEDVALUE(Issues[control_label],"Multiple controls")'),
    "Source label": ("Issues", 'SELECTEDVALUE(Issues[source_key],"No single source")'),
    "Action label": ("Issues", 'SELECTEDVALUE(Issues[action],"Drill through from a case ID")'),
    "Team label": ("Issues", 'SELECTEDVALUE(Issues[department],"Multiple teams")'),
    "Owner label": ("Issues", 'COALESCE(SELECTEDVALUE(Issues[owner]),"Unassigned")'),
    "State label": ("Issues", 'SELECTEDVALUE(Issues[state],"Multiple states")'),
    "Severity label": ("Issues", 'SELECTEDVALUE(Issues[severity],"Multiple levels")'),
    "Deadline label": ("Issues", 'SUBSTITUTE(LEFT(SELECTEDVALUE(Issues[deadline]),16),"T"," ")'),
    "Recovery label": (
        "Issues",
        'IF(ISBLANK([Recovery rate]),"No recorded loss",FORMAT([Recovery rate],"0.0%"))',
    ),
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
    derived = {"reason_group", "control_label", "resolution_period"}
    selected = ", ".join(json.dumps(col) for col in names if col not in derived)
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
        steps.extend(
            [
                'Labeled = Table.AddColumn(Monthly, "control_label", each Text.Proper(Text.Replace([category], "_", " "), "en-US"), type text)',
                'Grouped = Table.AddColumn(Labeled, "reason_group", each if [cause] = null or [cause] = "" then [control_label] else [cause], type text)',
                'Periods = Table.AddColumn(Grouped, "resolution_period", each if [resolved] = null then "Still open" else [resolved], type text)',
            ]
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
                    expression=expr.strip(),
                    **(
                        {}
                        if title == "Period label" or title.endswith((" color", " insight", " label"))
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
NAVY = "#102E4C"
TEAL = "#00786D"
BLUE = "#265FC7"
RUST = "#AF4C24"
RED = "#AB303C"
SLATE = "#425F80"
WHITE = "#FFFFFF"
MINT = "#E0F4EF"
PEACH = "#FFF0E6"
ICE = "#E6EFFF"

# Each page has a filter-aware headline, a row of KPIs and two rows of panels.
# Keep the drill-through keys in the source tables even when columns have friendly labels.
merchant = ["Payments.merchant", "Attempts", "Linked", "Link rate", "Success rate", "Attempted INR"]
payment = ["Payments.id", "Payments.channel", "Payments.status", "Link label", "Attempted INR"]
queue = ["Issues.id", "Issues.department", "Issues.severity", "Issues.state", "Exposure INR"]
pages = [
    (
        "Executive Overview",
        "Overview insight",
        [
            ("Attempted value · INR", "Attempted INR", BLUE, ICE),
            ("Reconciled cases", "Reconciled share", TEAL, MINT),
            ("Gross exposure · INR", "Exposure INR", RUST, PEACH),
            ("Confirmed loss · INR", "Loss INR", NAVY, WHITE),
            ("Recovered · INR", "Recovered INR", TEAL, WHITE),
        ],
    ),
    (
        "Transaction Reconciliation",
        "Payment insight",
        [
            ("Payment attempts", "Attempts", NAVY, WHITE),
            ("Linked", "Linked", TEAL, MINT),
            ("Unlinked", "Unlinked", RUST, PEACH),
            ("Gateway success", "Success rate", BLUE, ICE),
            ("Settlement gap · INR", "Settlement delta INR", NAVY, WHITE),
        ],
    ),
    (
        "Revenue Assurance",
        "Revenue insight",
        [
            ("Gross exposure · INR", "Exposure INR", RUST, PEACH),
            ("Awaiting attribution · INR", "Unallocated INR", BLUE, ICE),
            ("Excess refund cases", "Refund flags", NAVY, WHITE),
            ("Confirmed loss · INR", "Loss INR", NAVY, WHITE),
            ("Recovered · INR", "Recovered INR", TEAL, MINT),
        ],
    ),
    (
        "Exception Operations",
        "Queue insight",
        [
            ("Open cases", "Open issues", NAVY, WHITE),
            ("Overdue cases", "Open overdue", RED, PEACH),
            ("Overdue exposure · INR", "Open overdue INR", RUST, WHITE),
            ("Mean age · hours", "Average hours", BLUE, ICE),
            ("Within SLA", "SLA met", TEAL, MINT),
        ],
    ),
    (
        "Data Quality and Pipeline Monitoring",
        "Quality insight",
        [
            ("Acceptance rate", "Accepted rate", TEAL, MINT),
            ("Repeated rows", "Duplicate rows", RUST, PEACH),
            ("Rejected rows", "Rejected rows", NAVY, WHITE),
            ("Load time · ms", "Load ms", NAVY, WHITE),
            ("Pipeline success", "Pipeline success", BLUE, ICE),
        ],
    ),
]
details = [
    ("Transaction detail", "Payments.id"),
    ("Exception detail", "Issues.id"),
    ("Merchant performance", "Payments.merchant"),
]
ids = [uuid5(NAMESPACE_URL, p[0]).hex[:20] for p in pages + details]
write(
    definition / "pages/pages.json",
    dict(pageOrder=ids, activePageName=ids[0]),
    prefix + "pagesMetadata/1.0.0",
)

aliases = {
    "Payments.merchant": "Merchant",
    "Payments.id": "Payment ID",
    "Payments.channel": "Channel",
    "Payments.matched": "Linked",
    "Payments.status": "Status",
    "Payments.order_key": "Order",
    "Issues.id": "Case ID",
    "Issues.reason_group": "Reason",
    "Issues.control_label": "Control",
    "Issues.severity": "Severity",
    "Issues.state": "State",
    "Issues.department": "Team",
    "Issues.resolution_period": "Period",
    "Batches.batch": "Batch",
    "Quality.source": "Source",
    "Exposure INR": "Exposure",
    "Attempted INR": "Value (INR)",
    "Issue count": "Cases",
    "Pareto share": "Cumulative",
    "Accepted rate": "Accepted",
    "Duplicate rows": "Repeats",
    "Rejected rows": "Rejected",
    "Open issues": "Open",
    "Open overdue": "Overdue",
    "Pipeline success": "Success",
    "Failed loads": "Failed",
    "Successful loads": "Loaded",
    "Unallocated INR": "Unallocated",
    "Received rows": "Received",
    "SLA met": "Within SLA",
    "Load ms": "Time (ms)",
    "Success rate": "Success",
    "Link rate": "Linked %",
    "Exposure share": "Share",
    "Average hours": "Age (h)",
    "Unlinked": "Unlinked",
    "Link label": "Link status",
}


def field(ref):
    measure = ref in measures
    table, prop = (measures[ref][0], ref) if measure else ref.split(".")
    assert measure or prop in sources[table][1].replace("*", "").split()
    return {
        "Measure" if measure else "Column": dict(
            Expression=dict(SourceRef=dict(Entity=table)), Property=prop
        )
    }


def refname(ref):
    return measures[ref][0] + "." + ref if ref in measures else ref


def projection(ref):
    item = dict(field=field(ref), queryRef=refname(ref))
    if ref in aliases:
        item["displayName"] = aliases[ref]
    return item


def literal(v):
    return dict(expr=dict(Literal=dict(Value=v)))


def text_value(value):
    return literal("'" + value.replace("'", "''") + "'")


def number(n):
    return literal(str(n) + "D")


def color(code):
    return {"solid": {"color": text_value(code)}}


def style(**properties):
    return [dict(properties=properties)]


yes, no = literal("true"), literal("false")


def place(
    slot, kind, box, title, roles, objects, *, bg=WHITE, sort=None, heading=False, action=None, alt=None
):
    x, y, width, height = box
    container = dict(
        background=style(show=yes, color=color(bg), transparency=number(0)),
        border=style(
            show=yes, color=color(bg if bg != WHITE else "#DCE5F0"), radius=number(9), width=number(1)
        ),
        padding=style(top=number(7), bottom=number(6), left=number(12), right=number(12)),
        general=style(altText=text_value(alt or title)),
    )
    if title:
        container["title"] = style(
            show=yes,
            text=text_value(title),
            bold=yes,
            fontSize=number(16 if heading else 11 if kind in ("card", "slicer") else 12),
            fontColor=color(WHITE if heading else SLATE if kind == "card" else NAVY),
        )
    if action:
        container["visualLink"] = style(show=yes, type=text_value(action))
    vis = dict(visualType=kind, objects=objects, visualContainerObjects=container)
    if roles:
        query = dict(
            queryState={
                role: dict(projections=[projection(r) for r in refs]) for role, refs in roles.items()
            }
        )
        if sort:
            query["sortDefinition"] = dict(
                sort=[dict(field=field(metric), direction=direction) for metric, direction in sort]
            )
        vis["query"] = query
    if kind == "slicer":
        vis["syncGroup"] = dict(groupName="Batch", fieldChanges=True, filterChanges=True)
    name = uuid5(NAMESPACE_URL, folder.name + "/" + slot).hex[:20]
    pos = dict(x=x, y=y, width=width, height=height, z=len(order), tabOrder=len(order))
    order.append(name)
    write(
        folder / "visuals" / name / "visual.json",
        dict(name=name, position=pos, visual=vis),
        prefix + "visualContainer/2.1.0",
    )


def button(label, action, box):
    def styled(**props):
        return style(show=yes) + [dict(properties=props, selector=dict(id="default"))]

    objects = dict(
        text=styled(
            text=text_value(label),
            fontSize=number(11),
            fontColor=color(WHITE),
            horizontalAlignment=text_value("center"),
        ),
        fill=styled(fillColor=color("#1956BB"), transparency=number(0)),
        icon=style(show=no),
        outline=style(show=no),
    )
    place("button", "actionButton", box, "", {}, objects, bg="#1956BB", action=action, alt=label)


def card(slot, box, title, metric, ink=NAVY, bg=WHITE, size=22, heading=False):
    value_color = color(ink)
    if metric == "Open overdue":
        value_color = {"solid": {"color": {"expr": field("SLA color")}}}
    # Leave the currency cards on automatic units. Counts must show the full value.
    labels = dict(fontSize=number(size), color=value_color)
    if (
        not metric.endswith("INR")
        or title.startswith(("Attempt ", "Gross exposure ", "Unallocated "))
        and box[2] >= 300
    ):
        labels["labelDisplayUnits"] = number(1)
    objects = dict(categoryLabels=style(show=no), labels=style(**labels))
    place(slot, "card", box, title, {"Values": [metric]}, objects, bg=bg, heading=heading)


def headline(title, measure, detail=False):
    width = 1074 if detail else 782
    card("heading", (18, 14, width, 90), title, measure, "#C4F5EC", NAVY, 14, True)
    if not detail:
        place(
            "batch",
            "slicer",
            (812, 14, 280, 90),
            "Reporting batch",
            {"Values": ["Batches.batch"]},
            dict(
                data=style(mode=text_value("Dropdown")),
                header=style(show=no),
                items=style(fontColor=color(NAVY), textSize=number(11)),
            ),
        )
    button(
        "Back" if detail else "Reset batch", "Back" if detail else "ClearAllSlicers", (1104, 14, 158, 90)
    )


def kpis(items):
    n = len(items)
    for i, (label, metric, ink, bg) in enumerate(items):
        start, end = i * 1256 // n, (i + 1) * 1256 // n
        card("kpi" + str(i), (18 + start, 116, end - start - 12, 88), label, metric, ink, bg)


def chart(slot, box, title, axis, metric, ink, tips, *, trend=False):
    kind = "lineChart" if trend else "clusteredBarChart"
    objects = dict(
        dataPoint=style(defaultColor=color(ink)),
        categoryAxis=style(
            show=yes,
            showAxisTitle=no,
            labelColor=color(SLATE),
            fontSize=number(10),
            maximumSize=number(44),
        ),
        valueAxis=style(
            show=yes if trend else no,
            showAxisTitle=no,
            labelColor=color(SLATE),
            fontSize=number(9),
            gridlineColor=color("#E3EBF3"),
            labelDisplayUnits=number(1000000 if trend else 1),
        ),
        labels=style(
            show=no if metric == "Settlement delta INR" else yes,
            color=color(NAVY),
            fontSize=number(10),
            labelPrecision=number(2 if metric.endswith("INR") else 0),
            labelDisplayUnits=number(1000000 if trend else 1),
            labelPosition=text_value("Above" if trend else "OutsideEnd"),
        ),
    )
    if trend:
        objects["lineStyles"] = style(showMarker=yes, markerSize=number(7), strokeWidth=number(3))
    place(
        slot,
        kind,
        box,
        title,
        dict(Category=[axis], Y=[metric], Tooltips=tips),
        objects,
        sort=[(axis, "Ascending")] if trend else [(metric, "Descending")],
    )


def table(slot, box, title, cols, weights, sort, totals=True):
    assert len(cols) == len(weights) and sort in cols
    widths = [int((box[2] - 52) * w / sum(weights)) for w in weights]
    objects = dict(
        columnHeaders=style(
            autoSizeColumnWidth=no,
            columnAdjustment=text_value("fixedWidth"),
            fontColor=color(SLATE),
            backColor=color("#EAF1FA"),
            fontSize=number(10),
            bold=yes,
            wordWrap=no,
        ),
        columnWidth=[
            dict(properties=dict(value=number(width)), selector=dict(metadata=refname(ref)))
            for ref, width in zip(cols, widths)
        ],
        values=style(
            fontSize=number(10),
            fontColorPrimary=color(NAVY),
            fontColorSecondary=color(NAVY),
            backColorPrimary=color(WHITE),
            backColorSecondary=color("#F3F7FB"),
            wordWrap=no,
        ),
        grid=style(rowPadding=number(3), gridVertical=no, gridHorizontal=no),
        total=style(totals=yes if totals else no, fontSize=number(10), bold=yes),
    )
    if "Issues.severity" in cols:
        objects["values"].append(
            dict(
                properties=dict(fontColor={"solid": {"color": {"expr": field("Severity color")}}}),
                selector=dict(
                    metadata="Issues.severity", data=[dict(dataViewWildcard=dict(matchingOption=1))]
                ),
            )
        )
    place(slot, "tableEx", box, title, {"Values": cols}, objects, sort=[(sort, "Descending")])


def split(y, left, height=240):
    return (18, y, left, height), (30 + left, y, 1232 - left, height)


def main_page(i):
    title, insight, metrics = pages[i]
    display = [
        "Executive overview",
        "Transaction reconciliation",
        "Revenue assurance",
        "Exception operations",
        "Data quality & pipeline",
    ][i]
    headline(f"Reconcile360     /     {i + 1:02d}     {display}", insight)
    kpis(metrics)
    a, b = split(216, 563)
    c, d = split(468, 667, 238)
    if i == 0:
        chart(
            "trend",
            a,
            "Monthly payment value  ·  INR",
            "Payments.occurred",
            "Attempted INR",
            BLUE,
            ["Attempts", "Success rate"],
            trend=True,
        )
        chart(
            "teams",
            b,
            "Gross exposure by team  ·  INR",
            "Issues.department",
            "Exposure INR",
            RUST,
            ["Exposure share", "Issue count", "Open overdue"],
        )
        table(
            "merchants",
            c,
            "Merchant performance  ·  right-click to drill through",
            merchant,
            [99, 84, 75, 96, 86, 150],
            "Attempted INR",
        )
        chart(
            "mix",
            d,
            "Reconciliation outcomes  ·  cases",
            "Cases.outcome",
            "Case count",
            TEAL,
            ["Period label"],
        )
    elif i == 1:
        chart(
            "channels",
            a,
            "Unlinked attempts by channel",
            "Payments.channel",
            "Unlinked",
            RUST,
            ["Linked", "Link rate", "Attempts"],
        )
        chart(
            "status",
            b,
            "Payment attempts by status",
            "Payments.status",
            "Attempts",
            BLUE,
            ["Attempted INR", "Unlinked"],
        )
        c, d = split(468, 764, 238)
        table(
            "payments",
            c,
            "Largest attempts  ·  right-click a payment ID to inspect",
            payment,
            [280, 90, 105, 77, 122],
            "Attempted INR",
            False,
        )
        chart(
            "gap",
            d,
            "Absolute settlement gap  ·  INR",
            "BankControl.settled",
            "Settlement delta INR",
            RUST,
            ["Period label"],
            trend=True,
        )
    elif i == 2:
        a, b = split(216, 616)
        chart(
            "controls",
            a,
            "Gross exposure by control  ·  INR",
            "Issues.control_label",
            "Exposure INR",
            RUST,
            ["Issue count", "Loss INR", "Recovered INR", "Recovery rate"],
        )
        card(
            "unallocated",
            (b[0], b[1], b[2], 114),
            "Awaiting attribution",
            "Attribution insight",
            TEAL,
            MINT,
            14,
        )
        card(
            "refund-amount",
            (b[0], 342, 302, 114),
            "Refund value  \u00b7  INR",
            "Refund INR",
            BLUE,
            WHITE,
            20,
        )
        card("recovery", (b[0] + 314, 342, 302, 114), "Recovery rate", "Recovery label", NAVY, WHITE, 16)
        # The Pareto table below keeps tied causes at the same cumulative share.
        c, d = split(468, 587, 238)
        table(
            "pareto",
            c,
            "Exposure concentration  ·  cumulative share",
            ["Issues.reason_group", "Issue count", "Exposure INR", "Pareto share"],
            [180, 68, 130, 108],
            "Exposure INR",
            False,
        )
        table(
            "cases",
            d,
            "Largest findings  ·  right-click a case ID to inspect",
            ["Issues.id", "Issues.severity", "Exposure INR", "Unallocated INR"],
            [244, 88, 116, 120],
            "Exposure INR",
            False,
        )
    elif i == 3:
        a, b = split(216, 480)
        chart(
            "overdue",
            a,
            "Overdue cases by team",
            "Issues.department",
            "Open overdue",
            RED,
            ["Open issues", "Overdue share", "Open overdue INR"],
        )
        table(
            "teams",
            b,
            "Team workload and service levels",
            [
                "Issues.department",
                "Open issues",
                "Open overdue",
                "Overdue share",
                "Average hours",
                "SLA met",
            ],
            [127, 73, 95, 134, 95, 103],
            "Open overdue",
        )
        c, d = split(468, 773, 238)
        table(
            "queue",
            c,
            "Cases by exposure  ·  right-click a case ID to inspect",
            queue,
            [266, 105, 90, 103, 132],
            "Exposure INR",
            False,
        )
        table(
            "resolutions",
            d,
            "Resolution month and open backlog",
            ["Issues.resolution_period", "Issue count", "Average hours", "SLA met"],
            [114, 72, 89, 106],
            "Issue count",
            False,
        )
    else:
        chart(
            "repeats",
            a,
            "Rows received by source",
            "Quality.source",
            "Received rows",
            TEAL,
            ["Duplicate rows", "Repeat rate"],
        )
        chart(
            "duration",
            b,
            "Load time by batch  ·  ms",
            "Batches.batch",
            "Load ms",
            BLUE,
            ["Accepted rate", "Duplicate rows"],
        )
        table(
            "sources",
            c,
            "Source quality  ·  accepted vs received",
            [
                "Quality.source",
                "Received rows",
                "Accepted rows",
                "Duplicate rows",
                "Rejected rows",
                "Accepted rate",
            ],
            [140, 100, 116, 90, 85, 90],
            "Duplicate rows",
        )
        table(
            "loads",
            d,
            "Batch history  ·  attempts and retries",
            ["Batches.batch", "Successful loads", "Failed loads", "Load ms", "Pipeline success"],
            [185, 72, 72, 95, 106],
            "Failed loads",
        )


def detail_page(i):
    title, key = details[i]
    page.update(
        visibility="HiddenInViewMode",
        pageBinding=dict(
            name=ids[i + 5] + "bind",
            type="Drillthrough",
            parameters=[dict(name="detail", boundFilter="focus", fieldExpr=field(key))],
        ),
        filterConfig=dict(
            filters=[dict(name="focus", field=field(key), type="Categorical", howCreated="Drillthrough")]
        ),
    )
    headline(
        "Reconcile360     /     " + title, ["Payment label", "Case label", "Merchant label"][i], True
    )
    if i == 2:
        kpis(
            [
                ("Attempts", "Attempts", NAVY, WHITE),
                ("Linked", "Linked", TEAL, MINT),
                ("Unlinked", "Unlinked", RUST, PEACH),
                ("Gateway success", "Success rate", BLUE, ICE),
                ("Attempted · INR", "Attempted INR", NAVY, WHITE),
            ]
        )
        a, b = split(216, 601)
        chart(
            "monthly",
            a,
            "Payment value by month  ·  INR",
            "Payments.occurred",
            "Attempted INR",
            BLUE,
            ["Link rate", "Attempts"],
            trend=True,
        )
        chart(
            "channels",
            b,
            "Unlinked attempts by channel",
            "Payments.channel",
            "Unlinked",
            RUST,
            ["Link rate", "Attempts"],
        )
        c, d = split(468, 760, 238)
        table(
            "payments",
            c,
            "Largest payment attempts",
            payment,
            [270, 99, 108, 79, 122],
            "Attempted INR",
            False,
        )
        chart("status", d, "Payment status", "Payments.status", "Attempts", TEAL, ["Attempted INR"])
        return
    if i == 0:
        kpis(
            [
                ("Attempt · INR", "Attempted INR", BLUE, ICE),
                ("Gateway status", "Status label", NAVY, WHITE),
                ("Allocation", "Link label", TEAL, MINT),
                ("Channel", "Channel label", NAVY, WHITE),
            ]
        )
        rows = [
            [("Order reference", "Order label")],
            [
                ("Merchant", "Merchant label"),
                ("Payment month", "Month label"),
                ("Batch", "Batch label"),
            ],
            [("Investigation guidance", "Payment action label")],
        ]
    else:
        kpis(
            [
                ("Gross exposure · INR", "Exposure INR", RUST, PEACH),
                ("Unallocated · INR", "Unallocated INR", BLUE, ICE),
                ("Confirmed loss · INR", "Loss INR", NAVY, WHITE),
                ("Recovered · INR", "Recovered INR", TEAL, MINT),
                ("Recovery rate", "Recovery label", NAVY, WHITE),
            ]
        )
        rows = [
            [
                ("Control", "Control label"),
                ("Severity", "Severity label"),
                ("State", "State label"),
                ("Deadline · UTC", "Deadline label"),
            ],
            [("Source record", "Source label"), ("Team", "Team label"), ("Case owner", "Owner label")],
            [("Recommended action", "Action label")],
        ]
    for row, items in enumerate(rows):
        weights = {1: [1256], 3: [628, 314, 314], 4: [410, 229, 250, 367]}[len(items)]
        x = 18
        for col, ((title, metric), width) in enumerate(zip(items, weights)):
            card(
                f"row{row}-{col}",
                (x, 216 + row * 166, width - 12, 154),
                title,
                metric,
                TEAL if row == 2 else NAVY,
                MINT if row == 2 else WHITE,
                18 if width > 800 else 15,
            )
            x += width


serial = 0
for i, (name, *_) in enumerate(pages + details):
    folder = definition / "pages" / ids[i]
    order = []
    page = dict(
        name=ids[i],
        displayName=name,
        displayOption="FitToPage",
        width=1280,
        height=720,
        objects=dict(background=style(color=color("#EDF2F8"), transparency=number(0))),
    )
    if i < len(pages):
        main_page(i)
    else:
        detail_page(i - len(pages))
    serial += len(order)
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
