from pathlib import Path
from datetime import datetime, timezone
import json
import hashlib

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
BASE = T/'foundation_roles_resume_20261023'
bindings = {}
def bind(p):
    bindings[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p
def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def passage(name, lines, meaning, limit):
    p = ROOT/name
    content = bind(p).read_text(encoding='utf-8-sig').splitlines()
    return dict(path=name, sha256=bindings[name], line_numbers=lines,
                exact_repository_quotes=[content[i-1] for i in lines],
                authority='primary_lecture_transcript_not_item_summary',
                supported_meaning=meaning, inference_limits=limit)

channel_path=ROOT/'_knowledge_base/manual_reviews/channel_review_20260922/review.json'
strong_path=ROOT/'_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
channel=read(channel_path);strong=read(strong_path)
case=channel['cases'][2];strong_case=strong['levels'][1]
v32=read(T/'author_mar2_noise_20261023/source_preferences_v32.json')
pair=next(x for x in v32['preferences'] if x.get('id')=='P580_59081')
registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
registry_rows=[dict(index=i,id=x['id'],target=x['target'],author_text=x['author_text'],author_source=x['author_source'])
               for i,x in enumerate(registry) if x['id'] in ['LEVEL-J0115','LEVEL-J0117','LEVEL-S0003','LEVEL-S0024']]
journal_path=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
journal=[json.loads(x) for x in journal_path.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
exact_journal=[dict(line=i+1,record=x) for i,x in enumerate(journal)
               if abs(float(x.get('price') or -1)-59081.4)<0.1]
revisions={}
for stage in ['price_consensus_20260923','user_corrections_20260924','spacing_and_rejections_20260924']:
    p=ROOT/'_knowledge_base/manual_reviews'/stage/'review.json';d=read(p)
    revisions[stage]=dict(path=p.relative_to(ROOT).as_posix(),L02=d['levels'][1],
                         retired_prices=[x.get('price_approx') for x in d.get('retired_levels',[])])
working_path=ROOT/'_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json'
working=read(working_path)
chop=read(T/'level_chop_context_20261014/author_instruction.json')
same_chop=read(T/'LP_runtime_guard_20261014/author_instruction.json')
separated=read(T/'separated_holding_rule_20261022/author_reply.json')
general=read(T/'mirror_native_integration_20261023/author_independent_foundations.json')
previous=read(BASE/'limit_source_review/59081.json')
prior_limit=read(BASE/'limit_source_review/review.json')
clock=read(BASE/'clock_review/review.json')
snapshot=read(BASE/'clock_experiment/result/snapshot.json')
raw=read(BASE/'clock_experiment/result/preselection.json')
target=next(x for x in snapshot['selection_audit'] if x['price']==59081.4)
profile=next(x['structure'] for x in raw if x['price']==59081.4)
stronger=next(x for x in snapshot['selection_audit'] if x['price']==58042.6)
for filename in ['level_selection.py','mirror_group_admission.py','independent_limit_clock.py','level_evidence_strength.py']:
    bind(BASE/'candidate_clock/engine'/filename)
quotes=[
 passage('knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md',
         [635,663,683,697],
         'Two actual defended hits establish limit type; precision, contact count and shorter gaps affect relative strength. Separated rebound/return groups remain limits, though weaker than comparable compact groups.',
         'No automatic working admission, minimum3/4bars, maximumgap, universalATR threshold or permanent ban for separated groups.'),
 passage('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0003.md',
         [97,125,133],
         'Visible repeated defense with intervening bars and rebounds supports an actual group; imperfect precision affects quality.',
         'Illustrated price tolerance is not a universal numeric allowance; no mandatory continuous holding or single strong bar.'),
 passage('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',
         [21,27,33,47,69],
         'Current chop blocks trading while historical level and possible future strength remain. Later resolved-side bars or a newly defended limit can change current usability.',
         'Historical chop alone is not permanent deletion. These qualitative examples do not authorize blanket current-chop override or define a numeric recovery detector.'),
 passage('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',
         [643,657,669,691,697],
         'Repeated penetration is chop, not repeated clean confirmation; a later whole bar on one side permits reconsidering/keeping the level for a later return.',
         'Do not recast the June28–July1 bars as LP2 or ordinary clean group contacts. A standalone historical existence certificate cannot bypass current unresolved chop.'),
 passage('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',
         [471,491],
         'An actual stopped movement and later contact/rebound explain the level, rather than numerical proximity alone.',
         'This particular PN example does not make PN or a strong unique origin mandatory for all limit groups; no numerical strength bonus follows.')
]
checks=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
check('exact_59081_case_binding',case['robot_price']==59081.4 and case['bsu_date']=='2026-06-05')
check('case_is_visible_keep_not_bare_existence',case['decision']=='keep_as_weaker_confirmed_level' and case['keep_visible'])
check('keep_is_not_final_inflection',case['expected_inflection'] is False and case['expected_inflection_applies_after']=='2026-06-30')
check('author_actual_stop_and_later_limit',strong_case['touches']==[{'date':'2026-06-05','role':'strong_short_stop_bsu'},{'date':'2026-06-24','role':'limit_touch'}])
check('all_four_registry_sources_bound',len(registry_rows)==4)
check('preserved_reviews_not_claimed_verbatim_chat',all(x['author_text']['verified_verbatim_chat'] is False for x in registry_rows))
check('journal_exact_only_manual_add_and_bar_rejection',len(exact_journal)==2 and [x['line'] for x in exact_journal]==[115,117])
check('J117_actual_bar_is_june6_not_june5',exact_journal[1]['record']['bar_open_time_ms']==1780704000000)
check('all_later_review_revisions_keep_L02',all(x['L02']['price_approx']==59081 and 59081 not in x['retired_prices'] for x in revisions.values()))
check('working31_remaining_is_not_new_approval',working['remaining_robot_levels'][1]['price']==59081.4 and working['interpretation']['remaining_levels_are_not_explicitly_approved'])
check('pair_is_relative_strength_not_binary_invalidity',pair['relation_scope']=='comparative_strength_and_final_inflection' and 'Use ranking, not a binary invalid-level label for59081.' in pair['constraints'])
check('oct14_quote_not_level_removal',chop['verbatim']==same_chop['verbatim'] and 'это не ложный пробой, а распил' in chop['verbatim'])
check('frozen_prior_source_and_clock_reviews_pass',previous['all_checks_passed'] and prior_limit['all_checks_passed'] and clock['all_checks_passed'])
check('actual_current_rejection_is_channel',target['decision']=='rejected' and target['reasons']==['weak_channel_interior'])
check('own_current_chop_not_claimed',profile['currently_chopped'] is False and profile['channels']==[])
check('current_exact_group_ordinary_stops',target['origin_evidence']['separated_stopping_group']['indices']==[591,610] and target['origin_evidence']['separated_stopping_group']['independent_stopping_contexts_verified'])
check('reaction_before_proof_but_available_at_proof',target['reaction_episodes'][0]['end_index']==601 and target['reaction_episodes'][0]['best']['known_index']==610)
check('current_proof_and_owner_clock_guard_pass',target['independent_limit_clock_audit']['permitted'] and target['independent_limit_clock_audit']['indices']==[591,610])
check('relative_strength_still_weaker',stronger['strength_score']>target['strength_score'])
check('all_bound_sources_stable',all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in bindings.items()))
report={
 'schema':'independent_59081_limit_group_quality_source_scope_v1',
 'recorded_UTC':datetime.now(timezone.utc).isoformat(),
 'scope':'Source and unchanged-baseline audit only. Writes limited to this new source_review folder. No candidate, labels, historical reports or active-state edits; implementation still requires independent testing.',
 'conclusion':{
   'source_preserves_useful_weaker_limit_visible_keep':True,
   'source_is_more_than_bare_existence':True,
   'exact_later_removal_found':False,
   'current_hard_channel_refusal_requires_quality_review':True,
   'repeat_author_keep_question_needed':False,
   'unconditional_working_inclusion_at_every_future_asof':False,
   'new_universal_numeric_rule':None,
   'interpretation':'S0003 explicitly preserves the useful weaker line and visibility; it is not adequately represented by raw existence alone. S0024 confirms its actual stop and later same-kind limit confirmation. The current hard channel refusal is therefore a material unclosed source-alignment issue. However, this does not license a price-specific forced keep, superiority over58042, automatic trade entry, ignoring independently justified current chop or bypassing final neighbor competition.'},
 'author_evidence':{
   'S0003':{'path':channel_path.relative_to(ROOT).as_posix(),'json_pointer':'/cases/2','record':case,'provenance':'Exact preserved structured summary; original chat is not available verbatim in this record.'},
   'S0024':{'path':strong_path.relative_to(ROOT).as_posix(),'json_pointer':'/levels/1','record':strong_case,'provenance':'Exact preserved structured summary, not a new verbatim author quote.'},
   'registry_records':registry_rows,
   'exact_price_journal_records':exact_journal,
   'P580_59081':pair,
   'later_review_revisions':revisions,
   'working31':{'path':working_path.relative_to(ROOT).as_posix(),'remaining_record':working['remaining_robot_levels'][1],'interpretation':working['interpretation'],'meaning':'Absence of deletion in this review; explicitly not a new approval.'},
   'direct_Oct14_chop_quote':chop['verbatim'],
   'direct_revoked_continuous_holding':separated.get('verbatim'),
   'direct_independent_foundations':general.get('quote')},
 'primary_passages':quotes,
 'current_native_gap':{
   'baseline':'foundation_roles_resume_20261023/candidate_clock and clock_experiment/result',
   'price':59081.4,'origin_global_index':591,'group_indices':[591,610],
   'decision':target['decision'],'reasons':target['reasons'],'strength_score':target['strength_score'],
   'channel_context':target['channel_context'],
   'own_currently_chopped':profile['currently_chopped'],'own_channels':profile['channels'],
   'ordinary_reaction':target['reaction_episodes'][0],
   'independent_limit_clock_audit':target['independent_limit_clock_audit'],
   'stronger_58042_score':stronger['strength_score'],
   'mechanism':'Hard-channel group support currently requires an independently verified MIRROR certificate.59081 has an independently verified same-kind LIMIT proof, separated ordinary stopping group and real ordinary reaction but no mirror certificate. The group-quality route is therefore type-restricted. A looser any-group exemption is not established by these sources.',
   'availability':'Actual Jun5→Jun15 movement can reinforce the completed Jun5/Jun24 group only after Jun24 close (Jun25 00UTC). Requiring every reaction to begin after group completion would discard this specifically supported earlier constituent stop. No early historical selection is claimed.'},
 'bounded_plan_assessment':{
   'source_compatible_for_experiment':True,
   'candidate_activation_approved_here':False,
   'proposed_scope':'Only independently validated existing-limit proof with current all-owner preparation, exact own ordinary stopping group and actual native ordinary reaction from a group member; provide typed evidence for hard weak_channel_interior review only.',
   'engineering_conjunction_not_author_formula':True,
   'retain':['existing0.75channel penalty','all original numerical scores and spacing/neighbor comparisons','current ownLP/chop roles','foreignPN context','legacy matched-breakout attribution guard','source58042>59081 ranking'],
   'not_authorized':['bypass for every group','requiremirror for all quality','newPN/strong-arrival/continuous-hold universal requirement','reaction/bodynumericbonus','transferring nearby labels','hardcoded59081orJun5/Jun24','automaticearlyhistoricalworkingavailability','forcing selected59081 if an independently justified later selector rejects it']},
 'guard_expectations':[
   'Absent/stale/mismatched proof, wrong quote/kind/origin, missing or extra current owner, manual exclusion or orphan provenance must refuse reinforcement.',
   'Every cited group member must remain an exact own ordinary event with independent native stopping context; ownLP1/LP2/chop, continuation/formation-chop credit and foreign breakout displacement cannot supply the ordinary witness.',
   'The new evidence must consume existing native reaction episodes rather than recompute unmasked geometry or sum separate rebounds as one continuous departure.',
   'Known=max(group completion,current proof,contact/context,reaction availability), after all required bar closes; preserve actual reaction end separately and rebase every new index field.',
   'Existing current chop/rejection controls, relative58042 ranking, negatives and both hard-channel call sites require collateral verification; broad any-separated-group exemption is not supported.',
   'Selection can still fail an independently justified final neighbor or other quality filter; report the actual native reason, never call weak_channel_interior a spacing rejection.',
   'No source clarification is needed for existing59081 keep, Jun5 stop, Jun24 confirmation, Jun6 noncontact or Jun30/July1 chop. A genuinely new role/date ambiguity would need its own bounded evidence first.'
 ],
 'numeric_authority':'All existing ATR thresholds,10-bar reaction horizon,channel multiplier0.75,score/spacing thresholds and conjunctive proof requirements are engineering choices. The quoted primary two-hit statement defines limit type; it is not an unconditional two-contact working-selection rule.',
 'search_limit':'Exact target fields of all246journal rows and385registry rows, currentv32, named later preserved reviews and direct author-instruction files were inspected. Substring matches inside another price\'s marker/evidence do not transfer labels. No claim of an exhaustive unseen original chat archive.',
 'checks':checks,'all_checks_passed':all(x['passed'] for x in checks),'source_hashes':bindings,
 'old_reports_immutable':True,'engine_or_state_modified':False
}
assert report['all_checks_passed'],[x for x in checks if not x['passed']]
p=OUT/'review.json';p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'all_checks_passed':True,'checks':len(checks),'bindings':len(bindings),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
