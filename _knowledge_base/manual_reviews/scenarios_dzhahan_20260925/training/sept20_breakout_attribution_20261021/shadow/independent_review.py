"""Independent saved-output and one-origin hook checks; no598 selector replay."""
import ast
from copy import deepcopy
import hashlib
import importlib.util
import inspect
import json
from math import isclose
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'weak_68839_continuation_20261020'
HASHES,CHECKS={},{}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):HASHES[path.relative_to(ROOT).as_posix()]=sha(path);return path
def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def check(name,value):CHECKS[name]=bool(value)
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,bind(path));obj=importlib.util.module_from_spec(spec)
    sys.modules[name]=obj;spec.loader.exec_module(obj);return obj


def main():
    bind(Path(__file__))
    report=read(OUT/'replay_report.json')
    for p,h in report['source_hashes'].items():assert sha(ROOT/p)==h,p
    HASHES.update(report['source_hashes'])
    check('frozen_shadow_source_hashes_match',True)
    ledger=read(STAGE/'chain_observer/ledger.json')
    baseline=read(BASE/'result/snapshot.json');snapshot=read(OUT/'snapshot.json')
    old={r['price']:r for r in baseline['selection_audit']}
    new={r['price']:r for r in snapshot['selection_audit']}
    working=read(OUT/'working_selection.json');paths=read(OUT/'applied_paths.json')
    skipped=read(OUT/'skipped_paths.json');audit=read(OUT/'audit_global.json')
    before_eval=read(OUT/'baseline_author_evaluation.json');after_eval=read(OUT/'author_evaluation.json')
    prefs=read(STAGE/'source_preferences_v28.json')
    check('all598_identical_raw_price_origin_identities',len(old)==len(new)==598 and
        {(q,r['bsu_index'],r['bsu_time']) for q,r in old.items()}==
        {(q,r['bsu_index'],r['bsu_time']) for q,r in new.items()})
    check('raw_preselection_byte_identical',sha(bind(OUT/'preselection.json'))==sha(bind(BASE/'result/preselection.json')))
    check('snapshot_audit_equals_export',snapshot['selection_audit']==audit)
    kept={p for p,r in new.items() if r['decision']=='kept'}
    oldkept={p for p,r in old.items() if r['decision']=='kept'}
    check('working_export_equals_kept_audit',working['selection']==sorted(
        [r for r in new.values() if r['decision']=='kept'],key=lambda r:r['price'])
        and working['selection_count']==len(kept)==22 and working['as_of_ms']==snapshot['as_of_ms'])
    changed=[p for p in old if old[p]!=new[p]]
    check('only80092_audit_changes_and_no_replacements',changed==[80092.3]
          and oldkept-kept=={80092.3} and not kept-oldkept)
    check('all_other597_entire_audits_identical',all(old[p]==new[p] for p in old if p!=80092.3))
    protected=(81787.,97963.2,107432.6,117896.7,125849.7,90025.,85211.1,100688.,104203.9,120321.,119844.9,68839.,95700.1)
    check('protected_examples_full_audit_equal',all(old[p]==new[p] for p in protected))
    check('83774_known_failure_unchanged',old[83774.3]==new[83774.3] and new[83774.3]['decision']=='kept')
    check('raw80092_remains_while_working_rejected',new[80092.3]['decision']=='rejected'
          and new[80092.3]['strength_score']==0. and not new[80092.3]['reaction_episodes'])
    pairs=[x for x in prefs['preferences'] if x.get('exact_origin_learning_eligible')]
    check('old10_exact_selection_constraints_pass',len(pairs)==10 and all(
        x['preferred']['reference_price'] in kept and x['disfavored']['reference_price'] not in kept for x in pairs))
    check('selection_overrides120321_119844_not_restored',all(
        (x['price'] in kept)==bool(x['selection_label']) for x in prefs['selection_overrides']))
    for name,e in [('baseline',before_eval),('trial',after_eval)]:
        check(name+'_combined_evaluator_integrity',all(e['legacy_evaluation']['integrity'].values())
              and all(e['selection_overrides_evaluation']['integrity'].values()))
    check('author_quality_failure_not_hidden',report['quality']['baseline_failed_ids']==[
        'A20261019_APR6_EXISTS_WEAK_LOCAL','A20261021_SEP20_80092_NOT_INDEPENDENT_81787_BREAKOUT']
        and report['quality']['trial_failed_ids']==['A20261019_APR6_EXISTS_WEAK_LOCAL']
        and not after_eval['passes_all_author_constraints'])

    run=module(OUT/'run_replay.py','_independent_chain_shadow')
    fixture=module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_independent_chain_fixture')
    source=inspect.getsource(fixture.fixture)
    needle="T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle)==1
    ns=dict(fixture.__dict__,BASE=BASE,REVIEW_PREFS=STAGE/'source_preferences_v28.json')
    exec(compile(source.replace(needle,'REVIEW_PREFS'),'<capture_params_only>','exec'),ns)
    c=ns['fixture'](BASE/'candidate') # Intercepted before structural discovery.
    HASHES.update(c['bindings'])
    selection=c['selection'];original=selection.ordinary_departures
    helper=module(T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py','_independent_partition')
    full=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars'][:701]
    generated=bind(OUT/'ordinary_departures_in_process.py').read_text(encoding='utf-8')
    restored=generated.replace('        entry_gain_steps = {}\n','').replace(
        '                entry_gain_steps[i] = max(0.0, step)\n','').replace(
        '            adjusted = adjust_path(event, context, price, i, atr, entry_gain_steps)\n'
        '            if adjusted is not None:\n'
        "                ordinary_displacement = adjusted['adjusted_displacement']\n"
        "                ordinary_path = adjusted['adjusted_path']\n"
        '                distance = ordinary_displacement/atr\n','')
    check('hook_AST_only_bookkeeping_and_path_substitution',
          ast.dump(ast.parse(restored))==ast.dump(ast.parse(inspect.getsource(original))))
    tree=ast.parse((OUT/'run_replay.py').read_text(encoding='utf8'))
    assignments=[n for n in ast.walk(tree) if isinstance(n,ast.Assign)
        for t in n.targets if isinstance(t,ast.Attribute) and isinstance(t.value,ast.Name) and t.value.id=='selection']
    check('only_native_attribute_hook_is_ordinary_departures',len(assignments)==2
          and all(n.targets[0].attr=='ordinary_departures' for n in assignments))
    source_rows=[]
    for x in ledger['observations']:
        x=deepcopy(x);x['origin_kind']=x['kind'];x['chain_known_index']=x['observation_known_index']
        x['boundary']['attribution_mode']='known_origin';source_rows.append(x)
    check('applied_paths_use_exact_frozen_source_chain',len(paths)==2 and all(x['source_chain'] in source_rows for x in paths))
    for n,path in enumerate(paths):
        i,last=path['origin_index'],path['evaluated_through_index'];atr=path['native_origin_event']['atr']
        part=path['partition'];obs=path['observation'];chain=path['source_chain'];b=chain['boundary']
        check(f'path{n}_strict_closed_clocks',b['known_index']<=b['verification_known_index']<i-2
              and chain['chain_known_index']==i+1<=last and all(j<=b['known_index'] for j in b['proof_indices'])
              and chain['observation_known_at_ms']==full[i+1]['open_time_ms']+86400000)
        check(f'path{n}_existing_proximity_exact',obs['existing_close_near_atr']==report['existing_close_near_atr']==.5
              and isclose(obs['distance_close_to_boundary_atr'],abs(full[i]['close']-b['price'])/atr)
              and obs['distance_close_to_boundary_atr']<=.5)
        exclusions={x['index']:x['already_excluded_positive_gain'] for x in part['steps']}
        replay=helper.breakout_path_partition(full[:last+1],i,last,path['origin_kind'],path['price'],atr,obs,exclusions)
        check(f'path{n}_partition_reproduced',replay==part)
        gain=0.;prior=path['price'];distance=0.;length=0.
        sign=1 if path['origin_kind']=='L' else -1
        for step in part['steps']:
            step_value=sign*(full[step['index']]['close']-prior)
            check(f'path{n}_step{step["index"]}_OHLC_exact',step_value==step['directional_step'])
            expected=0. if step['index']==i else max(0.,min(max(0.,step_value),
                max(0.,sign*(full[step['index']]['close']-b['price'])) if step['index']==i+1 else max(0.,step_value))
                -step['already_excluded_positive_gain'])
            check(f'path{n}_step{step["index"]}_deduction_exact',isclose(expected,step['breakout_excluded_positive_gain'],abs_tol=1e-9))
            gain+=expected;distance+=step_value;length+=abs(step_value);prior=full[step['index']]['close']
        check(f'path{n}_arithmetic_preserves_negative_and_wick',isclose(gain,part['breakout_excluded_positive_gain'])
              and isclose(max(0.,distance-sum(exclusions.values())-gain),part['adjusted_displacement'])
              and isclose(max(0.,length-sum(exclusions.values())-gain),part['adjusted_path'])
              and part['steps'][0]['breakout_excluded_positive_gain']==0.)
    # One actual origin, no598 selector replay. Exercise the complete hook with
    # its original native episode search rather than only the pure arithmetic.
    event=deepcopy(paths[0]['native_origin_event']);context=deepcopy(paths[0]['native_stopping_context'])
    price=paths[0]['price'];identity={(paths[0]['origin_index'],price,event['kind'])}
    contexts={(event['index'],event['kind']):context}
    args=(c['bars'],price,[event],c['params'])
    native=original(*args,contexts=contexts)
    def one(supplied,ctx=contexts):
        diagnostics,refusals={},{}
        hook,_=run.make_departures(selection,helper,full,c['offset'],supplied,identity,.5,diagnostics,refusals)
        return hook(*args,contexts=ctx),diagnostics,refusals
    empty,diag,ref=one([])
    check('one_origin_empty_ledger_exact_native_equivalence',empty==native and not diag and not ref)
    altered,diag,ref=one(source_rows)
    check('one_origin_chain_recomputes_no_qualifying_episode',not altered and len(diag)==2 and bool(native))
    held=deepcopy(contexts);held[next(iter(held))]['basis']='clean_hold'
    held_native=original(*args,contexts=held);held_trial,diag,ref=one(source_rows,held)
    check('one_origin_clean_hold_is_protected',held_trial==held_native and not diag
          and any(x['reason']=='native_context_not_rejection_tail' for x in ref.values()))
    late=deepcopy(source_rows);late[0]['chain_known_index']=len(full)+1
    late_trial,diag,ref=one(late)
    check('one_origin_future_chain_cannot_deduct',late_trial==native and not diag
          and any(x['reason']=='chain_not_yet_closed' for x in ref.values()))
    check('original_native_function_unmodified',selection.ordinary_departures is original)
    check('shadow_reports_no_activation',not any(report['decision'][k] for k in
          ('general_promotion_allowed','active_candidate_switch_allowed','production_allowed','complete_strength_fix_claimed')))
    check('all_bound_sources_remain_unchanged',all(sha(ROOT/k)==v for k,v in HASHES.items()))
    result=dict(schema='independent_source_chain_shadow_review_v1',checks=CHECKS,
        all_checks_passed=all(CHECKS.values()),source_hashes=HASHES,
        verification_scope='Saved598 comparison, AST hook reconstruction, two exact path partitions and one-origin native hook controls; no598 selector/PN/discovery rerun.',
        counts=report['counts'],selected_removed=report['selected_removed'],selected_added=report['selected_added'],
        quality=report['quality'],partition_summary=dict(first_path_preserved=paths[0]['partition']['adjusted_displacement'],
            first_path_preserved_ATR=paths[0]['partition']['adjusted_distance_atr'],
            breakout_gain_excluded=paths[0]['partition']['breakout_excluded_positive_gain']),
        findings=[
            'Only exact raw-origin ordinary rejection_tail episodes with a source-proven closed chain can change.',
            'Existing0.5ATR close-near guard remains; no larger distance is introduced.',
            'Same-bar1048.8 and remaining645.9 up to81787 are retained; only4792.8 beyond that boundary is deducted. The later negative411.7 step remains.',
            'Native episode search and origin evidence rerun removes the now-subthreshold episode; raw origin/contact geometry remains byte-identical.',
            'Only80092.3 audit changes; protected origins and all other597 audits remain exact. Existing Apr6 failure remains.',
            'Boundary is structurally verified on the pre-PN prefix, not proven earliest historical working selection.',
            'Exact four-bar pattern and close-hold relation remain an engineering hypothesis; successful single-case diagnostic does not justify a universal strength rule.',
            'Other two screened origins have no proven matching boundary and receive no inferred author labels.'],
        diagnostic_publication_allowed=all(CHECKS.values()),research_promotion_allowed=False,
        active_candidate_change_allowed=False,production_promotion_allowed=False)
    (OUT/'independent_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(checks=len(CHECKS),all_checks_passed=all(CHECKS.values()),
                         failed=[k for k,v in CHECKS.items() if not v],bindings=len(HASHES))))


if __name__=='__main__':main()
