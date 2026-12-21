# KPI dictionary

All value measures divide integer paise by 100 at the display boundary. For exact controls compare source and SQL in paise. Use the same batch scope and refresh time in both tools.

|Metric|Definition and source|Interpretation boundary|
|---|---|---|
|Attempted INR|SUM(analytics.Payments.amount) / 100|Includes failed and repeated attempts. Excludes refunds.|
|Success rate|Captured and processed attempts / attempts|Gateway acceptance, independent of settlement.|
|Link rate|Linked / attempts|Includes all attempts in the denominator, even failed attempts. Distinct from gateway success.|
|Linked|SUM(Payments.matched)|One unique allocation per event. Unlinked includes ineligible attempts and supplemental entries.|
|Reconciled share|RECONCILED cases / all FactReconciliation cases|Includes warnings in numerator and NO_ACTION in denominator.|
|Decision coverage|1 minus abstentions / engine cases|Measures certainty of disposition.|
|Accuracy|Cases with correct disposition and required allocations / labeled cases|Correct abstention can earn credit.|
|Allocation precision, recall, F1|TP/(TP+FP), TP/(TP+FN), harmonic mean|Event-settlement pair is the scoring unit. False-match rate is FP/(TP+FP).|
|Exception false-positive rate|False flags / eligible actual negatives|Depends on the labeled population and scenario. Missing labels are not negatives.|
|Refund ratio|Processed refund paise / eligible capture paise, preaggregated per order|Include multiple credits, avoid fan-out.|
|Settlement delta|Sum of absolute differences between grouped credits and summary nets|Independent unlinked wires are reviewed separately.|
|Detected exposure|SUM(Issues.exposure) / 100|Gross control findings across statuses. Potential overlaps.|
|Unallocated|SUM(Issues.unallocated) / 100|Uncertain refunds and unlinked credits.|
|Confirmed loss / recovery|SUM(loss) / 100 and SUM(recovered) / 100|Operator entered. Recovery effectiveness is recovered / loss. Blank at zero denominator.|
|Age and SLA|Hours between creation and resolution or refresh. A breach is strictly past deadline.|Calendar clock in UTC. An unresolved case within deadline may later breach.|
|Open overdue / overdue share|Unresolved cases past deadline / all open cases|The count excludes late cases already closed. A blank share means no open cases.|
|Overdue exposure|Sum of exposure on open overdue cases / 100|INR under review at refresh time. May overlap across controls.|
|Exposure share|Team exposure / selected exposure|Respects the chosen batch and role scope.|
|SLA met|Cases without a breach / all visible cases|Includes unresolved cases still within deadline. Refresh to recalculate age.|
|Pareto share|Exposure of reason groups with at least the current group exposure / selected total|Equal values share a cumulative rank. Uses recorded cause and falls back to category when blank.|
|Repeat rate|Identical repeated rows / received rows|Repeated exports are reported separately from rejected inputs.|
|Accepted rate|Accepted / received source rows|Identical duplicate exports contribute to repeats. Distinct from invoice completeness.|
|Pipeline success|Committed batches / (committed batches + failed attempts)|Unchanged replays excluded. Query timings include local connection and fetch costs.|
|Throughput|Main gateway event count / measured processing seconds|Distinguish engine-only, generation, warehouse load and total wall time.|

SQL reference in database/analysis.sql. Power BI DAX and M are readable in powerbi/TMDL/tables. Ratios use DIVIDE to avoid implying success when the denominator is empty.
