"""Independent saved full-output review; never runs discovery, selection or PN."""
from copy import deepcopy
import importlib
import json
from pathlib import Path

import evaluate as ev
from review_mechanism import independent_partition, load

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
STAGE = OUT.parent
PUBLIC = STAGE / 'public_result'
PREV = T / 'group_native_admission_20261120'
ACTIVE = T / 'author_touch_entry_quality_20261120'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def main():
    required = ['snapshot.json','verification.json','gate_summary.json','gate_runs.json','preselection.json',
        'historical_PN_context.json','catalog_coverage.json','catalog_reconciliation.json',
        'author_evaluation_v43.json','causal_credit_acceptance.json','group_evaluation.json',
        'author81787_evaluation.json','author91227_group_evaluation.json','role_evaluation/report.json']
    missing = [name for name in required if not (PUBLIC/name).is_file()]
    if missing:
        raise RuntimeError('Full producer/evaluators not finished: ' + repr(missing))
    snapshot = ev.read(PUBLIC/'snapshot.json'); producer = ev.read(PUBLIC/'verification.json')
    gates = ev.read(PUBLIC/'gate_summary.json'); runs = ev.read(PUBLIC/'gate_runs.json')
    previous = ev.read(PREV/'public_result/snapshot.json')
    active = ev.read(ACTIVE/'confirmations_result/snapshot.json')
    rows = {(r['price'],r['bsu_index']):r for r in snapshot['selection_audit']}
    old = {(r['price'],r['bsu_index']):r for r in previous['selection_audit']}
    active_rows = {(r['price'],r['bsu_index']):r for r in active['selection_audit']}
    history = [r for r in ev.read(MARKET)['bars'] if r['open_time_ms']+86400000 <= snapshot['as_of_ms']]
    before_selected = {k for k,r in old.items() if r['decision']=='kept'}
    selected = {k for k,r in rows.items() if r['decision']=='kept'}
    active_selected = {k for k,r in active_rows.items() if r['decision']=='kept'}
    producer_bad = ev.valid_hashes(producer['source_hashes'])
    gates_bad = ev.valid_hashes(gates['source_hashes'])
    runtime = ev.read(STAGE/'runtime_before.json'); protected = ev.read(STAGE/'protected_inputs.json')
    runtime_bad, protected_bad = ev.valid_hashes(runtime), ev.valid_hashes(protected)
    mechanism = ev.read(OUT/'mechanism_review.json')
    mechanism_bad = ev.valid_hashes(mechanism['source_hashes'])
    bindings = ev.read(STAGE/'integration_binding.json')
    common_path = T/'native_start_priority_20261120/common.py'
    common = load(common_path, '_independent_author91227_full_common')
    module_name = '_independent_author91227_full_candidate'
    common.package(STAGE/'candidate', module_name)
    helper = importlib.import_module(module_name+'.engine.retrospective_current_transition')
    attribution = snapshot['breakout_attribution']
    wrappers = attribution.get('current_mirror_retrospective_quality', [])
    applied_wrappers = [w for w in wrappers if w['applied']]
    applied_ids = {(w['price'],w['origin_index']) for w in applied_wrappers}
    proof_reviews = []; partition_reviews = []; cache_refusals = []
    for wrapper in wrappers:
        cache_refusals.extend(wrapper.get('input_refusals', []))
        proofs = [p['contract'] for p in wrapper['prepared'] if p.get('accepted')]
        for ticket in proofs:
            scope = ticket['scope']; event = scope['event']; sequence = ticket['sequence']
            fresh = helper.contract(history, *(ticket[k] for k in ('scope','own_contact','first_boundary',
                'first_priority','first_dependencies','second_boundary','second_priority','second_dependencies')),
                last=ticket['last_index'], close_near_atr=ticket['existing_close_near_atr'])
            subject = scope['identity']
            item_checks = {
                'contract_revalidates_exactly': fresh == ticket and fresh.get('accepted') is True,
                'subject_equals_exported_wrapper': subject == {'origin_index':wrapper['origin_index'],
                    'kind':wrapper['kind'],'price':wrapper['price']},
                'current_evaluation_clock': scope['evaluation_known_index']==len(history)-1
                    and scope['evaluation_closed_count']==len(history),
                'closed_order': subject['origin_index'] <= scope['geometry_known_index'] <= event['index']
                    < sequence['first_cross'] < sequence['second_cross'] <= scope['evaluation_known_index'],
                'first_priority_is_prior_closed_frame': ticket['first_priority']['cutoff']==sequence['first_cross']
                    and ticket['first_priority']['as_of_ms']==history[sequence['first_cross']-1]['open_time_ms']+86400000,
                'second_priority_is_prior_closed_frame': ticket['second_priority']['cutoff']==sequence['second_cross']
                    and ticket['second_priority']['as_of_ms']==history[sequence['second_cross']-1]['open_time_ms']+86400000,
                'no_historical_admission_or_entry_claim': ticket['historical_group_admission_established'] is False
                    and ticket['historical_ordinary_admission_authorized'] is False and ticket['entry_permission'] is False,
                'no_positive_strength_or_contact_rewrite': ticket['positive_strength_authorized'] is False
                    and ticket['own_strength_changed'] is False and ticket['contact_roles_changed'] is False,
                'actual_own_geometry_prefix_bound': ticket['own_contact']['prefix_ohlc_sha256']==helper.fingerprint(
                    [[r['open_time_ms'],r['open'],r['high'],r['low'],r['close']] for r in history[:event['index']+1]])}
            proof_reviews.append({'price':wrapper['price'],'origin':wrapper['origin_index'],
                'contact':event['index'],'formation_known':scope['geometry_known_index'],
                'first_cross':sequence['first_cross'],'second_cross':sequence['second_cross'],
                'current_evaluation':scope['evaluation_known_index'],'checks':item_checks,
                'all_checks_passed':all(item_checks.values())})
        for partition in wrapper['applied']:
            eligible = []
            for ticket in proofs:
                if partition.get('terminate_old_episode'):
                    last = partition['reclaim_index']; exclusions = {}
                else:
                    if partition['steps'][0]['index'] != ticket['scope']['event']['index']:
                        continue
                    last = partition['steps'][-1]['index']
                    exclusions = {s['index']:s['already_excluded_positive_gain'] for s in partition['steps']
                                  if s['already_excluded_positive_gain']}
                fresh = helper.partition(history,ticket,last,ticket['scope']['event']['atr'],exclusions)
                arithmetic = independent_partition(history,ticket,partition)
                eligible.append(fresh==partition and (partition.get('terminate_old_episode') or
                                                      arithmetic is not None and arithmetic['all_checks_passed']))
            partition_reviews.append({'price':wrapper['price'],'origin':wrapper['origin_index'],
                'known':partition.get('historical_transition_known_index'),
                'current':partition.get('current_evaluation_known_index'),
                'last':partition.get('reclaim_index',partition.get('steps',[{}])[-1].get('index')),
                'validated_by_exported_proof_and_independent_arithmetic':any(eligible)})
    changed_fields = {}
    for field in ('reaction_episodes','origin_evidence','native_admission_strength_score','stopping_contacts',
                  'independent_strength','strength_score','independent_mirror_formation','postformation_confirmations',
                  'later_ordinary_contact_certificates','later_ordinary_scoping_refusals'):
        changed_fields[field] = sorted(k for k in rows if rows[k].get(field) != old[k].get(field))
    controls = []
    for price in (81787.,74900.,117896.7,88560.1,85211.1,71805.2,104203.9,62216.4,67300.1,94000.):
        key = next(k for k in rows if k[0]==price)
        controls.append({'price':price,'origin':key[1], 'selected':key in selected,
            'native_episodes_equal_to_previous':rows[key]['reaction_episodes']==old[key]['reaction_episodes'],
            'own_profile_exact':rows[key]['independent_strength']==old[key]['independent_strength']})
    author = ev.read(PUBLIC/'author_evaluation_v43.json'); group = ev.read(PUBLIC/'group_evaluation.json')
    identity = ev.read(PUBLIC/'author81787_evaluation.json'); new_group = ev.read(PUBLIC/'author91227_group_evaluation.json')
    causal = ev.read(PUBLIC/'causal_credit_acceptance.json'); roles = ev.read(PUBLIC/'role_evaluation/report.json')
    catalog = ev.read(PUBLIC/'catalog_coverage.json'); reconciled = ev.read(PUBLIC/'catalog_reconciliation.json')
    gate_checks = {
        'v43_author_constraints':author['passes_all_author_constraints'],
        'April20_causal_credit':causal['all_checks_passed'],
        'typed_roles':all(roles['checks'].values()),
        'source_bound_catalog_reconciliation':all(reconciled['checks'].values()),
        'J0242_group':group['all_input_checks_passed'] and group['passes_current_review_gate'],
        'exact_81787_identity':identity['passes_current_review_gate'],
        'reviewed_91227_group':new_group['evaluation_valid'] and new_group['pass']}
    previous_files={p.relative_to(PREV/'candidate_validated').as_posix():ev.sha(p) for p in (PREV/'candidate_validated').rglob('*.py')}
    current_files={p.relative_to(STAGE/'candidate').as_posix():ev.sha(p) for p in (STAGE/'candidate').rglob('*.py')}
    code_delta={'added':sorted(current_files.keys()-previous_files.keys()),'removed':sorted(previous_files.keys()-current_files.keys()),
        'changed':sorted(k for k in previous_files.keys()&current_files.keys() if previous_files[k]!=current_files[k])}
    technical = {
        'producer_checks_pass':producer['all_checks_passed'],
        'producer_sources_unchanged':not producer_bad,'gate_sources_unchanged':not gates_bad,
        'independent_mechanism_review_valid_and_bound':mechanism['all_checks_passed'] and not mechanism_bad,
        'full701_closed_market_and_same_asof':len(history)==701 and snapshot['as_of_ms']==previous['as_of_ms']==active['as_of_ms'],
        'all687_exact_candidate_identities':len(rows)==687 and rows.keys()==old.keys()==active_rows.keys(),
        'all687_raw_geometry_exact':ev.read(PUBLIC/'preselection.json')==ev.read(PREV/'public_result/preselection.json'),
        'full701_PN_context_exact':ev.read(PUBLIC/'historical_PN_context.json')==ev.read(ACTIVE/'confirmations_result/historical_PN_context.json'),
        'all687_own_strength_exact_previous_and_active':all(rows[k]['independent_strength']==old[k]['independent_strength']==active_rows[k]['independent_strength'] for k in rows),
        'all687_own_scores_exact_previous_and_active':all(rows[k]['strength_score']==old[k]['strength_score']==active_rows[k]['strength_score'] for k in rows),
        'all_stopping_contexts_exact':not changed_fields['stopping_contacts'],
        'all_mirror_and_confirmation_facts_exact':all(not changed_fields[f] for f in ('independent_mirror_formation','postformation_confirmations','later_ordinary_contact_certificates','later_ordinary_scoping_refusals')),
        'catalog_proved_records_equal_active':snapshot['formation_catalog']['proved_formation_records']==active['formation_catalog']['proved_formation_records'],
        'catalog_pending_records_equal_active':snapshot['formation_catalog']['pending_candidates']==active['formation_catalog']['pending_candidates'],
        'native_episode_changes_have_applied_contract':set(changed_fields['reaction_episodes']).issubset(applied_ids),
        'native_origin_and_score_changes_have_applied_contract':all(set(changed_fields[f]).issubset(applied_ids) for f in ('origin_evidence','native_admission_strength_score')),
        'all_new_contracts_revalidate':bool(proof_reviews) and all(r['all_checks_passed'] for r in proof_reviews),
        'all_new_partitions_revalidate_and_conserve_positive_path':bool(partition_reviews) and all(r['validated_by_exported_proof_and_independent_arithmetic'] for r in partition_reviews),
        'no_current_consumer_cache_scope_refusals':not cache_refusals,
        'previous_historical_adjustments_exact':attribution['historical_mirror_second_crossing']==previous['breakout_attribution']['historical_mirror_second_crossing'],
        'accepted_control_levels_retained_with_same_episodes':all(c['selected'] and c['native_episodes_equal_to_previous'] and c['own_profile_exact'] for c in controls),
        'helper_copy_matches_reviewed_frozen_source':bindings['source_sha256']==bindings['target_sha256']==ev.sha(ROOT/bindings['source'])==ev.sha(ROOT/bindings['target']),
        'candidate_changes_only_composition_and_reviewed_helper':code_delta=={'added':['engine/retrospective_current_transition.py'],'removed':[],'changed':['engine/breakout_attribution.py']},
        'all7_evaluators_completed':len(runs)==7 and all(r['exit_code'] in (0,1) and not r['stderr'] for r in runs),
        'legacy_catalog_M04_M05_failure_visible':catalog['all_author_areas_represented_in_catalog'] is False and catalog['missing_catalog_area_ids']==['M04','M05'],
        'existing_catalog_alias_reconciliation_preserved':reconciled['alias_checks']==ev.read(PREV/'public_result/catalog_reconciliation.json')['alias_checks'],
        'runtime_194_hashes_equal':len(runtime)==194 and not runtime_bad,
        'protected_sources_unchanged':not protected_bad,
        'automatic_orders_and_active_model_disabled':snapshot['automatic_orders_allowed'] is False and snapshot['active_model_connected'] is False,
    }
    new_selected = sorted(selected-before_selected)
    newly_selected_group_observations=[]
    for key in new_selected:
        profile=rows[key]['independent_strength']['profile']
        newly_selected_group_observations.append({'price':key[0],'origin':key[1],'bsu_time':rows[key]['bsu_time'],
            'prior_reasons':old[key]['reasons'],'prior_stronger_price':old[key].get('stronger_price'),
            'ordinary_contacts':[{'index':e['index'],'date_UTC':e['time'][:10],'kind':e['kind'],'price':e['price']}
                for e in profile['events'] if e.get('confirms_level')],
            'explicit_mirror_pair':profile.get('mirror_pair'),
            'same_reviewed91227_group':ev.classify(profile,ev.read(ev.CONTRACT))['historical_group_match'],
            'own_evidence_and_score_unchanged':rows[key]['independent_strength']==old[key]['independent_strength'],
            'native_episodes_unchanged':rows[key]['reaction_episodes']==old[key]['reaction_episodes'],
            'new_author_approval_inferred':False,'quality_scope_review_required':True})
    research_supported = all(technical.values()) and all(gate_checks.values()) and not new_selected
    sources = [Path(__file__), OUT/'review_mechanism.py', OUT/'mechanism_review.json', OUT/'group_contract.json',
        STAGE/'integration_binding.json',STAGE/'runtime_before.json',STAGE/'protected_inputs.json',
        STAGE/'source_preferences_v43.json',PREV/'public_result/snapshot.json',PREV/'public_result/preselection.json',
        ACTIVE/'confirmations_result/snapshot.json',ACTIVE/'confirmations_result/historical_PN_context.json',
        PREV/'public_result/catalog_reconciliation.json',MARKET,common_path,
        *[PUBLIC/name for name in required],*[STAGE/'candidate'/k for k in current_files]]
    report = {'schema':'independent_author91227_full_output_review_v1',
        'all_checks_passed':all(technical.values()) and all(gate_checks.values()),
        'technical_checks':technical,'all_technical_checks_passed':all(technical.values()),
        'semantic_gate_checks':gate_checks,'all_required_semantic_gates_passed':all(gate_checks.values()),
        'research_pointer_advance_supported':research_supported,
        'research_pointer_change_recommended':research_supported,
        'reason':'The complete candidate preserves own evidence and accepted controls, passes all confirmed constraints, '
            'and introduces no newly selected unreviewed group; it can replace the known-failing research pointer.' if research_supported
            else 'One or more technical/semantic checks or a newly selected group still require resolution.',
        'changed_native_identities':changed_fields['reaction_episodes'],
        'research_pointer_recommendation':'Advance research-only pointer to this candidate and full result.' if research_supported
            else 'Do not advance until the listed technical/semantic or newly selected group issue is resolved.',
        'working_count':len(selected),'removed_from_previous':sorted(before_selected-selected),
        'added_from_previous':new_selected,'removed_from_active':sorted(active_selected-selected),
        'added_from_active':sorted(selected-active_selected),'changed_fields':changed_fields,'controls':controls,
        'newly_selected_group_observations':newly_selected_group_observations,
        'proof_reviews':proof_reviews,'partition_reviews':partition_reviews,'applied_subjects':sorted(applied_ids),
        'cache_scope_refusals':cache_refusals,'candidate_code_delta':code_delta,
        'invalid_source_bindings':{'producer':producer_bad,'gates':gates_bad,'mechanism':mechanism_bad,
                                  'runtime':runtime_bad,'protected':protected_bad},
        'catalog_scope':{'legacy_missing':catalog['missing_catalog_area_ids'],
            'reconciled_missing':reconciled['reconciled_coverage']['missing_catalog_area_ids'],
            'reconciled_working_missing':reconciled['reconciled_coverage']['missing_working_area_ids'],
            'old_reader_report_rewritten':False,'all385_semantically_reviewed':False},
        'source_hashes':{ev.rel(p):ev.sha(p) for p in sources},
        'scope_limits':['Research pointer only; runtime/trading/model activation remains separate.',
            'Passing the confirmed constraints does not establish complete author methodology coverage.',
            'No model retraining, entry-scenario completion or profitability computation is claimed.',
            'Subtractive current-quality mechanism is an engineering generalization, not historical entry authorization.'],
        'engine_runs':0,'PN_runs':0,'runtime_changed_by_review':False,'active_pointer_changed_by_review':False}
    report['restrictions']=report['scope_limits']
    (OUT/'public_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (PUBLIC/'final_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'technical_pass':report['all_technical_checks_passed'],
        'semantic_pass':report['all_required_semantic_gates_passed'],'research_pointer_advance_supported':research_supported,
        'working_count':len(selected),'new_selected':new_selected,
        'failed':[k for k,v in {**technical,**gate_checks}.items() if not v]},ensure_ascii=False))


if __name__ == '__main__':
    main()
