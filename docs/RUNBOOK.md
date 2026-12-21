# Configuration and recovery

Use the Windows account that owns the dedicated LocalDB instance. The default driver uses the current LocalDB named pipe with Network=dbnmpntw and integrated authentication. The driver cannot use default SQLAlchemy input sizing so it is explicitly disabled. The instance may idle out. Start it with sqllocaldb start Reconcile360, then restart the local API to resolve the fresh pipe. No SQL password is stored.

R360_SQLITE selects a local file only for tests, R360_TEST_SQL=1 enables database tests, R360_WRITE_KEY enables API mutations. .env.example is a reference. Variables are read from the process. No dotenv loader. Use separate shells for SQL and SQLite testing. Keep application data, logs and credentials out of commits.

## Failed load
1. Inspect /pipeline/status or audit.FailedLoads. A failed transaction rolls back bronze, silver, facts and initial workflow records. FailedLoads and RejectedRecords receive a batch rejection separately. File-generation and connection failures before loading may only appear on the console.
2. Check the named source and column. Preserve original evidence. For a failed uncommitted batch, correct the input then rerun its profile and seed. For a changed committed batch use a fresh ID and review overlapping data. Never edit an existing fact to make a control pass.
3. Run python -m src.validate in the project environment. Compare control totals, label scores and journal head. A failed job can leave an unreferenced journal. There is no multi-file atomic commit. Keep the journal matching PipelineRuns.journal_head.
4. Regenerate Excel and refresh the BI import. A repeated unchanged load returns unchanged. Schedule only one loader for a batch at a time.

## Practical troubleshooting
- A missing data/dev error during upstream tests indicates the working directory is wrong. Run them from upstream/working.
- Windows paths contain spaces. Use quoted paths and PowerShell's call operator. The sandbox and interactive account must not share private pytest temp folders. Use a fresh --basetemp under artifacts if necessary.
- SQL validation requires SHOWPLAN permission in this dedicated instance. Plans are saved under artifacts. No global database settings are changed.
- The local workbook requires Excel for pivot creation. Close it before replacing generated outputs. If the editor cannot open a PBIP, follow powerbi/README.md.
- Run Python without -O. Tests and reference checks use assertions. Estimate timings on your machine before choosing batch sizes.

## Docker demo

After restoring the engine, start Docker Compose from the repository root on a machine with Docker installed. The container uses an unprivileged account and the named fixture volume. Only the loopback port is exposed. Keep 8000 free and start with a clean demo volume.

    docker compose up --build --wait --wait-timeout 90
    python scripts/check_fixture.py
    docker compose up --force-recreate --wait --wait-timeout 90
    python scripts/check_fixture.py
    docker compose down

Both checks expect one development batch, 100 decisions and 72 review cases. The second run tests reuse of the same database. If startup fails, check **docker compose logs fixture** for engine restore errors, volume ownership or changed batch inputs. Preserve the existing volume when stopping the demo. Pick a separate Compose project name to isolate a new run.

## Power BI and the LocalDB instance

The Store version of Desktop can start the dedicated process before the command-line tools detect it. If the instance appears stopped while the report is connected, the SQL adapter and Desktop verifier can read the dedicated instance log to locate its local pipe. They check the path of the connected master database before using the warehouse. No credentials or pipe names need to be copied into configuration. Start the instance before opening the project when possible. Wait for each refresh to finish before requesting another.
