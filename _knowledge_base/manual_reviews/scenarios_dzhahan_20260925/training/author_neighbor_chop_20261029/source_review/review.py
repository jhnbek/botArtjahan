"""Read-only source scope: chopped63770 and author-prioritized90025 versus88560.1."""
from pathlib import Path
import hashlib
import json
import math

ROOT=Path(r'C:/Projects/bot_treiding/botArtjahan')
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT=Path(__file__).resolve().parent
HASHES={}

def bind(path):
    p=Path(path);HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p

def read(path):return json.loads(bind(path).read_text(encoding='utf-8'))

reply=read(OUT.parent/'author_reply.json')
year_confirmation=read(OUT.parent/'period_confirmation.json')
period_quote=next((year_confirmation[k] for k in ['verbatim','exact_user_answer','quote','answer'] if k in year_confirmation),None)
source90025=read(T/'author_90025_review_20261019/author_reply.json')
separated=read(T/'separated_holding_rule_20261022/author_reply.json')
mirror_group=read(T/'author_71805_mirror_20261023/author_reply.json')
source_limit=read(T/'confirmed_limit_strength_20261019/author_reply.json')
spacing=read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
snapshot=read(T/'foundation_quality_20261027/result/snapshot.json')
raw=read(T/'foundation_quality_20261027/result/preselection.json')
bars=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars'][:snapshot['closed_D1_count']]

primary=[]
for h,u,first,last,meaning in [
 ('d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf','0001',197,221,
  'Repeated chop does not erase a level. Tradability is withheld until a bar stops chopping and confirms it; this does not define a lifetime crossing-count veto.'),
 ('83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37','0003',231,245,
  'Two individually plausible false breakouts can form overall chop. A fully separated non-piercing bar can make a subsequent retest meaningful again.'),
 ('59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4','0002',267,287,
  'The entire picture and later repeated rejection/holding matter despite earlier chop. Old chop is not permanent deletion.'),
 ('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7','0001',651,697,
  'Two contacts establish limit type; repeated precise holding strengthens it. Separated returns still form a limit. The later direct author instruction removes mandatory continuity; no universal numeric strength weight follows.'),
]:
    p=bind(ROOT/f'knowledge/catalog/lectures/{h}/source_unit-{u}.md')
    primary.append(dict(path=p.relative_to(ROOT).as_posix(),line_start=first,line_end=last,
        context='\n'.join(p.read_text(encoding='utf-8').splitlines()[first-1:last]),bounded_meaning=meaning))

audits={price:next(a for a in snapshot['selection_audit'] if a['price']==price) for price in [63770.0,90025.0,88560.1]}
def clock(index):
    return dict(full_bar_ordinal=index,date_UTC=bars[index]['open_time'][:10],closed_at_ms=bars[index]['open_time_ms']+86400000)

facts=[]
for price,a in audits.items():
    p=next(x for x in raw if x['price']==price)
    facts.append(dict(price=price,technical_coordinate_date=a['bsu_time'][:10],native_decision=a['decision'],
        native_score=a['strength_score'],origin_evidence=a['origin_evidence'],
        reaction_episodes=a['reaction_episodes'],stopping_contacts=a['stopping_contacts'],
        independent_held_limit_basis=a.get('independent_held_limit_basis'),interaction_chopping=a['interaction_chopping'],
        native_precise_contact_count=p['structure']['precise_contact_count'],
        type_confluence=a['type_confluence'],
        episode_clocks=[dict(contact=clock(e['best']['index']),proof_available=clock(e['best']['known_index'])) for e in a['reaction_episodes']]))

a637=audits[63770.0];a900=audits[90025.0];a885=audits[88560.1]
late637=next(c for c in a637['stopping_contacts'] if c['index']==649)
fresh900=next(c for c in a900['stopping_contacts'] if c['index']==447)
atr=next(a['neighbor_ATR_postfilter']['author_ATR'] for a in snapshot['selection_audit'] if a.get('neighbor_ATR_postfilter'))
checks={
 'direct63770_working_exclusion':reply['working_exclusion']['price']==63770.0 and reply['working_exclusion']['working_selection'] is False,
 'direct_only90025_comparator':reply['neighbour_resolution']['excluded_price']==88560.1 and reply['neighbour_resolution']['retained_comparison_price']==90025.0 and reply['neighbour_resolution']['compare_only_this_neighbour'] is True,
 'geometric_existence_not_rejected':reply['working_exclusion']['geometric_existence_rejected'] is False,
 'ordinary_contact_labels_not_changed':reply['working_exclusion']['ordinary_contact_labels_changed'] is False,
 'explicit_year_confirmation_is2026':isinstance(period_quote,str) and '2026' in period_quote,
 'original_written2025_preserved':reply['author_written_period']['start']=='2025-06-04' and reply['author_written_period']['end']=='2025-08-17',
 'no_new_numeric_spacing_or_ATR_formula':reply['new_spacing_threshold_supplied'] is False and reply['new_ATR_formula_or_reference_date_supplied'] is False,
 'native63770_only_scored_episode_is_Feb23':len(a637['reaction_episodes'])==1 and a637['reaction_episodes'][0]['best']['index']==489 and clock(489)['date_UTC']=='2026-02-23',
 'native63770_Aug2_has_no_stop_basis':late637['basis'] is None and a637['origin_evidence']['own_reactions']==[],
 'native90025_has_prior_group_before_fresh_contact':a900['origin_evidence']['dense_group']['known_index']==403 and 403<447,
 'native90025_fresh_retest_keeps_chop_and_separation':fresh900['fresh_retest_after_chop']['last_chop_index']==444 and fresh900['fresh_retest_after_chop']['full_separation_indices']==[445,446],
 'native_score_order_disagrees_with_author_working_precedence':a900['strength_score']<a885['strength_score'],
 'lifetime_chop_fraction_not_a_discriminating_threshold':a637['interaction_chopping']['fraction']<a900['interaction_chopping']['fraction'],
 'continuity_still_explicitly_revoked':separated['interpretation']['continuous_holding_requirement_revoked'] is True,
 'single_formative_bar_still_not_required':mirror_group['interpretation']['single_formative_bar_required'] is False,
}
bind(Path(__file__))
report=dict(schema='neighbor_and_chop_quality_source_scope_v1',all_checks_passed=all(checks.values()),checks=checks,
 direct_source=reply,period_confirmation=year_confirmation,
 period_resolution=dict(effective_start='2026-06-04',effective_end='2026-08-17',
    based_on_explicit_author_correction=True,original2025_quote_unchanged=True,
    original_reply_pending_flag_is_historical=True,root_period_check_not_reperformed=True),
 primary_contexts=primary,previous_direct_answers=dict(accepted90025=source90025,separated_holding=separated,
    mirror_group_without_unique_BSU=mirror_group,limit_confirmation_context=source_limit,one_ATR=spacing),
 native_facts=facts,
 interpretation63770=dict(working_selection=False,geometric_existence=None,ordinary_contacts_unchanged=True,
    no_blanket_rejection_of_mirror_or_separated_groups=True,
    reason='Reviewed strong repeated chop and lack of meaningful reaction; the later mirror geometry alone does not establish current working quality.',
    engineering_gap='Saved working evidence reuses the Feb23–25 reaction/held pair while Aug2 own stopping basis is absent and later interactions include chop. Historical existence support and renewed working-quality support are not separated consistently in this admission path.',
    qualitative_next_check='Observe whether independent ordinary stopping/holding and reaction have been re-established after the relevant chop phase, with their causal clocks. Preserve the historical group and allow future renewal.',
    not_authorized=['Reject every old group after any chop.','Require continuous holding or one strong formative bar.','Choose a new lifetime crossing fraction threshold.','Treat every range overlap as a canonical chop event.','Erase earlier actual reaction geometry because the author describes no useful reaction in the reviewed later interval.']),
 pair90025_over88560=dict(author_working_precedence_confirmed=True,
    evidence_authority='Oct29 names only90025 as comparator for excluded88560.1; Oct19 independently accepted the Nov27–29 andJan12 group.',
    native_evidence=dict(prior_group_known=clock(403),fresh_contact=clock(447),fresh_reaction_known=clock(449),
        former_chop=[clock(i) for i in [443,444]],full_separation=[clock(i) for i in [445,446]],
        reaction_ATR=a900['reaction_episodes'][0]['best']['distance_atr'],
        current_score90025=a900['strength_score'],current_score88560=a885['strength_score'],
        score_difference=a885['strength_score']-a900['strength_score'],
        absolute_gap=90025.0-88560.1,current_author_D1_ATR=atr,current_gap_ATR=(90025.0-88560.1)/atr),
    bounded_inference='The reviewed multi-day held foundation followed by an independent fresh retest is concrete evidence for assessing preference. Direct author precedence is stronger supervision than this current heuristic score; it is not itself a runtime price whitelist.',
    limits=['No new1.0688ATR cutoff is supplied.','No mandate that every limit group outranks every long-tail level.','No universal switch from native score to contact count.','No blanket denial of long LP-tail existence or own ordinary mirror confirmation.','Any general comparator must be tested against other accepted groups and roles; this audit changes no weights.']),
 scope=dict(read_only=True,selector_or_PN_replay=False,old_artifacts_or_engine_or_state_changed=False,
    source_subset='Four original lecture contexts plus five prior direct author answers and current native records.',
    source_inventory_not_exhaustive=True,author_question_sent_by_this_agent=False),
 source_hashes=HASHES)
assert report['all_checks_passed'],checks
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=True,checks=len(checks),source_hashes=len(HASHES),report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()),ensure_ascii=False))
