# Power BI Desktop

Open [Reconcile360.pbip](Reconcile360.pbip) on the Windows account that owns the synthetic warehouse. The report links to Reconcile360.SemanticModel by relative path. The active definition is model.bim. The TMDL folder is an independent reference. Keep the two model formats separate. A Desktop save can offer a format upgrade. Preserve a copy before choosing any conversion.

## Reading the dashboard

Each page starts with a finding for the current selection. Read the headline first, then select a bar or batch to investigate. Right-click an identifier in a ranked table to open its detail page.

- **Executive Overview** identifies the team with the most gross exposure. Check the confirmed loss and recovery cards separately before interpreting that amount.
- **Transaction Reconciliation** highlights the channel with the most unlinked attempts. Compare the gateway status with allocation before treating a payment as unsettled.
- **Revenue Assurance** ranks controls by exposure and shows which control accounts for the most unallocated value. The running share groups equal exposures together.
- **Exception Operations** shows which open cases are past deadline, the money associated with them and each team's SLA performance. A closed case that breached SLA still affects compliance.
- **Data Quality** separates repeated exports from rejected rows. Compare batch duration with received volume and failed attempts when investigating a slow run.

## Blank cards after opening

A fresh clone contains the queries, model and page layouts. Desktop stores the imported rows in a local `.pbi/cache.abf` file. Two copies of the project can therefore show different data even when they use the same SQL queries.

1. Open the PBIP you plan to use for the demo. If you have a separate Walkthrough copy, refresh and save that copy.
2. Check that the [six warehouse loads](../README.md#reproduce-from-a-fresh-checkout) have finished. Start the instance with `sqllocaldb start Reconcile360` and select **Home > Refresh**. Check the source below if Desktop asks for credentials.
3. Wait until the refresh finishes. Clear the batch filter and check the totals below. Save locally, keeping the current project format, then close and reopen the same PBIP. Keep its local cache on that computer.
4. If only one card is blank, check its denominator. For example, recovery rate is undefined when no loss has been recorded. If every page is blank, check the refresh error and [LocalDB connection](../docs/RUNBOOK.md#power-bi-and-the-localdb-instance).

## Refresh and inspect

1. Run `sqllocaldb start Reconcile360`. The eight Power Query imports navigate to tables and views on `(localdb)\Reconcile360` in `Reconcile360DW`. Use current Windows credentials only for this project instance. Refresh all tables. No native SQL text or credentials are embedded.
2. For the six-batch snapshot, expect 13,884 payment attempts, 2,053 of 3,100 reconciled decisions, ₹36,571,995.04 gross exposure and zero recorded loss or recovery. Compare against current SQL after any additional loads or case edits.
3. Choose dev_42_500 on Executive Overview. Transaction Reconciliation should show 415 attempts and 347 linked. In Desktop edit mode, Ctrl-click **Reset batch**. Each visible page has one synchronized batch dropdown. The button clears the page's slicers. The dropdown should return to **All**. The headline and rankings recalculate with the selection.
4. Right-click a merchant in Executive Overview, an ID in Transaction Reconciliation or an issue ID in Exception Operations. Select **Drill through** and inspect the corresponding record. Ctrl-click **Back** to return. Check chart tooltips and the severity and breach colors. The resolution table groups pending cases under **Still open** and adds a row for each month with resolutions.
5. Use **View as** with one operations role at a time. The six read roles cover the departments in config/rules.csv. Each role filters Issues to its department and hides rows in the other six fact tables. Batches is shared, including event counts and load timing. Assigning multiple roles combines their visibility. Viewer assignment and deployment remain outside this local project.

## Repeatable verification

From the repository root with the project environment active, run `python scripts/schemas.py` to cache Microsoft schemas. Run `python scripts/build_bi.py` to rebuild and validate 113 schema-backed files including 99 visuals. Preserve manual edits before rebuilding. Extract [Microsoft.AnalysisServices 19.114.12](https://www.nuget.org/packages/Microsoft.AnalysisServices/19.114.12) under artifacts/tom so lib/net472 is available. Run `.\scripts\check_model.ps1` to regenerate TMDL and compare the role filters after deserialization.

With the refreshed project open, run `.\scripts\verify_desktop.ps1 -RequireSqlSource`. This checks every live Power Query expression against the checked-in SQL imports and rejects an embedded fixture. Omit the switch for a fixture run. Use `-Port` to specify the local Analysis Services port when several copies are open. The script checks the six active relationships and evaluates all 65 measures. It requires refreshed partitions and checks 31 results per batch, two values per exposure reason and three overall pipeline metrics against SQL. Each role is tested in a separate session. A full pass writes artifacts/desktop-checks.json. Use `-MetadataOnly` to skip the data and role tests. Failures is intentionally disconnected so failed-only batches can be retained. Its measure uses TREATAS when the batch selection is filtered.

For a connector-independent test, run `python -m scripts.desktop_fixture` against the dedicated synthetic warehouse. Open the printed **Reconcile360 Fixture.pbip** and refresh. The temporary project embeds synthetic rows in place of SQL navigation and retains the transformations, measures, roles and report. Keep this copy inside ignored artifacts. It can verify rendering and DAX against SQL even when the Desktop connector has yet to authenticate. The original project also passed a separate direct SQL refresh on 21 December 2026.

See [verification results](../docs/TEST_RESULTS.md) and Microsoft's [report project format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [button action reference](https://github.com/microsoft/skills-for-fabric/blob/main/skills/powerbi-report-cli/references/authoring/button-part-02.md).

## Desktop gallery

These Desktop captures use a walkthrough copy refreshed from the dedicated synthetic SQL warehouse on 21 December 2026. The five main pages show all six batches. The detail pages use preselected example filters for a payment, a case and merchant M5. The project itself opens without those example filters. Ages and deadlines reflect the refresh time.

|Page|What to inspect|
|---|---|
|[Executive Overview](../docs/screenshots/overview.png)|Payment value, reconciled share, exposure and verified losses|
|[Transaction Reconciliation](../docs/screenshots/transactions.png)|Channels, payment status and settlement gaps|
|[Revenue Assurance](../docs/screenshots/revenue.png)|Ranked exposure, review balances and recovery|
|[Exception Operations](../docs/screenshots/operations.png)|Department queues, severity and breached deadlines|
|[Data Quality and Pipeline Monitoring](../docs/screenshots/quality.png)|Repeated rows, timing and failed attempts|
|[Transaction detail](../docs/screenshots/payment.png)|One payment and its order|
|[Exception detail](../docs/screenshots/exception.png)|Rule, owner, source and next action|
|[Merchant performance](../docs/screenshots/merchant.png)|Attempts and acceptance for one merchant|
