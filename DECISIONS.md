# Decisions
Keep upstream checkouts isolated and save fixes as patches in the outer repository. Use uv and explicit interpreter paths. LocalDB is the first SQL candidate after acceptance.
Use batch-scoped keys and exact integer paise. Preserve raw records separately from classified findings. Keep SQL Server LocalDB dedicated to Reconcile360.

## Integration decisions
- One batch per increment keeps replay detection and rollback easy to demonstrate. The verified membership-only projection avoids outcome leakage but retains synthetic grouping.
- Use SQLAlchemy Core shared by LocalDB and SQLite fixtures. The built-in named pipe driver works with explicit network selection and input sizing disabled. The dedicated Windows owner instance protects unrelated databases.
- Retain the working model as TMSL and provide an independently round-tripped TMDL reference. No fictitious PBIX or unsupported rendering claims.
- Drive Excel directly from SQL. Cache formula values for non-calculating readers and independently check totals through desktop automation.
- Keep the commercial rules deterministic. No paid readers, external publishing or hosted services.

## Desktop and demo verification

- Use SQL navigation and explicit types in Power Query. Test the downstream transformations and report with a disposable embedded copy when Desktop connector access is unavailable. Keep that data out of Git. Include only reviewed report screenshots in the gallery. Require a match between every live partition query and the checked-in SQL import when verifying a direct refresh.
- Use the built-in ClearAllSlicers action because the prototype bookmark did not clear the synchronized batch selection in Desktop. Each visible page has only the batch slicer.
- Limit operations roles to their own issue rows and shared batch metadata. Block the remaining facts because they lack a department key. Test each named role against the warehouse.
- Keep the SQLite demo unprivileged and isolated on loopback. Check both initial startup and reuse of its named volume in CI.
- Compare batch metrics with separately grouped SQL sources to avoid double counting. Compare overall pipeline success separately to include failed attempts without a committed batch. Match paise and counts exactly and use a 1e-10 absolute tolerance for rates.
- Rank each headline within the current selection and break ties by name. Present unresolved overdue work separately from historical SLA compliance. Keep the unresolved bucket in the resolution table even before the first resolution.
- Use stable page and visual slot identifiers. Keep semantic model measures numeric for charts and comparisons, and use separate labels for investigation guidance.
- Share the Power BI definitions and keep imported rows local. Test the relative project links and default view on a clean checkout. Use Desktop and LocalDB to verify the actual data separately.
