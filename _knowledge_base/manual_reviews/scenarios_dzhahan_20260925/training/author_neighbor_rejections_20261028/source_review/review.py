"""Read-only interpretation of J46/J53 proximity rejection and existing ATR scope."""
from pathlib import Path
import hashlib
import json
import math

ROOT=Path(r'C:/Projects/bot_treiding/botArtjahan')
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT=Path(__file__).resolve().parent
HASHES={}

def bind(p):
    p=Path(p);HASHES[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p

def read(p):return json.loads(bind(p).read_text(encoding='utf-8'))

reply=read(OUT.parent/'author_reply.json')
confirmation=read(T/'author_one_ATR_spacing_20261026/author_confirmation.json')
v33=read(T/'author_one_ATR_spacing_20261026/source_preferences_v33.json')
snapshot=read(T/'foundation_quality_20261027/result/snapshot.json')
raw=read(T/'foundation_quality_20261027/result/preselection.json')
working=read(T/'foundation_quality_20261027/result/working_selection.json')
registry=read(T/'author_correction_kb_alignment_20261007/levels/correction_registry.json')
journal=[json.loads(s) for s in bind(ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text(encoding='utf-8').splitlines()]
prior_J53=read(T/'bar_quality_review_20261027/source_review/report.json')
rule=v33['author_asset_spacing_rules'][0]
atr_metadata=next(a['neighbor_ATR_postfilter'] for a in snapshot['selection_audit'] if a.get('neighbor_ATR_postfilter'))
atr=atr_metadata['author_ATR']
targets=[]
for price,journal_number in [(114710.0,46),(88560.1,53)]:
    audit=next(a for a in snapshot['selection_audit'] if a['price']==price)
    profile=next(p for p in raw if p['price']==price)
    reg=next(x for x in registry if x['id']==f'LEVEL-J{journal_number:04d}')
    peers=[]
    for level in sorted((p for p in working['selection'] if p['price']!=price),key=lambda p:abs(p['price']-price))[:3]:
        peer_audit=next(a for a in snapshot['selection_audit'] if a['price']==level['price'])
        gap=abs(price-level['price'])
        peers.append(dict(price=level['price'],technical_origin_time=level['bsu_time'],absolute_gap=gap,
            current_author_D1_ATR_gap=gap/atr,below_existing_one_ATR=gap<atr,
            native_working_score=peer_audit['strength_score'],
            author_named_as_competitor=False))
    targets.append(dict(price=price,technical_origin_time=audit['bsu_time'],kind=profile['structure']['kind'],
        old_journal_line=journal_number,old_journal_record=journal[journal_number-1],
        registry_author_text=reg['author_text'],registry_superseded_by=reg['superseded_by'],
        current_native_decision=audit['decision'],current_native_reasons=audit['reasons'],
        current_native_score=audit['strength_score'],nearest_current_working_lines=peers,
        origin_ATR_for_contrast_only=profile['structure']['atr_at_bsu'],
        using_origin_ATR_as_selection_cutoff_authorized=False,
        exact_new_author_working_selection=False,geometric_existence_rejection_inferred=False,
        type_or_contact_role_rejection_inferred=False,
        named_competitor_found_in_reviewed_exact_sources=False))

primary=[]
for rel,first,last,meaning in [
 ('knowledge/catalog/lectures/012cef9f72cc8aa7b7279d8feafdee46645fda1f0b752fbde79a742651fc0920/source_unit-0001.md',377,469,
  'Both nearby levels exist. Under one calculated daily ATR, directional trade room can favour the upper line for long or lower for short. No BTC J46/J53 competitor or historical ATR reference is named.'),
 ('knowledge/catalog/lectures/0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',473,503,
  'A stronger confirmed PN boundary may be preferable to a nearby local line, while the local line still exists and can be traded. Context-specific selection is distinct from geometric existence.'),
]:
    p=bind(ROOT/rel);primary.append(dict(path=rel,line_start=first,line_end=last,
        text='\n'.join(p.read_text(encoding='utf-8').splitlines()[first-1:last]),scope=meaning))

checks={
 'new_direct_quote_matches_received_answer':reply['verbatim']=='25 июля 2025 исключаем т.к. уровень находится близко к другому уровню, 2 апреля 2025 - исключаем по той же причине',
 'both_exact_working_rejections_confirmed':{(d['price'],d['bsu_date'],d['wick'],d['working_selection']) for d in reply['decisions']}=={(114710.0,'2025-07-25','L',False),(88560.1,'2025-04-02','H',False)},
 'new_answer_does_not_name_competitor':reply['stronger_neighbor_named'] is False,
 'new_answer_does_not_name_ATR_reference':reply['ATR_reference_date_specified'] is False,
 'new_answer_does_not_change_threshold':reply['numeric_threshold_changed'] is False,
 'new_answer_does_not_reject_geometry_or_roles':reply['geometric_existence_rejected'] is False and reply['contact_roles_relabelled'] is False,
 'prior_general_one_ATR_explicitly_confirmed':confirmation['status']=='explicit_author_confirmation' and 'ближе чем 1 АТР' in confirmation['verbatim'],
 'existing_rule_one_daily_ATR_strict_weaker':rule['threshold_ATR']==1.0 and rule['comparison']=='strictly_less_than' and rule['action']=='exclude_strictly_weaker_neighbor',
 'existing_ATR_math_unchanged':rule['ATR_calculation_changed'] is False and rule['strength_formula_changed'] is False,
 'saved_current_ATR_matches':math.isclose(atr,1370.58,abs_tol=1e-8),
 'baseline_count_and_clock_match':len(raw)==687 and len(working['selection'])==20 and working['as_of_ms']==snapshot['as_of_ms'],
 'no_other_current_working_line_below_one_ATR_for_either_target':all(not p['below_existing_one_ATR'] for t in targets for p in t['nearest_current_working_lines']),
 'old_reviews_were_inflection_and_without_notes':all(t['old_journal_record']['review_mode']=='inflection' and t['old_journal_record']['note']=='' for t in targets),
 'old_J53_specific_missing_explanation_preserved_as_history':prior_J53['exact_record']['id']=='LEVEL-J0053',
}
bind(Path(__file__))
report=dict(schema='J46_J53_neighbor_rejection_source_scope_v1',all_checks_passed=all(checks.values()),checks=checks,
 conclusion='Both current working exclusions are now explicit. Proximity is the clarified reason; it does not reject existence, level type, ordinary contacts or all LP-tail reactions. The already confirmed one-D1-ATR rule remains authoritative, but its saved current-cutoff implementation does not numerically explain these two decisions without an unnamed competitor or a different, unspecified evaluation context.',
 direct_answer=reply,previous_one_ATR_confirmation=confirmation,
 current_reference_scale=dict(value=atr,metadata=atr_metadata,
    inherited_metadata_authority_note='The saved metadata universal_author_numeric_rule=false is historical implementation wording. It does not override the later explicit Oct26 confirmation.'),
 target_comparisons=targets,primary_KB=primary,
 semantic_scope=dict(working_exclusion_confirmed=True,geometric_existence_rejection_inferred=False,
    old_inflection_scope_resolved_for_current_working_selection=True,
    universal_all_types_existence_ban=False,eternal_price_blacklist=False,
    close_neighbor_cause_is_not_LP_or_reaction_attribution_cause=True,
    changing_ATR_date_to_fit_answer_allowed=False,reviving_3_5_percent_allowed=False,
    numerical_equality_or_tie_rules_changed=False),
 applicability=dict(formal_one_ATR_rule_can_remain_in_engine=True,
    these_two_rejections_reproduced_by_current_one_ATR_alone=False,
    author_named_pairwise_target_available=False,
    origin_ATR_not_substituted=True,nearest_native_neighbor_not_assigned_to_author=True),
 clarification=dict(needed_to_generalize_the_cause=True,already_answered='Exclude both reviewed lines from the current working set.',
    remaining='Which competing line is intended for each case, and is proximity judged at the present closed-history cutoff or another named historical market context?',
    proposed_question='Какие именно соседние уровни вы имеете в виду для 114710 от 25 июля и 88560,1 от 2 апреля? Для сравнения брать дневной ATR на последнем закрытом баре показанного графика или ATR какого-то конкретного участка?',
    question_sent_by_this_agent=False),
 scope=dict(read_only=True,PN_or_selector_replay=False,engine_state_old_stages_unchanged=True,
    source_search='Exact new reply; Oct26 confirmed spacing instruction; exactJ46/J53 journal and registry; prior boundedJ53 source history; two original lecture contexts; saved active687/20 audit.',
    not_exhaustive_all_corpus=True),source_hashes=HASHES)
assert report['all_checks_passed'],checks
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=True,checks=len(checks),source_hashes=len(HASHES),report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest()),ensure_ascii=False))
