"""Identify unlabelled body crossings at an already established BTC level on closed D1."""
import json
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.engine import level_structure as g
from candidate.engine.chop_reinforcement import _prior_group
from candidate.engine.independent_mirror_certificate import own_geometry_params
from candidate.engine.level_discovery import Bar, DiscoveryParams, structure_params
from candidate.engine.level_history import daily_level_history

DAY=86400000


def main():
    source=T/'author_Aug29_neighbor_20261127/validation_plan/final_current/selection_audit.json'
    row=next(r for r in json.loads(source.read_bytes()) if r['price']==74900.)
    price,origin,kind=row['price'],row['bsu_index'],row['independent_strength']['profile']['kind']
    raw=json.loads((T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').read_bytes())['bars']
    bars=[Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in raw]
    assert raw[origin]['open_time'][:10]==row['bsu_time'][:10] and getattr(bars[origin],'high' if kind=='H' else 'low')==price
    params=own_geometry_params(structure_params(DiscoveryParams()))
    found=[]
    for i in range(origin+1,len(bars)):
        b=bars[i]
        if (b.open-price)*(b.close-price)>=0:
            continue
        prefix,clock=daily_level_history(bars[:i+1],interval='1d',as_of_ms=b.open_time+DAY)
        seed=origin-clock['start_index']
        if seed<0:
            continue
        atrs=g.atr_series(prefix,params.atr_period)
        proof=_prior_group(prefix[:-1],price,seed,kind,params,atrs[:-1])
        if not proof:
            continue
        profile=g.level_profile(prefix,price,seed,kind,params,atrs)
        roles=[e for e in profile['events'] if e['index']==len(prefix)-1 and e['known_index']<=len(prefix)-1]
        if not any(e['role']=='chop' for e in roles):
            continue
        assert proof['known_at_ms']<=b.open_time
        found.append(dict(date=raw[i]['open_time'][:10],open=b.open,close=b.close,high=b.high,low=b.low,
                          own_roles=sorted({e['role'] for e in roles}),known_at_ms=b.open_time+DAY,
                          prior_proof=proof,window_offset=clock['start_index']))
    result=dict(price=price,origin=row['bsu_time'],scope='Source-bound working origin. Each body crossing is evaluated on its own D1 close; the prior formation is evaluated before the bar opens.',
                raw_source=source.relative_to(T).as_posix(),knowledge_source='chop_contact_reinforcement_20261124/source_review/report.json',
                candidates=found,author_confirmed_reinforcement=False,new_weight_or_entry=False)
    (OUT/'body_crossings.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(price,len(found),[r['date'] for r in found])


if __name__=='__main__':
    main()
