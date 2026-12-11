from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'limit_group_quality_20261023'
bound=set();checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):bound.add(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def check(name,value,details=None):checks.append(dict(name=name,passed=bool(value),details=details))
author=read(STAGE/'author_confirmation.json')
prefs=read(STAGE/'source_preferences_v33.json')
old=read(T/'author_mar2_noise_20261023/source_preferences_v32.json')
evaluation=read(STAGE/'author_evaluation.json')
tests=read(OUT/'verification.json')
for name,report in [('independent_tests',tests),('current_author_evaluation',evaluation)]:
    bad=[]
    for path,expected in report['source_hashes'].items():
        p=ROOT/path;bound.add(p)
        if not p.is_file() or sha(p)!=expected:bad.append(path)
    check(name+'_source_hashes_current',not bad,bad)
check('all41_independent_controls_pass',tests['all_checks_passed'] and len(tests['checks'])==41)
check('all_v33_author_constraints_pass',evaluation['passes_all_author_constraints'])
quote='да, всё верно, если два уровня находится ближе чем 1 АТР, то убираем более слабый, надо убрать 59 081'
check('exact_new_author_quote_bound',author['verbatim']==quote and author['source']=='direct_user_message_in_current_conversation')
source=prefs['sources'][author['id']]
check('v33_source_quote_and_sha_exact',source['quote']==quote and source['sha256']==sha(STAGE/'author_confirmation.json'))
check('new_under_one_D1_ATR_rule_explicit',author['rule']['threshold_ATR']==1.0
      and author['rule']['comparison']=='strictly_less_than' and author['rule']['action']=='exclude_strictly_weaker_neighbor'
      and prefs['author_asset_spacing_rules']==[{'source_id':author['id'],**author['rule']}])
overrides=[x for x in prefs['selection_overrides'] if x['source_id']==author['id']]
check('exact_selection_only_override_without_origin_relabel',len(overrides)==1 and overrides[0]['price']==59081.4
      and overrides[0]['selection_label']==0 and overrides[0]['foundation_existence_label'] is None
      and not overrides[0]['origin_BSU_relabelled'] and overrides[0]['evaluation_only'] and overrides[0]['no_runtime_price_blacklist'])
check('old_pairs_and_origin_labels_unchanged',prefs['preferences']==old['preferences']
      and prefs['author_level_role_reviews']==old['author_level_role_reviews'])
check('old_3_5percent_revocation_preserved',prefs['revoked_author_rules']==old['revoked_author_rules']
      and any(x['id']=='A20261020_REVOKE_BTC_3_5_PERCENT_SPACING' and x['enabled'] is False for x in prefs['revoked_author_rules']))
check('supersession_only_current_working_keep',author['supersedes']['old59081_keep_visible_for_current_working_set'] is True
      and author['supersedes']['historical_foundation_and_confirmations'] is False
      and author['supersedes']['canceled_3_5_percent_rule_revived'] is False)
snapshot_path=BASE/'result/snapshot.json';bound.add(snapshot_path)
check('author_binds_unchanged_current_snapshot',sha(snapshot_path)==author['existing_snapshot_sha256'])
weaker=tests['actual_current_weaker_audit'];stronger=tests['actual_stronger_summary'];spacing=weaker['neighbor_ATR_postfilter']
check('actual_exclusion_and_stronger_keep_match_new_author',weaker['decision']=='rejected'
      and weaker['reasons']==['nearby_stronger_level_within_snapshot_author_ATR']
      and stronger['price']==58042.6 and stronger['decision']=='kept' and stronger['strength_score']>weaker['strength_score'])
check('ATR_formula_and_strength_formula_not_changed_by_source',author['rule']['ATR_calculation_changed'] is False
      and author['rule']['strength_formula_changed'] is False)
bound.update([Path(__file__),OUT/'verify.py'])
report={
 'schema':'independent_author_confirmed_one_ATR_current_implementation_review_v1',
 'recorded_UTC':datetime.now(timezone.utc).isoformat(),
 'scope':'Narrow source binding,41 cheap synthetic/record controls and unchanged-module inspection. No full OHLC/PN replay, training, candidate edits, old-state edits or historical-report edits.',
 'conclusion':{
   'current_59081_working_selection_alignment_resolved':True,
   'existing_current_candidate_requires_no_target_behavior_change':True,
   'old_keep_visible_superseded_for_current_working_set':True,
   'historical_limit_existence_and_Jun5_Jun24_roles_preserved':True,
   '3_5percent_minimum_or_converted_floor_revived':False,
   'ATR_or_score_formula_changed':False,
   'overall_training_or_multi_asset_goal_complete':False,
   'interpretation':'The new direct answer explicitly authorizes the already observed exclusion of59081.4 in favor of stronger58042.6 and confirms the generic under-one-D1-ATR comparison. This resolves the prior current-working keep conflict without changing frozen algorithm/results or recasting historical existence.'},
 'new_author_source':{'path':(STAGE/'author_confirmation.json').relative_to(ROOT).as_posix(),
   'sha256':sha(STAGE/'author_confirmation.json'),'json_pointer':'/verbatim','exact_quote':quote,
   'authority':'new_direct_author_answer_2026-10-26'},
 'observed_current_result':{
   'raw_count':687,'working_count':20,'weaker_price':59081.4,'weaker_score':weaker['strength_score'],
   'weaker_working':False,'weaker_raw_foundation_retained':True,
   'stronger_price':58042.6,'stronger_score':stronger['strength_score'],'stronger_working':True,
   'gap_price':spacing['gap_price'],'existing_author_D1_ATR':spacing['author_ATR'],
   'gap_ATR':spacing['gap_ATR'],'reason':weaker['reasons'][0],
   'snapshot_path':snapshot_path.relative_to(ROOT).as_posix(),'snapshot_sha256':sha(snapshot_path)},
 'boundary_and_symmetry':{
   'ordinary_gap_below_one_ATR':'Strictly weaker neighbor removed; tested below/above price,HH/LL/HL/LH and reversed input order.',
   'gap_equal_one_ATR':'Both survive this filter.',
   'gap_above_one_ATR':'Both survive this filter.',
   'equal_strength':'Neither is strictly weaker; both survive this filter.',
   'stronger_comparison':'Actual score>score, with no strength-equality tolerance.',
   'scope':'Already selected same-market levels only; no revival of previously rejected levels. Survivor ordering is retained.'},
 'numerical_precision_caveat':{
   **tests['numerical_boundary_caveat'],
   'literal_mathematical_strict_less_than_for_every_representable_gap':False,
   'existing_relative_isclose_tolerance':1e-12,
   'current_ATR_times_tolerance_price_units':spacing['author_ATR']*1e-12,
   'interpretation':'The frozen implementation treats values microscopically below1ATR within its existing floating-comparison equality band as equal. This tolerance was explicitly tested and is not represented as a second author-defined threshold. The actual0.757927ATR case is far outside the band; no hidden engine correction was made.'},
 'ATR_and_scope_provenance':{
   'native_call':'prune_nearby_selected_levels(...,atrs[-1] if atrs else None)',
   'scale':'author_prior_closed_D1_ATR5',
   'formula':'Existing author_scale prior closed-window formula, excluding subject bar; helper consumes the supplied ATR and does not compute a new scale.',
   'availability':'Current level scores remain available only after last closed D1; ATR earlier known time is not used to backdate working selection.',
   'legacy_frozen_metadata':'Old helper docstring and snapshot universal_author_numeric_rule=false correctly describe their pre-answer provenance. They remain immutable history. Current authority is supplied by the new direct answer/v33 binding; no stale provenance flag is treated as a counter-instruction.',
   'canceled_percent_floor':'v33 keeps the3.5%revocation unchanged. The new rule is an explicit weaker-neighbor comparison, not restoration of the canceled percent floor or its ATR conversions.'},
 'verification':{'independent_controls':41,'independent_controls_pass':tests['all_checks_passed'],
   'v33_author_evaluation_pass':evaluation['passes_all_author_constraints'],
   'new_runtime_price_blacklist':False,'new_BSU_labels':False},
 'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
 'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(bound)},
 'root_mutable_state_bound':False
}
assert report['all_checks_passed'],[x for x in checks if not x['passed']]
p=OUT/'review.json';p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'all_checks_passed':True,'source_checks':len(checks),'bindings':len(bound),'sha256':sha(p)}))
