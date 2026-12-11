"""Read-only inventory of holding restrictions in the active baseline.

Parses source/JSON only; does not import or execute candidate functions.
"""
import ast
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge/catalog/lectures').is_dir())
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'distributed_limit_group_20261022'
E=BASE/'candidate/engine'
bindings={}
texts={}


def bind(path):
    path=Path(path)
    bindings[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def code(name):
    if name not in texts:texts[name]=bind(E/name).read_text(encoding='utf-8')
    return texts[name]


def location(name,fn,lo,hi):
    tree=ast.parse(code(name))
    node=next(n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==fn)
    return {'path':(E/name).relative_to(ROOT).as_posix(),'function':fn,
            'function_lines':[node.lineno,node.end_lineno], 'restriction_lines':[lo,hi],
            'excerpt':'\n'.join(code(name).splitlines()[lo-1:hi])}


reply=read(OUT.parent/'author_reply.json')
previous=read(BASE/'source_review/review.json')
primary=[]
for ctx in previous['primary_contexts']:
    p=bind(ROOT/ctx['path']);a,b=ctx['lines'];text=p.read_text(encoding='utf-8')
    primary.append({'id':ctx['id'],'path':ctx['path'],'lines':[a,b],
                    'expanded_context_matches_previous_review':'\n'.join(text.splitlines()[a-1:b])==ctx['expanded_context'],
                    'supported_meaning':ctx['supported_meaning'],
                    'key_passages':[{'line':i+1,'text':line} for i,line in enumerate(text.splitlines())
                                    if a<=i+1<=b and any(s in line for s in ('Но это тоже лимит','Но все равно это лимит','Достаточно два удара',
                                        'не перебивают друг друга','в одну цену, один снизу','нужно, чтобы один из баров после распила',
                                        'разные','неважно, какой уровень','А это был просто хвост'))]})

definitions=[
 ('type_limit','level_structure.py','level_profile',583,588,'already_noncontinuous',
  'limit_level requires two distinct ordinary contacts of one kind. No adjacent or all-intermediate-side condition.',
  'Keep the noncontinuous type definition; two contacts do not automatically establish strength or working selection.'),
 ('two_bar_name','level_discovery.py','has_two_bar_limit',741,748,'already_noncontinuous',
  'Despite its name, counts at least two close wick hits without adjacency.',
  'Do not mistake the name for a continuity restriction; no need to alter it for this instruction.'),
 ('clean_limit_group','level_structure.py','clean_limit_group',527,546,'mandatory_general_group_subset',
  'Requires at least3 same-kind contacts, exact earliest quoted wick, a consecutive pair, price-span bounds and a confirmed reaction.',
  'Remove adjacency as necessary group eligibility. Keep role, price/precision, exact-origin and causal reaction constraints; the existing count3 remains engineering, not an author universal minimum.'),
 ('dense_group','level_evidence_strength.py','dense_stopping_group',64,95,'mandatory_general_foundation_and_strength',
  'Any intervening entry bar or open/close across the line resets the group. Sets held_side_verified=True.',
  'Remove whole-interval same-side continuity as necessary distributed-group membership. Continue excluding LP/chop contacts as participants. Report separated episodes honestly; do not retain a continuous-held flag after changing semantics.'),
 ('dense_chop_span','level_evidence_strength.py','_dense_price_group',100,128,'historical_span_restriction',
  'Any chop run overlapping the full first-to-last group interval rejects that group, even when later ordinary confirmations occur.',
  'Keep chop events and participant exclusions. Distinguish historical group evidence from current trading readiness; later causal re-confirmation may matter. Do not equate any historical chop with permanent nonexistence, and do not remove the chop guard blindly.'),
 ('stop_clean_hold','level_selection.py','stopping_contexts',126,171,'optional_local_reaction_episode',
  'clean_hold normally requires same-kind contacts within working_hold_max_gap3 and all intervening bodies on the held side, with formation-chop handling; validated held_contact_support is another route.',
  'It may remain a named short clean episode, but cannot be the required certificate for every dispersed limit group. Do not expand every separated historical contact into one clean_hold or grant its reaction privileges automatically.'),
 ('independent_group_consumer','level_selection.py','independent_held_limit_basis',327,350,'mandatory_indirect_group_consumer',
  'The clean-group route then requires its limit_pairs to be clean_hold contexts, plus a closed ordinary departure.',
  'Provide a separated ordinary group proof path so this consumer no longer reintroduces adjacency/whole-interval continuity. Keep known-index checks, own ordinary participants and LP-excluded departure evidence.'),
 ('near_contact_support','level_structure.py','held_near_contact_support',258,286,'scoped_contact_geometry_alternative',
  'Backward search stops at any intervening own-side body crossing. Used for a wider near contact lacking the existing rejection tail.',
  'This is contact admission, not just group scoring. Never delete its break in isolation: a replacement separated-support proof must still meet the configured distance bounds, participant ordinary rules and closed ordinary departure. The old continuous route may remain an optional subset.'),
 ('foreign_chop_recovery','independent_limit_foundation.py','discover_independent_limits',128,155,'scoped_foreign_role_exception',
  'After a PN origin plus independently closed ordinary departure, a later same-kind retest is searched only while all intervening opens/closes hold the origin side.',
  'Not a universal definition of limit. Removing this constraint would broaden a foreign-chop association exception; use a separately verified causal support contract, preserve retained foreign events/manual/orphan/LP vetoes, and do not silently grant all formerly excluded origins.'),
 ('fresh_retest','fresh_retest_context.py','recover_fresh_retests',63,90,'post_chop_episode_protection',
  'Needs a pre-existing independent own foundation, full-bar separation after chop, then held-side bodies until the retest.',
  'Keep the source-supported separation and no-circular/future-proof guards. This endpoint-specific short episode is not a reason to reject a historical distributed group. Any change to it is a separate recovery scope, not required to remove universal continuity.'),
 ('foundation_consumers','level_evidence_strength.py','origin_evidence',142,161,'foundation_and_strength_propagation',
  'dense_group and clean_limit_group can validate the origin; clean groups with spanning chop are removed. Density/body evidence later contributes to score.',
  'Update consumers consistently with any new group semantics and known clock. A group change can alter original_foundation_valid, body credits, density_score, and working admission; it is not merely a display tag.'),
 ('fresh_foundation_consumer','fresh_retest_context.py','prior_original_foundations',23,35,'causal_proof_consumer',
  'Uses dense/clean groups as earlier original foundations, rejecting spanning chop on the clean route.',
  'A new separated certificate must carry its full completion time. It cannot justify an earlier retest or use a recovered contact to manufacture its own prerequisite.'),
 ('neighbor_holding_priority','held_boundary_priority.py','holding_preference_edges',14,20,'comparative_selection_consumer',
  'Requires independent_held_limit_basis, clean_limit_group containing the BSU, and a channel.',
  'Do not automatically convert every distributed group into a stronger channel boundary. Preserve the independently established group/ordinary departure/channel evidence and existing neighbor scope; review whether optional clean-group naming is still the only eligible type.'),
 ('salience_guard','origin_salience.py','review_origin_salience',83,100,'working_admission_consumer',
  'Accepts original/PN/inflection, reinforced own mirror, independent held proof or a validated clean_hold pair.',
  'Feed a valid separated group certificate into the own-foundation path without making clean_hold mandatory. Existing reinforced mirror already expressly allows separated side changes and is not a limit-type relabeling.'),
 ('reaction_path','level_selection.py','ordinary_departures',226,273,'LP_and_episode_protection',
  'LP positive gains are deducted; negative displacement ends the episode. clean_hold has special repeated-sweep/start-delay treatment.',
  'Keep LP deductions, path efficiency and distinct reaction episodes. Do not concatenate all rebounds across months or award clean_hold privileges just because the historical line has separated contacts.'),
 ('same_bar_contact_side','level_structure.py','confirming_contact',349,375,'endpoint_geometry_and_LP_protection',
  'The contact bar itself must open/close on its own held side; exclusions, LP2-return and own piercing are checked before distance/reaction.',
  'Preserve: endpoint-side geometry is not continuous holding over intervening days. Removing the universal group rule does not make LP/chop an ordinary contact or widen0.03%/near-touch limits.'),
 ('LP2_adjacency','level_discovery.py','_two_bar_rejection',310,327,'LP_pattern_definition',
  'One outside close followed by immediate next-bar return, requiring separated prebar.',
  'Preserve: adjacency here defines a two-bar LP pattern, not limit-group existence. Do not globally remove all consecutive checks.'),
 ('repeated_sweeps','level_structure.py','repeated_wick_sweeps',393,409,'chop_pattern_definition',
  'Adjacent repeated wick penetrations form chop.',
  'Preserve the classified source event; dispersed ordinary holding is not permission to count penetrations as confirmations.'),
 ('inflection_history','level_discovery.py','annotate_inflection_lifecycle',548,572,'role_lifecycle_not_limit_definition',
  'Collects later same-side confirmations until a non-LP outside close breaks this inflection lifecycle.',
  'Do not confuse one role lifecycle with all later historical returns at the quote. Keep the lifecycle clock; a later new episode or mirror is separate evidence.'),
]
inventory=[{'id':ident,**location(name,fn,a,b),'classification':scope,'current_condition':condition,'recommended_scope':recommendation}
           for ident,name,fn,a,b,scope,condition,recommendation in definitions]
code('level_discovery.py')
snapshot=read(BASE/'result/snapshot.json')
profiles=read(BASE/'result/preselection.json')
audits=snapshot['selection_audit']
stats={'raw':len(profiles),'working':sum(x['decision']=='kept' for x in audits),
       'raw_clean_limit_group':sum(bool(x['structure'].get('clean_limit_group')) for x in profiles),
       'audit_dense_group':sum(bool(x['origin_evidence'].get('dense_group')) for x in audits),
       'audit_independent_held_basis':sum(bool(x.get('independent_held_limit_basis')) for x in audits),
       'raw_clean_group_prices':[x['price'] for x in profiles if x['structure'].get('clean_limit_group')]}
bind(Path(__file__))
checks={
 'latest_direct_author_revokes_continuity':reply['source_kind']=='direct_user_message' and reply['interpretation']['continuous_holding_requirement_revoked'] is True,
 'primary_contexts_revalidated_against_files':all(x['expanded_context_matches_previous_review'] for x in primary),
 'all_inventory_functions_found_by_AST':len(inventory)==19,
 'base598_and19working':stats['raw']==598 and stats['working']==19,
 'reported_native_group_counts':stats['raw_clean_limit_group']==2 and stats['audit_dense_group']==56 and stats['audit_independent_held_basis']==12,
 'simple_limit_type_has_no_adjacency':"limit = any(len({e['index'] for e in by_kind[kind]}) >= 2" in code('level_structure.py'),
 'actual_adjacent_clean_group_gate_present':"if b['index']==a['index']+1" in code('level_structure.py') and 'if not pairs:continue' in code('level_structure.py'),
 'actual_dense_whole_interval_gate_present':"broken = (index in forbidden or direction*(bar.open-price) < 0" in code('level_evidence_strength.py'),
 'episode_maxgap_is_existing3':'working_hold_max_gap: int = 3' in code('level_discovery.py'),
 'reinforced_mirror_already_disclaims_continuity':'continuous_same_side_holding_required=False' in code('origin_salience.py'),
 'LP_positive_deduction_still_present':'entry_gain += max(0.0, step)' in code('level_selection.py'),
 'all_source_hashes_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items()),
}
report={
 'schema':'active_holding_continuity_source_inventory_v1','active_baseline':BASE.relative_to(ROOT).as_posix(),
 'scope':{'read_only':True,'candidate_import_or_execution':False,'selector_or_PN_replay':False,
          'no_labels_or_prefs_written':True,'active_or_old_files_changed':False,'new_questions_sent':False,
          'inventory_scope':'active candidate source files listed in source_hashes; no claim about every repository implementation'},
 'direct_author_reply':reply,
 'conclusion':'Remove mandatory adjacency/continuous same-side holding from general group/foundation eligibility. The active limit_level type already permits separated contacts; mandatory restrictions remain in clean/dense certificates and their consumers. Short clean-hold reaction episodes and LP/LP2/chop/endpoint predicates are different concepts and must not become blanket-deleted checks.',
 'primary_contexts':primary,'inventory':inventory,'saved_baseline_counts':stats,
 'concrete_scope':{
   'general_group_change':['Eliminate the compulsory adjacent pair from the general qualified-group route.',
      'Do not discard all earlier ordinary group members merely because an intervening non-participant body changes side. Maintain separate same-kind holding subseries and typed mirror/history edges.',
      'Do not require a short clean_hold episode as the only proof of a distributed group. A separated group must be grounded in actual admissible contacts and closed ordinary stop/rebound evidence.',
      'Preserve quote span/precision, own endpoint-side geometry, actual source roles and full known-time. Remove or rename stale held_side_verified/continuous-support assertions if semantics change.'],
   'LP_and_history':['An LP/chop event remains itself and contributes no ordinary positive credit; removing a group continuity rule does not relabel it.',
      'Intervening historical LP/chop may end one local reaction episode without permanently deleting the quote or all later ordinary evidence. Reconfirmation/current trading readiness must be separately proved.',
      'Do not broaden the existing foreign-chop recovery or wider-near-contact exception by deleting their whole-interval predicate alone; these affect admitted contacts/raw origins and need their own causal proof checks.',
      'No recovered proof may be known before its final participant/departure; no later group may retroactively authorize an earlier reaction.'],
   'consumer_review':['original_foundation_valid and weak_price_origin','density_score and body-strength sources',
      'clean-group reaction minimum1.5 vs normal2.0 and clean-group score+1.0',
      'fresh_retest prior-proof dependency','neighbor held-boundary priority','origin salience admission','raw profile priority/quote choice'],
   'avoid':['Replacing continuity by an arbitrary new maximum gap or new minimum count',
      'Treating any2 matching wicks as sufficiently strong for working selection',
      'Summing separated rebounds into one ordinary departure',
      'Treating a mirror change of side as proof that no limit episode ever existed',
      'Global deletion of consecutive/side guards that actually define LP2, chop or contact geometry'],
   'verification_scope':'A concrete implementation must be checked on the complete saved raw/working set and author constraints; this static source report does not approve any changed selector.'},
 'source_strength_meaning':previous['group_type_strength_selection_separation'],
 'engineering_constants_not_author_minima':[3,0.02,1.5,2.0],
 'checks':checks,'all_checks_passed':all(checks.values()),'source_hashes':bindings,
 'candidate_change_reviewed':False,'promotion_approved':False,
}
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'all_checks_passed':report['all_checks_passed'],'checks':len(checks),'inventory':len(inventory),
 'bindings':len(bindings),'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))
