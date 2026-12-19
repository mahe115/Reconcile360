import json
from pathlib import Path
import sys
from recon.match.controller import reconcile
from recon.metrics.score import score, AnswerKey

results = {}
for family in ('dev','primary','stress','large'):
    path = Path('data')/family
    r = reconcile(path)
    results[family] = dict(seconds=r.elapsed_seconds, rows=r.record_count, throughput=r.throughput,
        score=score(r.to_agent_output(),AnswerKey.load(path)).to_dict(),
        decisions=[(v.case_id,v.outcome,v.category,v.exposure_paise,sorted(v.allocations),v.confidence,list(v.reasons)) for v in r.verdicts])
Path(sys.argv[1]).write_text(json.dumps(results,sort_keys=True))
