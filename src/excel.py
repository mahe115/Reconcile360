"""Create a self-contained management workbook, with cached SQL control totals."""

import openpyxl
import xlsxwriter

from .db import ROOT, connect

QUERIES = {
    "Transaction Summary": (
        "Payments",
        """SELECT LEFT(occurred,7) period,channel,COUNT(*) attempts,SUM(amount) attempt_paise,
SUM(CASE WHEN status IN ('CAPTURED','PROCESSED') THEN amount ELSE 0 END) captured_paise,
SUM(matched) linked FROM analytics.Payments GROUP BY LEFT(occurred,7),channel ORDER BY 1,2""",
    ),
    "Reconciliation Results": (
        "Results",
        "SELECT batch,id,outcome,category,amount amount_paise,confidence FROM gold.FactReconciliation ORDER BY id",
    ),
    "Exception Register": (
        "Exceptions",
        "SELECT id,category,department,severity,state,exposure exposure_paise,unallocated unallocated_paise,loss loss_paise,recovered recovered_paise,owner,deadline,breach,action,evidence FROM analytics.Operations ORDER BY exposure DESC,id",
    ),
    "Refund Analysis": (
        "Refunds",
        "SELECT batch,LEFT(occurred,7) period,COUNT(*) refunds,SUM(amount) refund_paise FROM analytics.Refunds GROUP BY batch,LEFT(occurred,7) ORDER BY 1,2",
    ),
    "Department SLA Analysis": (
        "TeamSLA",
        "SELECT department,COUNT(*) cases,SUM(breach) breaches,SUM(exposure) exposure_paise,SUM(unallocated) review_paise FROM analytics.Operations GROUP BY department ORDER BY 4 DESC",
    ),
    "Data Quality": (
        "Quality",
        "SELECT batch,source,received,accepted,repeats,rejected FROM audit.DataQualityResults ORDER BY 1,2",
    ),
    "Source-to-target": (
        "Lineage",
        """SELECT q.batch,q.source,COUNT_BIG(*) raw_rows,q.accepted,q.repeats,q.rejected,
COUNT_BIG(*)-q.accepted-q.repeats-q.rejected unexplained FROM bronze.RawRecords r JOIN audit.DataQualityResults q ON r.batch=q.batch AND r.source=q.source GROUP BY q.batch,q.source,q.accepted,q.repeats,q.rejected ORDER BY 1,2""",
    ),
}


def generate():
    path = ROOT / "excel/Reconcile360_MIS.xlsx"
    with (
        connect().connect() as con,
        xlsxwriter.Workbook(path, {"strings_to_formulas": False, "strings_to_urls": False}) as book,
    ):
        main = book.add_worksheet("Executive Summary")
        navy = "#142B49"
        title = book.add_format(
            {
                "font_size": 16,
                "bg_color": navy,
                "font_color": "white",
                "bold": True,
                "valign": "vcenter",
                "indent": 1,
            }
        )
        money = book.add_format(
            {"num_format": "#,##0.00", "bold": True, "font_color": "#2563EB", "font_size": 13}
        )
        percent = book.add_format({"num_format": "0.00%", "bold": True, "font_size": 13})
        note = book.add_format({"font_color": navy, "bold": True, "indent": 1, "bg_color": "#E6EFF9"})
        data = {}
        for name, (table, query) in QUERIES.items():
            sheet = book.add_worksheet(name)
            sheet.hide_gridlines(2)
            result = con.exec_driver_sql(query)
            headers = list(result.keys())
            values = [list(row) for row in result]
            data[table] = values
            sheet.merge_range(
                0, 0, 0, len(headers) - 1, name + "   /   Synthetic INR   ·   values in paise", title
            )
            sheet.set_row(0, 34)
            sheet.freeze_panes(3, 1)
            sheet.add_table(
                2,
                0,
                len(values) + 2,
                len(headers) - 1,
                {
                    "name": table,
                    "data": values,
                    "columns": [{"header": h} for h in headers],
                    "style": "Table Style Medium 2",
                },
            )
            for i, h in enumerate(headers):
                sheet.set_column(
                    i, i, min(55, max(16, len(h) + 3, max(len(str(r[i])) for r in values) + 2))
                )
                if h in ("breaches", "unexplained", "exposure_paise", "repeats"):
                    sheet.conditional_format(
                        3, i, len(values) + 2, i, {"type": "data_bar", "bar_color": "#D97706"}
                    )
        main.hide_gridlines(2)
        main.set_column("A:A", 32)
        main.set_column("B:B", 24)
        main.set_column("C:I", 13)
        main.set_default_row(23)
        main.set_row(0, 38)
        main.merge_range("A1:I1", "Reconcile360    /    Operations review", title)
        main.merge_range(
            "A2:I2",
            "Synthetic portfolio   |   All batches   |   INR   |   Exposure and unallocated funds are separate",
            note,
        )
        ex = data["Exceptions"]
        outcomes = data["Results"]
        metrics = [
            (
                "Attempted payments",
                "=SUM(Payments[attempt_paise])/100",
                sum(r[3] for r in data["Payments"]) / 100,
            ),
            (
                "Reconciled case share",
                '=IFERROR(COUNTIFS(Results[outcome],"RECONCILED")/ROWS(Results[outcome]),0)',
                sum(r[2] == "RECONCILED" for r in outcomes) / len(outcomes),
            ),
        ]
        for i, (name, col) in enumerate(
            [
                ("Detected exposure", "exposure"),
                ("Unallocated funds", "unallocated"),
                ("Confirmed loss", "loss"),
                ("Recovered", "recovered"),
            ]
        ):
            metrics.append((name, f"=SUM(Exceptions[{col}_paise])/100", sum(r[i + 5] for r in ex) / 100))
        for i, (name, formula, value) in enumerate(metrics, 3):
            main.write(i, 0, name, note)
            main.write_formula(i, 1, formula, percent if i == 4 else money, value)
        teams = data["TeamSLA"]
        main.write("A12", "Department selector", note)
        main.write("B12", teams[0][0])
        main.data_validation("B12", {"validate": "list", "source": [r[0] for r in teams]})
        main.write("A13", "Department exposure", note)
        main.write_formula(
            "B13",
            "=SUMIFS(Exceptions[exposure_paise],Exceptions[department],B12)/100",
            money,
            teams[0][3] / 100,
        )
        main.write("A14", "SLA breaches", note)
        main.write_formula(
            "B14",
            "=IFERROR(_xlfn.XLOOKUP(B12,TeamSLA[department],TeamSLA[breaches]),0)",
            None,
            teams[0][2],
        )
        chart = book.add_chart({"type": "bar"})
        chart.add_series(
            {
                "name": "Exposure",
                "categories": ["Department SLA Analysis", 3, 0, 2 + len(teams), 0],
                "values": ["Department SLA Analysis", 3, 3, 2 + len(teams), 3],
                "fill": {"color": "#2563EB"},
            }
        )
        chart.set_title({"name": "Detected exposure by team · paise"})
        chart.set_legend({"none": True})
        main.insert_chart("D4", chart)
        for i, sheet in enumerate(QUERIES, 17):
            main.write_url(i, 0, "internal:'" + sheet + "'!A1", string=sheet)
    book = openpyxl.load_workbook(path, data_only=True, read_only=True)
    assert len(book.sheetnames) == 8
    assert all(
        abs(book.worksheets[0]["B" + str(i)].value - v) < 0.001 for i, (_, _, v) in enumerate(metrics, 4)
    )
    assert all(r[-1] == 0 for r in data["Lineage"])
    book.close()
    print(path, [(label, v) for label, _, v in metrics])


if __name__ == "__main__":
    generate()
