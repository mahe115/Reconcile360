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

Fourteen analytical SELECT statements and the department summary procedure ran against LocalDB. Two queue-count queries returned 394 records for the sampled day. Both estimated plans used an index seek. The half-open range median was 0.206 ms vs 0.334 ms for LEFT on the date string over 20 warm executions. See artifacts/range.sqlplan and date_function.sqlplan. Small local measurements vary. Date strings should become typed columns before production migration. Neither Docker nor hosted CI has been run here.
