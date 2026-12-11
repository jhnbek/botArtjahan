"""Assemble source-bound diagnosis from the saved bounded runs; no recompute."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
ACTIVE=T/'formation_catalog_20261029/candidate'
BOUND={}

def bind(path):
    data=path.read_bytes();BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest();return data

def read(path):return json.loads(bind(path).decode('utf-8-sig'))

def main():
    evidence=read(OUT/'evidence.json');proof=read(OUT/'certificate.json')['certificate']
    tested=read(OUT/'prototype_review.json');oldbindings=read(OUT/'source_bindings.json')
    context=read(OUT/'prefix_context.json');read(OUT/'actual_params.json')
    prefix=T/'level_quality_resume_20261030/prefix_replay/2025-12-18'
    oldsnapshot=read(prefix/'snapshot.json');oldraw=read(prefix/'preselection.json')
    currentraw=read(T/'formation_catalog_20261029/result/preselection.json')
    currentworking=read(T/'formation_catalog_20261029/result/working_selection.json')
    author=read(T/'confirmed_limit_strength_20261019/author_reply.json')
    independent=read(T/'mirror_native_integration_20261023/author_independent_foundations.json')
    separated=read(T/'separated_holding_rule_20261022/author_reply.json')
    primary=T/'foundation_roles_resume_20261023/limit_source_review/review.json'
    prior=read(primary)
    passages=[]
    for source in prior['exact_primary_passages']:
        if source['line_start'] not in (641,663,697,97,125):continue
        lines=bind(ROOT/source['path']).decode('utf-8-sig').splitlines()
        passages.append({**source,'current_exact_quote_verified':source['exact_quote']==lines[source['line_start']-1]})
    target=evidence['price'];current=next(x for x in currentraw if x['price']==target)
    kept=next(x for x in currentworking['selection'] if x['price']==target)
    own=evidence['own_profile'];native=evidence['native_profile']
    owners=proof['foreign_context_evidence']
    parent=next(x for x in context['retained_origins'] if x['index']==owners[0]['origin_index'] and x['kind']==owners[0]['origin_kind'])
    clocks=[{'contact_index':e['index'],'contact_time':e['time'],'owner_parent_index':e['origin_index'],
        'owner_parent_time':e['origin_time'],'owner_parent_price':e['origin_price'],
        'owner_parent_known_index':e['origin_known_index'],'owner_parent_known_at_ms':e['origin_known_at_ms'],
        'foreign_role':e['role'],'role_known_index':e['known_index'],'role_known_at_ms':e['known_at_ms'],
        'context_source':e['context_source'],'actual_suppressed_contacts':e['suppressed_contacts']}
        for e in owners]
    checks={
        'saved_prefix_is_exactly_422_closed_bars':evidence['closed_count']==422 and evidence['offset']==0,
        'saved_prefix_has_no_exact_seed':not any(x['price']==target for x in oldraw),
        'actual_seed_native_strong_false':native['strong'] is False,
        'actual_seed_has_no_exact_ordinary_confirmation':not native['exact_price_indices'],
        'actual_native_control_events_reproduced':all(x['events_exactly_reproduced'] for x in evidence['control_profiles'].values()),
        'independent_own_geometry_has_source_group':own['clean_limit_group']['indices']==[398,420,421],
        'all_three_current_owners_same_retained_PN_parent':len(owners)==3 and all(x['origin_index']==126 and x['origin_known_index']==394 for x in owners),
        'proof_native_prefix_controls_pass':tested['all_checks_passed'] and all(tested['checks'].values()),
        'proof_available_only_after_group_close':proof['known_index']==421 and proof['known_at_ms']==oldsnapshot['as_of_ms'],
        'current_group_global_identity_is_same':current['bsu_index']+152==398 and [i+152 for i in current['structure']['clean_limit_group']['indices']]==[398,420,421],
        'current_known_reaction_is_same_after_rebase':current['structure']['qualified_index']+152==own['qualified_index']==407,
        'current_parent_is_before_native_window':parent['index']<152 and kept['decision']=='kept',
        'primary_passages_match_exact_source_lines':all(x['current_exact_quote_verified'] for x in passages),
        'all_original_diagnostic_bindings_still_current':all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in oldbindings.items()),
        'all_prototype_bindings_still_current':all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in tested['source_hashes'].items()),
    }
    BOUND.update(oldbindings);BOUND.update(tested['source_hashes'])
    for file in ['reproduce.py','prototype.py','verify_prototype.py','finalize_report.py']:bind(OUT/file)
    rel=lambda p:p.relative_to(ROOT).as_posix()
    report={
        'schema':'temporal_85211_foreign_PN_scope_diagnosis_v1','all_checks_passed':all(checks.values()),'checks':checks,
        'conclusion':'The Dec18 raw omission is a native window/foreign-context scope gap. Independent native own held-limit evidence exists by Dec17 close; a separate data-only certificate validates every scoped PN owner on its closed prefix. No native admission, selection or scoring was changed.',
        'scope':{'single_seed_diagnosis':True,'full_discovery_rerun':False,'selector_rerun':False,
            'closed_prefix_PN_recomputed':True,'diagnostic_closed_count':422,'native_window_offset':0,
            'prototype_owner_closed_counts':[399,421,422],'actual_seed_price':target,'technical_seed_index':398,
            'author_unique_BSU_assigned':False,'native_integration_done':False,'active_files_changed':False},
        'source_semantics':{
            'direct_source_path':rel(T/'confirmed_limit_strength_20261019/author_reply.json'),
            'direct_source_quote':author['exact_user_answer'],
            'independent_foundation_source':{'path':rel(T/'mirror_native_integration_20261023/author_independent_foundations.json'),'quote':independent.get('quote')},
            'separated_holding_source':{'path':rel(T/'separated_holding_rule_20261022/author_reply.json'),'quote':separated.get('verbatim')},
            'primary_passages':passages,
            'boundary':'Existing group/held predicates are engineering proof consumers, not a universal author minimum count, mandatory clean-hold or PN requirement. Formation evidence alone is not working/entry authorization.'},
        'foreign_owner_ledger':clocks,
        'parent_confirmation':{'parent':{'index':parent['index'],'kind':parent['kind'],'price':parent['price'],'time':parent['time'],'known_index':parent['known_index'],'known_at_ms':parent['known_at_ms']},
            'evidence':parent['evidence'],'retained_PN_subset_is_not_author_working_selection':True},
        'own_vs_actual':{'own_tags':own['basis_tags'],'own_strong':own['strong'],'own_group':own['clean_limit_group'],
            'own_qualified_index':own['qualified_index'],'actual_tags':native['basis_tags'],'actual_strong':native['strong'],
            'actual_group':native['clean_limit_group'],'actual_exact_confirmation_indices':native['exact_price_indices'],
            'actual_rejection_reasons':native['rejection_reasons'],
            'first_loss':'discover_strong_levels rejects seed before selector because no exact ordinary confirming contact remains; strong is also false.'},
        'current_comparison':{'current_offset':152,'same_seed_local_index':current['bsu_index'],
            'same_group_local':current['structure']['clean_limit_group'],'working_now':kept['decision'],
            'reason_for_different_context':'Parent global126 is outside current local window starting152; historical_PN_context.project_retained_origins omits it from local automatic masks. The read-only full-contact ledger may still report it without changing native roles.',
            'window_policy_changed':False},
        'existing_route_gap':[
            {'path':rel(ACTIVE/'engine/level_structure.py'),'lines':[679,686],'fact':'Exact ordinary confirmation and native strong gate precede raw admission.'},
            {'path':rel(ACTIVE/'engine/historical_PN_context.py'),'lines':[16,34],'fact':'Only parent origins inside the native local window are projected.'},
            {'path':rel(ACTIVE/'engine/independent_limit_foundation.py'),'lines':[103,117],'fact':'Older independent limit recovery requires PN and strong arrival; this non-PN seed does not use that route.'},
            {'path':rel(ACTIVE/'engine/level_selection.py'),'lines':[330,377],'fact':'Existing independent_held_limit_basis proves the own group with ordinary departure and native held pair; the prototype reuses it without assigning scalar credit.'}],
        'prototype_result':{'path':rel(OUT/'certificate.json'),'proof_known_index':proof['known_index'],'proof_known_at_ms':proof['known_at_ms'],
            'held_basis':proof['independent_held_limit_basis'],'checks_count':len(tested['checks']),
            'origin_is_not_a_native_stopping_bar':proof['stopping_contexts'][0]['basis'] is None,
            'formation_group_distinct_from_unique_BSU':True,'working_selection_authorized':False,'automatic_orders_allowed':False},
        'next_step':'Independent review, then separately authorized integration of this certificate into the data-only formation catalog. Preserve all foreign events and keep working/scoring untouched; do not import it as a strength bypass.',
        'limitations':tested['limitations']+['Single-seed diagnostic; no claim that all historical missing groups or all prefixes are covered.',
            'The diagnostic proposal recognizes only native-proved singleton foreign PN chop associations, not arbitrary LP/LP2 or unproved owners.'],
        'source_hashes':BOUND}
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'failed':[k for k,v in checks.items() if not v],'source_count':len(BOUND)},ensure_ascii=False))
    if not report['all_checks_passed']:
        raise SystemExit(1)

if __name__=='__main__':main()
