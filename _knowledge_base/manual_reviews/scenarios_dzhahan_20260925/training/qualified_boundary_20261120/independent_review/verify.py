"""Independent saved-artifact/static review. Never runs PN, discovery or selector."""
import ast
import hashlib
import json
from math import isclose
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
BOUND = {}
CORRECTION = {
    'first_attempt_check': 'all47_paths_partition_arithmetic_consistent',
    'initial_failure_was_reviewer_expectation_error': True,
    'incorrect_expectation': 'Signed raw displacement minus old and new exclusions was compared directly with a nonnegative serialized field.',
    'correct_native_contract': 'base/adjusted displacement and path use max(0, residual). Negative residual does not represent positive reaction distance.',
    'affected_negative_residual_paths': 14,
    'source_path': (OUT/'candidate/engine/breakout_path.py').relative_to(ROOT).as_posix(),
    'source_lines': [172,178,179],
    'candidate_or_mechanism_changed_to_pass': False,
    'first_attempt_report_preserved': False,
    'preservation_note': 'The first report was overwritten by the corrected verifier before this preservation request; no reconstructed document is presented as the original first attempt.',
    'no_PN_or_selector_rerun_for_correction': True,
}


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    BOUND[p.relative_to(ROOT).as_posix()] = sha(p)
    return json.loads(p.read_text(encoding='utf-8-sig'))


def hash_failures(mapping):
    return [p for p,h in mapping.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]


def functions(p):
    tree=ast.parse(p.read_text(encoding='utf-8-sig'))
    result={}
    def collect(body,prefix=''):
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                result[prefix+n.name]=ast.dump(n,include_attributes=False)
            elif isinstance(n,ast.ClassDef):collect(n.body,prefix+n.name+'.')
    collect(tree.body)
    return result


def partition_consistent(p):
    eq=lambda a,b:isclose(a,b,rel_tol=1e-12,abs_tol=1e-8)
    s=p['steps'];raw=sum(x['directional_step'] for x in s)
    path=sum(abs(x['directional_step']) for x in s)
    old=sum(x['already_excluded_positive_gain'] for x in s)
    new=sum(x['breakout_excluded_positive_gain'] for x in s)
    return all((eq(raw,p['raw_displacement']),eq(path,p['raw_path']),
        eq(old,p['already_excluded_positive_gain']),eq(new,p['breakout_excluded_positive_gain']),
        eq(max(0.,raw-old),p['base_displacement']),eq(max(0.,path-old),p['base_path']),
        eq(max(0.,raw-old-new),p['adjusted_displacement']),eq(max(0.,path-old-new),p['adjusted_path']),
        all(x['already_excluded_positive_gain']>=0 and x['breakout_excluded_positive_gain']>=0
            and x['already_excluded_positive_gain']+x['breakout_excluded_positive_gain']<=max(0,x['directional_step'])+1e-8 for x in s)))


def main():
    started=time.perf_counter()
    reports={name:read(OUT/path) for name,path in {
        'mechanism':'mechanism_review/report.json',
        'eligibility83755':'eligibility_review/report.json',
        'substitute116288':'eligibility_review/substitute116288.json'}.items()}
    consumers=read(OUT/'mechanism_review/consumer_evidence.json')
    before=read(OUT/'candidate_before.json')
    runtime=read(OUT/'runtime_before.json')
    protected=read(OUT/'protected_inputs.json')
    baseline=read(T/'held_PN_catalog_20261030/result/snapshot.json')
    prefs=read(T/'author_88560_choice_20261029/source_preferences_v38.json')
    code={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')}
    delta={'added':sorted(set(code)-set(before)),'removed':sorted(set(before)-set(code)),
           'changed':sorted(k for k in before if k in code and before[k]!=code[k])}
    bad_sources={k:hash_failures(r['source_hashes']) for k,r in reports.items()}
    bad_runtime=hash_failures(runtime);bad_protected=hash_failures(protected)
    oldlate=T/'late_contact_attribution_20261030/candidate/engine/late_contact_attribution.py'
    newlate=OUT/'candidate/engine/late_contact_attribution.py'
    helper=OUT/'candidate/engine/boundary_qualification.py'
    old_functions=functions(oldlate);new_functions=functions(newlate)
    changed_functions=sorted(k for k in old_functions if new_functions.get(k)!=old_functions[k])
    allowed_methods=['LateContactAttribution.__init__','LateContactAttribution.certificates',
                     'LateContactAttribution.export','LateContactAttribution.guarded_prefix']
    helper_tree=ast.parse(helper.read_text(encoding='utf-8-sig'))
    numeric_constants=sorted({n.value for n in ast.walk(helper_tree)
        if isinstance(n,ast.Constant) and type(n.value) in (int,float)})
    helper_text=helper.read_text(encoding='utf-8-sig')
    rows={r['price']:r for r in consumers['consumers']}
    old_rows={r['price']:r for r in baseline['selection_audit']}
    attr=consumers['attribution']; paths=attr['applied_paths']
    collateral={p for p,r in rows.items() if p!=83774.3 and r['before']!=r['after']}
    starts=lambda r,key:[x['index'] for x in r[key]]
    checks={
        'mechanism_53_boolean_checks_pass':len(reports['mechanism']['checks'])==53 and all(type(v) is bool and v for v in reports['mechanism']['checks'].values()),
        'eligibility_27_boolean_checks_pass':len(reports['eligibility83755']['checks'])==27 and all(type(v) is bool and v for v in reports['eligibility83755']['checks'].values()),
        'substitute_17_boolean_checks_pass':len(reports['substitute116288']['checks'])==17 and all(type(v) is bool and v for v in reports['substitute116288']['checks'].values()),
        'all_three_report_statuses_true':all(r['all_checks_passed'] is True for r in reports.values()),
        'all_nested_source_bindings_current':not any(bad_sources.values()),
        '194_runtime_files_unchanged':len(runtime)==194 and not bad_runtime,
        'all_protected_inputs_unchanged':not bad_protected,
        'candidate_only_new_qualification_and_late_seam':delta=={'added':['engine/boundary_qualification.py'],'removed':[],'changed':['engine/late_contact_attribution.py']},
        'before_late_module_matches_saved_rejected_baseline':sha(oldlate)==before['engine/late_contact_attribution.py'],
        'only_expected_late_methods_changed':changed_functions==sorted(allowed_methods) and set(old_functions)==set(new_functions),
        'existing_contact_screen_subject_prepare_and_adjust_exact':all(old_functions[k]==new_functions[k] for k in ['eligible_contact','LateContactAttribution.screen','SubjectAttribution.prepare','SubjectAttribution.adjust']),
        'helper_no_price_date_or_new_numeric_threshold_constants':numeric_constants==[0,1,86400000],
        'qualification_explicitly_disables_attribution_and_selection': 'attribution=None' in helper_text and 'selection_evaluated=False' in helper_text and 'single_strong_origin_required=False' in helper_text,
        'guard_scoping_does_not_strip_any_exclusions':'automatic_origin_exclusions=()' not in helper_text and 'automatic_origin_events=()' not in helper_text and 'closed_guard(params.automatic_origin_events, bars)' in helper_text,
        'six_consumers_and_report_identical':len(rows)==6 and reports['mechanism']['consumer_results']==consumers['consumers'],
        'six_before_episode_arrays_exact_active_baseline':all(r['before']==old_rows[p]['reaction_episodes'] for p,r in rows.items()),
        'six_before_body_arrays_exact_active_baseline':all(r['baseline_body']==old_rows[p]['origin_evidence']['body_strength_evidence'] for p,r in rows.items()),
        'April180_removed_Dec405_exact_preserved':starts(rows[83774.3],'before')==[180,405] and rows[83774.3]['after']==rows[83774.3]['before'][1:] and [x['index'] for x in rows[83774.3]['trial_body']]==[405],
        '71805_episode_and_body_exact_preserved':rows[71805.2]['before']==rows[71805.2]['after'] and rows[71805.2]['baseline_body']==rows[71805.2]['trial_body'],
        'four_other_affected_consumers_exact':collateral=={67307.3,74900.,90025.,117896.7}==set(reports['mechanism']['affected_collateral_subjects']),
        '67307_only601_episode_removed':starts(rows[67307.3],'before')==[601] and rows[67307.3]['after']==[],
        '74900_only554_removed_510_and694_preserved':rows[74900.]['after']==[rows[74900.]['before'][0],rows[74900.]['before'][2]] and starts(rows[74900.],'after')==[510,694],
        '90025_only447_episode_removed_not_new_author_negative':starts(rows[90025.],'before')==[447] and rows[90025.]['after']==[] and '90025 is not a current mandatory positive' in reports['mechanism']['collateral_scope'],
        '117896_only331_episode_removed_contact_roles_unchanged':starts(rows[117896.7],'before')==[331] and rows[117896.7]['after']==[] and attr['contacts_and_foreign_roles_changed'] is False,
        'all47_paths_partition_arithmetic_consistent':len(paths)==47 and all(partition_consistent(p['partition']) for p in paths),
        'all_path_boundaries_and_qualifications_known_before_contact':all(p['boundary']['known_index']<p['contact_index'] and p['boundary']['native_boundary_qualification']['known_index']<p['contact_index'] and p['boundary']['source_closed_count']==p['contact_index'] and p['boundary']['verification_known_index']==p['contact_index']-1 for p in paths),
        'metadata_does_not_claim_historical_working_or_author_priority':all(p['boundary']['working_selection_proved'] is False and p['boundary']['causal_ownership_is_engineering_hypothesis'] is True for p in paths),
        'no_numerical_parameters_or_author_inputs_used':attr['numerical_parameters_changed'] is False and attr['author_inputs_used'] is False,
        'all_five_boundary_choices_match_actual_paths':{(x['subject_price'],x['contact_index'],x['boundary_price']) for x in reports['mechanism']['boundary_choices']}=={(p['subject_price'],p['contact_index'],p['boundary']['price']) for p in paths},
        '116288_causal_dependency_is_explicit':reports['substitute116288']['checks']['Aug10_body_crosses_preexisting_upper_boundary'] and reports['substitute116288']['checks']['parent_117896_confirmed_before_Aug10_open'],
        '83755_single_tail_veto_not_claimed':reports['eligibility83755']['author_scope']['no_universal_single_bar_or_LP_tail_ban'] is True,
        'full701_not_run_and_promotion_explicitly_false':reports['mechanism']['full701_run'] is False and reports['mechanism']['promotion_authorized'] is False and reports['mechanism']['candidate_acceptable_for_promotion'] is False,
        'collateral_not_automatically_author_failures':'not author labels' in reports['mechanism']['collateral_scope'],
    }
    for p in [oldlate,newlate,helper,OUT/'candidate/engine/breakout_path.py',Path(__file__)]:BOUND[p.relative_to(ROOT).as_posix()]=sha(p)
    matrix=[]
    for p,r in rows.items():
        matrix.append({'price':p,'before_starts':starts(r,'before'),'after_starts':starts(r,'after'),
            'old_body_contributors':[x['index'] for x in r['baseline_body'] if x['contributes_to_score']],
            'new_body_contributors':[x['index'] for x in r['trial_body'] if x['contributes_to_score']],
            'working_selection_recomputed':False,'new_author_label_assigned':False})
    report={
        'schema':'qualified_boundary_independent_saved_artifact_review_v1',
        'all_checks_passed':all(checks.values()),'checks':checks,
        'verdict':'BOUNDED_HYPOTHESIS_INSUFFICIENT_DO_NOT_PROMOTE',
        'promote_candidate':False,'full701_run':False,'all_author_constraints_evaluated':False,
        'independent_review_scope':'Static code diff, hashes, exact six saved consumer arrays,47 arithmetic partitions and causal clocks. Mechanism controls were read and hash-validated, not rerun. The two eligibility reports were authored by this reviewer earlier; their consistency and bindings are checked here, not presented as new independent PN replications.',
        'runtime_count':len(runtime),'protected_input_count':len(protected),
        'nested_source_binding_counts':{k:len(r['source_hashes']) for k,r in reports.items()},
        'hash_failures':{'runtime':bad_runtime,'protected':bad_protected,'reports':bad_sources},
        'candidate_delta':delta,'changed_late_functions':changed_functions,
        'helper_numeric_constants':numeric_constants,'consumer_matrix':matrix,
        'reviewer_formula_correction':CORRECTION,
        'boundary_choices':[{'subject_price':x['subject_price'],'contact_index':x['contact_index'],'boundary_price':x['boundary_price'],'known_index':x['known_index']} for x in reports['mechanism']['boundary_choices']],
        'interpretation':[
            'The April credit is removed without deleting the Dec1 episode. This does not repair the separate Dec1 working-quality problem.',
            '71805 reaction and body evidence survive this stricter qualification screen.',
            '67307.3,74900,90025,117896.7 are collateral consumers with changed evidence. Without a full selection replay their working outcomes are not established; none receives an automatic new author label.',
            '117896 loses a reaction to116288, whose own qualification includes growth across the already-confirmed117896 boundary. The source-supported geometric pair remains real, while causal independence and comparative priority remain unresolved.',
            '90025 is not a current mandatory author target; its episode loss alone is not a current-label regression.',
            'Passing technical checks is not evidence of acceptable full-history working selection or authorization to promote this candidate.'
        ],
        'limitations':['No PN/selector/discovery/full701 replay was executed by this verification.','Existing source thresholds and temporal guards do not establish unique economic ownership of a movement.','Static no-price-constant inspection is limited to the new helper and exact reviewed seam; it is not a whole-repository safety proof.'],
        'seconds':round(time.perf_counter()-started,3),'source_hashes':dict(sorted(BOUND.items()))}
    (HERE/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'verdict':report['verdict'],'seconds':report['seconds']},ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
