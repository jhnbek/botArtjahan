"""Observe all exact author-pair endpoints without forcing them into selection.

The full frozen Q is first reproduced, capturing its market-derived context.
Missing exact endpoints are retrospective, explicitly labelled diagnostic
probes. Their existence here is not automatic discovery, admission or a label
that the algorithm should accept a false-breakout wick.
"""
from copy import deepcopy
from pathlib import Path
import importlib
import json
import sys
from prepare_context import OUT,T,ROOT,read,sha,write

Q=T/'level_chop_context_20261014'
A=T/'author_origin_stop_20261014'
sys.path[:0]=[str(Q),str(A),str(ROOT)]
from own_stop_feature import own_stop_feature,DAY,timestamp
snapshot_module=importlib.import_module('candidate.snapshot')
selector=importlib.import_module('candidate.engine.level_selection')
discovery=importlib.import_module('candidate.engine.level_discovery')
geometry=importlib.import_module('candidate.engine.level_structure')


def main():
    prefs_path=A/'source_preferences_v2.json'
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    baseline_path=Q/'candidate_experiment/snapshot.json'
    prefs,raw,baseline=read(prefs_path),read(raw_path)['bars'],read(baseline_path)
    captured=[]
    original=selector.select_working_levels
    def capture(bars,levels,params,audit=None):
        captured.append((deepcopy(bars),deepcopy(params)))
        return original(bars,levels,params,audit=audit)
    selector.select_working_levels=capture
    try: reproduced=snapshot_module.discover_author_daily_levels(raw,baseline['as_of_ms'])
    finally:selector.select_working_levels=original
    assert reproduced==baseline,'frozen_Q_full_regeneration_mismatch'
    assert len(captured)==1
    bars,params=captured[0]
    structure_params=discovery.structure_params(params)
    atrs=geometry.atr_series(bars,structure_params.atr_period)
    daily=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in bars]
    by_time={b.open_time:i for i,b in enumerate(bars)}
    candidates={(r['price'],r['bsu_time'][:10]):r for r in baseline['selection_audit']}
    endpoints=[]
    for pair in prefs['preferences']:
        if not pair['exact_origin_learning_eligible']:continue
        for side in ('preferred','disfavored'):
            source=pair[side]['observed_OHLC_identity']
            price=source['observed_wick_price'];when=source['open_time_ms']
            i=by_time[when];kind='H' if source['wick']=='high' else 'L'
            assert getattr(bars[i],source['wick'])==price
            profile=geometry.level_profile(bars,price,i,kind,structure_params,atrs)
            own=[e for e in profile['events'] if e['kind']==kind and i in e.get('indices',[e['index']])]
            foreign=[e for e in geometry.contextual_entry_events(bars,price,structure_params,atrs)
                     if e['kind']==kind and i in e.get('indices',[e['index']])]
            excluded=geometry.contact_is_excluded(bars[i],price,kind,atrs[i],structure_params)
            feature=own_stop_feature(daily,baseline['as_of_ms'],origin_time_ms=when,
                price=price,kind=kind,context_events=params.automatic_origin_events)
            key=(price,source['bar_open_UTC'][:10])
            matched=key in candidates
            same_price=[dict(origin=r['bsu_time'],decision=r['decision'],reasons=r['reasons'])
                        for r in baseline['selection_audit'] if r['price']==price]
            endpoints.append(dict(pair_id=pair['id'],side=side,
                identity=dict(price=price,date=key[1],kind=kind,index=i),
                automatic_exact_candidate=matched,
                diagnostic_probe_not_candidate_injection=not matched,
                baseline_decision=candidates[key] if matched else None,
                other_source_BSU_at_same_price=same_price if not matched else [],
                own_context_events=own,foreign_context_events=foreign,
                origin_contact_excluded=excluded,
                profile_strong=profile['strong'],profile_failures=profile['rejection_reasons'],
                exact_own_stop_feature=feature,author_relation_scope=pair['relation_scope'],
                no_selection_admission_or_negative_label_from_probe=True))
    assert len(endpoints)==12
    write('author_pair_endpoint_probes.json',dict(
        schema='source_bound_exact_endpoint_diagnostics_v1',full_Q_regeneration_exact=True,
        automatic_candidate_count=len(baseline['selection_audit']),
        endpoint_count=len(endpoints),automatic_exact_endpoints=sum(e['automatic_exact_candidate'] for e in endpoints),
        manual_identity_probes=sum(not e['automatic_exact_candidate'] for e in endpoints),
        rows=endpoints,production_promoted=False,model_trained=False,
        score_or_admission_changed=False,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [prefs_path,raw_path,baseline_path]},
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),A/'own_stop_feature.py']}))
    print(json.dumps([dict(pair=e['pair_id'],side=e['side'],price=e['identity']['price'],
        automatic=e['automatic_exact_candidate'],excluded=e['origin_contact_excluded'],
        own_roles=[v['role'] for v in e['own_context_events']],
        stop=e['exact_own_stop_feature']['status']) for e in endpoints],ensure_ascii=False))

if __name__=='__main__':main()
