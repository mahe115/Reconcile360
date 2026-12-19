"""Normalization must fail closed before a bad export can become a claim."""
import csv
import shutil
from pathlib import Path
import pytest
from recon.match.controller import reconcile
from recon.match.normalize import NormalizationError

@pytest.mark.parametrize('fault', [
    'empty','missing','width','short','duplicate','column','date','amount',
    'negative','type','conflict','orphan','currency','gross','pricing','unlisted','bank_currency',
    'reused','header','summary_count'
])
def test_invalid_export(tmp_path, fault):
    d=tmp_path/'bad'
    shutil.copytree(Path('data/dev'), d)
    table={'conflict':'settlement_detail','orphan':'settlement_detail',
           'reused':'settlement_detail','pricing':'pricing_rules','bank_currency':'bank_statement',
           'summary_count':'settlement_summary','unlisted':'answer_key_cases'}.get(fault,'gateway_ledger')
    p=d/(table+'.csv')
    with p.open(encoding='utf8',newline='') as stream:
        rows=list(csv.reader(stream))
    h,r=rows[:2]
    if fault=='missing':
        p.unlink()
    elif fault=='empty':
        rows=[]
    elif fault=='width':
        r.append('extra')
    elif fault=='short':
        r.pop()
    elif fault=='duplicate':
        rows.append(r)
    elif fault=='header':
        for row in rows:
            row.append(row[0])
    elif fault=='column':
        h[0]='bad'
    elif fault=='conflict':
        other=r.copy()
        other[h.index('fee_paise')]='9999999'
        rows.append(other)
    elif fault=='reused':
        rows.append(['different_id',*r[1:]])
    elif fault=='pricing':
        rows.append([r[0],'432',r[2]])
    elif fault=='unlisted':
        rows.pop()
    else:
        field,value={'orphan':('settlement_id','missing'),'date':('created_at','2026-02-31'),
           'negative':('amount_paise','-3'),'amount':('amount_paise','0.1'),'type':('event_type','VOID'),
           'currency':('currency','USD'),'bank_currency':('currency','USD'),
           'summary_count':('line_count','9999'),'gross':('amount_paise','999999')}[fault]
        r[h.index(field)]=value
    if fault!='missing':
        with p.open('w',encoding='utf8',newline='') as stream:
            csv.writer(stream).writerows(rows)
    with pytest.raises(NormalizationError):
        reconcile(d)

def test_interrupt(tmp_path):
    from recon.match.exceptions import write_exceptions, build_exception_list
    target=tmp_path/'queue.csv'
    items=build_exception_list(reconcile('data/dev'))
    write_exceptions(items,target)
    previous=target.read_bytes()
    def interrupted():
        yield items[0]
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        write_exceptions(interrupted(),target)
    assert previous==target.read_bytes()
    write_exceptions(items,target)
    assert previous==target.read_bytes()

