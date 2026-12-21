# Environment audit | 19 December 2026
Windows x64 build 26200, PowerShell 5.1.26100.10248. Intel i5-13450HX, 16 logical processors. RAM 16.85 GB with 3.05 GB available at inspection. D drive 429 GB free. Run stress tests serially.

Git 2.51.0.windows.1. Default Python 3.9.8 with pip 21.2.4, no py launcher or make on PATH. uv 0.9.26 found managed CPython 3.14.2 and created .venv with uv venv --no-cache --python 3.14 .venv. Other Python directories had no python.exe. Check pins before selecting final interpreter. New empty sandbox Git initialization preserved under artifacts/empty-init and reinitialized by workspace owner. CIM blocked in sandbox, used registry and .NET instead.

SQL Server 2019 LocalDB 15.0.4382.1 installed, MSSQLLocalDB listed. No full engine service, SSMS, sqlcmd, Docker or modern Microsoft SQL ODBC driver detected. Legacy SQL Server ODBC registered. Prefer local SqlClient, or obtain approval for modern drivers if needed. Excel executable 16.0.20625.20232 present. Power BI reported by owner, standard executable and Appx probes inconclusive. No modeling MCP tool exposed. VS Code CLI present, Python 2026.14.0, Pylance 2026.4.1, debugpy 2026.6.0, OpenAI ChatGPT 26.1215.41732 and SQLite IntelliView 0.5.2 detected. GitHub and document connectors available, no direct SQL integration detected. Recheck BI integration at development stage.
Validated .venv313 CPython 3.13.11 under project-local .python with uv. See docs/baseline/requirements.lock.

## Delivery checks
VS Code user installation 1.151.1. SQL Server LocalDB 15.0.4382.1 dedicated user instance Reconcile360 verified with the legacy named pipe driver. Reconcile360DW exists and six batches are loaded. Power BI Desktop still inaccessible after registered app, process, standard folder and Appx checks. No configured local modeling MCP or direct Desktop connector. Microsoft browser service plugins cannot confirm local report rendering. Microsoft Analysis Services TOM 19.114.12 in artifacts enabled TMSL and TMDL checks. Excel COM produced a verified pivot. CPython 3.13.11 in .venv360 and a clean .venv-ci. See requirements.txt. No system-wide installation.

## 21 December 2026

Power BI Desktop 2.161.851.0 was installed by the owner. PBIP and PBIR opened. The local Analysis Services endpoint accepted TOM and read-only DAX queries including named role sessions. The embedded synthetic test copy refreshed. The Desktop SQL connector refreshed all eight tables from Reconcile360DW with Windows authentication. No local modeling MCP was needed. Docker, WSL and Podman were unavailable.
