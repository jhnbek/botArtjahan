"""Source-only supersession review; never edits preferences, candidate or state."""
from pathlib import Path
import hashlib
import json
import re

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=OUT.parents[5]
bindings={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):bindings[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8'))
def passage(h,u,a,b,quote,scope):
    p=ROOT/'knowledge/catalog/lectures'/h/f'source_unit-{u:04}.md'
    lines=bind(p).read_text(encoding='utf-8').splitlines()
    assert quote in '\n'.join(lines[a-1:b])
    return dict(path=p.relative_to(ROOT).as_posix(),line_start=a,line_end=b,quote=quote,scope=scope)

reply=read(STAGE/'author_reply.json')
quote=next((reply[k] for k in ['verbatim','quote','exact_user_answer','exact_user_message','exact_text'] if isinstance(reply.get(k),str)),None)
assert quote,'Direct author quote field must be explicit'
normalized=re.sub(r'\s+','',quote)
v36=read(T/'author_neighbor_chop_20261029/source_preferences_v36.json')
v37=read(STAGE/'source_preferences_v37.json')
old=next(x for x in v36['author_manual_working_level_reviews'] if x['id']=='A20261019_WINTER_MANUAL90025')
j53=next(x for x in v36['author_scoped_origin_selection_reviews'] if x['id']=='J0053_APR02_88560_WORKING_REJECTION_RESTORED')
current=v37['author_manual_working_level_reviews'][0]
new_origin=next(x for x in v37['author_scoped_origin_selection_reviews'] if x['id']=='A20261029_89828_NOV11_EXACT_WORKING_ORIGIN')
new_j53=next(x for x in v37['author_scoped_origin_selection_reviews'] if x['id']==j53['id'])
area=v37['author_historical_PN_area_reviews'][0]
allowed_changed={'sources','parent_binding','version_note','author_manual_working_level_reviews',
    'author_scoped_origin_selection_reviews','superseded_author_manual_working_level_reviews',
    'author_historical_PN_area_reviews','v37_extension'}
changed_top_fields=[k for k in set(v36)|set(v37) if v36.get(k)!=v37.get(k)]
old_scoped={x['id']:x for x in v36['author_scoped_origin_selection_reviews']}
new_scoped={x['id']:x for x in v37['author_scoped_origin_selection_reviews']}
direct_source=v37['sources'][reply['id']]
question_path=bind(ROOT/reply['source_question'])
prior_group=read(T/'author_90025_review_20261019/author_reply.json')
prior_neighbor=read(T/'author_neighbor_chop_20261029/author_reply.json')
group_policy=read(T/'mirror_native_integration_20261023/author_independent_foundations.json')
separated=read(T/'separated_holding_rule_20261022/author_reply.json')
market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
bars=market['bars']
anchor_index,anchor=next((i,b) for i,b in enumerate(bars) if b['open_time'][:10]=='2024-11-11')
dates=['2025-11-27','2025-11-28','2025-11-29','2025-11-30','2026-01-10','2026-01-11','2026-01-12']
contacts=[]
for date in dates:
    i,b=next((i,b) for i,b in enumerate(bars) if b['open_time'][:10]==date)
    contacts.append(dict(date=date,full_bar_ordinal=i,OHLC={k:b[k] for k in ['open','high','low','close']},
        low_gap_to89828=b['low']-89828.0,low_equals89828=b['low']==89828.0,
        scope='Descriptive observed geometry only. No new ordinary/LP/chop label or tolerance inferred.'))

primary=[
    passage('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290',1,39,87,
        'это усиливающий фактор любого уровня',
        'Historical recurrence and later confirmation can reinforce any type; PN, mirror and limit each have distinct strength factors. The passage does not supply a universal additive score or require all types together.'),
    passage('21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290',1,579,609,
        'было движение, которое именно у этого уровня остановилось',
        'The actual stop at an already recognized line is reinforcement. Consolidation is discussed as accumulation, with present trading and future confirmation distinguished. No automatic credit to every nearby wick or every large later move follows.'),
    passage('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7',1,393,409,
        'этот бар такой пролетный',
        'Explicit counterexample to a PN-only rank: a large PN bar can be a transit bar while the meaningful subsequent struggle occurs elsewhere. The whole situation, not the bar label alone, matters.'),
    passage('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7',1,649,697,
        'Но это тоже лимит',
        'Precise repeated holds and rebounds are quality evidence; separated contacts still form a limit. The later direct author revocation means continuity cannot become a mandatory condition.'),
    passage('0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b',1,481,503,
        'его основа это паранормальный бар, и у него есть подтверждение',
        'A confirmed PN foundation is preferred over a particular nearby local line. The same passage permits a good local level; this is not an absolute PN-over-other-types order.'),
    passage('c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7',1,115,127,
        'это является подтверждением уровня',
        'A specifically demonstrated near miss may confirm an already established line. It supports a separate contextual near-region witness, not changing a numeric ordinary-contact threshold to fit this case.'),
    passage('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8',3,37,57,
        'Может быть незначительное расхождение в цене',
        'Mirror geometry may allow a small difference, but this excerpt supplies no numerical matching policy for the present197/240-dollar gaps. It cannot alone authorize recoding these bars as native ordinary contacts.')
]

supersession=[
    dict(json_pointer='/author_manual_working_level_reviews/0',old_id=old['id'],
        action='Supersede active90025 manual target with the new89828 target and explicit Nov11 price anchor; retain the old record/source verbatim in superseded history.',
        active_fields=['author_price','price_semantics','observed_origin_identity','contextual_working_price_target.preferred_manual_price','evaluation_contract.positive_target_scope'],
        warning='Do not retain90025 as an additional mandatory target and do not create a new binary negative90025 label merely from this correction.'),
    dict(json_pointer='/author_scoped_origin_selection_reviews/9',old_id=j53['id'],
        action='Preserve J53 working_selection=false and its exact Apr2 identity. Update the CURRENT intended rival to89828 using the correction source; retain prior90025 attribution as superseded history.',
        warning='Geometric existence/type/contact roles of88560.1 are not rejected. No runtime quote blacklist.'),
    dict(json_pointer='/author_manual_working_level_reviews/0/confirmations',
        action='Preserve old named Nov27–29/Jan12 confirmations and earlier Nov30/Jan11 source roles separately. Add the new10–12 consolidation/rebound context with January2026 marked contextual inference.',
        warning='Do not copy old own-line ordinary/LP/chop classifications onto89828 and do not relabel these prices as exact touches89828.'),
    dict(json_pointer='/author_manual_working_level_reviews/0/source_records',
        action='Leave captured J108/J149/J150 and their quoted prices unchanged; annotate supersession outside those historical records.'),
    dict(json_pointer='/author_manual_working_level_reviews/0/inherited_channel_context',
        action='Keep historical C05 lower90025/C06 upper90025 verbatim. A new derived current channel view may carry the correction and provenance but cannot silently claim the old source literally said89828.',
        warning='Changing the line coordinate requires a fresh geometric/contact evaluation; source-level price correction is not a proof that all old channel calculations remain equivalent.'),
    dict(json_pointer='/v36_extension/neighbour88560_resolved',
        action='Do not edit frozenv36. In the next preferences version, explicitly supersede the old90025 rival summary and any CURRENT evaluation descriptions. Immutable source quotes remain unchanged.'),
    dict(json_pointer='/author_manual_working_level_reviews/0/contextual_working_price_target/compared_robot_origins',
        action='Preserve90599.9/90589.8 as historical compared alternatives without inventing fresh exact-origin negative labels. The corrected intended working line is89828.')
]

checks=dict(
    direct_correction_mentions_both_prices='90025' in normalized and '89828' in normalized,
    direct_anchor_year_and_date='11ноября2024' in normalized,
    direct_better_rebound_and_PN='отбивается' in quote and 'пн' in quote.lower(),
    OHLC_anchor_exact=anchor_index==20 and anchor['high']==89828.0,
    old_target_was_manual90025=old['author_price']==90025.0 and old['working_selection'] is True,
    old_target_did_not_assign_unique_BSU=old['fixed_BSU_assigned'] is False,
    old_J53_exclusion_and_neighbor=j53['working_selection'] is False and j53['exact_rival_price']==90025.0,
    earlier_confirmations_retained=len(old['confirmations'])==4 and len(old['earlier_confirmations_retained'])==6,
    late_listed_lows_not_exact89828=all(not r['low_equals89828'] for r in contacts),
    Jan_month_is_contextual_inference='январ' not in quote.lower() and '12 января 2026' in prior_group['exact_user_answer'],
    no_mandatory_single_origin_policy_preserved=group_policy['interpretation']['mandatory_single_strong_formative_bar'] is False,
    no_mandatory_continuity_preserved=separated['interpretation']['continuous_holding_requirement_revoked'] is True,
    prior_neighbor_source_preserved=prior_neighbor['neighbour_resolution']['retained_comparison_price']==90025,
    primary_passages_verified=len(primary)==7,
    v37_only_intended_top_fields_changed=set(changed_top_fields)<=allowed_changed,
    v37_one_active_manual_target_corrected=len(v37['author_manual_working_level_reviews'])==1 and current['author_price']==89828.0 and current['working_selection'] is True,
    v37_old_manual_record_archived_exactly=any(x.get('record')==old for x in v37['superseded_author_manual_working_level_reviews']),
    v37_source_registry_old_records_unchanged=all(v37['sources'].get(k)==v for k,v in v36['sources'].items()),
    v37_J108_J149_J150_source_records_unchanged=current['source_records']==old['source_records'],
    v37_C05_C06_source_records_unchanged=current['inherited_channel_context']==old['inherited_channel_context'],
    v37_earlier_confirmation_records_unchanged=current['earlier_confirmations_retained']==old['earlier_confirmations_retained'],
    v37_old_confirmation_dates_preserved_without_exact_touch_claim=[x['date'] for x in current['confirmations']]==[x['date'] for x in old['confirmations']] and all(x['exact_touch_to_new_price_asserted'] is False and x['geometry_requires_recalculation_at_new_price'] is True for x in current['confirmations']),
    v37_exact_origin_required_separately=new_origin['price']==89828.0 and new_origin['bsu_date']=='2024-11-11' and new_origin['wick']=='H' and new_origin['working_selection'] is True and current['exact_origin_review_id']==new_origin['id'],
    v37_origin_bound_to_actual_High=new_origin['observed_origin_identity']==reply['explicit_price_anchor'],
    v37_J53_working_exclusion_geometry_scope_preserved=all(new_j53[k]==j53[k] for k in ['price','bsu_date','wick','working_selection','existence','existence_supervised','observed_origin_identity','raw_candidate_deletion_authorized']),
    v37_J53_only_current_rival_corrected=new_j53['exact_rival_price']==89828.0 and new_j53['previous_rival_price']==90025.0 and new_j53['latest_author_source_id']==reply['id'],
    v37_other_scoped_reviews_exactly_preserved=all(new_scoped.get(k)==v for k,v in old_scoped.items() if k!=j53['id']),
    v37_no_new_binary90025_negative=v37['v37_extension']['old90025_not_new_unconditional_negative'] is True and not any(x.get('price')==90025 and x.get('working_selection') is False for x in v37['author_scoped_origin_selection_reviews']),
    v37_price_component_does_not_deny_named_anchor=current['fixed_BSU_assigned'] is False and current['component_does_not_deny_author_assigned_anchor'] is True and new_origin['author_explicit_price_anchor_assigned'] is True,
    v37_typed_area_does_not_create_native_touches=all(area[k] is False for k in ['exact_touch_count_increment_authorized','ordinary_event_reclassification_authorized','blanket_PN_over_limit_priority','general_detector_complete']),
    v37_January_month_explicitly_inferred=area['contextual_date_interpretation']['month_and_year_explicit_in_this_reply'] is False,
    v37_parent_SHA_matches=v37['parent_binding']['sha256']==sha(T/'author_neighbor_chop_20261029/source_preferences_v36.json'),
    v37_direct_reply_SHA_and_quote_match=direct_source['sha256']==sha(STAGE/'author_reply.json') and direct_source['quote']==quote,
    direct_anchor_market_SHA_matches=reply['explicit_price_anchor']['source_sha256']==sha(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'),
    direct_question_SHA_matches=reply['source_question_sha256']==sha(question_path))
bind(Path(__file__).resolve())
report=dict(schema='author89828_price_anchor_source_supersession_v1',all_checks_passed=all(checks.values()),checks=checks,
    direct_reply=dict(path=(STAGE/'author_reply.json').relative_to(ROOT).as_posix(),quote=quote),
    conclusion='The source corrects the intended author line to89828 at the Nov11,2024 High. It explains relative quality using better rebound after nearby consolidation plus the historical PN anchor; it does not prescribe a universal PN/limit score.',
    observed_anchor=dict(full_bar_ordinal=anchor_index,source_date='2024-11-11',wick='H',price=89828.0,
        OHLC={k:anchor[k] for k in ['open','high','low','close']},source_open_time_ms=anchor['open_time_ms'],
        actual_daily_close_ms=anchor['open_time_ms']+86400000,
        author_named_price_anchor=True,universal_unique_formative_bar_required=False,
        engine_PN_confirmation_or_earliest_working_discovery_established_by_this_report=False),
    supersession_plan=supersession,late_confirmation_geometry=contacts,
    actual_v37_review=dict(path=(STAGE/'source_preferences_v37.json').relative_to(ROOT).as_posix(),
        changed_top_fields=sorted(changed_top_fields),active_price_target=89828.0,
        exact_origin_requirement=new_origin['id'],old_manual_record_archived_exactly=checks['v37_old_manual_record_archived_exactly'],
        historical_source_records_unchanged=True,active90025_manual_positive_found=False,
        source_scope_note='The retained confirmation source string new_direct_answer and repeated_in_new_answer flags refer to the older90025 reply, whose complete record is archived; they do not assert that the current reply enumerates Nov27-29. The new per-contact scope explicitly preserves area references without transferring exact-touch roles.',
        no_required_correction_found=all(checks.values())),
    date_interpretation=dict(verbatim_fragment='с 10-12',month_year='2026-01',status='contextual_inference_not_verbatim',
        basis='Previous author named Jan12,2026 and the reviewed winter chart; keep the inference explicit rather than silently inserting the month into the quote.'),
    primary_contexts=primary,
    supported_region_evidence_contract=dict(
        proposed_type='source_supported_nearby_consolidation_and_rebound',
        anchor_price=89828.0,anchor_full_bar_ordinal=20,anchor_kind='H',
        author_qualitative_support=True,native_ordinary_contact_inferred=False,
        ordinary_touch_count_increment=0,new_scalar_bonus_authorized=False,
        numeric_matching_margin_authorized=False,
        context_dates=['2026-01-10','2026-01-11','2026-01-12'],date_month_status='contextual_inference',
        automatic_detection_established=False,
        required_separation='Keep author-supported area/context, observed OHLC geometry, native exact/near ordinary contacts and later departure attribution as different records. An automatic region detector is a separate engineering task; no technical-cap clarification is required from the author to preserve the qualitative answer.'),
    allowed_general_findings=[
        'Historical price recurrence, independently attributed holding/rebound and later confirmation are distinct evidence types with distinct clocks.',
        'An already significant line can be reinforced by a later stop or successful response; a large subsequent displacement alone does not establish that the response belongs to every nearby line.',
        'A named PN price anchor for this case is compatible with the general permission for independent limit/mirror groups without one mandatory strong origin.'
    ],
    not_authorized=[
        'A new PN multiplier, mandatory minimum rebound, new proximity tolerance or changed ATR reference.',
        'Automatically transferring90025 ordinary contact roles/score to89828 or adding LP body/reaction credit.',
        'A universal requirement of both PN and sharp reaction, a universal PN-over-limit rank, continuous holding or a single formative bar.',
        'Automatic deletion of90025 raw geometry or a permanent negative label on the old quote.',
        'Backdating late January reinforcement to Nov11,2024 or claiming earliest full-engine availability from a named historical anchor.'
    ],
    next_step='v37 has correctly superseded the target. Inspect full-history anchor availability and nearby-region evidence independently; existing90025 results cannot be declared compliant with the corrected exact target by closeness alone. Preserve the native detector until an automatic recovery contract is separately verified.',
    limitations=['Read-only source and identity review only; no detector, PN graph, scoring, selection or preferences were changed.',
        'This report does not calculate an automatic relative-strength formula or determine every old confirmation role at the corrected quote.',
        'Only the listed sources and target fields were audited, not an exhaustive repository supersession inventory.'],
    source_hashes=bindings)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),source_bindings=len(bindings),
    failures=[k for k,v in checks.items() if not v],sha256=sha(OUT/'report.json')),ensure_ascii=False))
if not report['all_checks_passed']:raise SystemExit(1)
