"""Determine whether the local price was already discoverable before its September/October LP."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.snapshot import discover_author_daily_levels

MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PRIOR=T/'Dec25_replay_20261127/local_entry_geometry/patterns.json'
DAY=86400000


def run(day):
    cutoff=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)
    market=json.loads(MARKET.read_bytes())['bars']
    past=[b for b in market if b['open_time_ms']+DAY<=cutoff]
    at_close=day in ('2025-10-01','2025-10-28')
    native={}
    from candidate.engine import level_selection
    select=level_selection.select_working_levels
    def observe(bars,levels,params,*args,**kwargs):
        if at_close:
            for level in levels:
                if level.price in (114710.,116123.):
                    native[level.price]=[dict(role=e['role'],indices=e['indices'],kind=e['kind'])
                        for e in level.structure['events'] if len(bars)-1 in e['indices'] and e['known_index']<len(bars)]
        return select(bars,levels,params,*args,**kwargs)
    level_selection.select_working_levels=observe
    try:
        snapshot=discover_author_daily_levels(past,cutoff)
    finally:
        level_selection.select_working_levels=select
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count']==len(past)
    audit=snapshot['selection_audit']
    patterns=json.loads(PRIOR.read_bytes())['records']
    i=len(past)-int(at_close)
    results=[]
    for pattern in patterns:
        if pattern['scope']!='main_comparison' or pattern['inspected_indices']!=[i]:
            continue
        price=pattern['price']
        row=next((x for x in audit if x['price']==price and x['bsu_time']==pattern['origin']['date']),None)
        view=dict(price=price,origin=pattern['origin']['date'],
                  previously_observed_setup_own_role=pattern['own_role'],
                  previously_observed_setup_native_roles=[x['role'] for x in pattern['raw_native_events']])
        view['found_at_close' if at_close else 'found_before_open']=bool(row)
        if row:
            own=row['independent_strength']
            view['working_at_close' if at_close else 'working_before_pattern']=row['decision']=='kept'
            view.update(reasons=row['reasons'],
                        stronger=row.get('stronger_price'),score=row['strength_score'],
                        own_mirror=own['profile']['mirror_pair'],own_ordinary_reactions=[e['best']['index'] for e in own['reaction_episodes']],
                        origin_admitted=row['origin_evidence']['original_foundation_valid'])
            if at_close:
                view['observed_native_on_signal_D1']=native[price]
                view['observed_own_on_signal_D1']=[dict(role=e['role'],indices=e['indices'],kind=e['kind'])
                    for e in own['profile']['events'] if i in e['indices'] and e['known_index']<=i]
        results.append(view)
    assert len(results)==2
    report=dict(cutoff_utc=day+'T00:00:00Z',market_sha256=hashlib.sha256(MARKET.read_bytes()).hexdigest(),
                complete_closed_D1=len(past),last_closed=past[-1]['open_time'],pool=len(audit),teacher_inputs=False,
                chart_prices=[r['price'] for r in audit if r['decision']=='kept'],
                conditional_author_role_is_separate=True,rows=results,execution_eligible_from_this_check=None)
    label='at_close' if at_close else 'before'
    (OUT/f'local_{label}_{day}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(day,[(r['price'],r['reasons']) for r in results if 'reasons' in r])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('day',choices=('2025-09-30','2025-10-01','2025-10-27','2025-10-28'))
    run(cli.parse_args().day)
