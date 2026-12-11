"""Sensitivity of independent strength to the disputed pre-LP origin episode.

Only the scoring experiment excludes the old origin contact as a source of
ordinary departure. The complete source profile, later formations, touches
and LP confirmations remain available. This is not an automatic credit rule.
"""
from math import isclose
from pathlib import Path
import sys
from unittest.mock import patch
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
CLOCK=T/'working_ATR_clock_20261130'
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.engine import level_selection
from candidate.engine.independent_strength import IndependentStrengthComparator
from candidate.engine.level_discovery import Bar, DiscoveryParams, Level


def read(path):
    return json.loads(path.read_bytes())


def main():
    dec=T/'Dec25_replay_20261127/selection/trial'
    config=read(dec/'selection_params.json')['params']
    bars=[Bar(**b) for b in read(dec/'selector_context.json')['bars']]
    cutoff=bars[-1].open_time+86400000
    params=DiscoveryParams(**config)
    levels={r['price']:r for r in read(dec/'preselection.json')}
    rows={r['price']:r for r in read(dec/'selection_audit.json')}
    prefix=read(T/'catalog_neighbor_contrasts_20261130/origin_credit.json')
    engine=IndependentStrengthComparator()
    normal=level_selection.ordinary_departures
    output=[]
    for hit in prefix['matched_episodes']:
        first=hit['first_LP_known']
        start=hit['origin_index']
        if hit['native_turn'] or hit['observations'][0]['origin_reaction']:
            continue
        price=hit['price']
        level=Level(**levels[price])
        baseline=engine.calculate(bars,level,params,as_of_ms=cutoff)
        stored=rows[price]['independent_strength']
        assert not stored['confirmed_inflection'] and baseline['score']==stored['score']
        old_episode,=[e for e in baseline['reaction_episodes'] if e['best']['index']==start]
        assert old_episode['end_index']>=first>start
        def without_origin(bars,price,events,p,*args,**kwargs):
            other=[e for e in events if not (e['index']==start and e.get('confirms_level'))]
            return normal(bars,price,other,p,*args,**kwargs)
        with patch.object(level_selection,'ordinary_departures',without_origin):
            changed=engine.calculate(bars,level,params,as_of_ms=cutoff)
        for field in ('profile','stopping_contexts','interaction_chopping','touch_entry_evidence','type_confluence'):
            assert baseline[field]==changed[field]
        assert all(ep['best']['index']!=start for ep in changed['reaction_episodes'])
        output.append(dict(price=price,origin_date=hit['date'],first_LP_index=first,score_before=baseline['score'],
                   score_without_disputed_credit=changed['score'],
                   subsequent_reaction_indices=[ep['best']['index'] for ep in changed['reaction_episodes']],
                   mirror_pair_preserved=changed['profile'].get('mirror_pair'),
                   residual_foundation_valid=changed['origin_strength_evidence']['valid']))
    target,=[r for r in output if r['price']==91151]
    neighbor=rows[94000]['independent_strength']['score']
    assert isclose(target['score_before'],rows[91151]['strength_score'])
    result=dict(scope='independent strength counterfactual on December 25; no population selection changed',
                source_prefix_report='catalog_neighbor_contrasts_20261130/origin_credit.json',tested=output,
                independently_confirmed_turns_omitted=[r['price'] for r in prefix['matched_episodes'] if r['native_turn']],
                author_94000_score=neighbor, score_order_reverses=target['score_before']>neighbor>target['score_without_disputed_credit'])
    (OUT/'reaction_credit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(output),target['score_before'],target['score_without_disputed_credit'],neighbor,result['score_order_reverses'])


if __name__=='__main__':
    main()
