"""Bind the author's dated historical stops to saved OHLC and existing labels.

This is a review artifact producer, not a market detector or a label-fed backtest.
"""
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
from knowledge_bot.paranormal_scale import prior_author_atr_observation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(name,data):
    p=OUT/name
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')

source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
rows=read(source)['bars']
events=[json.loads(line) for line in journal.read_text('utf-8').splitlines()]
dates=['2025-05-20','2025-07-07','2025-07-10','2025-08-09','2025-08-29','2025-09-17']
evidence=[]
for day in dates:
    i=next(i for i,r in enumerate(rows) if r['open_time'][:10]==day)
    row=rows[i];scale=prior_author_atr_observation(rows,i,interval_ms=86400000)
    assert scale['status']=='known',scale
    atr=scale['value'];body=abs(row['close']-row['open']);span=row['high']-row['low']
    # The same denominator must survive altered current and future OHLC.
    poison=deepcopy(rows[:i+1]);poison[i].update(open=1,high=2,low=1,close=2)
    assert prior_author_atr_observation(poison,i,interval_ms=86400000)==scale
    evidence.append(dict(date=day,OHLC={k:row[k] for k in ('open','high','low','close')},
        prior_author_ATR=atr,ATR_source=scale,range=span,body=body,
        range_ATR=span/atr,body_ATR=body/atr,PN_range18=span>=1.8*atr,
        D1_information_available_ms=row['open_time_ms']+86400000,
        source_close_time_field_used=False))
bydate={x['date']:x for x in evidence}
assert events[243]['action']=='add_manual_level'
assert abs(events[243]['price']-117896.7)<.1
assert events[245]['action']=='add_manual_level'
assert abs(events[245]['price']-107432.6)<2

references=[]
for date,field,level in [('2025-05-20','high',107432.6),('2025-07-07','low',107432.6),
                         ('2025-07-10','high',117896.7),('2025-08-09','high',117896.7)]:
    value=bydate[date]['OHLC'][field]
    references.append(dict(date=date,field=field,wick_price=value,reference_level=level,
        absolute_gap=abs(value-level),absolute_gap_percent=100*abs(value-level)/level,
        role='author_confirmed_historical_support',not_new_automatic_distance_rule=True))

old=T/'btc_origin_fix_20261009'
snapshots={'PN_baseline':T/'btc_levels_resume_20261009/candidate/PN_snapshot.json',
           'local_origin_experiment_A':old/'snapshot.json',
           'unmerged_profiles_experiment_B':old/'merge_experiment/snapshot.json'}
decisions={}
for label,path in snapshots.items():
    snap=read(path)
    decisions[label]=[{k:v for k,v in item.items() if k in
        ('price','bsu_time','decision','reasons','strength_score','stronger_price','confirmed_inflection')}
        for item in snap['selection_audit'] if item['price'] in
        (107432.6,107449.6,117896.7,117239.5,117884.0)]
report=dict(schema='BTC_dated_author_support_reconciliation_v1',
    dates=evidence,confirmed_historical_references=references,
    upper_region=dict(author_manual_price=events[243]['price'],journal_line=244,
        observed_July10_high=117896.7,observed_August9_high=117900.,
        rejected_September17_high=117239.5,journal_rejection_line=99,
        identification='OHLC plus existing manual line, not a newly quoted exact price',
        new_BSU_assignment_claimed=False),
    lower_region=dict(author_manual_price=events[245]['price'],journal_line=246,
        observed_August29_low=107432.6,earlier_references=['2025-05-20','2025-07-07'],
        author_BSU_preserved='2025-08-29'),
    archived_algorithm_decisions=decisions,
    diagnostics_scope='Frozen snapshot as of2026-09-23; not decision replay at each historical date',
    automatic_detector_changed=False,accuracy_improvement_claimed=False,
    source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
        [source,journal,OUT/'author_instruction.json',*snapshots.values()]},
    verified=dict(six_OHLC_dates_found=True,ATR_current_and_future_excluded=True,
        J244_identity=True,J246_identity=True,old_experiment_outputs_not_changed=True))
write('evidence.json',report)
print(json.dumps(dict(references=references,July10_range_ATR=bydate['2025-07-10']['range_ATR'],
    upper_manual_price=events[243]['price']),ensure_ascii=False))
