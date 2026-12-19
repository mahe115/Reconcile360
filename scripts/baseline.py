"""Repeat the upstream Make recipes in disposable directories on Windows."""
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import psutil

root = Path(__file__).resolve().parents[1]
label = sys.argv[1]
assert label.isidentifier()
src = root / 'upstream' / ('original' if label.startswith('original') else 'working')
base = root / 'artifacts/baseline'
logs, out, metrics, tests = [base / d / label for d in ('logs','outputs','metrics','test_results')]
shutil.copytree(src, out, ignore=shutil.ignore_patterns('.git','__pycache__','.pytest_cache','runs'))
for d in (logs, metrics, tests):
    d.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, PYTHONUTF8='1', PYTHONPATH='src', PYTHONDONTWRITEBYTECODE='1')
for key in ('ANTHROPIC_API_KEY','OPENROUTER_API_KEY'):
    env.pop(key, None)
runs = {}

def run(name, args):
    cmd = [sys.executable, *args]
    start = dt.datetime.now().astimezone().isoformat()
    t = time.perf_counter()
    rss = 0
    with (logs/(name+'.out')).open('wb') as stdout, (logs/(name+'.err')).open('wb') as stderr:
        p = subprocess.Popen(cmd, cwd=out, env=env, stdout=stdout, stderr=stderr)
        while p.poll() is None:
            try:
                proc = psutil.Process(p.pid)
                rss = max(rss, sum(q.memory_info().rss for q in [proc,*proc.children(recursive=True)]))
            except psutil.Error:
                pass
            time.sleep(.02)
    runs[name] = dict(command=cmd,start=start,exit=p.returncode,seconds=round(time.perf_counter()-t,4),sampled_rss=rss)
    (metrics/'runs.json').write_text(json.dumps(runs,indent=2))
    print(name,p.returncode,flush=True)

families = ['data/dev','data/primary','data/stress']
run('tests',['-m','pytest','tests','-q','-ra','--junitxml='+str(tests/'pytest.xml')])
run('adversarial',['-m','pytest','tests/test_adversarial.py','-q'])
run('sample',['-m','recon.metrics.report',*families])
for folder,family,seed,n in [('dev','development',42,500),('primary','primary',20260905,500),('stress','stress',101,500),('large','primary',20260905,2000)]:
    run('generate_'+folder,['-m','recon.datagen.cli','--family',family,'--seed',str(seed),'--records',str(n),'--out','data/'+folder])
    run('ambiguity_'+folder,['tools/ambiguity.py','data/'+folder])
run('baseline',['-m','recon.metrics.baselines',*families])
run('agent',['-m','recon.match.controller',*families])
run('offline',['-m','recon.match.controller','data/dev','--adjudicate','--min-confidence','0.70'])
run('large',['-m','recon.metrics.report','data/large'])
for i in ('1','2','3'):
    sub = 'runs/'+i
    run('report'+i,['-m','recon.metrics.report',*families])
    run('journal'+i,['-m','recon.match.controller',*families,'--audit-dir',sub])
    run('audit'+i,['-m','recon.match.audit',sub])
    run('queue'+i,['-m','recon.match.exceptions',*families,'--out-dir',sub])
    run('demo'+i,['-m','recon.metrics.dashboard',*families,'--out',sub+'/index.html'])
    run('measure'+i,[str(root/'scripts/measure.py'),str(metrics/(i+'.json'))])
run('holdout',['tools/holdout.py'])
run('stats',['tools/refresh_stats.py'])
differences=[str(p.relative_to(src)) for p in [*src.glob('data/*/*'),src/'README.md'] if p.read_text(encoding='utf8')!=(out/p.relative_to(src)).read_text(encoding='utf8')]
(metrics/'differences.json').write_text(json.dumps(differences))
(metrics/'files.txt').write_text('\n'.join(str(p.relative_to(out)) for p in out.rglob('*') if p.is_file()))
sys.exit(int(any(r['exit'] for r in runs.values()) or bool(differences)))
