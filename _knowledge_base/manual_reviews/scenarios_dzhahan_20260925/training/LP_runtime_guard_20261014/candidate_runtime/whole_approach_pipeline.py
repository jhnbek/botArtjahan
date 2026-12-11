"""Causal research candidate; existing models and teacher labels stay frozen.

Close-to-close runs are observable geometry, not proof of intrabar continuity.
The frozen v2 policy also invokes the symmetric author-confirmed half-ATR body
and post-chop retouch state machine. The old explicit LONG evidence API remains
available for reproducing earlier experiments; exact execution needs a price event.
"""
from __future__ import annotations

import math

from .prepare_market_training import HOUR, closed_prefix
from .scenario_breakout_approach import assess_long_approach_path
from .scenario_hourly_atr import closed_hourly_atr
from .scenario_breakout_state import RULE_VERSION, replay_breakout_state, observe_trigger
from .scenario_full_bar_confirmation import (
    SETUP as CONFIRMATION_SETUP, evaluate_full_bar_confirmation, evaluate_confirmation_execution)
from .scenario_image_features import FEATURE_NAMES as BASE_NAMES
from .scenario_model import features_for_entry

EXTRA_NAMES = (
    'full_bar_beyond', 'full_bar_run', 'close_distance_h1_atr',
    'closed_crossings_since_d1', 'run_origin_distance_atr', 'run_progress_atr',
    'run_bars', 'run_origin_known', 'last_cross_origin_distance_atr',
    'last_cross_origin_known', 'bars_since_closed_cross', 'returned_after_cross',
    'whole_approach_skip_if_uninterrupted',
)
FEATURE_NAMES = tuple(BASE_NAMES) + EXTRA_NAMES
SCHEMA = 'closed_h1_whole_approach_geometry_v2_symmetric'


def trajectory(bars, level, cutoff, daily_close, direction):
    """Retain run origin across advancing closes and freeze ATR at that origin.

    A non-advancing close ends a *close run*, not necessarily the author's
    uninterrupted approach. Previous crossing memory survives that event.
    A close crossing is explicitly not a qualified repeated breakout.
    All retained history is used: shifting an 80-bar window must not move an
    origin. Origins truncated by the supplied history remain unknown.
    """
    if direction not in ('long', 'short') or not math.isfinite(level) or level <= 0:
        raise ValueError('invalid_trajectory_side_or_level')
    h = closed_prefix(bars, cutoff, HOUR, limit=len(bars))
    atr = closed_hourly_atr(h, cutoff)['value']
    sign = 1 if direction == 'long' else -1
    origin = None
    last_cross = None
    crossings = 0
    full_run = 0
    for i, b in enumerate(h):
        if i and sign * (b['close'] - h[i-1]['close']) > 0:
            if origin is None:
                origin = i - 1
        else:
            origin = None
        full = sign * ((b['low'] if sign == 1 else b['high']) - level) > 0
        full_run = full_run + 1 if full else 0
        if (i and b['open_time_ms'] >= daily_close
                and sign * (h[i-1]['close'] - level) <= 0
                and sign * (b['close'] - level) > 0):
            crossings += 1
            last_cross = (i, origin)

    def measurement(index):
        if index is None or index < 9:
            return None
        start = h[index]
        frozen = closed_hourly_atr(h[:index+1], start['close_time_ms'])['value']
        distance = sign * (level - start['close']) / frozen
        progress = sign * (h[-1]['close'] - start['close']) / frozen
        return dict(origin_time_ms=start['close_time_ms'], origin_price=start['close'],
                    atr_at_origin=frozen, distance_atr=distance, progress_atr=progress)

    current = measurement(origin)
    crossed = measurement(last_cross[1]) if last_cross else None
    # Invoke the author's whole-path helper with uncertainty preserved. Neither
    # candle colour nor a close run proves the significant-pullback condition.
    rule = None
    m = crossed or current
    if direction == 'long' and m and m['origin_price'] < level:
        rule = assess_long_approach_path(
            [m['origin_price'], h[-1]['close']], level, m['atr_at_origin'], None)
    features = dict(
        full_bar_beyond=float(full_run > 0), full_bar_run=float(full_run),
        close_distance_h1_atr=sign * (h[-1]['close'] - level) / atr,
        closed_crossings_since_d1=float(crossings),
        run_origin_distance_atr=current['distance_atr'] if current else 0.,
        run_progress_atr=current['progress_atr'] if current else 0.,
        run_bars=float(len(h)-1-origin) if origin is not None else 0.,
        run_origin_known=float(current is not None),
        last_cross_origin_distance_atr=crossed['distance_atr'] if crossed else 0.,
        last_cross_origin_known=float(crossed is not None),
        bars_since_closed_cross=float(len(h)-1-last_cross[0]) if last_cross else 0.,
        returned_after_cross=float(last_cross is not None and sign*(h[-1]['close']-level) < 0),
        whole_approach_skip_if_uninterrupted=float(
            m is not None and m['distance_atr'] >= 1),
    )
    return features, dict(current_close_run=current, retained_crossing_origin=crossed,
                          author_rule=rule, significant_pullback_confirmed=None,
                          repeated_setup_qualified=None, intrabar_continuity_proven=False)


def entry_features(bars, level, cutoff, daily_close, direction):
    h = closed_prefix(bars, cutoff, HOUR)
    extra, audit = trajectory(bars, level, cutoff, daily_close, direction)
    return {**features_for_entry(h, level, direction), **extra}, audit


def confirmed_approach_gate(bars, level, cutoff, direction, evidence=None):
    """Enforce only causally supplied, explicitly confirmed LONG evidence.

    Evidence must be an independent setup observation, not a hindsight label.
    A repeat requires explicit qualification; number of wick touches is never
    sufficient. This API does not manufacture missing author definitions.
    """
    if direction != 'long':
        return dict(blocked=False, status='long_rule_not_applicable')
    if evidence is None:
        return dict(blocked=False, status='approach_evidence_unavailable')
    required = {'origin_time_ms', 'known_at_ms', 'origin_price',
                'uninterrupted_confirmed', 'qualified_repeat_known_at_ms'}
    if set(evidence) != required:
        raise ValueError('invalid_approach_evidence_schema')
    origin, known = evidence['origin_time_ms'], evidence['known_at_ms']
    repeat = evidence['qualified_repeat_known_at_ms']
    if (type(origin) is not int or type(known) is not int or origin % HOUR
            or origin > known or known > cutoff
            or (repeat is not None and (type(repeat) is not int or repeat < origin or repeat > cutoff))):
        raise ValueError('noncausal_approach_evidence')
    h = closed_prefix(bars, cutoff, HOUR, limit=len(bars))
    at_origin = next((b for b in h if b['close_time_ms'] == origin), None)
    if at_origin is None or evidence['origin_price'] != at_origin['close']:
        raise ValueError('approach_origin_not_bound_to_observed_close')
    atr = closed_hourly_atr(h, origin)['value']
    prices = [at_origin['close']] + [b['close'] for b in h if b['close_time_ms'] > origin]
    rule = assess_long_approach_path(prices, level, atr, evidence['uninterrupted_confirmed'])
    blocked = rule['first_breakout_permitted'] is False and repeat is None
    return dict(blocked=blocked, status='wait_for_qualified_repeat' if blocked else
                'qualified_repeat_observed' if repeat is not None else rule['action'],
                rule=rule, qualified_repeat_known_at_ms=repeat)


def score(features, model):
    if (model.get('feature_schema') != SCHEMA or model.get('feature_names') != list(FEATURE_NAMES)
            or model.get('automatic_order_execution_allowed') is not False):
        raise ValueError('invalid_whole_approach_model_schema')
    if set(features) != set(FEATURE_NAMES):
        raise ValueError('invalid_whole_approach_features')
    for key in ('weights', 'mean', 'scale'):
        if len(model[key]) != len(FEATURE_NAMES) or any(
                isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                for v in model[key]):
            raise ValueError('invalid_whole_approach_parameters')
    if any(v <= 0 for v in model['scale']) or not math.isfinite(model['bias']):
        raise ValueError('invalid_whole_approach_scale_or_bias')
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           for v in features.values()):
        raise ValueError('invalid_whole_approach_feature_value')
    value = model['bias'] + math.fsum(
        (features[n]-m)/s*w for n,m,s,w in zip(
            FEATURE_NAMES, model['mean'], model['scale'], model['weights']))
    if not math.isfinite(value):
        raise ValueError('nonfinite_whole_approach_score')
    return value


def predict_entry(bars, level, cutoff, daily_close, direction, model, *, evidence=None, price_event=None,
                  level_bounds=None):
    if cutoff < daily_close:
        raise ValueError('entry_precedes_daily_confirmation')
    features, audit = entry_features(bars, level, cutoff, daily_close, direction)
    raw = score(features, model)
    setup = model.get('entry_setup', 'learned_readiness_with_breakout_filter')
    if setup == CONFIRMATION_SETUP:
        if evidence is not None:
            raise ValueError('confirmation_setup_uses_closed_bars_not_retouch_evidence')
        confirmation = evaluate_full_bar_confirmation(
            bars, level, cutoff, daily_close, direction, level_bounds=level_bounds)
        policy = model.get('execution_policy', 'immediate_close')
        execution = evaluate_confirmation_execution(confirmation, policy=policy, price_event=price_event)
        ready = execution['setup_confirmed']
        return dict(raw_entry_score=raw, predicts_entry=ready,
                    approach_gate=dict(blocked=False, status='separate_confirmation_setup'),
                    automatic_approach_gate=confirmation,
                    predicts_entry_window_readiness=ready,
                    execution_trigger=confirmation['confirmation_event'] if policy == 'immediate_close' else execution,
                    execution_assessment=execution, execution_policy=policy,
                    execution_signal=execution['trigger_met'], decision_source='explicit_closed_H1_confirmation_setup',
                    entry_setup=setup, raw_score_is_diagnostic_only=True,
                    trajectory=audit, decision_time_ms=cutoff,
                    exact_fill_assumed=False, research_only=True, automatic_order_execution_allowed=False)
    if setup != 'learned_readiness_with_breakout_filter':
        raise ValueError('unknown_frozen_entry_setup')
    gate = confirmed_approach_gate(bars, level, cutoff, direction, evidence)
    policy = model.get('breakout_policy')
    automatic = None
    trigger = None
    if policy is not None:
        if policy.get('version') != RULE_VERSION or policy.get('pullback_measure') != 'body':
            raise ValueError('unsupported_frozen_breakout_policy')
        automatic = replay_breakout_state(bars, level, cutoff, daily_close, direction,
                                           pullback_measure=policy['pullback_measure'])
        if price_event is not None:
            trigger = observe_trigger(automatic, **price_event)
    ready = raw >= 0 and not gate['blocked'] and not (automatic and automatic['blocked'])
    return dict(raw_entry_score=raw, predicts_entry=bool(ready),
                entry_setup=setup, decision_source='learned_score_and_breakout_filter',
                approach_gate=gate, automatic_approach_gate=automatic,
                predicts_entry_window_readiness=bool(ready),
                execution_trigger=trigger, execution_signal=bool(ready and trigger and trigger['trigger_met']),
                trajectory=audit, decision_time_ms=cutoff,
                research_only=True, automatic_order_execution_allowed=False)
