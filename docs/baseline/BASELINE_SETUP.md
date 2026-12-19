# Clean Windows setup
Run from root in PowerShell. Use Git and uv. CI and README specify Python 3.13. No make or activation required.

    git clone https://github.com/RUSHAB3979/recon-agent.git upstream/original
    git -C upstream/original tag upstream-original eb4249ed7621fad77f4c717ad5fa12ac242b82ef
    git -C upstream/original worktree add -b baseline-fixes ../working upstream-original
    $env:UV_PYTHON_INSTALL_DIR="$PWD\.python"
    $env:UV_CACHE_DIR="$PWD\.uv-cache"
    uv venv --python 3.13.11 .venv313
    uv pip install --python .venv313/Scripts/python.exe -r docs/baseline/requirements.lock
    .venv313\Scripts\python scripts/baseline.py original

Execute before applying any patch. The runner copies code to a fresh output folder, strips provider keys, sets PYTHONPATH=src and PYTHONUTF8=1 and reproduces Make recipes serially. Never run make clean against shipped data.
    .venv313\Scripts\python scripts/verify.py original
    git -C upstream/working apply ../../docs/baseline/fixes.patch
    .venv313\Scripts\python scripts/baseline.py corrected
    .venv313\Scripts\python scripts/verify.py corrected

Apply only in a fresh worktree. For existing corrected checkout use a fresh run label such as replay1 in both Python commands. Keep PYTHONOPTIMIZE unset. See summary.json for verified reference.
