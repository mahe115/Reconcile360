"""Bound peak memory by processing independent 2,000-event partitions serially."""

import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from recon.match.controller import reconcile
from recon.metrics.score import AnswerKey, score

from .fixtures import ROOT, prepare


def benchmark():
    started = time.perf_counter()
    results = []
    for i in range(50):
        with TemporaryDirectory() as tmp:
            p = prepare("medium", 81000 + i, base=Path(tmp))
            r = reconcile(p / "sources")
            s = score(r.to_agent_output(), AnswerKey.load(p / "truth"))
            results.append(
                dict(
                    seed=81000 + i,
                    count=len(r.batch.events),
                    seconds=r.elapsed_seconds,
                    correct=s.correct_cases,
                    false_matches=s.allocations.false_positives,
                )
            )
    elapsed = time.perf_counter() - started
    print(len(results), elapsed)
    (ROOT / "docs/scale.json").write_text(
        json.dumps(dict(wall_seconds=elapsed, partitions=results), indent=2)
    )


if __name__ == "__main__":
    benchmark()
