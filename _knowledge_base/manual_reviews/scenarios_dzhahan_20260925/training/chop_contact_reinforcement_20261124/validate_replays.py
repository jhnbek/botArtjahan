"""Bind replay outputs and run existing acceptance gates; discovery is frozen."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime
import hashlib,importlib.util,json,subprocess,sys
OUT=Path(__file__).resolve().parent;T=OUT.parent;BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_gates_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def legacy_own_fields(value):
    """Exclude only the new top-level evidence field; retain all old fields."""
    return {key:item for key,item in value.items() if key!='chop_reinforcement_evidence'}


def refresh_native_catalog(snapshot, selected, full_bars, working_offset):
    """Refresh native selection metadata; frozen formation evidence stays intact.

    Replay selected objects already use full supplied-history indices. Mirror
    the canonical builder's native records after its single index rebase.
    """
    catalog=snapshot['formation_catalog'];before=deepcopy(catalog)
    count=len(full_bars);cutoff=full_bars[-1]['open_time_ms']+86400000
    assert count==snapshot['closed_D1_count']
    assert cutoff==catalog['observed_closed_cutoff_ms']<=snapshot['as_of_ms']
    assert catalog['index_coordinates']=='original_supplied_bar_sequence'
    assert catalog['local_window_offset']==working_offset
    assert catalog['native_selection_requested'] and catalog['native_selection_evaluated']
    assert catalog['native_observed_count']==len(snapshot['selection_audit'])
    identity=lambda row:(row['price'],row['bsu_index'],row['bsu_time'])
    expected={identity(row) for row in snapshot['selection_audit'] if row['decision']=='kept'}
    assert len(selected)==len(expected) and {identity(row) for row in selected}==expected
    returned={(row['bsu_index'],row['price']) for row in snapshot['levels']}
    records=[]
    for level in selected:
        index=level['bsu_index'];kind=level['structure'].get('kind')
        assert type(index) is int and working_offset<=index<count and kind in ('H','L',None)
        bar=full_bars[index]
        assert int(datetime.fromisoformat(level['bsu_time']).timestamp()*1000)==bar['open_time_ms']
        assert level['structure'].get('bsu_index',index)==index
        if kind is None:
            assert level['price'] in (bar['high'],bar['low'])
        else:
            assert level['price']==bar['high' if kind=='H' else 'low']
        records.append(dict(price=level['price'],bsu_index=index,bsu_time=level['bsu_time'],
            kind=kind,basis_tags=list(level['basis_tags']),
            working_status='selected_by_existing_native_selector',
            returned_in_snapshot_levels=(index,level['price']) in returned,
            evaluated_at_index=count-1,evaluated_after_close_ms=cutoff,
            entry_status='not_evaluated_by_catalog',entry_eligibility_evaluated=False,
            automatic_orders_allowed=False))
    catalog['native_working_records']=records
    selected_prices={row['price'] for row in selected}
    for record in catalog['proved_formation_records']:
        assert 'native_selected_same_price' in record
        record['native_selected_same_price']=record['price'] in selected_prices

    # Allow only the native records and per-proof selected flag to differ.
    frozen_view=lambda value:deepcopy(value)
    old_frozen=frozen_view(before);new_frozen=frozen_view(catalog)
    for value in (old_frozen,new_frozen):
        value.pop('native_working_records')
        for record in value['proved_formation_records']:
            record.pop('native_selected_same_price')
    assert old_frozen==new_frozen
    digest=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
    return dict(schema='derived_native_catalog_refresh_v1',
        native_working_count_before=len(before['native_working_records']),
        native_working_count_after=len(records),
        native_observed_count_unchanged=catalog['native_observed_count'],
        full_closed_count=count,local_window_offset=working_offset,
        local_closed_count=count-working_offset,
        selected_objects_already_rebased=True,additional_rebase_applied=False,
        evaluated_at_full_index=count-1,evaluated_after_close_ms=cutoff,
        full_identity_and_OHLC_verified=True,
        only_native_records_and_selected_flags_changed=True,
        frozen_catalog_payload_sha256=digest(old_frozen),
        proof_certificates_pending_and_enumeration_unchanged=True,
        new_working_or_entry_authorization=False,
        native_record_identities=[identity(row) for row in records],
        proof_selected_flag_changes=[dict(record_id=old['record_id'],
            before=old['native_selected_same_price'],after=new['native_selected_same_price'])
            for old,new in zip(before['proved_formation_records'],catalog['proved_formation_records'])
            if old['native_selected_same_price']!=new['native_selected_same_price']])


for date in ('2026-01-14','current'):
    folder=OUT/'replays'/date;report=c.read(folder/'report.json')
    assert report['all_checks_passed'],date
    old=c.read(T/'same_area_evidence_20261124/replays'/date/'snapshot.json')
    audit=c.read(folder/'selection_audit.json')
    old_by={row['price']:row for row in old['selection_audit']}
    legacy_own_fields_unchanged=set(old_by)=={row['price'] for row in audit} and all(
        legacy_own_fields(row['independent_strength'])==
        legacy_own_fields(old_by[row['price']]['independent_strength']) for row in audit)
    assert legacy_own_fields_unchanged and report['checks']['legacy_own_fields_unchanged'],date
    kept=[x for x in audit if x['decision']=='kept']
    old_kept=[x for x in old['selection_audit'] if x['decision']=='kept']
    by_price={x['price']:x for x in audit}
    # Preserve display-only subset; complete output is selected_levels.json.
    old['levels']=[x for x in old['levels'] if by_price[x['price']]['decision']=='kept']
    for level in old['levels']:level['selection']=by_price[level['price']]
    old['selection_audit']=audit
    old['breakout_attribution']=c.read(folder/'attribution.json')
    selected=c.read(folder/'selected_levels.json')
    full=[bar for bar in c.read(c.MARKET)['bars'] if bar['open_time_ms']+c.DAY<=old['as_of_ms']]
    working_offset=c.read(BASE/'prefixes'/date/'selection_params.json')['working_offset']
    catalog_review=refresh_native_catalog(old,selected,full,working_offset)
    catalog_review['source_hashes']={c.rel(path):c.sha(path) for path in [
        Path(__file__),OUT/'candidate/engine/formation_catalog.py',c.MARKET,
        folder/'selected_levels.json',folder/'selection_audit.json',
        T/'same_area_evidence_20261124/replays'/date/'snapshot.json',
        BASE/'prefixes'/date/'selection_params.json']}
    catalog_review_path=OUT/'catalogue_review'/f'{date}.json'
    c.save(catalog_review_path,catalog_review)
    old['research_replay_provenance']=dict(discovery_recomputed=False,
        frozen_discovery_snapshot=c.rel(BASE/'prefixes'/date/'snapshot.json'),
        fresh_selection_report=c.rel(folder/'report.json'),
        display_scope='prior snapshot subset; full fresh selected objects in selected_levels.json',
        complete_selected_objects=c.rel(folder/'selected_levels.json'),
        comparison_baseline=c.rel(T/'same_area_evidence_20261124/replays'/date/'snapshot.json'),
        legacy_own_fields_unchanged=legacy_own_fields_unchanged,
        selected_level_objects_unchanged=kept==old_kept)
    c.save(folder/'snapshot.json',old)
    c.save(folder/'verification.json',report)
    raw=BASE/'prefixes'/date/'preselection.json'
    c.save(folder/'manifest.json',{c.rel(p):c.sha(p) for p in [raw,folder/'snapshot.json',folder/'report.json',folder/'verification.json',folder/'working_selection.json',folder/'selected_levels.json',catalog_review_path]})
folder=OUT/'replays/current';snapshot=folder/'snapshot.json';raw=BASE/'prefixes/current/preselection.json'
prefs=BASE/'source_preferences_v46.json';offset=c.read(BASE/'prefixes/current/selection_params.json')['working_offset']
commands=[
 [T/'author_touch_entry_quality_20261120/evaluator_review/evaluate_working_targets.py','--preferences',prefs,'--preselection',raw,'--snapshot',snapshot,'--working-selection',folder/'working_selection.json','--symbol','BTCUSDT','--interval','1d','--preselection-offset',str(offset),'--output',folder/'author_evaluation_v46.json'],
 [T/'level_quality_resume_20261030/evaluate_causal_credit.py','--snapshot',snapshot,'--raw',raw,'--output',folder/'causal_credit_acceptance.json'],
 [T/'foundation_roles_resume_20261023/evaluate_known_roles.py','--snapshot',snapshot,'--preselection',raw,'--working-evaluation',folder/'author_evaluation_v46.json','--output-dir',folder/'role_evaluation'],
 [T/'level_group_coverage_20261123/catalog_reader_review/evaluate_catalog_coverage.py','--snapshot',snapshot,'--output',folder/'catalog_coverage.json'],
 [T/'author_90597_rejection_20261120/group_review/evaluate.py','--snapshot',snapshot,'--output',folder/'group_evaluation.json'],
 [T/'episode_transition_quality_20261120/native_stop_review/evaluate_81787.py','--snapshot',snapshot,'--output',folder/'author81787_evaluation.json'],
 [T/'author_91227_rejection_20261123/source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author91227_group_evaluation.json'],
 [T/'author_90422_rejection_20261123/source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author90422_group_evaluation.json'],
 [T/'conditional_local_coverage_20261123/conditional_review/evaluate.py','--preferences',prefs,'--snapshot',snapshot,'--preselection',raw,'--working',folder/'working_selection.json','--verification',folder/'report.json','--manifest',folder/'manifest.json','--market',c.MARKET,'--symbol','BTCUSDT','--interval','1d','--output',folder/'conditional_locals.json']]
runs=[]
for command in commands:
    run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=c.ROOT,capture_output=True,text=True,encoding='utf-8')
    runs.append(dict(command=list(map(str,command)),exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
    print(command[0].name,run.returncode,run.stdout[-300:],flush=True)
c.save(folder/'gate_runs.json',runs)
checks={'all_processes_successful':all(x['exit_code']==0 and not x['stderr'] for x in runs)}
for filename,field in [('author_evaluation_v46.json','passes_all_author_constraints'),('causal_credit_acceptance.json','all_checks_passed'),('catalog_coverage.json','all_author_areas_represented_in_catalog'),('group_evaluation.json','passes_current_review_gate'),('author81787_evaluation.json','passes_current_review_gate'),('author91227_group_evaluation.json','pass'),('author90422_group_evaluation.json','pass'),('conditional_locals.json','input_checks_passed')]:
    checks[filename]=c.read(folder/filename).get(field,False) if (folder/filename).exists() else False
checks['roles_pass']=all(c.read(folder/'role_evaluation/report.json')['checks'].values())
bindings={c.rel(p):c.sha(p) for p in [Path(__file__),snapshot,raw,prefs,*(x[0] for x in commands)]}
c.save(folder/'gate_summary.json',dict(checks=checks,all_required_checks_passed=all(checks.values()),source_hashes=bindings))
print(json.dumps(checks),flush=True)
assert all(checks.values())
