"""Real-selector frozen replay and optional full discovery of isolated candidate.

Shadow inputs retain their explicitly incomplete PN-parent-removal provenance.
This script does not turn that provenance diagnostic into a deployable graph.
"""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from time import monotonic
from prepare import OUT,T,ROOT,BASE,PREVIOUS,read,write,sha

Q=T/'level_chop_context_20261014'
sys.path[:0]=[str(ROOT),str(Q)]
NAME='_neighbor_ATR_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
discovery=importlib.import_module(NAME+'.engine.level_discovery')
selector=importlib.import_module(NAME+'.engine.level_selection')
history=importlib.import_module(NAME+'.engine.level_history')
import pn_causal_lineage as lineage

RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
raw=read(RAW)['bars']
cutoff=read(BASE/'own_origin/snapshot.json')['as_of_ms']
fullbars=[discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw if r['open_time_ms']+86400000<=cutoff]
bars,window=history.daily_level_history(fullbars,interval='1d',as_of_ms=cutoff)
offset=window['start_index']

def emit(name,value):write('candidate_checks/'+name,value)
def kept(rows):return {r['price'] for r in rows if r['decision']=='kept'}

def install_shadow_removal():
    audit=read(PREVIOUS/'parent_admission_audit.json')
    by_identity={(r['identity']['open_time_ms'],r['identity']['kind'],r['identity']['price']):r for r in audit['parents']}
    real=lineage.discover_PN_lineage
    def wrapper(localbars,*,as_of_ms,external_origin_events=()):
        result=real(localbars,as_of_ms=as_of_ms,external_origin_events=external_origin_events)
        assert as_of_ms<=audit['as_of_ms'] and not result['blocked_external_late_reclassification']
        assert len(result['retained_origins'])==len(by_identity)
        allowed=[]
        for origin in result['retained_origins']:
            row=by_identity[(localbars[origin['index']].open_time,origin['kind'],origin['price'])]
            assert row['local_origin']==origin and row['admission_known_at_ms']<=as_of_ms
            if row['verdict'] not in ('origin_suppressed_in_historical_context','PN_confirmation_not_established_at_local_admission'):
                allowed.append(origin)
        constraints,events=lineage.scanner.historical_false_breakouts(localbars,allowed,as_of_ms=as_of_ms)
        for event in events:event.update(context_source='research_causally_retained_PN_subset',
            origin_status='locally_verified_PN_subset_not_global_level_proof',scope_complete_for_all_foundation_types=False)
        return {**result,'retained_origins':allowed,'constraints':constraints,'events':events}
    lineage.discover_PN_lineage=wrapper
    return real

def capture_params(shadow):
    """Run unchanged context producers, stop before expensive enumeration.

    Observe the existing replace(...own_current_leg_evidence=...) call at the
    final context boundary; never rewrite its values or fabricate parameters.
    """
    replace=discovery.replace
    saved={}
    class Captured(Exception):pass
    def capture(*args,**kwargs):
        value=replace(*args,**kwargs)
        if 'own_current_leg_evidence' in kwargs:
            saved['params']=value;raise Captured()
        return value
    old_lineage=install_shadow_removal() if shadow else None
    discovery.replace=capture
    try:
        try:discovery._discover_levels_in_window(bars,discovery.DiscoveryParams())
        except Captured:pass
    finally:
        discovery.replace=replace
        if old_lineage:lineage.discover_PN_lineage=old_lineage
    assert saved
    return saved['params']

def assessments(snapshot_path,pre_path):
    import evaluate_preferences,evaluate_roles
    return dict(preferences=evaluate_preferences.assess(snapshot_path),
                roles=evaluate_roles.assess(OUT/'role_supervision.json',snapshot_path,pre_path))

def replay_one(name,folder,shadow):
    start=monotonic();before=read(folder/'snapshot.json');pre=read(folder/'preselection.json')
    p=capture_params(shadow)
    emit(name+'_params.json',asdict(p))
    def run(with_filter):
        levels=[discovery.Level(**deepcopy(row)) for row in pre];audit=[]
        actual=selector.prune_nearby_selected_levels
        if not with_filter:selector.prune_nearby_selected_levels=lambda bars,levels,records,atr:levels
        try:selected=selector.select_working_levels(bars,levels,p,audit=audit)
        finally:selector.prune_nearby_selected_levels=actual
        return selected,history.rebase_bar_indices(audit,offset),levels
    _,unchanged,_=run(False)
    assert unchanged==before['selection_audit'],name+': frozen real-selector baseline replay differs'
    selected,new_audit,levels=run(True)
    assert len(new_audit)==len(before['selection_audit'])==len(pre)
    old={r['price']:r for r in before['selection_audit']};now={r['price']:r for r in new_audit}
    old_kept=kept(before['selection_audit']);new_kept=kept(new_audit)
    assert new_kept<=old_kept
    expected=set() if not shadow else {73653.6,76200.9}
    assert old_kept-new_kept==expected
    for price in old:
        for field,value in old[price].items():
            if field not in ('decision','reasons','stronger_price','gap_percent'):
                assert now[price][field]==value,(name,price,field)
    assert all(p in new_kept for p in (107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6))
    result=deepcopy(before);result['selection_audit']=new_audit
    # The snapshot's few display-nearest levels are preserved only if selected.
    result['levels']=[lv for lv in result['levels'] if lv['price'] in new_kept]
    for lv in result['levels']:lv['selection']=deepcopy(now[lv['price']])
    result['neighbor_selection_research']=dict(hypothesis='monotone1authorATR',
        full_selection_audit=True,preselection_geometry_frozen=True,
        source_graph='incomplete_shadow_parent_removal' if shadow else 'validated_baseline',promoted=False)
    stable='shadow' if shadow else 'baseline'
    emit(stable+'_snapshot.json',result)
    emit(stable+'_preselection.json',pre)
    emit(name+'_assessments.json',assessments(OUT/'candidate_checks'/f'{stable}_snapshot.json',OUT/'candidate_checks'/f'{stable}_preselection.json'))
    summary=dict(dataset=name,candidates=len(pre),before=len(old_kept),after=len(new_kept),
        removed=sorted(old_kept-new_kept),added=sorted(new_kept-old_kept),
        disabled_filter_exact_baseline_reproduced=True,full_real_selector_called=True,
        all_preselection_geometry_and_old_scoring_fields_preserved=True,
        changes=[dict(price=p,before=old[p],after=now[p]) for p in sorted(old_kept-new_kept)],
        elapsed_seconds=monotonic()-start)
    emit(name+'_result.json',summary)
    print(name,len(pre),len(old_kept),'->',len(new_kept),'removed',summary['removed'],flush=True)
    return summary

def full():
    start=monotonic();saved={};original=selector.select_working_levels
    def capture(bars,levels,p,audit=None):
        saved['preselection']=[asdict(lv) for lv in deepcopy(levels)]
        return original(bars,levels,p,audit=audit)
    selector.select_working_levels=capture
    try:actual=snapshot.discover_author_daily_levels(raw,cutoff)
    finally:selector.select_working_levels=original
    frozen=read(BASE/'own_origin/preselection.json')
    assert saved['preselection']==frozen
    expected=read(OUT/'candidate_checks/baseline_snapshot.json')
    assert actual['selection_audit']==expected['selection_audit']
    emit('full_baseline_snapshot.json',actual)
    emit('full_baseline_result.json',dict(full_discovery=True,candidates=len(actual['selection_audit']),
        selected=len(kept(actual['selection_audit'])),raw_preselection_exactly_unchanged=True,
        full_audit_matches_frozen_real_selector_replay=True,elapsed_seconds=monotonic()-start))
    print('Full baseline:',len(actual['selection_audit']),'candidates;',len(kept(actual['selection_audit'])),'selected; exact geometry/audit match.',flush=True)

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'replay'
    if mode=='full':full();return
    results=[replay_one('baseline546',BASE/'own_origin',False),
             replay_one('shadow641',PREVIOUS/'shadow_removal',True)]
    runtime_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    assert runtime_unchanged
    emit('replay_result.json',dict(results=results,runtime_unchanged=True,
        incomplete_shadow_graph_not_promoted=True,active_model_changed=False,
        reproduction='python -B neighbor_candidate_replay.py replay; python -B neighbor_candidate_replay.py full',
        inputs={p.relative_to(ROOT).as_posix():sha(p) for p in [RAW,Path(__file__),
            OUT/'candidate/engine/neighbor_spacing.py',OUT/'candidate/engine/level_selection.py']}))

if __name__=='__main__':main()
