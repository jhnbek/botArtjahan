"""Source-bound explicit H1 entry families, not an autonomous family selector.

A review binds the author's family choice to the original D1/market/level.
It supplies neither an entry hour nor future H1 prices. The caller verifies
source bytes and must apply the final resolved-D1 guard after this helper.
Only a currently observed quote can satisfy the ATR family; historical ATR
hits do not latch an entry permission. Existing independent executions and
prior confirmation/zone/retest restrictions apply to supplemental families.
The reviewed D1 LP family requires a fresh whole H1 after D1 closure.
"""
from __future__ import annotations

from copy import deepcopy
import math
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_atr import closed_author_atr
from .scenario_author_piercing import classify_level_piercing
from .scenario_breakout_state import replay_breakout_state
from .scenario_confirmation_zone_policy import POLICIES
from .scenario_entry_execution import SCHEMA, _event
from .scenario_full_bar_confirmation import confirmation_price_in_zone, price_within_breakout_limit
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = 'author_reviewed_explicit_entry_family_v1'
RULE_VERSION = 'source_bound_explicit_observed_H1_entry_family_v1'
ATR_FAMILY = 'observed_one_H1_ATR_after_breakout'
CLOSED_BODY_FAMILY = 'closed_H1_body_breakout'
FULL_H1_LP_FAMILY = 'full_closed_H1_after_D1_false_breakout'
AUTHOR_SCALE = 'author_prior_closed_D1_ATR5'
AUTO_POLICY = 'auto_prior_ATR_chop_zone'
_OHLC = ('open', 'high', 'low', 'close')
_REVIEW_FIELDS = {
    'schema', 'entry_family', 'direction', 'explicit_author_supervision',
    'market_symbol', 'market_category', 'level', 'level_bounds',
    'signal_daily_bar', 'daily_known_at_ms', 'source_ref', 'source_sha256', 'source_quote',
}


def _positive(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _bar(row, interval):
    if (not isinstance(row, dict) or type(row.get('open_time_ms')) is not int
            or row['open_time_ms'] < 0 or row['open_time_ms'] % interval
            or type(row.get('close_time_ms')) is not int
            or row['close_time_ms'] != row['open_time_ms']+interval
            or not all(_positive(row.get(key)) for key in _OHLC)
            or row['high'] < max(row['open'], row['close'])
            or row['low'] > min(row['open'], row['close'])):
        raise ValueError('reviewed_entry_family_invalid_closed_bar')
    return {key:row[key] for key in ('open_time_ms', 'close_time_ms', *_OHLC)}


def _context(review, daily, level, bounds, signal, symbol, category):
    if (not isinstance(review, dict) or set(review) != _REVIEW_FIELDS
            or review.get('schema') != REVIEW_SCHEMA
            or review.get('explicit_author_supervision') is not True
            or review.get('direction') not in ('long', 'short')
            or review.get('entry_family') not in (ATR_FAMILY, CLOSED_BODY_FAMILY, FULL_H1_LP_FAMILY)):
        raise ValueError('invalid_reviewed_entry_family_schema_or_fields')
    if (not isinstance(symbol, str) or not symbol.strip()
            or not isinstance(category, str) or not category.strip()
            or review['market_symbol'] != symbol or review['market_category'] != category):
        raise ValueError('reviewed_entry_family_market_mismatch')
    if (not _positive(review['level']) or review['level'] != level
            or not isinstance(review['level_bounds'], (list, tuple))
            or len(review['level_bounds']) != 2
            or not all(_positive(value) for value in review['level_bounds'])
            or list(review['level_bounds']) != list(bounds)):
        raise ValueError('reviewed_entry_family_level_or_bounds_mismatch')
    if (not isinstance(review['source_ref'], str) or not review['source_ref'].strip()
            or not isinstance(review['source_sha256'], str)
            or re.fullmatch(r'[0-9a-fA-F]{64}', review['source_sha256']) is None
            or not isinstance(review['source_quote'], str) or not review['source_quote'].strip()):
        raise ValueError('reviewed_entry_family_requires_source_SHA_and_quote')
    permission = signal+DAY
    if type(review['daily_known_at_ms']) is not int or review['daily_known_at_ms'] != permission:
        raise ValueError('reviewed_entry_family_original_D1_time_mismatch')
    d = closed_prefix(daily, permission, DAY)
    actual, expected = _bar(d[-1], DAY), _bar(review['signal_daily_bar'], DAY)
    if actual['open_time_ms'] != signal or actual != expected:
        raise ValueError('reviewed_entry_family_D1_OHLC_mismatch')
    return d, dict(entry_family=review['entry_family'], direction=review['direction'],
        daily_known_at_ms=permission, source_ref=review['source_ref'],
        source_sha256=review['source_sha256'], source_quote=review['source_quote'],
        explicit_author_supervision=True, source_bytes_verification_required_by_caller=True,
        supplies_H1_arming_time=False, supplies_future_H1_OHLC=False,
        automatic_family_selector=False, adds_D1_vote=False)


def _first_qualified_body(hourly, level, bounds, cutoff, signal, side):
    """Eligibility belongs to the state BEFORE the body-break bar opens."""
    permission = signal+DAY
    frozen = assess_prior_atr_chop(hourly, level, permission, signal, side, level_bounds=bounds)
    episode = frozen['episode_start_ms']
    if episode is None:
        return dict(confirmed=False, status='no_bounded_pre_D1_approach_episode',
                    frozen_D1_approach=frozen)
    sign = 1 if side == 'long' else -1
    for bar in hourly:
        if bar['open_time_ms'] < permission or bar['close_time_ms'] > cutoff:
            continue
        if (sign*(bar['open']-level) > 0
                or sign*(bar['close']-(bounds[1] if side=='long' else bounds[0])) <= 0):
            continue
        piercing = classify_level_piercing(level,bar['close'],side)
        if not piercing['breakout_confirmed']:
            continue
        before = replay_breakout_state(hourly,level,bar['open_time_ms'],episode,side,
                                       pullback_measure='body')
        if not before['trigger_armed'] or before['blocked']:
            continue
        return dict(confirmed=True, status='first_eligible_closed_H1_body_breakout',
            known_at_ms=bar['close_time_ms'], signal_bar=deepcopy(bar),
            eligibility_cutoff_ms=bar['open_time_ms'], before_trigger_bar=before,
            frozen_D1_approach=frozen, closed_price_piercing=piercing,
            trigger_bar_cannot_qualify_itself=True, first_eligible_event_latched=True)
    return dict(confirmed=False, status='wait_eligible_closed_H1_body_breakout',
                frozen_D1_approach=frozen)


def _reviewed_lp_confirmation(result, rule, hourly, level, bounds, cutoff, at, permission, event):
    side = rule['direction']
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    closed_prefix(h, permission, HOUR, limit=len(h))
    eligible = (_bar(bar, HOUR) for bar in h if bar['open_time_ms'] >= permission)
    edge = bounds[1] if side == 'long' else bounds[0]
    def beyond(value):
        return value > edge if side == 'long' else value < edge

    first = next((b for b in eligible if beyond(b['low' if side == 'long' else 'high'])), None)
    rule.update(applies=True, confirmation_known_at_ms=first['close_time_ms'] if first else None)
    fresh = first is not None and first['close_time_ms'] == cutoff == at
    price = h[-1]['close'] if event is None else event['price']
    sign = 1 if side == 'long' else -1
    rule['observed_price'] = price
    trigger = None
    status = 'wait_fresh_full_H1_after_D1_LP'
    if first is not None:
        lost_side = any(not beyond(bar['close']) for bar in h
                        if bar['close_time_ms'] > first['close_time_ms'])
        if lost_side:
            status = 'reviewed_full_H1_side_lost'
        elif fresh and beyond(price) and price_within_breakout_limit(price, level):
            trigger = 'full_closed_H1'
        elif not price_within_breakout_limit(first['close'], level):
            status = 'wait_return_after_distant_reviewed_full_H1'
            if beyond(price) and confirmation_price_in_zone(price, level, sign):
                trigger = 'observed_return_after_full_H1'
        else:
            status = 'reviewed_full_H1_close_not_current_or_side_lost'

    if trigger is None:
        rule.update(status=status, trigger=None, trigger_met=False, setup_ready=False)
        return {**result, 'reason':status, 'action':'wait', 'execution_signal':False, 'predicts_entry':False,
                'setup_ready':False, 'execution_condition':dict(rule), 'reviewed_entry_family':dict(rule)}

    signal_open = permission - DAY
    cycle = f"{signal_open}:{float(level).hex()}:{side}"
    rule.update(status=FULL_H1_LP_FAMILY, trigger=trigger, trigger_met=True,
                execution_signal=True, setup_ready=True, signal_bar=first, setup_cycle=cycle)
    ready = {**result, 'action':side, 'predicts_entry':True, 'execution_signal':True, 'setup_ready':True,
             'execution_supported':True, 'predicted_direction':side, 'chosen_direction':side,
             'chosen_direction_source':'source_reviewed_explicit_entry_family', 'selected_setup':'daily_false_breakout',
             'reason':FULL_H1_LP_FAMILY, 'execution_condition':dict(rule), 'reviewed_entry_family':dict(rule),
             'setup_cycle':cycle}
    return apply_setup_expiry(ready, setup_known_at_ms=permission, observed_at_ms=at)


def apply_reviewed_entry_family(base, daily, hourly, level, cutoff, signal_daily_open, *,
        entry_family_review=None, level_bounds=None, price_event=None,
        market_symbol=None, market_category=None, entry_policy=AUTO_POLICY):
    """Apply the explicit family on its reviewed D1, market and level."""
    if entry_family_review is None:
        return dict(base)
    if (type(cutoff) is not int or cutoff < 0 or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open < 0
            or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('reviewed_entry_family_invalid_time')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (tuple, list)) or len(bounds) != 2
            or not all(_positive(value) for value in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError('reviewed_entry_family_invalid_level_bounds')
    if entry_policy not in (*POLICIES, AUTO_POLICY):
        raise ValueError('reviewed_entry_family_invalid_entry_policy')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    permission = signal_daily_open+DAY
    if (not isinstance(base, dict) or base.get('schema') != SCHEMA
            or base.get('action') not in ('long', 'short', 'wait')
            or type(base.get('execution_signal')) is not bool
            or base.get('automatic_order_execution_allowed') is not False
            or type(base.get('decision_time_ms')) is not int or base['decision_time_ms'] != cutoff
            or type(base.get('observed_at_ms')) is not int or base['observed_at_ms'] != at):
        raise ValueError('reviewed_entry_family_requires_exact_time_public_base')
    for key in ('setup_expiry', 'daily_prerequisite_ledger', 'prerequisite_majority',
                'execution_condition', 'confirmation_zone_policy', 'automatic_confirmation_zone_selection',
                'reviewed_confirmation_zone', 'prior_atr_chop', 'extended_confirmation_retest',
                'reviewed_H1_LP_direction_veto', 'daily_direction_guard'):
        if base.get(key) is not None and not isinstance(base[key], dict):
            raise ValueError('reviewed_entry_family_invalid_base_context')
    cycles = {f'{signal_daily_open}:{float(level).hex()}:{side}' for side in ('long', 'short')}
    ordinary_cycle = base.get('setup_cycle') in cycles
    if base.get('selected_setup') == 'no_reaction_breakout':
        cycles.update(f'{permission}:{level:.12g}:{side}:reviewed_no_reaction_breakout'
                      for side in ('long','short'))
    if base.get('setup_cycle') not in cycles:
        raise ValueError('reviewed_entry_family_original_D1_cycle_mismatch')
    expiry = base.get('setup_expiry') or {}
    if (expiry.get('setup_known_at_ms') != permission
            or expiry.get('deadline_ms') != permission+SCENARIO_LIFETIME_MS
            or expiry.get('lifetime_ms') != SCENARIO_LIFETIME_MS
            or expiry.get('observed_at_ms') != at or expiry.get('setup_cycle') != base['setup_cycle']):
        raise ValueError('reviewed_entry_family_original_30h_mismatch')
    d, context = _context(entry_family_review, daily, level, bounds, signal_daily_open,
                          market_symbol, market_category)
    ledger, majority = base.get('daily_prerequisite_ledger') or {}, base.get('prerequisite_majority') or {}
    if (ledger.get('cutoff_ms') != cutoff or ledger.get('context_known_at_ms') != permission
            or ledger.get('signal_daily_open_time_ms') != signal_daily_open
            or ledger.get('context_bar_open_times') != [b['open_time_ms'] for b in d[-4:]]
            or ledger.get('daily_scale_method') != AUTHOR_SCALE
            or not isinstance(ledger.get('facts'), list) or majority.get('cutoff_ms') != permission):
        raise ValueError('reviewed_entry_family_requires_causal_author_D1_ledger')
    counted = count_prerequisites(ledger['facts'], permission)
    if (any(fact.get('timeframe') != 'D1' for fact in counted['votes'])
            or majority.get('counts') != counted['counts'] or majority.get('votes') != counted['votes']
            or majority.get('chosen_direction') != counted['chosen_direction']
            or any(type(value) is not int for value in (majority.get('counts') or {}).values())):
        raise ValueError('reviewed_entry_family_D1_assessment_mismatch')
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    side = context['direction']
    rule = dict(rule_version=RULE_VERSION, applies=False, execution_signal=False, review=context,
        entry_family=context['entry_family'], direction=side, original_D1_known_at_ms=permission,
        deadline_ms=permission+SCENARIO_LIFETIME_MS, observed_at_ms=at,
        prerequisite_counts=deepcopy(counted['counts']), prerequisite_votes_changed=False,
        previous_action=base['action'], previous_selected_setup=base.get('selected_setup'),
        model_probabilities_changed=False, trigger_latched=False,
        final_daily_direction_guard_required=True, expiry_clock_reset=False,
        deduplication_policy='unchanged_external_consume_once',
        exact_fill_assumed=False, automatic_order_execution_allowed=False)

    def preserve(status, **details):
        return {**result, 'reviewed_entry_family': {**rule, 'status':status, **details}}

    if not result['setup_expiry']['active']:
        return preserve('original_D1_scenario_not_active')
    if result.get('duplicate_signal_suppressed'):
        return preserve('already_consumed_signal_preserved')
    if context['entry_family'] == FULL_H1_LP_FAMILY:
        if not any(v['prerequisite_id'] == 'D1.false_breakout' and v['direction'] == side
                   for v in counted['votes']):
            raise ValueError('reviewed_full_H1_requires_aligned_D1_false_breakout')
        if (not ordinary_cycle or counted['chosen_direction'] not in (None, side)
                or (base.get('daily_direction_guard') or {}).get('blocked_existing_signal')
                or (base.get('reviewed_H1_LP_direction_veto') or {}).get('applied')):
            return preserve('existing_direction_or_cycle_restriction_preserved')
        return _reviewed_lp_confirmation(result, rule, hourly, level, bounds, cutoff, at, permission, event)
    if result['execution_signal']:
        return preserve('existing_independent_execution_preserved')
    if not ordinary_cycle:
        return preserve('existing_reviewed_cycle_preserved')
    if result['action'] != 'wait':
        return preserve('only_existing_WAIT_can_be_supplemented')
    if counted['chosen_direction'] not in (None, side):
        return preserve('reviewed_family_opposes_resolved_D1_majority')
    if (base.get('daily_direction_guard') or {}).get('blocked_existing_signal'):
        return preserve('existing_daily_direction_veto_preserved')
    if (base.get('reviewed_H1_LP_direction_veto') or {}).get('applied'):
        return preserve('existing_reviewed_risky_H1_veto_preserved')
    inherited = (base.get('confirmation_zone_policy') or {}).get('entry_policy')
    selected = (base.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')
    old = base.get('execution_condition') or {}
    if ('after_full_H1_zone' in (entry_policy, inherited, selected)
            or (base.get('reviewed_confirmation_zone') or {}).get('applies')
            or old.get('policy') == 'wait_for_level_proximity'):
        return preserve('existing_full_H1_zone_obligation_preserved')
    if (old.get('full_H1_or_ATR_alone_sufficient') is False
            or old.get('one_ATR_entry_permitted') is False
            or (base.get('extended_confirmation_retest') or {}).get('applies')):
        return preserve('existing_explicit_confirmation_or_retest_obligation_preserved')
    inherited_prior = base.get('prior_atr_chop') or {}
    if (inherited_prior.get('direction') in (None, side)
            and (inherited_prior.get('applies') or inherited_prior.get('block_ATR_entry'))):
        return preserve('existing_prior_ATR_obligation_preserved')
    family = context['entry_family']
    if family == ATR_FAMILY and event is None:
        return preserve('wait_current_observed_price')
    # Existing prefix validation enforces exact boundaries and continuity;
    # future OHLC is discarded before any numerical inspection.
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    for bar in h:
        _bar(bar, HOUR)
    closed_prefix(h, permission, HOUR, limit=len(h))
    prior = assess_prior_atr_chop(h, level, cutoff, signal_daily_open, side, level_bounds=bounds)
    rule['prior_ATR_chop'] = prior
    if prior['applies'] or prior['block_ATR_entry']:
        return preserve('prior_ATR_confirmation_obligation_preserved')
    if family == CLOSED_BODY_FAMILY:
        observation = _first_qualified_body(h,level,bounds,cutoff,signal_daily_open,side)
        rule.update(applies=True, closed_body_observation=observation)
        if not observation['confirmed']:
            return preserve(observation['status'])
        if observation['known_at_ms'] != cutoff or at != cutoff:
            return preserve('closed_body_trigger_not_current_boundary')
        price = h[-1]['close'] if event is None else event['price']
        sign = 1 if side == 'long' else -1
        band_held = sign*(price-(bounds[1] if side == 'long' else bounds[0])) > 0
        rule.update(observed_price=price, level_band_held=band_held,
            observation_source='closed_H1_close' if event is None else 'observed_price_event',
            delayed_quote_cannot_redeem_old_close=True, ongoing_H1_extremes_used=False)
        if not band_held:
            return preserve('closed_body_current_quote_lost_outgoing_side')
    else:
        atr = closed_author_atr(h, cutoff, interval_ms=HOUR)
        sign = 1 if side == 'long' else -1
        distance, target = sign*(event['price']-level), level+sign*atr['value']
        if not all(math.isfinite(value) for value in (distance, target)):
            raise ValueError('reviewed_entry_family_nonfinite_quote_distance')
        met = distance >= atr['value'] or math.isclose(distance, atr['value'], rel_tol=1e-12)
        band_held = sign*(event['price']-(bounds[1] if side == 'long' else bounds[0])) > 0
        piercing = classify_level_piercing(level,event['price'],side)
        rule.update(applies=True, closed_H1_ATR=atr, observed_price=event['price'],
            current_directional_distance=distance, threshold_price=target, threshold_met=met,
            level_band_held=band_held, current_price_piercing=piercing, ongoing_H1_extremes_used=False)
        if not met or not band_held or not piercing['breakout_confirmed']:
            return preserve('wait_current_quote_one_H1_ATR_beyond_level')
    cycle = f'{signal_daily_open}:{float(level).hex()}:{side}'
    rule.update(execution_signal=True, trigger=family, status=family, setup_cycle=cycle)
    result = {**result, 'action':side, 'predicts_entry':True, 'execution_signal':True,
        'setup_ready':True, 'execution_supported':True, 'predicted_direction':side,
        'chosen_direction':side, 'chosen_direction_source':'source_reviewed_explicit_entry_family',
        'selected_setup':'reviewed_explicit_entry_family', 'reason':family,
        'execution_condition':deepcopy(rule), 'reviewed_entry_family':deepcopy(rule),
        'setup_cycle':cycle, 'observed_at_ms':at, 'research_only':True,
        'automatic_order_execution_allowed':False}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)
