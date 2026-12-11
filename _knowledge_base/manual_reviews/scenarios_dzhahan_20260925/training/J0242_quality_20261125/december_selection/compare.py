"""Compare both complete Dec17 runs without omitting fields or collateral."""
from pathlib import Path
import hashlib, json
from collections import Counter

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parent.parent
DAY = 86400000

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def identity(row): return f"{row['price']}|{row['bsu_index']}|{row['bsu_time']}"
def by_identity(rows):
    result={identity(row): row for row in rows}
    assert len(result)==len(rows)
    return result
def differences(a,b,path=''):
    if a==b: return []
    if isinstance(a,dict) and isinstance(b,dict):
        out=[]
        for key in sorted(set(a)|set(b)):
            here=path+'/'+str(key)
            if key not in a: out.append(dict(path=here,operation='added',after=b[key]))
            elif key not in b: out.append(dict(path=here,operation='removed',before=a[key]))
            else: out.extend(differences(a[key],b[key],here))
        return out
    if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        out=[]
        for i,(av,bv) in enumerate(zip(a,b)): out.extend(differences(av,bv,path+'/'+str(i)))
        return out
    return [dict(path=path,operation='changed',before=a,after=b)]
def count_paths(changes): return dict(Counter('/'.join(c['path'].split('/')[:3]) for c in changes))

def main():
    folder=OUT/'2025-12-17'
    data={v:{name:read(folder/v/(name+'.json')) for name in
        ('verification','input_bindings','selection_audit','selected_levels','attribution','snapshot','pn_calls','J0242_evaluation','gate_run','catalogue_review')}
        for v in ('baseline','trial')}
    baseline,trial=data['baseline'],data['trial']
    ba,ta=by_identity(baseline['selection_audit']),by_identity(trial['selection_audit'])
    bs,ts=by_identity(baseline['selected_levels']),by_identity(trial['selected_levels'])
    audit_diff=differences(ba,ta)
    selected_diff=differences(bs,ts)
    attribution_diff=differences(baseline['attribution'],trial['attribution'])
    # Also capture the original array order; identity mapping is not an ignored field.
    order_changes={key:differences([identity(x) for x in baseline[key]],[identity(x) for x in trial[key]])
        for key in ('selection_audit','selected_levels')}
    snaps={v:dict(d['snapshot']) for v,d in data.items()}
    for v in snaps:
        snaps[v]['levels']=by_identity(snaps[v]['levels'])
        snaps[v]['selection_audit']=by_identity(snaps[v]['selection_audit'])
    snapshot_diff=differences(snaps['baseline'],snaps['trial'])
    save(folder/'all_field_diff.json',dict(schema='all_fields_exact_structural_diff_v1',
        comparison='fresh baseline vs fresh trial on identical frozen inputs',
        ignored_fields=[], identity_key='price|bsu_index|bsu_time',array_order_changes=order_changes,
        selection_audit=audit_diff,selected_levels=selected_diff,attribution=attribution_diff,
        snapshot=snapshot_diff,verification=differences(baseline['verification'],trial['verification']),
        PN_calls=differences(baseline['pn_calls'],trial['pn_calls']),
        source_bindings_note='Candidate path, producer path, execution time, hashes and timings are retained as differences; they are not algorithmic collateral.'))
    changed=[]
    for key in sorted(set(ba)|set(ta)):
        rowdiff=differences(ba.get(key),ta.get(key))
        if rowdiff:
            changed.append(dict(identity=key,price=(ta.get(key) or ba[key])['price'],
                before_decision=ba.get(key,{}).get('decision'),after_decision=ta.get(key,{}).get('decision'),
                changed_fields=[x['path'] for x in rowdiff]))
    removed=[{k:bs[key][k] for k in ('price','bsu_index','bsu_time')} for key in sorted(set(bs)-set(ts))]
    added=[{k:ts[key][k] for k in ('price','bsu_index','bsu_time')} for key in sorted(set(ts)-set(bs))]
    decision_changes=[x for x in changed if x['before_decision']!=x['after_decision']]
    common_selected_changes=[key for key in set(bs)&set(ts) if bs[key]!=ts[key]]
    native_fields=['independent_strength','reaction_episodes','strength_score','native_admission_strength_score']
    assert all(all(field in row for field in native_fields) for row in ba.values())
    exact_native={field:all(ba[key].get(field)==ta[key].get(field) for key in ba) for field in native_fields}
    basepath=T/'chop_contact_reinforcement_20261124/candidate'
    trialpath=OUT.parent/'candidate'
    bfiles={p.relative_to(basepath).as_posix():sha(p) for p in basepath.rglob('*.py')}
    tfiles={p.relative_to(trialpath).as_posix():sha(p) for p in trialpath.rglob('*.py')}
    code_changes=[dict(path=k,before=bfiles.get(k),after=tfiles.get(k)) for k in sorted(set(bfiles)|set(tfiles)) if bfiles.get(k)!=tfiles.get(k)]
    pn_summary={}
    for v,d in data.items():
        calls=d['pn_calls']
        pn_summary[v]=dict(call_count=len(calls),calls_completed=sum(x['status']=='completed' for x in calls),
            full_closed_counts=[x['full_closed_count'] for x in calls],
            unique_closed_counts=sorted({x['full_closed_count'] for x in calls}),
            earliest_closed_cutoff_ms=min(x['closed_cutoff_ms'] for x in calls),
            latest_closed_cutoff_ms=max(x['closed_cutoff_ms'] for x in calls),
            call_seconds=sum(x['seconds'] for x in calls),native_attribution_stats=d['attribution'].get('late_ordinary_contacts',{}).get('stats'),
            standalone_discovery_runs=0,closed_prefix_attribution_enabled=True,cache_used=False,
            contrast_with_direct_probe='Earlier historical_probe called only the quality consumer on saved profiles; no full selection or internal attribution PN ran there.')
    # The accepted baseline already contains the consumer call; only its quality
    # helper differs in this trial. Compare actual immutable source bytes.
    checks=dict(
        baseline_producer_passed=baseline['verification']['all_checks_passed'],
        trial_producer_passed=trial['verification']['all_checks_passed'],
        same_raw_params_market_and_clock=all(baseline['input_bindings'][k]==trial['input_bindings'][k] for k in
            ('raw','full_market','frozen_snapshot','exact_params','raw_count','full_closed_count','working_offset','as_of_ms')),
        candidate_changes_only_side_channel_quality_helper={x['path'] for x in code_changes}=={'engine/side_channel_quality.py'},
        all_audit_identities_equal=set(ba)==set(ta),
        independent_strength_exact=exact_native['independent_strength'],
        no_other_working_decision_changed={x['price'] for x in decision_changes}=={115749.0},
        only_target_removed={x['price'] for x in removed}=={115749.0} and not added,
        common_selected_objects_exact=not common_selected_changes,
        baseline_gate_inputs_valid=baseline['J0242_evaluation']['all_input_checks_passed'],
        trial_gate_inputs_valid=trial['J0242_evaluation']['all_input_checks_passed'],
        baseline_reproduces_J0242_conflict=not baseline['J0242_evaluation']['passes_current_review_gate'] and
            {x['price'] for x in baseline['J0242_evaluation']['selected_historical_group_conflicts']}=={115749.0},
        trial_J0242_gate_passed=trial['J0242_evaluation']['passes_current_review_gate'],
        identical_internal_PN_inputs=[{k:x[k] for k in ('full_closed_count','closed_cutoff_ms','params_sha256','input_bars_sha256')} for x in baseline['pn_calls']]==
            [{k:x[k] for k in ('full_closed_count','closed_cutoff_ms','params_sha256','input_bars_sha256')} for x in trial['pn_calls']],
        all_internal_PN_prefixes_closed=all(x['within_run_cutoff'] for d in data.values() for x in d['pn_calls']),
        no_discovery_pool_rebuild=all(d['verification']['standalone_discovery_runs']==0 for d in data.values()))
    hashes={rel(Path(__file__)):sha(Path(__file__))}
    for path in (ROOT/'knowledge_bot/scenario_author_atr.py', ROOT/'knowledge_bot/scenario_author_piercing.py'):
        hashes[rel(path)]=sha(path)
    for d in data.values():
        hashes.update(d['verification']['source_hashes'])
        hashes.update(d['J0242_evaluation']['source_hashes'])
    for path in folder.rglob('*.json'): hashes[rel(path)]=sha(path)
    dec25=OUT/'2025-12-25/report.json'
    if dec25.exists():
        dec25_report=read(dec25);hashes.update(dec25_report.get('source_hashes',{}));hashes[rel(dec25)]=sha(dec25)
    else:
        dec25_report=dict(status='blocked_missing_exact_params',full_selector_run=False,
            reason='Producer did not capture complete params; no guarded429 record. Reconstructed event union is not proven complete.')
    checks['all_bound_sources_unchanged']=all(sha(ROOT/k)==v for k,v in hashes.items())
    gates={v:dict(input_checks_passed=d['J0242_evaluation']['all_input_checks_passed'],
        passed=d['J0242_evaluation']['passes_current_review_gate'],
        selected_conflicts=[x['price'] for x in d['J0242_evaluation']['selected_historical_group_conflicts']],
        exit_code=d['gate_run']['exit_code']) for v,d in data.items()}
    report=dict(schema='december_full_selection_isolated_comparison_v1',
        all_checks_passed=all(checks.values()),checks_scope='Executed Dec17 and proven bindings only; Dec25 is explicitly incomplete.',
        all_requested_dates_completed=False,full_historical_scope_completed=False,checks=checks,source_hashes=hashes,
        dates={'2025-12-17':dict(status='completed',baseline_working_count=len(bs),trial_working_count=len(ts),
            raw_count=len(ba),closed_D1_count=421,removed=removed,added=added,
            changed_audit_records=changed,working_decision_changes=decision_changes,
            common_selected_object_changes=common_selected_changes,
            exact_native_fields=exact_native,all_field_diff=rel(folder/'all_field_diff.json'),
            field_diff_counts=dict(audit=len(audit_diff),selected=len(selected_diff),attribution=len(attribution_diff),snapshot=len(snapshot_diff)),
            gate_status=gates,PN_accounting=pn_summary,
            seconds={v:d['verification']['seconds'] for v,d in data.items()}),
            '2025-12-25':dec25_report},candidate_file_changes=code_changes,
        remaining_scope=['Dec25 full selection requires a producer-bound complete params artifact; frozen direct consumer checks are separate evidence.',
            'This is a bounded two-candidate comparison on Dec17 frozen discovery; it does not complete all historical J0242 or general author-quality coverage.'])
    save(OUT/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks,
        working_counts=[len(bs),len(ts)],removed=removed,added=added,changed_audit_records=len(changed),
        all_requested_dates_completed=False),ensure_ascii=False))

if __name__=='__main__': main()
