# Decisions
Keep upstream checkouts isolated and save fixes as patches in the outer repository. Use uv and explicit interpreter paths. LocalDB is the first SQL candidate after acceptance.
Use batch-scoped keys and exact integer paise. Preserve raw records separately from classified findings. Keep SQL Server LocalDB dedicated to Reconcile360.

## Integration decisions
- One batch per increment keeps replay detection and rollback easy to demonstrate. The verified membership-only projection avoids outcome leakage but retains synthetic grouping.
- Use SQLAlchemy Core shared by LocalDB and SQLite fixtures. The built-in named pipe driver works with explicit network selection and input sizing disabled. The dedicated Windows owner instance protects unrelated databases.
- Retain the working model as TMSL and provide an independently round-tripped TMDL reference. No fictitious PBIX or unsupported rendering claims.
- Drive Excel directly from SQL. Cache formula values for non-calculating readers and independently check totals through desktop automation.
- Keep the commercial rules deterministic. No paid readers, external publishing or hosted services.
