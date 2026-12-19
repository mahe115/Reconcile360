"""Expose the isolated, accepted engine checkout to package adapters."""

import sys
from pathlib import Path

engine_src = Path(__file__).resolve().parents[1] / "upstream/working/src"
if not engine_src.exists():
    raise RuntimeError("Restore the verified engine as described in README.md")
sys.path.insert(0, str(engine_src))
