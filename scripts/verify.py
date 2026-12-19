"""Independent checks of exported CSVs, ground truth, journal, and measured results."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import statistics
import sys
from bs4 import BeautifulSoup

assert __debug__
base = Path('artifacts/baseline')
label = sys.argv[1]
out, logs, metrics = [base/d/label for d in ('outputs','logs','metrics')]
def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, strict=True))
        assert all(None not in r and None not in r.values() for r in rows)
        return rows

def check(family, trial):
    folder = out/'data'/family
    def source(name):
        rows = read(folder/(name+'.csv'))
        for r in rows:
            assert r.get('currency','INR') == 'INR'
            for k,v in r.items():
                if k.endswith(('_at','_date')):
                    assert datetime.fromisoformat(v).tzinfo is None
                if k.endswith(('_paise','_bps')):
                    assert int(v)>=0 or k in ('gross_effect_paise','net_effect_paise')
        return rows
    def index(name,key):
        rows=source(name)
        result={r[key]:r for r in rows}
        assert len(rows)==len(result) and '' not in result
        return result
    events=index('gateway_ledger','event_id')
    summaries=index('settlement_summary','settlement_id')
    bank=index('bank_statement','bank_row_id')
    prices=index('pricing_rules','method')
    cases=index('answer_key_cases','case_id')
    meta=json.loads((folder/'dataset_meta.json').read_text())
    details=source('settlement_detail')
    assert [len(x) for x in (events,summaries,bank,cases,details)]==[meta['n_'+k] for k in ('gateway_events','settlements','bank_rows','cases','settlement_detail_rows')]
    for field, table in [('event_ids',events),('settlement_ids',summaries),('bank_row_ids',bank)]:
        assert sorted(i for c in cases.values() for i in c[field].split('|') if i)==sorted(table)
    amounts=Counter()
    parents={e['txn_id']:e for e in events.values() if e['event_type']=='PAYMENT'}
    refunds=Counter()
    for e in events.values():
        n=int(e['amount_paise'])
        assert n>0
        amounts[e['event_type']]+=n
        if e['event_type']=='REFUND':
            refunds[e['txn_id']]+=1
            amounts['partial_count']+=n<int(parents[e['txn_id']]['amount_paise'])
    amounts['multi_refund_txns']=sum(v>1 for v in refunds.values())
    seen={}
    by_set=defaultdict(Counter)
    def rate(n,bps):
        return int((Decimal(n)*int(bps)/10000).quantize(Decimal(1),rounding=ROUND_HALF_UP))
    for r in details:
        sid=r['settlement_id']
        assert sid in summaries
        if r['detail_id'] in seen:
            assert seen[r['detail_id']]==r
            amounts['duplicates']+=1
            continue
        seen[r['detail_id']]=r
        g,f,t,n=[int(r[k+'_paise']) for k in ('gross_effect','fee','tax','net_effect')]
        assert n==g-f-t
        if r['event_id']:
            e=events[r['event_id']]
            assert abs(g)==int(e['amount_paise']) and r['line_type']==e['event_type']
        else:
            assert g<0
            by_set[sid]['anonymous']+=abs(n)
        if g>0:
            price=prices[e['method']]
            fee=rate(g,price['fee_rate_bps'])
            tax=rate(fee,price['gst_rate_bps'])
            by_set[sid]['variance']+=abs(fee-f) or abs(tax-t)
        by_set[sid].update(gross_payment=max(g,0),refund=max(-g,0),fee=f,tax=t,net_amount=n,lines=1)
    credits=Counter()
    for b in bank.values():
        credits[b['utr']]+=int(b['credit_amount_paise'])
    assert set(credits)<={s['utr'] for s in summaries.values()}
    for sid,s in summaries.items():
        assert by_set[sid]['lines']==int(s['line_count'])
        for k in ('gross_payment','refund','fee','tax','net_amount'):
            assert by_set[sid][k]==int(s[k+'_paise'])
            amounts[k]+=by_set[sid][k]
        by_set[sid]['bank_delta']=abs(credits[s['utr']]-by_set[sid]['net_amount'])
    amounts['credits']=sum(credits.values())
    truth={(a['event_id'],a['settlement_id']) for a in source('answer_key_allocations')}
    predicted=set()
    queue={}
    assert len(trial['decisions'])==len(cases)
    for cid,outcome,category,exposure,pairs,confidence,reasons in trial['decisions']:
        c=cases[cid]
        for event,sid in pairs:
            assert event in events and sid in summaries
            predicted.add((event,sid))
        ids=c['settlement_ids'].split('|')
        expected=0
        if outcome=='ABSTAIN':
            assert c['scenario'] in ('DESCRIBED_REFUND','AMBIGUOUS_REFUND') and category=='AMBIGUOUS_REFUND'
            expected=sum(by_set[s]['anonymous'] for s in ids)
        else:
            assert outcome==c['expected_outcome']
            if outcome=='EXCEPTION':
                assert category==c['expected_exception_category']
                if category=='CAPTURED_UNSETTLED':
                    expected=sum(int(events[i]['amount_paise']) for i in c['event_ids'].split('|') if events[i]['status'] in ('CAPTURED','PROCESSED'))
                else:
                    expected=sum(by_set[s]['variance']+by_set[s]['bank_delta'] for s in ids)
        assert expected==exposure,(cid,expected,exposure)
        if outcome in ('ABSTAIN','EXCEPTION'):
            amounts[outcome]+=exposure
            queue[cid]=(outcome,category,exposure)
    assert predicted<=truth and len(predicted)==trial['score']['allocations']['true_positives']
    assert len({e for e,s in predicted})==len(predicted)
    assert len(truth-predicted)==trial['score']['allocations']['false_negatives']
    if family!='large':
        rows=read(out/'runs/1'/family/'exceptions.csv')
        assert len(rows)==len(queue)
        for row in rows:
            x=int(row['exposure_paise'])
            assert queue.pop(row['case_id'])==(row['outcome'],row['category'],x)
            assert x==Decimal(row['exposure_rupees'])*100 and row['evidence'] and row['recommended_action']
    return dict(amounts)

runs=json.loads((metrics/'runs.json').read_text())
assert all(r['exit']==0 for r in runs.values())
assert not json.loads((metrics/'differences.json').read_text())
reference=None
times=defaultdict(list)
for i in '123':
    data=json.loads((metrics/(i+'.json')).read_text())
    for family,t in data.items():
        times[family].append(t.pop('seconds'))
        t.pop('throughput')
    path=out/'runs'/i
    html=(path/'index.html').read_text(encoding='utf8')
    soup=BeautifulSoup(html,'html.parser')
    text=soup.get_text(' ',strip=True)
    assert not soup.select('script, [src]')
    for f in ('dev','primary','stress'):
        assert 'agent '+str(data[f]['score']['correct_cases'])+'/100' in text
    def report(name):
        return re.sub(r'throughput +[^\n]+','',(logs/(name+'.out')).read_text(encoding='utf8'))
    assert report('sample')==report('report'+i)
    evidence=[data,report('report'+i),re.sub(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC|Chain head <code>[a-f0-9]{64}|[\d,]+/s|\d+\.\d+s','',html)]
    for f in ('dev','primary','stress'):
        evidence.append((path/f/'exceptions.csv').read_bytes())
        evidence.append([{k:v for k,v in json.loads(line).items() if k not in ('timestamp','previous_hash','record_hash')} for line in (path/f/'audit.jsonl').read_text(encoding='utf8').splitlines()])
    if reference:
        assert reference==evidence,[k for k,z in enumerate(evidence) if reference[k]!=z]
    reference=evidence
result={}
for f,t in data.items():
    sec=statistics.median(times[f])
    result[f]=dict(seconds=times[f],rows=t['rows'],rows_per_second=round(t['rows']/sec),financial=check(f,t),score=t['score'])
    print(f,t['score']['correct_cases'],result[f]['rows_per_second'],result[f]['financial'])
(metrics/'summary.json').write_text(json.dumps(result,indent=2))
print('seconds',sum(r['seconds'] for r in runs.values()),'peak',max(r['sampled_rss'] for r in runs.values()))
