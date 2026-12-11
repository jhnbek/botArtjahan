"""Observe the J0190 quote and the exact older endpoints on each side of its origin close."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.snapshot import discover_author_daily_levels

DAY=86400000
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def run(day):
    cutoff=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)
    market=json.loads(MARKET.read_bytes())['bars']
    bars=[b for b in market if b['open_time_ms']+DAY<=cutoff]
    snapshot=discover_author_daily_levels(bars,cutoff)
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count']==len(bars)
    # Identification targets are read after the teacher-free replay has finished.
    src=T/'author_Aug29_neighbor_20261127/validation_plan/final_2026-01-14/selection_audit.json'
    ref=next(r for r in json.loads(src.read_bytes()) if r['price']==92001.6)
    events=ref['independent_strength']['profile']['events']
    wanted={(e['price'],e['time']) for e in events if e.get('confirms_level')}
    result=[]
    for row in snapshot['selection_audit']:
        if (row['price'],row['bsu_time']) not in wanted:continue
        own=row['independent_strength']
        result.append(dict(price=row['price'],origin=row['bsu_time'][:10],selected=row['decision']=='kept',
                           reasons=row['reasons'],stronger=row.get('stronger_price'),own_mirror=own['profile']['mirror_pair'],
                           reactions=[dict(date=market[e['best']['index']]['open_time'][:10],index=e['best']['index'])
                                      for e in own['reaction_episodes']],native_origin_valid=row['origin_evidence']['original_foundation_valid']))
    entry=dict(asof_utc=day+'T00:00:00Z',closed_D1=len(bars),raw=len(snapshot['selection_audit']),matched=result,
               primary_author_record='contact_LP_credit_20261202/J0190_scope.json',coordinates='full supplied historical D1 sequence')
    (OUT/f'J0190_{day}.json').write_text(json.dumps(entry,indent=2)+'\n',encoding='utf-8')
    print(day,[(r['price'],r['selected']) for r in result])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('day',choices=('2026-01-09','2026-01-10'))
    run(cli.parse_args().day)
