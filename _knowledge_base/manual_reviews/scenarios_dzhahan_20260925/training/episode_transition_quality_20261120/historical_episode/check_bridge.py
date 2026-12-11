"""Verify alternative native mirror pair and delayed current-group bridge."""
from copy import deepcopy
import importlib
import json
from pathlib import Path
from diagnose import common,HERE,T,PREVIOUS,ORIGINAL,read,save,sha,rel,params_from
from prototype import observe_reclaimed_boundary


def rebase(value,offset,key=''):
    if isinstance(value,dict):return {k:rebase(v,offset,k) for k,v in value.items()}
    if isinstance(value,list):return [rebase(v,offset,'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key=='index' or key.endswith('_index')):return value+offset
    return value


def main():
    assert not (HERE/'bridge_result.json').exists()
    name='_historical_bridge_check';modules=common.package(PREVIOUS/'candidate',name)
    d=modules['engine.level_discovery'];g=importlib.import_module(name+'.engine.level_structure')
    cert=importlib.import_module(name+'.engine.independent_mirror_certificate')
    from own_mirror_foundation import find_own_mirror
    rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    diag=read(HERE/'diagnostic.json');gp460=params_from(d,read(HERE/'closed_460_guarded_frame.json')['params'])
    allframes=read(PREVIOUS/'public_result/guarded_frames.json')
    assert allframes['source_market_sha256']==sha(common.MARKET)
    gp464=params_from(d,next(f['params'] for f in allframes['frames'] if f['closed_count']==464))
    profile=deepcopy(diag['historical_native_profile'])
    # Narrow only which ordinary opposite endpoint is proposed. Keep every
    # LP/chop guard. The existing verifier rebuilds its entire real prefix.
    profile['events']=[e for e in profile['events'] if not e.get('confirms_level') or e['index'] in (439,456)]
    historical=find_own_mirror(bars[:460],dict(price=bars[456].high,bsu_index=456,bsu_time=g.time_of(bars[456])),
        profile,d.structure_params(gp460),g.atr_series(bars[:460],gp460.atr_period))
    current,reason=cert.certify_mirror_pair(bars[:464],463,'H',439,d.structure_params(gp464),
        g.atr_series(bars[:464],gp464.atr_period),geometry=g)
    raw=read(PREVIOUS/'public_result/preselection.json');snapshot=read(PREVIOUS/'public_result/snapshot.json')
    offset=snapshot['breakout_attribution']['working_offset']
    item=next(r for r in raw if r['price']==90597.)
    event=rebase(next(e for e in item['structure']['events'] if e['index']==456-offset and e['kind']=='H'),offset)
    proof=next(c for c in diag['comparisons'] if c['comparison']['supported'])
    results={str(i):observe_reclaimed_boundary(rows,event,current,historical,proof['certificate'],proof['comparison'],through_index=i)
        for i in (461,462,463,466)}
    base=(event,current,historical,proof['certificate'],proof['comparison'])
    controls={}
    def refused(name,change):
        values=list(deepcopy(base));change(values)
        controls[name]=observe_reclaimed_boundary(rows,*values,through_index=466)
    refused('future_origin_cannot_replace_physical_identity',lambda v:v[4]['subject']['identity'].update(origin_index=463,price=90597.))
    refused('first_found_but_different_historical_pair_not_a_bridge',lambda v:v.__setitem__(2,diag['historical_native_mirror']))
    refused('unproved_historical_mirror_refused',lambda v:v[2].update(fresh_prefix_validated=False))
    refused('future_boundary_known_refused',lambda v:v[3].update(known_index=463))
    refused('later_comparison_cannot_rewrite_crossing_past',lambda v:v[4].update(cutoff=464))
    refused('current_LP_contact_refused',lambda v:v[0].update(role='false_breakout',entry_context_only=True))
    refused('different_current_group_endpoint_refused',lambda v:v[1]['formation_group']['contacts'][0].update(price=90000.))
    # Current accepted mirror/limit controls are never interchangeable with the
    # actual delayed group, even when they possess the same native score fields.
    accepted_controls=[]
    for price in (71805.2,104203.9,74900.,117896.7,88560.1,85211.1):
        audit=next((r for r in snapshot['selection_audit'] if r['price']==price),None)
        if audit is None:
            accepted_controls.append(dict(price=price,status='not_exact_quote_in_snapshot_no_label_inferred'));continue
        other=audit.get('independent_mirror_formation',{})
        observed=observe_reclaimed_boundary(rows,event,other,historical,proof['certificate'],proof['comparison'],through_index=466)
        accepted_controls.append(dict(price=price,decision=audit['decision'],result=observed,
            kind='identity_nontransfer_control_not_full_alternative_market_replay'))
    checks=dict(historical_pair439456_reverified=historical is not None and historical['indices']==[439,456],
        historical_pair_known_before_cross=historical is not None and historical['known_index']==456,
        current_pair439463_rebuilt=current is not None and current['formation_group']['known_index']==463,
        no_reclaim_at461=not results['461']['supported'],
        reclaim462_not_actionable_before_group463=not results['462']['supported'] and results['462'].get('available_index')==463,
        delayed_bridge_actionable463=results['463']['supported'] and results['463']['physical_reclaim_index']==462,
        later_bar_does_not_shift_transition=results['466']['supported'] and results['466']['physical_reclaim_index']==462,
        all_invalid_transfers_refused=all(not v['supported'] for v in controls.values()),
        all_tested_accepted_group_identity_transfers_refused=all(not r.get('result',{}).get('supported',False) for r in accepted_controls),
        no_contact_or_current_group_mutated=event==base[0] and current==base[1],
        no_full_pipeline_or_PN_replay=True)
    result=dict(schema='historical_mirror_transition_bridge_checks_v1',all_checks_passed=all(checks.values()),checks=checks,
        historical_alternative_pair=historical,current_group_closed_464=current,current_group_refusal=reason,
        physical_contact=event,results=results,invalid_transfer_controls=controls,accepted_identity_controls=accepted_controls,
        consumer_connected=False,working_selection_changed=False,
        actual_accepted_episode_regressions_not_yet_run=True,
        source_hashes={rel(p):sha(p) for p in [Path(__file__),HERE/'prototype.py',HERE/'diagnostic.json',
            HERE/'closed_460_guarded_frame.json',common.MARKET,PREVIOUS/'public_result/guarded_frames.json',
            PREVIOUS/'public_result/preselection.json',PREVIOUS/'public_result/snapshot.json',
            *(PREVIOUS/'candidate').rglob('*.py')]})
    save(HERE/'bridge_result.json',result)
    print(json.dumps(dict(checks=checks,results=results,sha256=sha(HERE/'bridge_result.json')),ensure_ascii=False))


if __name__=='__main__':main()
