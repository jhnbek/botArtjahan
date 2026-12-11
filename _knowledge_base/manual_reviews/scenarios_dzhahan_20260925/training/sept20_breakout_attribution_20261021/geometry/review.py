"""Bounded closed-bar geometry and existing-foundation audit; no discovery/selection."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from math import isclose
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'weak_68839_continuation_20261020'
DAY = 86400000
HASHES, CHECKS = {}, {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def utc(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()


def check(name, value):
    CHECKS[name] = bool(value)


def main():
    bind(Path(__file__))
    answer = read(STAGE / 'author_reply.json')
    raw = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    snapshot = read(BASE / 'result/snapshot.json')
    preselection = read(BASE / 'result/preselection.json')
    pn_context = read(BASE / 'result/historical_PN_context.json')
    full = [dict(b, close_time_ms=b['open_time_ms']+DAY) for b in raw['bars']
            if b['open_time_ms']+DAY <= snapshot['as_of_ms']]
    prices = {r['price']: r for r in preselection}
    audits = {r['price']: r for r in snapshot['selection_audit']}
    quote = float(answer['interpretation']['author_context']['named_breakout_level'])
    reviewed = float(answer['interpretation']['reviewed_price'])
    origin = prices[quote]
    offset = audits[quote]['bsu_index']-origin['bsu_index']
    check('closed701_raw598_local_offset152', len(full) == 701 and len(preselection) == 598 and offset == 152)
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    name = '_sep20_geometry_candidate'
    spec = importlib.util.spec_from_file_location(name, BASE / 'candidate/__init__.py',
                                                 submodule_search_locations=[str(BASE / 'candidate')])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    discovery = importlib.import_module(name+'.engine.level_discovery')
    structure = importlib.import_module(name+'.engine.level_structure')
    pn = importlib.import_module(name+'.pn')
    from chop_context import spans_level, separated_prebar, qualifying_two_bar_return
    from knowledge_bot.scenario_author_atr import closed_author_atr, SOURCE_PATH, SOURCE_SHA256
    from knowledge_bot.scenario_author_piercing import classify_level_piercing
    from knowledge_bot.author_bar_progression import updates_lows
    for path in [BASE/'candidate/__init__.py', BASE/'candidate/pn.py', BASE/'candidate/author_scale.py',
                 BASE/'candidate/engine/level_discovery.py', BASE/'candidate/engine/level_structure.py',
                 BASE/'candidate/engine/level_selection.py', T/'level_chop_context_20261014/chop_context.py',
                 ROOT/'knowledge_bot/scenario_author_atr.py', ROOT/'knowledge_bot/paranormal_scale.py',
                 ROOT/'knowledge_bot/scenario_author_piercing.py', ROOT/'knowledge_bot/detector_prototype.py',
                 ROOT/'knowledge_bot/author_bar_progression.py', ROOT/SOURCE_PATH]:
        bind(path)
    check('original_Pine_source_hash_matches_author_ATR', HASHES[SOURCE_PATH] == SOURCE_SHA256)
    bars = [discovery.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in full]
    atrs = structure.atr_series(bars, 14)
    dates = {b['open_time'][:10]: i for i, b in enumerate(full)}
    rows = []
    for date in ['2026-09-17','2026-09-18','2026-09-19','2026-09-20','2026-09-21']:
        i = dates[date]
        b = full[i]
        atr = closed_author_atr(full, b['open_time_ms'], interval_ms=DAY)
        observed = pn.paranormal_observation(full[:i+1], i, interval_ms=DAY)
        check(date+'_prior_ATR_matches_native', atr['value'] == atrs[i] == observed['scale']['value'])
        check(date+'_ATR_excludes_subject_and_future', max(atr['source_history_open_times_ms']) < b['open_time_ms'])
        rows.append(dict(date_UTC=date, global_index=i, local_index=i-offset,
                         OHLC={k:b[k] for k in ('open','high','low','close')},
                         prior_author_ATR=atr['value'], range=b['high']-b['low'],
                         range_prior_ATR=(b['high']-b['low'])/atr['value'], numeric_PN=observed['confirmed'],
                         close_change=b['close']-full[i-1]['close'],
                         author_updates_lows=updates_lows(full[i-1]['close'], b['close']),
                         ATR_known_at_ms=b['open_time_ms'], OHLC_PN_known_at_ms=b['close_time_ms'],
                         OHLC_PN_known_at_UTC=utc(b['close_time_ms']), prior_ATR_trace=atr))
    pn_i, lp_i, subject_i, breakout_i = [dates[d] for d in ('2026-09-18','2026-09-19','2026-09-20','2026-09-21')]
    check('Sep18_and_Sep21_PN_other_three_not_PN', [r['numeric_PN'] for r in rows] == [False,True,False,False,True])
    before = deepcopy(full)
    lp_events = structure.level_events(bars[:lp_i+1], quote, atrs=atrs[:lp_i+1])
    lp = next(e for e in lp_events if e['index'] == lp_i and e['kind'] == 'H')
    later_lp = next(e for e in structure.level_events(bars[:subject_i+1], quote, atrs=atrs[:subject_i+1])
                    if e['index'] == lp_i and e['kind'] == 'H')
    native_lp = next(e for e in origin['structure']['events'] if e['index'] == lp_i-offset and e['kind'] == 'H')
    piercing = classify_level_piercing(quote, full[lp_i]['high'], 'long')
    check('Sep19_causal_singlebar_LP_has_detached_prebar', separated_prebar(bars, lp_i, quote)
          and full[pn_i]['high'] < quote and lp['role'] == later_lp['role'] == native_lp['role'] == 'false_breakout'
          and lp['known_index'] == lp_i and full[lp_i]['open'] < quote and full[lp_i]['close'] < quote
          and piercing['breakout_confirmed'])
    subject_events_at_upper = [e for e in structure.level_events(bars[:subject_i+1], quote, atrs=atrs[:subject_i+1])
                               if e['index'] == subject_i]
    check('Sep20_has_no_native_ordinary_contact_at81787', not any(e['confirms_level'] for e in subject_events_at_upper))
    check('Sep21_closed_body_breaks81787_from_below', full[breakout_i]['open'] < quote < full[breakout_i]['close'])

    # Verify the saved existing origin using only its May proof window. This is
    # not a full historical search or an earliest working-selection claim.
    origin_i = origin['bsu_index']+offset
    anchor = origin['inflection_check']
    known_i = anchor['confirmation_index']+offset
    p = discovery.DiscoveryParams()
    prior = range(origin_i-p.paranormal_lookback, origin_i)
    start = min(prior, key=lambda j: full[j]['close'])
    incoming = (quote-full[start]['close'])/atrs[origin_i]
    travel = sum(abs(full[j]['close']-full[j-1]['close']) for j in range(start+1, origin_i+1))
    efficiency = abs(full[origin_i]['close']-full[start]['close'])/travel
    retests = []
    for proof in anchor['held_retests']:
        j = proof['index']+offset
        contact = structure.confirming_contact(bars[:j+1], j, quote, 'H', atrs=atrs[:j+1])
        retests.append(dict(global_index=j, date_UTC=full[j]['open_time'][:10],
                            exact_high=full[j]['high'], recorded=proof, prefix_contact=contact,
                            known_at_ms=full[j]['close_time_ms']))
    old_lp2 = anchor['two_bar_false_breakouts'][0]
    first = old_lp2['breakout_index']+offset
    known_profile = structure.level_profile(bars[offset:known_i+1], quote, origin['bsu_index'], 'H')
    check('May5_identity_and_saved_confirmed_inflection_before_September', full[origin_i]['high'] == quote
          and anchor['status'] == 'confirmed' and known_i < pn_i and known_i == 573)
    check('May_incoming_and_efficiency_reproduce_saved_proof', isclose(incoming, anchor['incoming_atr'])
          and isclose(efficiency, anchor['efficiency']) and atrs[origin_i] == anchor['atr_at_bsu'])
    check('May_held_confirmations_reproduce_on_their_own_prefixes', len(retests) == 2 and all(
          x['prefix_contact'] and x['prefix_contact']['known_index'] == x['global_index'] < known_i for x in retests))
    check('May_LP2_valid_only_after_return', qualifying_two_bar_return(bars[:first+2], first, quote, True)
          and not qualifying_two_bar_return(bars[:first+1], first, quote, True))
    check('May_confirmation_reversal_met_existing_engineering_threshold',
          (quote-full[known_i]['close'])/atrs[origin_i] >= p.inflection_move_atr)
    check('May_only_quote_profile_is_already_strong', known_profile['strong'] is True
          and known_profile['qualified_index']+offset <= known_i)
    retained = [r for r in pn_context['full_history_resolution']['retained_origins'] if r['price'] == quote]
    check('81787_not_mislabelled_as_full_PN_retained_origin', not retained)
    check('source_OHLC_not_mutated', full == before)
    check('all_source_hashes_still_match', all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest() == v for k,v in HASHES.items()))
    timeline = [dict(event='existing_May5_inflection_foundation_confirmed', global_index=known_i,
                     known_at_ms=full[known_i]['close_time_ms'], known_at_UTC=utc(full[known_i]['close_time_ms'])),
                *[dict(event=name, global_index=i, known_at_ms=full[i]['close_time_ms'],
                       known_at_UTC=utc(full[i]['close_time_ms'])) for name,i in (
                    ('PN18_closed',pn_i),('own_LP19_at81787_closed',lp_i),
                    ('Sep20_post_LP_context_closed',subject_i),('Sep21_body_breakout_closed',breakout_i))]]
    result = dict(schema='Sep20_breakout_attribution_bounded_geometry_v1', all_checks_passed=all(CHECKS.values()),
        checks=CHECKS, scope=dict(raw_profiles=598, closed_D1=701, offset=offset, full_PN_or_discovery_rerun=False,
                                  selection_or_score_changes=False), bars=rows, timeline=timeline,
        LP19=dict(quote=quote, source_event=lp, saved_native_event=native_lp,
                  separated_prebar_index=pn_i, prebar_high=full[pn_i]['high'], piercing=piercing,
                  known_only_after_close=True, later_Sep20_does_not_create_LP19=True),
        post_PN_observations=[dict(global_index=i, date_UTC=full[i]['open_time'][:10],
            low_above_PN_low=full[i]['low']-full[pn_i]['low'], low_above_PN_open=full[i]['low']-full[pn_i]['open'],
            low_position_in_PN_range=(full[i]['low']-full[pn_i]['low'])/(full[pn_i]['high']-full[pn_i]['low']),
            close_minus_PN_close=full[i]['close']-full[pn_i]['close']) for i in (lp_i,subject_i)],
        Sep20_context=dict(own_low=reviewed, native_events_at81787=subject_events_at_upper,
            high_gap_below81787=quote-full[subject_i]['high'], high_gap_prior_ATR=(quote-full[subject_i]['high'])/atrs[subject_i],
            close_change=full[subject_i]['close']-full[lp_i]['close'],
            downward_excursion_from_LP_close=full[lp_i]['close']-full[subject_i]['low'],
            no_good_reaction_is_author_qualitative_assessment=True,
            near_retest_via_LP_is_author_context_not_new_native_touch_tolerance=True),
        Sep21_breakout=dict(quote=quote, open_gap_below=quote-full[breakout_i]['open'],
            open_gap_prior_ATR=(quote-full[breakout_i]['open'])/atrs[breakout_i],
            close_above=full[breakout_i]['close']-quote, close_attribution_known_at_ms=full[breakout_i]['close_time_ms'],
            D1_does_not_prove_intraday_path_or_exact_entry_time=True),
        existing81787_foundation=dict(origin_global_index=origin_i, origin_date_UTC=full[origin_i]['open_time'][:10],
            kind='H', price=quote, native_inflection_evidence_local_indices=anchor, proof_known_global_index=known_i,
            proof_known_at_ms=full[known_i]['close_time_ms'], incoming_prior_ATR=incoming,
            efficiency=efficiency, retests=retests, May_only_profile_summary={k:known_profile[k] for k in
                ('strong','qualified_index','contact_count','basis_tags')},
            full_PN_retained_matches=retained, full_PN_absence_is_not_level_nonexistence=True,
            actual_earliest_full_engine_selection_not_claimed=True,
            current_snapshot_selected=audits[quote]['decision']=='kept'),
        current80092_scoring=dict(origin_global_index=subject_i, audit=audits[reviewed],
            native_low_touch_geometry_preserved=True, later_reaction_known_global_index=breakout_i,
            author_rejects_independent_working_attribution=True),
        transferable_observer=dict(type='causal_typed_context_observation_only', inputs=[
            'Existing independent boundary with closed proof before subject sequence',
            'Shared High-Low/prior-authorATR PN classification',
            'Own boundary LP with detached prebar and actual known-close timestamp',
            'Subsequent OHLC relative to PN and LP, reported as continuous measurements',
            'Later body crossing of the same already-known boundary, only after its close'],
            outputs='Keep origin contact, post-PN context, own-LP and boundary breakout as distinct roles; flag overlapping credited departure for attribution review.',
            automatic_strength_veto=False, learned_no_pullback_threshold=False,
            foreign_LP_or_all_Low_to_long_veto=False, entry_permission=False),
        limitations=[
            'No numeric threshold for no pullback, poor LP reaction, near retest or relatively far opening is supplied by this reply.',
            'Sep20 closes 93.8 lower than Sep19; qualitative absence of an expected pullback is not literal zero downward movement.',
            'The May witness predates September; current saved selection is not proof of earliest historical full-engine discovery.',
            'Sep20 high is not a native ordinary touch of81787. Author pattern annotation must not silently broaden contact tolerance.',
            'The upper-boundary LP does not globally invalidate an ordinary confirmation of another quote; existing Sep18/117896 exception remains.',
            'No universal mirror ban, post-PN timer, new spacing or production rule is inferred.'],
        research_promotion_allowed=False, production_promotion_allowed=False, source_hashes=HASHES)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(CHECKS), all_checks_passed=all(CHECKS.values()),
                         failed=[k for k,v in CHECKS.items() if not v], sources=len(HASHES))))


if __name__ == '__main__':
    main()
