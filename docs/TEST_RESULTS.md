# Local verification · 19 December 2026

The [baseline acceptance report](baseline/BASELINE_ACCEPTANCE_REPORT.md) records the gate. The untouched suite passed 883 tests. The corrected branch passed 904, including 21 new checks. A local clean clone plus patch replay passed 904 again in 30.58s. The first replay ran outside the upstream root and failed all 21 relative-path tests. The corrected CI step uses working-directory upstream/working. No original assertions changed. Git noted a trailing blank line in the patch, with no application failure.

The final platform suite passed **10 of 10 in 7.16s** in a separate environment populated from both dependency locks. Coverage includes all three upstream score comparisons, idempotent re-ingestion, quarantine and retry after invalid orders, partial and multiple refunds, split payments, access control, rejected and successful state transitions including false-positive resolution, and a five-paise settlement fault. The opt-in SQL test loaded a new batch inside a rollback, exercised eight API reads and a case update, then proved the batch absent after rollback. The BI SQL test executed eight source projections, checked column names, six relationship key domains and amount totals. JUnit evidence in artifacts/platform.xml and artifacts/restored-verified.xml. Static checks passed with ruff check src tests.

## Numerical checks

[Warehouse results](warehouse_results.json) record six incremental loads, 15,500 base events, 53,544 bronze records, 518 repeated detail exports, 53,026 accepted logical rows and zero unexplained row differences. One failed initial load is preserved separately in SQL. A Windows private temporary directory had prevented owner access to the generated development folder. Staging now copies into the project directory before publication. Replays of dev, primary and holdout returned unchanged. No mandatory FK or unexplained duplicate fact failures were observed.

|Profile|Events|Correct cases|Matched pairs|Unclaimed truth pairs|Correct extension flags|
|---|---:|---:|---:|---:|---:|
|Dev|500|90/100|390|20|27|
|Primary|500|94/100|419|12|32|
|Stress|500|90/100|408|20|31|
|Medium|2,000|376/400|1,650|48|98|
|Holdout|2,000|360/400|1,631|80|99|
|Large|10,000|1,880/2,000|8,266|240|521|

The shared scorer and persisted pairs agree. Aggregate allocation precision 100%, recall 12,764 / 13,184 (96.81%), F1 98.38%, false-match rate 0%. Case accuracy 2,890 / 3,100 (93.23%). Non-abstention coverage 2,752 / 3,100 (88.77%). Reconciled share 66.23%. Eight explicitly labeled extension rules had 808 true positives, zero extras and zero misses. Their observed false-positive rate is zero on these generated negatives. Holdout is synthetic. Do not infer operational accuracy.

Source-to-target count and sum verification covers events, orders, settlements and credits. Allocation sets, outcomes, disposition amounts, extension labels and journal heads were checked per batch. Excel Desktop recalculated the six overview formulas, changed the department selector and verified the pivot total of 3,657,199,504 paise. Power BI schema, TOM round-trip and SQL contract checks passed. See [Desktop limitations](../powerbi/README.md).

## Performance

[Scale evidence](scale.json) covers 50 isolated 2,000-event batches, seeds 81000–81049. 100,000 events, 18,800 correct of 20,000 cases, zero observed false matches. Total 19.914s including fixture generation and scoring (5,022 gateway events/s). Controller time summed to 7.400s. This is a partitioned engine benchmark. Largest actual SQL load 10,000 base events in 9,336 ms through staging before commit. Combined stored loader durations 16,328 ms. Timings exclude generation.

Fourteen analytical SELECT statements and the department summary procedure ran against LocalDB. Two queue-count queries returned 394 records for the sampled day. Both estimated plans used an index seek. The half-open range median was 0.206 ms vs 0.334 ms for LEFT on the date string over 20 warm executions. See artifacts/range.sqlplan and date_function.sqlplan. Small local measurements vary. Date strings should become typed columns before production migration. The initial [Windows CI run](https://github.com/mahe115/Reconcile360/actions/runs/50504359872) subsequently passed on the public snapshot.

## Desktop and regression checks · 21 December 2026

- The corrected engine passed 904 tests in 30.76 seconds after assigning a fresh workspace temp directory. The first rerun could not access the default pytest temp directory. All 13 platform tests passed in 28.94 seconds with SQL enabled. Local evidence is in artifacts/engine-retest.xml and artifacts/desktop-suite.xml. Ruff checks passed. Both upstream worktrees stayed clean.
- Microsoft schema validation passed for 78 project files, including 64 visuals. TOM round-tripped eight tables, six relationships and all six role filters. The initial embedded test inferred numeric columns as text. Explicit Power Query types fixed the resulting SUM failures. The final disposable copy used the original transformations after replacing SQL navigation with embedded synthetic rows from the corresponding views and tables. Its eight partitions refreshed in Desktop. The direct connector was then tested separately.
- The live Desktop model had six active relationships and evaluated 32 measures. All 90 SQL comparisons passed across the six batches, including counts, exposure, unallocated amounts, settlement differences, loss and recovery. The read-only verifier saved artifacts/desktop-checks.json. Each role returned its own department and matched SQL counts and exposure. Billing saw 129 cases, Collections 14, Finance 146, Fulfilment 135, Payments 872 and Treasury 544. The other six fact tables returned zero rows in each role. The shared batch table remains visible.
- Selecting dev_42_500 on Executive Overview synchronized to Transaction Reconciliation with 415 attempts and 347 linked. A prototype reset bookmark retained the selection. The final ClearAllSlicers action restored all batches. Verified right-click drill-through to the selected transaction, exception and merchant, and return navigation. The [gallery](../powerbi/README.md#desktop-gallery) shows the actual report canvas. The breach card and severity cells displayed conditional colors. Some long category labels are shortened in the chart axes. No resolutions existed in this snapshot.
- The loopback SQLite demo passed two starts against the same disposable database. Both returned one development batch, 100 verdicts, 31,056,723 paise of engine exception exposure and 72 review cases. This checks the application independently of Docker. Docker was unavailable locally. The subsequent hosted checks are recorded below.

### Direct LocalDB import in Desktop

Opened powerbi/Reconcile360.pbip and refreshed using Windows authentication against the dedicated Reconcile360DW warehouse. All eight partitions reached Ready and the Executive Overview rendered with 66.23% reconciled share. The first reference SQL query on the current project timed out at 30 seconds. After increasing the SQL read timeout to 120 seconds, the rerun passed. The independent check matched all eight Power Query expressions to model.bim, checked six relationships, evaluated 32 measures and matched 90 DAX results to SQL. All six role sessions passed on the direct import. The verifier now records the source match and refresh time per partition in artifacts/desktop-checks.json. A negative test confirmed that the embedded copy fails the direct-source check. All three report definition tests passed again.

### Expanded direct SQL checks

On 21 December 2026 the current Desktop report passed 175 independent value comparisons and six department checks. Local evidence is in artifacts/desktop-checks.json. The 13 platform tests also passed in 4.76 seconds with SQL enabled, recorded in artifacts/desktop-expanded-suite.xml.

|Scope|Comparisons|Coverage|
|---|---:|---|
|Six batches|144|24 metrics each, including linked and unlinked attempts, success and reconciliation rates, refunds, resolution counts, losses, recovery, accepted rows, failed attempts and load time|
|14 reason groups|28|Exposure in paise and cumulative share with ties included|
|Entire pipeline|3|Six successful loads, one failed attempt and 85.71% success across all attempts|

The SQL reference aggregates each source separately before joining batches. Money and counts must match exactly. Rates use an absolute tolerance of 1e-10 and a missing denominator must leave the recovery rate blank. A separate synthetic check accepted correct rows and rejected five faults independently. These were a one-paise difference, a zero in place of a blank rate, a missing measure, a duplicate batch and a rate outside tolerance. The 175 comparisons exclude time-varying age and SLA metrics.

### Analytics redesign and validation

The final walkthrough copy refreshed directly from the eight SQL imports. All six active relationships, 65 DAX measures and six restricted role sessions passed the local verifier. All 217 comparisons matched SQL. This includes 31 metrics per batch, two metrics for each of 14 reasons, and three overall pipeline metrics. The seven additions per batch cover link rate, received rows, accepted rows, repeat rate, unresolved overdue count, overdue exposure and overdue share. For time-dependent checks, the SQL reference uses the Issues partition refresh timestamp. A deadline crossing during import can require a fresh comparison.

The [gallery](../powerbi/README.md#desktop-gallery) shows all eight redesigned pages rendered in Desktop. A separate copy had three synthetic detail filters preselected for visual review. The tests verify drill-through bindings, source fields and return buttons. The separate interaction checks below used the report menus. Long IDs can truncate in the ranked tables. Their detail views show the full selected identifier.

All 16 platform tests passed with SQL enabled. The report generator validated 113 schema-backed files including 99 visuals. Tests check filter synchronization, headline bindings, ranked tables, field references, non-overlapping layouts, accessibility labels, row filters and desktop pipe parsing. The first SQL run could not locate the instance that Desktop started. The adapter now verifies the dedicated master database path when using that instance's pipe. Local evidence is in artifacts/analytics-suite.xml and artifacts/desktop-checks.json.

## Release verification

The [hosted run for d2ea349](https://github.com/mahe115/Reconcile360/actions/runs/50765974963) passed both jobs. Windows restored the patched engine and ran the engine suite, portable platform tests and lint. Linux built the Compose demo, checked the API, recreated the container with the same volume and checked the API again. Both starts returned one development batch, 100 decisions and 72 review cases. See the [Docker commands](RUNBOOK.md#docker-demo).

The local SQL-enabled suite passed all 17 tests after adding project-link checks. Ruff passed. Excel recalculated six KPI checks and the department selector. The Desktop verifier matched all eight imports, 217 SQL values and six roles. Local evidence is in `artifacts/release-final-tests.xml` and `artifacts/desktop-checks.json`.

### Desktop interaction checks

The release copy used the six-batch local snapshot. Selecting `dev_42_500` on Executive Overview followed through all five visible pages. Transaction Reconciliation showed 415 attempts with 347 linked and 68 unlinked. Ctrl-clicking **Reset batch** restored **All** and a 66.23% reconciliation rate.

With all batches selected, right-click each table entry and choose **Drill through**. Each detail page showed the selected record. Ctrl-clicking **Back** returned to its source page.

| Source page | Selected record | Observed detail |
|---|---|---|
| Executive Overview | `M5` | 1,137 attempts, 951 linked and 186 unlinked |
| Transaction Reconciliation | `large_9041_10000_evt_PZeoae0CVIRHzX` | Processed and linked UPI payment for ₹6,00,014.88, merchant M4 |
| Exception Operations | `large_9041_10000_1_order_koULQKo5SiP88f` | High-severity duplicate payment in Detected state, zero recorded loss |
