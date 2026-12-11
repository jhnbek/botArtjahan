"""Author's D1 false-breakout direction and observed entry conditions.

Explicit policy parameters distinguish confirmed instructions from unresolved
numeric definitions. This module never selects a policy by scenario identity.
"""
from __future__ import annotations

import math

from .detector_prototype import PARANORMAL_RANGE_ATR, is_paranormal_range
from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_prerequisites import analyze_prerequisites
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_author_atr import closed_author_atr


def assess_daily_false_breakout(daily, hourly, level, cutoff, signal_daily_open, *,
                                near_close_fraction=None, level_bounds=None,
                                experimental_pn_widen=False, pn_timeframe=None,
                                price_event=None, daily_scale_method='legacy_prior_TR14'):
    """Return a D1 direction constraint and separate readiness/execution facts.

    Very-near D1 closes require a full closed H1 or an observed one-H1-ATR move.
    The numeric very-near boundary is required explicitly; None leaves it
    unresolved for closes already inside the ordinary 0.2--0.3% entry band.
    Widening is an off-by-default experiment using *past* unsuccessful H1s.
    """
    if daily_scale_method not in ('legacy_prior_TR14','author_prior_closed_D1_ATR5'):
        raise ValueError('unknown_daily_false_breakout_scale_method')
    if (type(cutoff) is not int or type(signal_daily_open) is not int
            or cutoff % HOUR or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('daily_lp_requires_closed_signal_D1_and_H1_boundary')
    if isinstance(level, bool) or not isinstance(level, (int, float)) or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_daily_lp_level')
    if near_close_fraction is not None and (
            isinstance(near_close_fraction, bool) or not isinstance(near_close_fraction, (int, float))
            or not math.isfinite(near_close_fraction) or not 0 <= near_close_fraction <= .003):
        raise ValueError('invalid_daily_lp_near_close_policy')
    if type(experimental_pn_widen) is not bool or pn_timeframe not in (None, 'D1', 'H1'):
        raise ValueError('invalid_daily_lp_pn_policy')
    if experimental_pn_widen and pn_timeframe is None:
        raise ValueError('pn_timeframe_required_for_widening_experiment')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_daily_lp_level_bounds')
    daily_close = signal_daily_open+DAY
    d = closed_prefix(daily, daily_close, DAY)
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    signal = d[-1]
    if signal['open_time_ms'] != signal_daily_open:
        raise ValueError('daily_lp_signal_bar_unavailable')
    atr = closed_hourly_atr(h, cutoff)['value']
    analysis = (analyze_prerequisites(d, level) if daily_scale_method=='legacy_prior_TR14'
                else analyze_prerequisites_with_author_atr(d, level))
    candidates = [side for side in ('long', 'short') if any(
        e['code'] in ('false_breakout', 'false_breakout_two_bar') for e in analysis['evidence'][side])]
    result = dict(applies=False, direction=None, daily_close_time_ms=daily_close,
                  decision_time_ms=cutoff, predicts_entry_window_readiness=False,
                  execution_signal=False, exact_fill_assumed=False,
                  experimental_pn_widen=experimental_pn_widen, pn_timeframe=pn_timeframe,
                  near_close_fraction=near_close_fraction, research_only=True,
                  automatic_order_execution_allowed=False)
    if daily_scale_method=='author_prior_closed_D1_ATR5':
        result.update(daily_scale_method=daily_scale_method,daily_ATR=analysis['scale_evidence'],
            piercing_method=analysis['piercing_method'],
            uncertain_false_breakouts=analysis['uncertain_false_breakouts'])
    observed_price = None
    observed_time = None
    if price_event is not None:
        if (not isinstance(price_event, dict) or set(price_event) != {'price', 'observed_at_ms'}
                or type(price_event['observed_at_ms']) is not int
                or not cutoff <= price_event['observed_at_ms'] < cutoff+HOUR
                or isinstance(price_event['price'], bool) or not isinstance(price_event['price'], (int, float))
                or not math.isfinite(price_event['price']) or price_event['price'] <= 0):
            raise ValueError('invalid_daily_lp_causal_price_observation')
        observed_price, observed_time = price_event['price'], price_event['observed_at_ms']
    if len(candidates) != 1:
        return {**result, 'status':'no_unique_closed_daily_false_breakout'}
    side = candidates[0]
    sign = 1 if side == 'long' else -1
    post = [b for b in h if b['open_time_ms'] >= daily_close]
    # Conservative research cancellation of this particular D1 setup. Other
    # learned/explicit setups remain available after its side is lost.
    invalid = next((b for b in post if sign*(b['close']-level) <= 0), None)
    if invalid is not None:
        return {**result, 'status':'daily_false_breakout_return_side_lost',
                'invalidated_at_ms':invalid['close_time_ms'], 'former_direction':side,
                'cancellation_is_research_convention':True}
    distance = sign*(signal['close']/level-1.)
    # PN classification always uses the author's scale, even when an explicit
    # historical caller requests legacy false-breakout geometry. Freeze before
    # the assessed D1; neither its own range nor the following day enters ATR.
    pn_daily_atr = closed_author_atr(d[:-1], signal_daily_open, interval_ms=DAY)
    pn_scale = pn_daily_atr['value']
    pn_daily = is_paranormal_range(signal['high'], signal['low'], pn_scale)
    pn_hourly = False
    pn_hourly_evidence = None
    for i, b in enumerate(h if pn_timeframe == 'H1' else []):
        if b['open_time_ms'] < signal_daily_open or i < 10:
            continue
        prior_evidence = closed_author_atr(h, b['open_time_ms'], interval_ms=HOUR)
        prior = prior_evidence['value']
        if is_paranormal_range(b['high'], b['low'], prior):
            pn_hourly = True
            pn_hourly_evidence = dict(open_time_ms=b['open_time_ms'],
                known_at_ms=b['close_time_ms'], range=b['high']-b['low'],
                range_prior_ATR=(b['high']-b['low'])/prior,
                body_prior_ATR=abs(b['close']-b['open'])/prior,
                prior_author_ATR=prior_evidence)
            break
    ordinary = sorted(level*(1+sign*f) for f in (.002, .003))
    possible_prior_visit = any(b['low'] <= ordinary[1] and b['high'] >= ordinary[0] for b in post)
    pn_qualifies = pn_daily if pn_timeframe == 'D1' else pn_hourly if pn_timeframe == 'H1' else False
    widened = experimental_pn_widen and pn_qualifies and bool(post) and not possible_prior_visit
    zone = sorted(level*(1+sign*f) for f in (.002, .005 if widened else .003))
    result.update(applies=True, direction=side, daily_signal_bar=signal,
                  daily_lp_evidence=analysis['evidence'][side], initial_close_distance_fraction=distance,
                  daily_body_prior_ATR=abs(signal['close']-signal['open'])/pn_scale,
                  daily_range_prior_ATR=(signal['high']-signal['low'])/pn_scale,
                  pn_daily_ATR_evidence=pn_daily_atr,
                  pn_hourly_evidence=pn_hourly_evidence,
                  paranormal_criterion='High-Low >= 1.8 prior closed author ATR',
                  paranormal_minimum_range_ATR=PARANORMAL_RANGE_ATR,
                  body_used_for_PN_classification=False,
                  pn_daily=pn_daily, pn_hourly=pn_hourly, widened=widened,
                  widening_wait_one_closed_H1_is_experimental_convention=True,
                  prior_H1_range_may_have_visited_base_zone=possible_prior_visit,
                  entry_zone=dict(lower=zone[0], upper=zone[1]),
                  current_h1_atr=atr, one_atr_price=level+sign*atr,
                  observed_price=observed_price, observed_at_ms=observed_time,
                  cancellation_is_research_convention=True)
    if near_close_fraction is None and distance <= .003:
        return {**result, 'status':'very_near_D1_close_boundary_unresolved'}
    is_near = near_close_fraction is not None and distance <= near_close_fraction+1e-12
    if is_near:
        first_full = next((b for b in post if (
            b['low'] > bounds[1] if side == 'long' else b['high'] < bounds[0])), None)
        full_now = first_full is not None and first_full['close_time_ms'] == cutoff
        observed_atr = observed_price is not None and sign*(observed_price-level) >= atr
        return {**result, 'status':'near_D1_full_H1_or_one_ATR',
                'predicts_entry_window_readiness':first_full is not None or observed_atr,
                'execution_signal':full_now or observed_atr,
                'full_H1_known_at_ms':first_full['close_time_ms'] if first_full else None,
                'trigger':'full_closed_H1' if full_now else 'observed_one_H1_ATR' if observed_atr else None}
    if cutoff == daily_close and ordinary[0] <= signal['close'] <= ordinary[1] and price_event is None:
        observed_price, observed_time = signal['close'], cutoff
    hit = observed_price is not None and zone[0] <= observed_price <= zone[1]
    return {**result, 'status':'daily_LP_near_level_entry' if hit else 'daily_LP_waiting_for_level_proximity',
            'predicts_entry_window_readiness':True,
            'execution_signal':hit, 'observed_price':observed_price, 'observed_at_ms':observed_time,
            'trigger':'observed_level_proximity' if hit else None}


def combine_daily_rule(base_decision, daily_rule):
    """Preserve the learned fallback when the specific daily setup is absent."""
    if not daily_rule['applies']:
        return {**base_decision, 'daily_false_breakout':daily_rule}
    ready = daily_rule['predicts_entry_window_readiness']
    return {**base_decision, 'base_decision':base_decision,
            'daily_false_breakout':daily_rule,
            'predicted_direction':daily_rule['direction'],
            'direction_overridden_by_closed_D1':base_decision['predicted_direction'] != daily_rule['direction'],
            'predicts_entry':ready, 'predicts_entry_window_readiness':ready,
            'execution_signal':daily_rule['execution_signal'], 'execution_trigger':daily_rule,
            'selected_setup':'daily_false_breakout', 'reason':daily_rule['status'],
            'strategy_family_fully_identified':daily_rule['status'] != 'very_near_D1_close_boundary_unresolved',
            'exact_fill_assumed':False, 'automatic_order_execution_allowed':False}


def predict_d1_guided(daily, hourly, level, cutoff, signal_daily_open, base_model, policy, *,
                      level_bounds=None, price_event=None):
    from .unified_setup_pipeline import predict_unified
    if (policy.get('schema') != 'closed_D1_false_breakout_v1'
            or policy.get('near_close_fraction') != .003 or policy.get('pn_timeframe') != 'D1'
            or type(policy.get('experimental_pn_widen')) is not bool
            or policy.get('automatic_order_execution_allowed') is not False):
        raise ValueError('unsupported_frozen_daily_lp_policy')
    rule = assess_daily_false_breakout(daily, hourly, level, cutoff, signal_daily_open,
        near_close_fraction=policy['near_close_fraction'], level_bounds=level_bounds,
        experimental_pn_widen=policy['experimental_pn_widen'], pn_timeframe=policy['pn_timeframe'],
        price_event=price_event)
    base = predict_unified(daily, hourly, level, cutoff, signal_daily_open, base_model,
                            level_bounds=level_bounds, price_event=price_event)
    return combine_daily_rule(base, rule)
