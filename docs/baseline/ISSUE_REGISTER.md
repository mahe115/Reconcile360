# Baseline issues
Reproduce B01–B04 from original output folder with PYTHONPATH=src and python -m pytest ../../../../scripts/test_exports.py -q. See test_results/original/edges.xml. Expected fail-closed rejection before attribution or preservation of last complete export. All corrections below are on baseline-fixes. Targeted retest 21 passed including 8 pre-existing safeguards.

|ID / severity / class|Component and fixture|Observed and cause|Proposed and applied correction|Retest / status|
|---|---|---|---|---|
|B01 P1 data integrity|normalize, width/short/header/conflict/pricing|DictReader accepts irregular shapes, first detail or last tariff silently wins|reject inconsistent widths and headers, conflicting rows and repeated rates|PASS closed|
|B02 P1 incorrect financial attribution|controller, currency/gross/bank_currency/reused|reference alone permitted incompatible events or bank values|validate signed amount, type, single use and currency before matching|PASS closed|
|B03 P1 incomplete results|controller, orphan/unlisted/summary_count|missing summary or partition records and wrong counts reached scoring|verify partition coverage and unique rollup cardinality|PASS closed|
|B04 P0 data corruption|exceptions, interrupt after first row|direct write truncated prior valid queue|publish by same-directory replacement after close, also journal and HTML|PASS closed|
|E01 P2 environment|git init in sandbox, git status as owner|ownership mismatch and read-only .git|preserve empty init, reinitialize as owner, commit under owner|PASS closed|
|E02 P2 installation|clone, uv pip install|network denied in sandbox|owner-context download to project directories|PASS closed|
|E03 P3 environment|py and make commands|commands unavailable, default 3.9 differs from CI|use uv and Python recipes|PASS closed|
|E04 P3 unsupported external integration|adjudication with provider keys absent|declining reader used by design|retain offline reader and mocked tests|live service unverified, optional|

P3 MET01 | datagen/io Path.write_text writes CRLF in JSON on Windows. Compare regenerated files against Git blobs. LF expected, CRLF observed. Normalize for text comparisons, CSVs identical. Open portability limitation.
BROWSER01 P2 | sandbox GPU failed on initial Chrome render. Isolated profile under owner with GPU disabled produced preview.png. Closed.
