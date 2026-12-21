# Reconcile360

[![Windows tests and Docker restart check](https://github.com/mahe115/Reconcile360/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mahe115/Reconcile360/actions/workflows/ci.yml)

**Enterprise transaction reconciliation, revenue assurance and financial operations intelligence**

Reconcile360 connects gateway events, settlement details and bank credits with synthetic order and fulfilment records. An operator can inspect a discrepancy, see its evidence and department, assign it and record the verified outcome. All example records are synthetic INR. The project uses no real customer records, bank credentials or paid calls.

## Review the project

- [Excel management pack](excel/Reconcile360_MIS.xlsx) includes an interactive department selector and a category pivot. The snapshot contains all six batches.
- [Power BI project](powerbi/Reconcile360.pbip) includes five analytical pages, three drill-through pages, synchronized batch filters, reset buttons and six operations roles. [Refresh and inspect the report](powerbi/README.md#refresh-and-inspect).
- [Executive findings](docs/EXECUTIVE_SUMMARY.md) explain the difference between potential exposure and verified loss.
- [SQL analyses](database/analysis.sql), [architecture](ARCHITECTURE.md), [KPI definitions](docs/KPI_DICTIONARY.md), [data dictionary](docs/DATA_DICTIONARY.md), [rules](BUSINESS_RULES.md) and [interview guide](docs/INTERVIEW_GUIDE.md).
- [Baseline acceptance](docs/baseline/BASELINE_ACCEPTANCE_REPORT.md), [platform results](docs/TEST_RESULTS.md) and [scope](PROJECT_SPEC.md).

## Report preview

[![Executive Overview for the six synthetic batches](docs/screenshots/overview.png)](powerbi/README.md)

Headlines change with the batch selection. On the six-batch snapshot, Treasury accounts for 67.7% of gross exposure, but Payments has the largest overdue queue. [Explore all eight pages](powerbi/README.md#desktop-gallery). The report passed 217 SQL comparisons and six role checks on a direct LocalDB refresh.

**Opening Power BI for the first time?** Git includes the report definitions. The imported data stays on your machine. After loading the warehouse, open the PBIP, select **Home > Refresh**, wait for the cards to populate and save locally. [Troubleshoot blank cards](powerbi/README.md#blank-cards-after-opening).

## Get the project

    git clone https://github.com/mahe115/Reconcile360.git
    cd Reconcile360

For a new installation, follow [Reproduce from a fresh checkout](#reproduce-from-a-fresh-checkout). The checkout includes the Excel snapshot, report definitions and verified engine patch. Setup restores the upstream source and generates the local data.

## Run an initialized warehouse

After loading the six SQL batches, run these commands in PowerShell from the repository root.

    $python = ".\.venv360\Scripts\python.exe"
    & $python -m src.pipeline primary
    & $python -m src.validate
    & $python -m uvicorn src.api:app --host 127.0.0.1 --port 8000

Open [local Swagger](http://127.0.0.1:8000/docs). Writes are disabled unless R360_WRITE_KEY is set before starting. See the [operator guide](docs/API.md). The Excel and Power BI files are independent of the API.

## Reproduce from a fresh checkout

Use 64-bit Windows with Git, uv, PowerShell, SQL Server 2019 LocalDB and the Windows SQL Server ODBC driver. Install prerequisites only with owner approval. Use the same Windows account for database and Excel work. No administrator access is needed for project packages. Use a dedicated instance with no unrelated databases.

    $env:UV_PYTHON_INSTALL_DIR="$PWD\.python"
    $env:UV_CACHE_DIR="$PWD\.uv-cache"
    uv venv --python 3.13.11 .venv360
    $python = ".\.venv360\Scripts\python.exe"
    uv pip install --python $python -r requirements.txt
    & $python scripts/restore.py
    if ((sqllocaldb info) -notcontains 'Reconcile360') { sqllocaldb create Reconcile360 -s }
    New-Item -ItemType Directory -Force artifacts | Out-Null
    foreach ($profile in 'dev','primary','stress','medium','holdout','large') {
        & $python -m src.pipeline $profile
        if ($LASTEXITCODE -ne 0) { throw "Load failed for $profile" }
    }
    & $python -m src.validate
    $env:R360_TEST_SQL='1'
    & $python -m pytest tests -q
    & $python -m src.benchmark

Use the baseline protocol separately for original vs corrected evidence. [Baseline setup](docs/baseline/BASELINE_SETUP.md) starts with empty upstream directories. The compact restore command above clones the exact original SHA and applies the accepted patch to its own worktree. It never needs provider credentials.

Regenerate Excel with the workbook closed. These commands replace the generated artifact. Copy manual edits elsewhere first.

    & $python -m src.excel
    & .\scripts\pivot.ps1
    & .\scripts\check_excel.ps1

The last two commands use installed Windows Excel. The first command alone produces tables, formulas, a chart and cached values. Optional SQLite fixture for development on machines without SQL Server follows. The SQL analytics, plans, Excel generation and BI refresh require LocalDB.

    $env:R360_SQLITE="$PWD\fixture.db"
    & $python -m src.pipeline dev
    & $python -m pytest tests/test_platform.py -q
    Remove-Item Env:R360_SQLITE

The [Docker demo](docs/RUNBOOK.md#docker-demo) runs the SQLite API after engine restore. [GitHub Actions](https://github.com/mahe115/Reconcile360/actions/runs/50765974963) verified Windows tests and a Linux container recreation using the same volume. LocalDB, Excel and Power BI Desktop have [separate local checks](docs/TEST_RESULTS.md).

## Attribution and project boundary

[RUSHAB3979/recon-agent](https://github.com/RUSHAB3979/recon-agent) supplies the original generator, deterministic allocation ladder, controls, case verdicts, journal, scoring and baseline report under MIT, Copyright (c) 2026. [Full notice](THIRD_PARTY_NOTICES.md). The upstream source stays in ignored worktrees. The local patch adds export guards and safe report publication. Reconcile360 adds commercial data, separate labels, transactional warehouse, rules, workflow, analytics, API, Excel, Power BI definitions, verification and documentation.
