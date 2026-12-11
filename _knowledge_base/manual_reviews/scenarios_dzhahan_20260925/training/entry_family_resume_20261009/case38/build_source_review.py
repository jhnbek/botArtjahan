"""Write the interpretation separately from causal measurements and quotations."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
e=json.loads((OUT/'closed_H1_evidence.json').read_text(encoding='utf-8'))
source=dict(e['source_sha256'])
source[(OUT/'closed_H1_evidence.json').relative_to(ROOT).as_posix()]=sha(OUT/'closed_H1_evidence.json')
source[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
short=e['short_event']; long=e['long_event']; known=e['directional_hourly_observations']
report=dict(
 schema='case38_final_2_2_entry_family_source_review_v1', scenario_id=38,
 current_authority='Latest explicit author_reconciled_counts38.json; earlier temporary2:1/unpromoted notices do not override it.',
 confirmed_counts=dict(long=2,short=2),
 confirmed_D1_votes=dict(long=['поджатие снизу','закругление'],short=['ложный пробой','длинный безоткатный подход']),
 PN_classification_preserved=True, PN_reversal_premise_excluded_due_to_confirmed_H1_accumulation=True,
 strict_close_extreme_premise_still_false=True,
 original_H1_image=dict(path='_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/images/1H_38.jpg',
  sha256='4ee89b25881c7c10fe4aefdd3eb3282e6741a03f09260f060865232b57d9549d',
  visually_inspected=True,
  exact_visible_caption=['1) ОТСУТСТВИЕ РЕАКЦИИ НА ЛП','2) ПРИЛИПАНИЕ К УРОВНЮ',
   '3) ПРОТОРГОВКА ВОЗЛЕ УРОВНЯ','3) ЗАКРЕПЛЕНИЕ БАРА НАД УРОВНЕМ',
   '(ОТТУДА ЗАХОДИМ В ЛОНГ)','ТВХ: как только бар закрепился над уровнем'],
  interpretation='Original caption selects a later full-H1 LONG. It neither explicitly evaluates the03:00SHORT nor explicitly prohibits the later-authorized chop+ATR alternative.',
  annotation_is_not_a_causal_no_reaction_detector=True,
  arrow_readiness_labels_not_historical_trade_outcomes=True),
 short_0300=dict(
  time_UTC=short['utc'], price=short['price'], level=e['level'],
  status='Matches the implemented existing closed-H1-LP tie-resolution policy; not independently confirmed by a case38 entry-specific author answer.',
  actual_family='daily_false_breakout / daily_LP_near_level_entry',
  tie_resolution='fresh closed_H1_false_breakout inSHORT at03:00; noD1vote added and no arbitrary full-belowH1 suffices',
  H1_bar=dict(open_UTC='2025-07-10T02:00:00Z',known_UTC='2025-07-10T03:00:00Z',open=2773.72,high=2797.94,low=2773.0,close=2782.75),
  LP_piercing_percent=0.31738763717097285, minimum_confirmed_piercing_percent=.03,
  body=9.03,upper_wick=15.19,lower_wick=.72,range=24.94,
  prior_ATR_for_subject_H1_classification=24.46399999999985,
  H1_range_prior_ATR=24.94/24.46399999999985, H1_PN=False,
  current_closed_H1_ATR=short['closed_H1_author_ATR'],
  distance_to_level_ATR=short['level_distance_ATR'],distance_to_level_percent=short['level_distance_percent'],
  SHORT_near_zone=dict(lower=2780.7205168552246,upper=2783.5096046354206),
  original_D1_close_distance_percent=.7557230842814233,
  no_immediate_D1_short_created=True, one_ATR_required_by_this_family=False,
  first_postD1_contact_known_UTC='2025-07-10T03:00:00Z',
  second_contact_not_yet_known_at_0300=True,
  postD1_chop_not_confirmed_by_current_closed_bar_detector=True,
  applicable_195_prior_obligation=False,
  context_risk='No-reaction wording in the image is retrospective/global and has no source-bound03:00 recognition time. The earlier fullH1s below the level do not themselves prove either no reaction or a permanently selectedSHORT.',
  do_not_invent_large_tail_veto=True,
  alternative_rejected='Calling this a chop+1ATR entry is false: only0.28631ATR was observed. Rejecting it because the next03–04bar later chopped would use future data.'),
 long_0709=dict(
  time_UTC=long['utc'],price=long['price'],level=e['level'],
  status='Within the latest explicitly authorized general positive-D1-tie + closed-H1-chop + observed1ATR rule.',
  actual_family='automatic_tied_D1_chop_ATR / observed_one_H1_ATR_after_chop',
  first_contact_bar_UTC='2025-07-10 02:00–03:00',second_contact_bar_UTC='2025-07-10 03:00–04:00',
  chop_first_known_UTC='2025-07-10T04:00:00Z',
  intervening_full_incoming_bar_UTC='2025-07-10 04:00–05:00',
  renewed_crossing_bar_UTC='2025-07-10 06:00–07:00',
  chop_active_at_cutoff0700=True,
  cutoff_UTC='2025-07-10T07:00:00Z',observed_event_UTC='2025-07-10T07:09:00Z',
  current_closed_H1_ATR=long['closed_H1_author_ATR'],
  distance_to_level_ATR=long['level_distance_ATR'],threshold_price=long['one_ATR_threshold_price'],
  fresh_closed_H1_LONG_LP_exists_at_0700=False,
  H1_0700_0800_future_high_low_unused=True,
  no_separate_no_reaction_or_near_retest_classification_required=True,
  applicable_195_prior_obligation=False,
  prior195_explanation='At original D1 closure the immediately preceding23–00H1 is wholly on the incoming side; no unresolved prior-ATR chop episode remains. The general #195 rule is preserved, but this geometry does not satisfy it.',
  future_result_not_used_to_authorize=True,
  not_claimed_full_H1_confirmation_at_0700=True),
 chronology_and_execution_limits=dict(
  changing_direction_after_positive_D1_tie_not_forbidden_by_current_author_rule=True,
  earlier_SHORT_does_not_lock_the_D1_direction=True,
  signals_not_fills=True,
  no_claim_simultaneously_open_hedged_positions_or_automatic_reversal=True,
  existing_consume_once_is_per_cycle_and_direction=True,
  no_claim_second_or_third_entry_attempt_policy=True,
  deadline_UTC='2025-07-11T06:00:00Z', expiry_restarted=False),
 author_and_KB_interpretation=[
  dict(source='author_reconciled_counts38.json',meaning='Fixes2:2 and the four named premises. It does not approve specific entry timestamps.'),
  dict(source='author_D1_tie_clarification.json',meaning='UseH1 in aD1tie. Do not infer an all-day direction lock from one earlier entry.'),
  dict(source='author_general_chop_rule.json + general_scope_application.json',meaning='Explicitly allows general chop+observed1ATR, while preserving195. Therefore the original laterfullH1arrow does not force every earlier observation toWAIT.'),
  dict(source='author_145_direction_tie_20261002.json + author_entry_family_followup_20261001.json',meaning='A reviewed145H1LP resolves that example’s positiveD1tie. Applying the same fresh-LP family to38 is the existing research generalization, not a new explicit38quote.'),
  dict(source='86d7…segment3:413–469',meaning='A genuinely selected D1 direction outranks a local oppositeH1signal; not a ban on oppositeH1whenD1is explicitlytied.'),
  dict(source='20dee…segment3:401–429',meaning='Long approach supportsLP; later no-reaction/near-retest can support breakout. The passage supplies no numeric threshold or recognition time to automatically veto03SHORT.'),
  dict(source='44e0…unit2:7–21',meaning='WholeH1afterchop is a primary established route. The later explicit generalATRpermission adds another route and is not undone by this older passage.')],
 conclusion=dict(
  numeric_or_causality_bug_found=False,
  latest_2_2_should_remain=True,
  LONG_0709_has_explicit_general_author_rule_support=True,
  SHORT_0300_has_implemented_family_support_but_no_case_specific_entry_confirmation=True,
  no_runtime_change_justified_from_future_chop_or_oldWAITproxy=True,
  remaining_semantic_point='Whether the fresh H1 LP02–03 is a tradableSHORT in this exact balancedD1 context, or the pictured no-reaction context should already forbid it at03:00.',
  author_question_if_entry_specific_validation_is_required='В №38 дневка остаётся2:2. Часовой бар10июля2025 с02:00до03:00 проколол уровень2789.09 вверх до2797.94 и закрылся обратно под ним на2782.75 — в0.227%от уровня. РазрешёнSHORTсразу в03:00после этого новогоH1ложного пробоя, или здесь уже действует указанное на картинке отсутствие реакции на дневнойЛП и нужно ждатьLONG?',
  question_not_yet_sent_by_this_agent=True,
  no_need_to_reask_D1_counts_PN_ATR_or_general_chop_permission=True),
 validation=dict(source_hashes_verified=True,frozen_module_SHA_equal_to_original_minute_execution=True,
  independent_diagnostic_H1_boundaries=9,sides_per_boundary=2,
  original_public_M1_observations=1800, original_public_calls=1809,
  original_causality_future_poison_checks_passed=True,
  new_full_public_replay_not_performed=True,
  production_state_models_labels_oldreports_unchanged=True),
 primary_sources=e['primary_KB'], runtime_source_evidence=e['runtime_evidence'], source_sha256=source)
with (OUT/'source_execution_review.json').open('x',encoding='utf-8') as f:
 json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
print(sha(OUT/'source_execution_review.json'))
