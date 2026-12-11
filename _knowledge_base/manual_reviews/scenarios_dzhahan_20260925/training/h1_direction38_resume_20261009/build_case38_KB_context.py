"""Independent source interpretation of the author's rejected 10:08 SHORT.

Reads immutable market/source artifacts. Does not run inference, classify new
charts, change labels or choose an autonomous numerical invalidation rule.
"""
from pathlib import Path
from datetime import datetime, timezone
import gzip
import hashlib
import json

ROOT = Path(__file__).resolve().parents[5]
C = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
T = C/'training'
E = T/'entry_family_resume_20261009'
H = Path(__file__).resolve().parent

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def ref(p, first=None, last=None, key=None):
    r = {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
    if first is not None:
        r.update(lines=[first,last], excerpt='\n'.join(p.read_text(encoding='utf-8').splitlines()[first-1:last]))
    if key is not None:
        r['json_pointer_or_record'] = key
    return r

def utc(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()

def bar(b):
    return {k:b[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')}

author_path = H/'author_instruction.json'
author = load(author_path)
old_author_path = E/'author_38_adhesion_resolution.json'
old_author = load(old_author_path)
known = 1752105600000
at = known + 10*3600000 + 8*60000
hpath = T/'bybit_history/bybit_linear_ETHUSDT_1h_1749772800000_1752969600000.json'
dpath = T/'bybit_history/bybit_linear_ETHUSDT_1d_1704067200000_1790467200000.json'
hourly = load(hpath)['bars']
daily = load(dpath)['bars']
evidence_path = E/'case38/closed_H1_evidence.json'
evidence = load(evidence_path)
level, bounds = evidence['level'], evidence['level_bounds']
post = [b for b in hourly if known <= b['open_time_ms'] and b['close_time_ms'] <= at]
assert len(post) == 10
assert all(b['open_time_ms'] == known+i*3600000 for i,b in enumerate(post))
assert all(b['close_time_ms'] <= known+10*3600000 for b in post)
signal_D1 = next(b for b in daily if b['open_time_ms'] == known-86400000)
lp = post[2]
assert lp['high'] == 2797.94 and lp['close'] == 2782.75
assert lp['high'] > bounds[1] and lp['close'] < bounds[0]
pre_lp_low = min(b['low'] for b in post[:2])
intervening = post[3:6]
retreat = min(intervening, key=lambda b:b['low'])
returned = post[6]
assert retreat['low'] == 2765.08 and pre_lp_low == 2754.43
assert returned['high'] > lp['high'] and returned['close'] > bounds[1]
assert returned['close_time_ms'] == known+7*3600000
first_immediate_retouch = post[3]
assert first_immediate_retouch['high'] > level and first_immediate_retouch['high'] < lp['high']

qpath = E/'case38_replay/minute_quotes.jsonl.gz'
with gzip.open(qpath,'rt',encoding='utf-8') as f:
    quote = next(json.loads(s) for s in f if json.loads(s)['at_ms'] == at)
assert quote['price'] == 2773.21
assert quote['after']['raw']['action'] == 'short'
assert quote['after']['consumed']['execution_signal'] is True
measurement = quote['after']['raw']['automatic_chop_quote']
assert measurement['H1_ATR_known_at_ms'] == known+10*3600000
assert quote['price'] > retreat['low'] > pre_lp_low

base = ROOT/'knowledge/catalog/lectures'
lp_primary = base/'86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md'
retest1 = base/'68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/source_unit-0001.md'
retest2 = retest1.with_name('source_unit-0002.md')
tail_primary = base/'d283644619b87628d65bc5024ba0c5376d4d47e5cfe906c7b3807e91f7fe566a/source_unit-0001.md'
timeframe_primary = base/'7b24f72eae6527f9d3a2aba7821e77b859a5bf45e6501b837697965eb896b33b/source_unit-0001.md'
invalidation_primary = timeframe_primary.with_name('source_unit-0002.md')
tie_source = T/'direction_readiness_resume_20261008/author_D1_tie_clarification.json'
general_atr_source = T/'automatic_reaction_context_20261008/author_general_chop_rule.json'
sources = [author_path,old_author_path,E/'author_38_reaffirmation.json',
    E/'pending_author_38_later_direction.json',hpath,dpath,evidence_path,qpath,
    E/'case38_replay/minute_report.json',E/'case38_replay/minute_verification.json',
    tie_source,general_atr_source,lp_primary,retest1,retest2,tail_primary,
    timeframe_primary,invalidation_primary]
for p in (hpath,dpath):
    assert sha(p) == evidence['source_sha256'][p.relative_to(ROOT).as_posix()]

primary = [
  {**ref(lp_primary,159,195), 'theme':'no_good_reaction_and_return',
   'meaning':'A shallow opposite move, failure to reach important prior extremes, and return toward the level support absence of the expected LP reaction. This is not a requirement of literally zero adverse movement.',
   'case_use':'Interpret the author-confirmed H1 LP02–03 and subsequent recovery; do not invent a scalar no-reaction cutoff.'},
  {**ref(tail_primary,195,231), 'theme':'return_to_false_breakout_wick',
   'meaning':'The lecture calls a return toward the LP wick an absence of reaction; exceeding the prior LP extreme weakens the old reversal idea. The discussion is contextual and about structural risk, not a universal immediate opposite entry.',
   'case_use':'By07:00, H1high2799.98 exceeds the original LP high2797.94, and close2794.40 is beyond the level band. This gives a concrete causal sufficient observation before10:08.'},
  {**ref(retest1,183,247), 'theme':'nearby_retest_depth_and_origin',
   'meaning':'Nearby retest is return after a shallow retreat relative to the initial movement, not merely a short bar count. The lecture uses30% and10bars in its illustrated context.',
   'case_use':'The author has named the pattern in38. Do not choose an unapproved initial-movement anchor and turn these examples into a new detector or reject his correction.'},
  {**ref(retest1,373,467), 'theme':'departure_strength_vs_chop',
   'meaning':'Departure from the level followed by return strengthens a retest; simply staying at the level or chopping is not identical to that stronger pattern.',
   'case_use':'Closed04–05 and05–06 are wholly below the band before06–07 returns. Earlier03–04 already contacts the level, so07 is a sufficient complete-window boundary, not a claimed unique earliest timestamp.'},
  {**ref(retest2,299,363), 'theme':'bar_count_is_not_direction_switch',
   'meaning':'The lecturer warns against mechanically switching from breakout to reversal at10 versus11bars; the whole context matters.',
   'case_use':'No new minimum number of bars or automatic context-expiry count is introduced.'},
  {**ref(retest2,621,659), 'theme':'false_breakout_then_nearby_retest_and_deep_reaction',
   'meaning':'A return after an LP can become a nearby retest supporting a breakout. A deep retracement can make that continuation less attractive, but does not itself order an opposite trade; waiting can be appropriate.',
   'case_use':'Supports the latest author explanation for rejectingSHORT10:08. Does not set a universal H1 LONG invalidation rule.'},
  {**ref(timeframe_primary,137,161), 'theme':'same_structure_on_lower_timeframe',
   'meaning':'No reaction after an LP followed by another break and outgoing close can occur on lower timeframes as well as D1.',
   'case_use':'The evidence here is H1. It is not added retroactively as a D1 vote.'},
  {**ref(lp_primary,413,469), 'theme':'direction_context_before_local_entry',
   'meaning':'A local reverse trigger or the absence of a LONG entry does not by itself authorizeSHORT against the selected larger context.',
   'case_use':'With author-confirmed D1 tie, H1 resolves direction. The lecture is contextual support; the latest author explicitly rejects the10:08SHORT.'},
  {**ref(invalidation_primary,161,187), 'theme':'structural_invalidation',
   'meaning':'Invalidation relates to breaking the relevant structural wick/zone rather than every fluctuation or a conveniently placed small stop.',
   'case_use':'This source does not identify which exact wick is the universal invalidation anchor for38. A new level±ATR, min-N-bars, or permanent direction lock cannot be attributed to this excerpt.'},
]

report = {
 'schema':'case38_H1_LP_no_response_nearby_retest_primary_context_v1',
 'scope':'Independent read-only interpretation of the latest author response about the10:08SHORT.',
 'runtime_changed':False,'state_changed':False,'labels_changed':False,'model_changed':False,
 'new_public_calls':0,'new_questions_to_author':0,'automatic_order_execution_allowed':False,
 'author_source':{**ref(author_path), 'author_answer_exact':author['author_answer_exact'],
     'source_kind':'direct_user_answer_preserved_by_root',
     'meaning':'The answer explains why the10:08SHORT is inappropriate: H1 supportsLONG through missing good LP reaction and a nearby retest through the LP.',
     'not_an_unanswered_same_SHORT_question':True},
 'source_chain':{
    'prior_0300':ref(old_author_path),
    'latest_reaffirmation':ref(E/'author_38_reaffirmation.json'),
    'superseded_open_1008_question':ref(E/'pending_author_38_later_direction.json'),
    'D1_tie_rule':ref(tie_source),
    'general_chop_ATR_rule':ref(general_atr_source),
    'latest_context_does_not_revoke_all_other_positive_tie_ATR_entries':True,
    'typo_message_still_revoked':old_author['revoked_message_not_applied']},
 'market':{'symbol':'ETHUSDT','category':'linear','level':level,'level_bounds':bounds,
    'original_signal_D1':bar(signal_D1),'permission_ms':known,'permission_UTC':utc(known),
    'deadline_ms':known+30*3600000,'deadline_UTC':utc(known+30*3600000),
    'D1_counts_unchanged':{'long':2,'short':2},
    'image_marker_is_not_UTC_permission':True},
 'closed_H1_available_by1008':[dict(bar(b),known_at_ms=b['close_time_ms'],known_UTC=utc(b['close_time_ms'])) for b in post],
 'causal_observations':[
   {'known_at_ms':lp['close_time_ms'],'known_UTC':utc(lp['close_time_ms']),
    'fact':'First post-D1 upper H1 LP closes; its geometry remains a fact even though the author rejectsSHORT03.',
    'bar':bar(lp),'latest_no_reaction_after_this_H1_not_backdated_to_its_own_close':True},
   {'known_at_ms':first_immediate_retouch['close_time_ms'],'known_UTC':utc(first_immediate_retouch['close_time_ms']),
    'fact':'Next H1 contacts the central level again but does not reach the first LP high.',
    'bar':bar(first_immediate_retouch),'alone_not_claimed_to_complete_universal_no_reaction_detector':True},
   {'known_at_ms':retreat['close_time_ms'],'known_UTC':utc(retreat['close_time_ms']),
    'fact':'Post-LP retreat low2765.08 stays above the pre-LP local low2754.43.',
    'bar':bar(retreat),'pre_LP_low':pre_lp_low,'comparison_is_measurement_not_new_invalidation_gate':True},
   {'known_at_ms':returned['close_time_ms'],'known_UTC':utc(returned['close_time_ms']),
    'fact':'After two whole incoming H1 bars,06–07 returns to the level, exceeds original LP high2797.94 and closes above the full band at2794.40.',
    'bar':bar(returned),'first_LP_high':lp['high'],
    'supported_interpretation':'Author-confirmed no-good-reaction and nearby-retest LONG context is causally supportable by this closed boundary.',
    'sufficient_not_claimed_earliest':True,'two_bars_is_observed_case_fact_not_rule':True},
   {'known_at_ms':post[8]['close_time_ms'],'known_UTC':utc(post[8]['close_time_ms']),
    'fact':'08–09 closes back below the band; later adverse movement exists and is not hidden from the audit.',
    'bar':bar(post[8]),'not_automatically_a_context_direction_flip':True},
   {'known_at_ms':post[9]['close_time_ms'],'known_UTC':utc(post[9]['close_time_ms']),
    'fact':'09–10 low2773.66 remains above the post-LP retreat minimum2765.08.',
    'bar':bar(post[9])}],
 'rejected_quote':{
    'observed_at_ms':at,'UTC':utc(at),'price':quote['price'],
    'quote_kind':'saved_actual_M1_open_not_minute_low_or_fill',
    'closed_H1_cutoff_ms':known+10*3600000,
    'ATR_measurement':measurement,
    'above_post_LP_retreat_low_by':quote['price']-retreat['low'],
    'above_pre_LP_local_low_by':quote['price']-pre_lp_low,
    'original_raw_SHORT_and_after_exact03veto_consumed_SHORT':quote['after'],
    'old_before03veto_consumed_state':quote['before']['consumed'],
    'author_resolved_expected_action':'WAIT_for_this_SHORT_candidate',
    'opposite_LONG_entry_created':False,
    '10_to11_final_H1_OHLC_used':False,
    'later_1800_LONG_annotation_used_to_judge1008':False},
 'primary_contexts':primary,
 'generic_detector_limits':{
    'no_reaction_does_not_mean_zero_adverse_excursion':True,
    'post_LP_retreat_from_first_LP_high':lp['high']-retreat['low'],
    'different_possible_impulse_bases':[
        {'origin_description':'local00–02minimum, diagnostic alternative not selected anchor',
         'origin':pre_lp_low,'retreat_fraction':(lp['high']-retreat['low'])/(lp['high']-pre_lp_low)},
        {'origin_description':'signalD1minimum, diagnostic alternative not selected anchor',
         'origin':signal_D1['low'],'retreat_fraction':(lp['high']-retreat['low'])/(lp['high']-signal_D1['low'])}],
    'author_pattern_not_rejected_using_unapproved_local_anchor':True,
    'thirty_percent_gate_introduced':False,'new_bar_count_gate_introduced':False,
    'hourly_LP_response_not_equated_to_existing_D1_only_trace':True,
    'general_adhesion_or_no_response_detector_created':False},
 'invalidation_review':{
    'established':'Original scenario expires30h afterD1. D1tie is resolved fromH1, and an earlier permitted entry alone is not a universal permanent direction latch. Structural invalidation matters in the primary examples.',
    'latest_case_resolution':'For this reviewed context, crossing1H1ATR downward at10:08 does not override the confirmedLONGpremises; the author has answered and the SHORT must be rejected.',
    'not_established':'An exact universal H1context-invalidation anchor, percentage, bar count, or last-close condition for this pattern has not been supplied. The primary context does not authorize choosing one silently.',
    'future_SHORT_in_same_unchanged_reviewed_context':'Reject while the source-bound context is in force; a new opposite execution trigger is not by itself proof that the direction premise ceased.',
    'future_conflicting_market_context':'Requires separate validated context/supervision; no claim thatLONG must remain physically valid for any possible futureOHLC.'},
 'implementation_scope_policy_separate_from_author_words':{
    'kind':'root_proposed_source_bound_engineering_policy_not_new_author_quote',
    'derived_activation_boundary_in_this_case_ms':returned['close_time_ms'],
    'manual_known07_in_review_requested':False,
    'causal_marker_proposal':{
      'source_context_precondition':'Qualitative H1LONG context is selected by the source-bound author review, not discovered just by this price comparison.',
      'LP_anchor':'First confirmed closed post-D1 H1LP against the reviewed direction, using the existing author-geometry classifier and the original working level.',
      'return':'A strictly later closed H1 reaches or exceeds the original upper LP extreme forLONG; low<=original lowerLPextreme mirrored forSHORT.',
      'known_time':'Close time of the first such later H1, derived from observed history;07:00 in this case.',
      'primary_comparison':'d283219 describes returning into the wick;225–231 additionally discusses passing its extreme. Requiring the tip is a sufficient conservative marker, not the literal minimum extent of every no-reaction pattern.',
      'not_classified_by_marker':['acceptable_depth_of_reaction','nearby_retest_quality','adhesion','universal_H1direction'],
      'causal_requirements':['Filter future H1beforeexaminingOHLC.','Never let the LPbar qualify as its own subsequent return.','Freeze firstLPanchor; a later LP must not silently replace it.','Require originalD1permission, exactreviewmarket/level, and original30h deadline.'],
      'observed_first_LP_known_at_ms':lp['close_time_ms'],
      'observed_first_LP_high':lp['high'],
      'observed_return_high':returned['high'],
      'independent_static_source_review':'Supported as the observable activation marker for this already source-selected context; insufficient as an autonomous universal no-response selector.'},
    'boundary_reason':'Sufficient closed evidence07:00, not the author providing an earliest timestamp or a seven-bar rule.',
    'prerequisites':[{'id':'H1.adhesion_without_D1_LP_reaction','direction':'long','source':'earlier_author_context_known03'},
        {'id':'H1.no_good_reaction_to_LP','direction':'long','source':'latest_author_explanation'},
        {'id':'H1.nearby_retest_through_LP','direction':'long','source':'latest_author_explanation'}],
    'scope':'Exact market/level/originalD1episode, positiveD1tie, source-boundH1context.',
    'persistence':'Retain reviewed context from07:00 through original30h deadline unless separately superseded. This is an explicit review-contract policy, not a discovered universal physical cancellation rule.',
    'effect':'Block existing opposite entry across families, including laterATR; preserveWAIT/LONG and unchangedD1votes. Do not manufactureLONGexecution or reset scenario time.',
    'validation_needed':'before07causality; source/bars identity;10:08SHORTveto; LONGowntriggerpreserved;30hexpiry; mirroredsyntheticcontext; no-reviewparity; unseenconflictingcontext must not be described as empiricallyvalidated.'},
 'source_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in sources},
 'producer_sha256':sha(Path(__file__)),
 'verification':{'closed_H1_no_gaps':True,'only_H1_closed_by1008':True,
    'source_market_hashes_match_previous_verified_artifact':True,
    'saved_quote_1008_found_and_verified':True,'no_new_runtime_calls':True}
}
out = H/'case38_KB_context.json'
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'path':out.relative_to(ROOT).as_posix(),'sha256':sha(out),
    'primary_contexts':len(primary),'closed_H1_count':len(post),
    'sufficient_context_known_UTC':utc(returned['close_time_ms']),
    'rejected_SHORT_UTC':utc(at)},ensure_ascii=False))
