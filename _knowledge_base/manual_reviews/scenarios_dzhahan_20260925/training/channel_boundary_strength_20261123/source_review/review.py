"""Source-only contract for symmetric own-strength channel comparison.

No detector, PN, selector, runtime or state mutation. Controls below are
implementation obligations, not claims that an unreviewed implementation passed.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rel(p):
    return p.relative_to(ROOT).as_posix()

def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    paths = {
        'independent_comparison': T/'author_74900_quality_20261120/author_independent_strength.json',
        '74900_contact_comparison': T/'author_74900_quality_20261120/author_instruction.json',
        'PN_over_local': T/'origin_channel_role_20261015/author_instruction.json',
        'three_ATR_not_sufficient': T/'local_chop_neighbor_20261015/author_followup.json',
        'optional_group_foundations': T/'mirror_native_integration_20261023/author_independent_foundations.json',
        '100688_local_permitted': T/'local_level_revision_20261020/author_reply.json',
        '114710_conditional_local': T/'author_116123_rejection_20261120/local_status_reply.json',
        'journal': ROOT/'_knowledge_base/user_level_feedback.jsonl',
        'feedback': ROOT/'_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json',
        'active_preferences': T/'author_90422_rejection_20261123/source_preferences_v44.json',
        'own_strength_producer': T/'author_90422_rejection_20261123/candidate/engine/independent_strength.py',
        'own_geometry_params': T/'author_90422_rejection_20261123/candidate/engine/independent_mirror_certificate.py',
        'market': T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
    }
    kb = [
        ('PN_foundation_and_local_context','0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',473,503),
        ('channel_relative_local_level','21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,405),
        ('later_LP_confirmation','06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',479,497),
        ('mirror_independent_foundation','44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',35,85),
        ('additional_contacts_strength','21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',39,87),
    ]
    contexts = []
    for source_id, suffix, start, end in kb:
        path = ROOT/'knowledge/catalog/lectures'/suffix
        paths[source_id] = path
        lines = path.read_text(encoding='utf-8').splitlines()
        contexts.append({'id': source_id, 'path': rel(path), 'sha256': sha(path),
            'line_start':start, 'line_end':end, 'excerpt':'\n'.join(lines[start-1:end]),
            'read_from_primary_file':True})
    hashes = {rel(p):sha(p) for p in paths.values()}
    direct_ids = list(paths)[:7]
    direct = {key:{'path':rel(paths[key]),'data':read(paths[key])} for key in direct_ids}
    journal = json.loads(paths['journal'].read_text(encoding='utf-8-sig').splitlines()[241])
    feedback = next(x for x in read(paths['feedback'])['changes'] if x['journal_row']==242)
    ordinary = [e for e in journal['structure']['events'] if e.get('confirms_level') and e.get('role') in ('touch','near_touch')]
    bars = read(paths['market'])['bars']
    by_time = {b['open_time_ms']:i for i,b in enumerate(bars)}
    contacts = []
    for e in ordinary:
        stamp = int(datetime.fromisoformat(e['time']).timestamp()*1000)
        i = by_time[stamp]
        contacts.append({k:e.get(k) for k in ('index','time','kind','price','role','known_index','known_time')} | {
            'current_history_index':i, 'source_local_index':e['index'],
            'exact_OHLC_identity':e['price']==bars[i]['high' if e['kind']=='H' else 'low']})
    prefs = read(paths['active_preferences'])
    comparison = next(x for x in prefs['author_strength_comparison_policies'] if x['id']=='INDEPENDENT_OWN_LEVEL_STRENGTH')
    PN_relation = next(x for x in prefs['preferences'] if x['id']=='P117_JUL28')
    checks = {
        'latest_own_strength_rule_is_direct_verbatim': direct['independent_comparison']['data']['verified_verbatim_chat'] is True,
        'v44_preserves_generic_own_strength_and_manual_constraints': all(comparison[k] for k in ['evaluate_each_level_without_other_level_roles','keep_own_LP_chop_and_manual_constraints','keep_closed_history_clock','selection_spacing_is_separate']),
        'v44_PN_relation_remains_explicit': PN_relation['status']=='explicit',
        'J0242_exact_dated_object_rejected':journal['price']==115738.1 and journal['bsu']['time'].startswith('2025-07-30') and journal['label']=='human_rejected',
        'J0242_primary_reason_codes_match_saved_feedback':journal['reason_codes']==feedback['reason_codes']==['запиленный','внутри_канала','нет_реакции'],
        'J0242_source_is_not_claimed_verbatim_explanation':journal['note']=='',
        'J0242_all_ordinary_contacts_match_actual_OHLC':all(x['exact_OHLC_identity'] for x in contacts),
        'J0242_source_contains_Oct12_and_Oct26_evidence':all(any(x['time'].startswith(d) for x in contacts) for d in ['2025-10-12','2025-10-26']),
        'J0242_archive_pair_not_replaced_by_price_radius':journal['structure']['mirror_pair']==[114,134],
        'no_mandatory_single_strong_origin_direct_rule':direct['optional_group_foundations']['data']['interpretation']['mandatory_single_strong_formative_bar'] is False,
        'current_100688_is_local_permitted_not_globally_rejected':direct['100688_local_permitted']['data']['local_level']['working_selection_permitted'] is True and any(x.get('price')==100688. and x.get('working_selection_permitted') for x in prefs['author_optional_working_level_reviews']),
        '114710_local_permission_is_conditional_not_autoentry':direct['114710_conditional_local']['data']['local_reference_allowed'] and not direct['114710_conditional_local']['data']['automatic_entry_authorized'],
        'primary_KB_directly_read_not_only_cached_summary':len(contexts)==5,
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in hashes.items()),
    }
    contract = {
        'schema':'channel_boundary_own_strength_source_contract_v1',
        'author_supported_rules':[
            {'id':'S1','rule':'Evaluate both compared existing levels by their own contacts, own reactions and own formations, as if the other level were absent. Apply the same own-strength policy to both operands.', 'source_ids':['independent_comparison','74900_contact_comparison']},
            {'id':'S2','rule':'Keep the independent comparison separate from native own LP/chop, foreign-context geometry, admission, spacing and trading eligibility; this source does not delete those rules.', 'source_ids':['independent_comparison','PN_over_local','three_ATR_not_sufficient']},
            {'id':'S3','rule':'In the reviewed July context, the confirmed July10 PN foundation outranks the July28 local boundary formed in its chop. A measured later 3ATR path alone does not settle independent strength.', 'source_ids':['PN_over_local','three_ATR_not_sufficient','PN_foundation_and_local_context']},
            {'id':'S4','rule':'Local is a relative contextual role, not an unconditional rejection. Existing manual local permission/entry caveats remain intact.', 'source_ids':['channel_relative_local_level','100688_local_permitted','114710_conditional_local']},
            {'id':'S5','rule':'No mandatory unique strong BSU or mandatory PN bar. A mirror or limit group can provide an independent foundation; foundation existence does not guarantee working selection.', 'source_ids':['optional_group_foundations','mirror_independent_foundation','J0242']},
            {'id':'S6','rule':'Additional confirmations and LP entry evidence may strengthen a level without relabelling LP as ordinary touch or claiming actual execution/profitability.', 'source_ids':['later_LP_confirmation','additional_contacts_strength']},
        ],
        'engineering_application_not_new_author_quote':[
            'For relational channel quality, use own-strength values for subject and qualifying channel boundary from the same closed history, parameters and as-of time. Do not compare a foreign-suppressed score on one side with an own score on the other.',
            'Keep existing channel geometry, reaction membership, boundary qualification and own-boundary/held/PN/mirror exceptions. Changing the strength source does not alone authorize a new channel or reaction attribution.',
            'Reject unavailable, wrong-identity, mismatched-frame or future boundary certificates; retain separate physical event, known-after-close, group formation and current-evaluation clocks.',
            'Do not choose a foreign boundary merely because its maximum score removes an unwanted line. Boundary relationship still requires the existing dated geometric proof.',
            'Keep source/object identity when reconciling J0242 across technical quotes. Changed independent formation or changed historical context requires reconciliation; a later author refusal is not a price blacklist.',
            'No new weights, ATR thresholds, numerical minimum spacing, global PN priority or obligatory single-bar foundation is justified by these sources.'
        ],
        'implementation_authorized_here':False,'new_required_gate_registered':False,
        'runtime_modified':False,'all_sources_semantically_completed':False,
    }
    controls = [
        {'id':'C01_foreign_roles_only','setup':'Hold own bars/line/manual constraints fixed; change only competing-line roles.','expected':'Both own strengths invariant; native/foreign role evidence remains separately available.','source_rules':['S1','S2']},
        {'id':'C02_own_chop_not_erased','setup':'Use 74900 Apr21 native own-chop and Sep15 foreign-suppressed contact.','expected':'Foreign role cannot suppress Sep15 own comparison; Apr21 own LP/chop stays native, not blindly converted to ordinary touch.','source_rules':['S1','S2']},
        {'id':'C03_manual_exclusion','setup':'Same physical contact with explicit author excluded_contacts.','expected':'Own view retains the manual exclusion.','source_rules':['S1','S2']},
        {'id':'C04_symmetric_comparison','setup':'Reverse input order and mirror H/L prices/directions using identical closed history.','expected':'Same pair ordering relation after index/side mapping; no raw/own mixed operands.','source_rules':['S1']},
        {'id':'C05_future_boundary','setup':'Boundary origin/contact or required PN confirmation closes after comparison cutoff.','expected':'Unavailable for that comparison; no historical use of current full-frame score.','source_rules':['S1','S3']},
        {'id':'C06_foreign_frame_cache','setup':'Reuse cached score with changed line endpoint, history window, as-of or manual constraint.','expected':'Scope mismatch fails/recomputes; no stale valid result.','source_rules':['S1','S2']},
        {'id':'C07_July_PN_vs_local','setup':'Actual July10 117896.7 and July28 119844.9 source identities with existing evidence.','expected':'Preserve source-required relation at reviewed context; do not globally make every PN outrank every mirror/group.','source_rules':['S3','S5']},
        {'id':'C08_departure_is_not_priority','setup':'Local line has large historical departure but established parent PN/channel relationship remains.','expected':'Path magnitude alone cannot override contextual priority; no removal of physical episode from own audit.','source_rules':['S2','S3']},
        {'id':'C09_locals_not_global_blacklist','setup':'Existing source-permitted100688 and conditional114710.','expected':'Preserve their distinct permissions/caveats; do not automatically promote or reject solely by local label.','source_rules':['S4']},
        {'id':'C10_independent_mirror_group','setup':'Valid dated mirror or separated-limit group lacks standalone strong origin bar.','expected':'No mandatory PN/single-BSU veto; existing quality and known-time checks still apply.','source_rules':['S5']},
        {'id':'C11_J0242_changed_quote','setup':'Same July15L/July30L/Aug4H dated reviewed core represented at Oct12H115749.','expected':'Preserve object-level conflict evidence, not clear it merely because technical quote changed.','source_rules':['S5']},
        {'id':'C12_J0242_new_independent_group','setup':'Nearby price has an independent dated formation or materially changed known support.','expected':'Do not transfer J0242 rejection by proximity; separate scope review.','source_rules':['S4','S5']},
        {'id':'C13_no_double_contacts_LP','setup':'An LP also provides entry-quality evidence and an existing ordinary contact elsewhere.','expected':'Preserve roles; do not double-count one event or claim profitable executed entry.','source_rules':['S6']},
        {'id':'C14_no_unproven_boundary','setup':'High-scoring nearby level lacks the existing channel relationship/qualification.','expected':'Score alone cannot select it as a channel boundary or transfer reaction ownership.','source_rules':['S1','S2']},
    ]
    save('contract.json',contract)
    report = {'schema':'channel_boundary_primary_source_review_v1','all_checks_passed':all(checks.values()),
        'checks':checks,'source_hashes':hashes,'direct_sources':direct,'primary_contexts':contexts,
        'J0242':{'source_kind':'saved primary journal/review field, not verified verbatim chat','journal_row':242,
            'price':journal['price'],'bsu':journal['bsu'],'reason_codes':journal['reason_codes'],
            'reason_labels':journal['reason_labels'],'mirror_pair_local':journal['structure']['mirror_pair'],
            'ordinary_contacts':contacts,'both_Oct12_and_Oct26_present_in_original_source':True,
            'historical_failure_diagnosis_not_solved_by_this_source_review':True},
        'active_v44_comparison_policy':comparison,'active_v44_PN_relation_status':PN_relation['status'],
        'controls':controls,'controls_execution_status':'not executed here; obligations for parent implementation/runner',
        'engine_runs':0,'PN_runs':0,'candidate_modified':False,'runtime_modified':False,
        'conclusion':'Primary sources support symmetric own-strength comparison within existing relational context. They do not support deleting foreign/native chop guards, a global local-level veto, mandatory single BSU/PN, new thresholds, or transferring J0242 by price.'}
    save('report.json',report)
    save('artifact_manifest.json',{'schema':'frozen_source_review_files_v1','files':{name:sha(OUT/name) for name in ['review.py','contract.json','report.json']}})
    print(json.dumps({'checks':len(checks),'pass':all(checks.values()),'negative_controls_specified':len(controls),'report_sha256':sha(OUT/'report.json')},ensure_ascii=False))
    assert all(checks.values())

if __name__=='__main__':
    main()
