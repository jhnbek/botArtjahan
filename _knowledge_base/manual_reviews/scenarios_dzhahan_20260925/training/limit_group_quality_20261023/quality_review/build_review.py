"""Bind independent quality review to frozen source, tests and public results."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent;T=STAGE.parent;BASE=T/'foundation_roles_resume_20261023'
bound=set();checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):bound.add(p);return json.loads(p.read_text(encoding='utf-8-sig'))
def check(name,value,details=None):checks.append(dict(name=name,passed=bool(value),details=details))
source=read(STAGE/'source_review/review.json')
tests=read(OUT/'verification.json')
public=read(STAGE/'public_report.json')
pending_path=OUT/'pending_review.json'
pending=read(pending_path)
for name,report in [('source',source),('independent_controls',tests),('fresh_public',public)]:
    mismatch=[]
    for path,expected in report['source_hashes'].items():
        p=ROOT/path;bound.add(p)
        if not p.is_file() or sha(p)!=expected:mismatch.append(path)
    check(name+'_hashes_current',not mismatch,mismatch)
    check(name+'_all_checks_pass',report['all_checks_passed'])
old=read(BASE/'clock_experiment/result/snapshot.json')
new=read(STAGE/'result/snapshot.json')
old_raw=read(BASE/'clock_experiment/result/preselection.json')
new_raw=read(STAGE/'result/preselection.json')
old_work=read(BASE/'clock_experiment/result/working_selection.json')
new_work=read(STAGE/'result/working_selection.json')
old_pn=read(BASE/'clock_experiment/result/historical_PN_context.json')
new_pn=read(STAGE/'result/historical_PN_context.json')
evaluation=read(STAGE/'result/author_evaluation.json')
before={(x['price'],x['bsu_index']):x for x in old['selection_audit']}
after={(x['price'],x['bsu_index']):x for x in new['selection_audit']}
changed=[list(k) for k in before if before[k]!=after.get(k)]
check('all687_raw_profiles_and_native_roles_exact',old_raw==new_raw and len(new_raw)==687)
check('all687_audit_identities_exact',before.keys()==after.keys() and len(after)==687)
check('only59081_audit_changed',changed==[[59081.4,591]],changed)
check('all687_scores_exact',all(before[k]['strength_score']==after[k]['strength_score'] for k in before))
check('all20working_and_rendered_levels_exact',old_work==new_work and new_work['selection_count']==20 and old['levels']==new['levels'])
check('fresh_PN_saved_JSON_semantics_exact',old_pn==new_pn)
check('native_breakout_attribution_exact',old['breakout_attribution']==new['breakout_attribution'])
check('fresh_full_and_prefix_PN_recomputed',public['full_PN_recomputed'] and public['prefix_PN_recomputed'] and not public['saved_PN_used_by_algorithm'])
check('all_current_author_constraints_pass',evaluation['passes_all_author_constraints'])
target=after[(59081.4,591)];prior=before[(59081.4,591)]
witness=target.get('independent_limit_group_reinforcement')
check('native_witness_equals_independent_fixture_rebase',witness==tests['global_witness'])
check('original_origin_strength_and_reaction_not_recomputed',target['origin_evidence']==prior['origin_evidence'] and target['reaction_episodes']==prior['reaction_episodes'])
check('group_quality_refusal_removed_only',prior['reasons']==['weak_channel_interior'] and target['reasons']==['nearby_stronger_level_within_snapshot_author_ATR'])
check('target_not_forced_working',target['decision']=='rejected' and target['stronger_price']==58042.6)
check('neighbor_comparison_remains_existing_engineering_rule',target['neighbor_ATR_postfilter']['universal_author_numeric_rule'] is False
      and target['neighbor_ATR_postfilter']['stronger_strength_score']>target['strength_score'])
check('all_other_known_negative_and_role_audits_exact',all(before[k]==after[k] for k in before if k!=(59081.4,591)))
check('only_current_validated_limit_receives_new_witness',
      [x['price'] for x in new['selection_audit'] if x.get('independent_limit_group_reinforcement')]==[59081.4])
old_files={p.relative_to(BASE/'candidate_clock').as_posix():p for p in (BASE/'candidate_clock').rglob('*.py')}
new_files={p.relative_to(STAGE/'candidate').as_posix():p for p in (STAGE/'candidate').rglob('*.py')}
code_changes=[k for k in sorted(old_files.keys()|new_files.keys()) if k not in old_files or k not in new_files or sha(old_files[k])!=sha(new_files[k])]
check('only_two_reviewed_engine_files_changed',code_changes==['engine/level_selection.py','engine/limit_group_admission.py'],code_changes)
selection=(STAGE/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
helper=(STAGE/'candidate/engine/limit_group_admission.py').read_text(encoding='utf-8')
check('both_hard_channel_call_sites_wired',selection.count('group_support = limit_group_reinforcement(bars, profiles[level.price], details)')==2)
check('channel_penalty_and_native_preparation_retained','scores[level.price]*=0.75' in selection
      and 'profile = prepare_recovered_limit_profile(profile, bars, params, atrs)' in selection)
check('no_target_price_date_or_numeric_strength_override_in_helper','59081' not in helper and '2026-' not in helper and 'numeric_strength_bonus=0' in helper)
bound.update(new_files.values());bound.add(BASE/'candidate_clock/engine/level_selection.py')
bound.update([Path(__file__),OUT/'verify.py',STAGE/'all_changes.json'])
report={
 'schema':'independent_limit_group_hard_channel_quality_final_review_v1',
 'recorded_UTC':datetime.now(timezone.utc).isoformat(),
 'recommendation':{'bounded_research_change_approved':True,'production_or_trade_model_promotion_reviewed':False,
   'complete_author_working_keep59081_resolved':False,'general_limit_group_coverage_established':False,
   'reason':'A current independently verified limit group can supply typed quality evidence to the hard channel gate without needing a mirror certificate. Native reaction and all current-owner safeguards remain causal. Numerical strength and final neighbor competition remain unchanged.'},
 'scope':'Read-only engine review,62 executable bounded controls, source review and fresh public artifacts. No candidate, runtime, labels, active-state or old-report edits; no heavy pipeline rerun by this reviewer.',
 'implementation_findings':[
   'Only engine/limit_group_admission.py and two level_selection hard-channel call sites differ from the active clock baseline. Existing mirror route keeps priority and behavior; no discovery, full unmasking or strength formula changes.',
   'Consumer requires exact profile/details proof and preparation-audit agreement, current prepared endpoints, independent same-kind stopping group, own ordinary member roles, and real native ordinary reaction from a member. It requires no mirror certificate.',
   'All current-owner verification is performed by mandatory prepare_recovered_limit_profile earlier in native selection. This helper is a downstream typed-evidence consumer, not an independent geometry/certificate checker. Tests cover the actual preparation→consumer route for manual exclusions, additional current foreign owner, orphan owner and stale proof. Standalone forged markers without proof cannot admit a group; arbitrary fully forged proof/audit structures are not cryptographically authenticated.',
   'Own LP1/LP2/chop, formation-chop and continuation contexts cannot supply group support. Existing independent_limit_clock matched-breakout guard is byte-identical to the reviewed baseline; no new unpartitioned attribution route is introduced.',
   'The native constituent reaction may physically precede complete formation, as sourceJun5stop/Jun24confirmation requires. Usable witness waits for max(proof,group,event,context,reaction availability). Market end remains separate, and all new *_index fields rebase correctly.',
   'No numeric strength bonus is added. Existing channel multiplication0.75, spacing and stronger-neighbor ATR postfilter remain. This is a bounded existing proof route, not a universal PN/strong-arrival/continuous-holding definition or an exemption for every separated group.'
 ],
 'actual_target':{
   'price':59081.4,'group_indices':[591,610],'market_reaction_end_index':601,
   'known_index':610,'known_at_UTC':'2026-06-25T00:00:00+00:00',
   'native_witness':witness,'score_before':prior['strength_score'],'score_after':target['strength_score'],
   'reason_before':prior['reasons'],'reason_after':target['reasons'],'working_after':False,
   'stronger_neighbor':target['neighbor_ATR_postfilter'],
   'remaining_source_scope':'S0003 still explicitly keeps a useful weaker59081 limit; this source label was not removed or rewritten. The group-quality channel mismatch is fixed, but final working exclusion remains under the pre-existing one-ATR stronger-neighbor engineering rule. Its numerical cutoff is not an author-issued universal rule, and source ranking58042>59081 alone is not a direct removal label. Do not claim complete working-keep alignment, fabricate an author removal or forcekeep through this change.'},
 'collateral':{'raw_before':687,'raw_after':687,'working_before':20,'working_after':20,
   'changed_scores':[],'changed_raw_profiles':[],'changed_audits':[59081.4],
   'added_working':[],'removed_working':[],'all_other686_audits_exact':True,
   'PN_context_and_attribution_exact':True,'current_author_evaluation_pass':evaluation['passes_all_author_constraints']},
 'test_limits':[
   'Real fixture uses frozen native59081 profile and audit with local/global offset152. GenericH control tests only downstream typed-contract symmetry, not an actualHformation in thoseLbars.',
   'Current fixed run covers one independent-limit proof. Other groups, missing62810Aug13confirmation, broader group discovery and all other assets remain outside this change.',
   'No earliest historical working selection, automatic trade-entry permission, TP/SL outcome or PnL result is established.',
   'Full public execution was performed by root and its immutable output/source bindings were independently checked here; this reviewer ran only bounded controls.'
 ],
 'initial_pending_review':{
   'path':pending_path.relative_to(ROOT).as_posix(),
   'sha256':sha(pending_path),
   'preserved_unchanged_as_history':True,
   'initial_all_checks_passed':pending['all_checks_passed'],
   'supersession':'Initial pending review correctly withheld approval because the public aggregate check compared native Python tuple constraints with JSON lists. Saved PN JSON was already semantically identical. Root corrected the comparator with a JSON roundtrip and reran the public pipeline. Current source bindings and PASS checks in this final review supersede the pending review\'s old public_report/run_public bindings; the historical file itself is not rewritten.',
   'candidate_changed_for_this_comparator_fix':False
 },
 'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),
 'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(bound)},
 'root_mutable_state_bound':False,
}
assert report['all_checks_passed'],[x for x in checks if not x['passed']]
p=OUT/'review.json';p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'all_checks_passed':True,'checks':len(checks),'bindings':len(bound),'sha256':sha(p)}))
