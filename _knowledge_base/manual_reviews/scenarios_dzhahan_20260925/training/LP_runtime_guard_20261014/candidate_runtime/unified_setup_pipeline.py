"""Joint WAIT/SHORT/LONG research model with causal, branch-local rules.

No scenario identity, captions, author direction or future entry hour is an
inference input. Other learned patterns remain readiness only: selecting the
complete author's strategy family is a separate, partially labelled problem.
"""
from __future__ import annotations

import math
import numpy as np

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_breakout_state import replay_breakout_state, observe_trigger
from .scenario_full_bar_confirmation import evaluate_full_bar_confirmation, evaluate_confirmation_execution
from .train_market_context_direction import context_features, FEATURE_NAMES as CONTEXT_NAMES
from .whole_approach_pipeline import entry_features, FEATURE_NAMES as ENTRY_NAMES

SIDES = ('short', 'long')
CLASSES = ('wait', 'short', 'long')
SCHEMA = 'joint_closed_context_two_sided_approach_v1'
AUTHOR_ATR_SCHEMA = 'joint_closed_context_author_ATR_LP_prebar_v3'
RULE_FEATURES = ('blocked_first_or_chop', 'touch_armed', 'repeat_armed', 'pullback_known',
                 'first_contact_known', 'first_contact_skipped', 'chop_active',
                 'full_confirmation_now', 'full_confirmation_active')
FEATURE_NAMES = tuple(CONTEXT_NAMES) + tuple(
    f'{side}_{name}' for side in SIDES for name in (*ENTRY_NAMES, *RULE_FEATURES)
) + ('hours_since_daily_close',)


def schema_feature_names(schema):
    """Keep historical weights isolated from the versioned author-ATR inputs."""
    if schema == SCHEMA:
        return FEATURE_NAMES
    if schema == AUTHOR_ATR_SCHEMA:
        from .scenario_author_model_features import CONTEXT_FEATURE_NAMES, ENTRY_FEATURE_NAMES
        return tuple(CONTEXT_FEATURE_NAMES) + tuple(
            f'{side}_{name}' for side in SIDES for name in (*ENTRY_FEATURE_NAMES, *RULE_FEATURES)
        ) + ('hours_since_daily_close',)
    raise ValueError('invalid_joint_model_schema')


def _build_snapshot(daily, hourly, level, cutoff, signal_daily_open, *, level_bounds=None,
                    feature_schema=SCHEMA):
    """Closed snapshots only; compute both sides without a teacher transform."""
    schema_feature_names(feature_schema)
    context_builder, entry_builder = context_features, entry_features
    if feature_schema == AUTHOR_ATR_SCHEMA:
        from .scenario_author_model_features import context_features as context_builder, entry_features as entry_builder
    features, timing = context_builder(daily, hourly, level, cutoff, signal_daily_open)
    states = {}
    for side in SIDES:
        entry, _ = entry_builder(hourly, level, cutoff, signal_daily_open+DAY, side)
        state = replay_breakout_state(hourly, level, cutoff, signal_daily_open+DAY, side,
                                      pullback_measure='body')
        confirmation = evaluate_full_bar_confirmation(
            hourly, level, cutoff, signal_daily_open+DAY, side, level_bounds=level_bounds)
        first = state['first_contact']
        rule = dict(blocked_first_or_chop=float(state['blocked']),
                    touch_armed=float(state['trigger_armed']), repeat_armed=float(state['repeat_touch_armed']),
                    pullback_known=float(state['qualifying_pullback'] is not None),
                    first_contact_known=float(first is not None),
                    first_contact_skipped=float(first is not None and first['skipped']),
                    chop_active=float(state['chop_active']),
                    full_confirmation_now=float(confirmation['confirmation_event'] is not None),
                    full_confirmation_active=float(confirmation['active_confirmation'] is not None))
        features.update({f'{side}_{k}': v for k, v in {**entry, **rule}.items()})
        states[side] = dict(approach=state, confirmation=confirmation)
    h = closed_prefix(hourly, cutoff, HOUR)
    features['hours_since_daily_close'] = (cutoff-signal_daily_open-DAY)/HOUR
    return features, dict(sides=states, level=level, cutoff_ms=cutoff,
                          last_closed_price=h[-1]['close'], closed_times=timing)


def build_inputs(daily, hourly, level, cutoff, signal_daily_open, *, level_bounds=None,
                 feature_schema=SCHEMA):
    features, snapshot = _build_snapshot(daily, hourly, level, cutoff, signal_daily_open,
                                         level_bounds=level_bounds, feature_schema=feature_schema)
    snapshot['confirmation_feature_snapshots'] = {}
    for side in SIDES:
        active = snapshot['sides'][side]['confirmation']['active_confirmation']
        if active is not None and active['known_at_ms'] < cutoff:
            # Reconstruct the context that selected (or rejected) this setup
            # when it actually became known. A later direction change cannot
            # retroactively activate a previously rejected confirmation.
            past, _ = _build_snapshot(daily, hourly, level, active['known_at_ms'], signal_daily_open,
                                      level_bounds=level_bounds, feature_schema=feature_schema)
            snapshot['confirmation_feature_snapshots'][side] = past
    return features, snapshot


def action_probabilities(features, model):
    names = schema_feature_names(model.get('feature_schema'))
    if (model.get('feature_names') != list(names)
            or model.get('classes') != list(CLASSES) or model.get('research_only') is not True
            or model.get('automatic_order_execution_allowed') is not False):
        raise ValueError('invalid_joint_model_schema')
    if set(features) != set(names):
        raise ValueError('invalid_joint_feature_schema')
    def numbers(value):
        if isinstance(value, list):
            return all(numbers(v) for v in value)
        return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)
    if (not all(numbers(features[n]) for n in names)
            or not all(numbers(model[k]) for k in ('mean', 'scale', 'weights', 'bias'))):
        raise ValueError('invalid_joint_parameter_type')
    values = np.asarray([features[n] for n in names], dtype=float)
    mean, scale = np.asarray(model['mean'], dtype=float), np.asarray(model['scale'], dtype=float)
    weights, bias = np.asarray(model['weights'], dtype=float), np.asarray(model['bias'], dtype=float)
    if (mean.shape != values.shape or scale.shape != values.shape
            or weights.shape != (len(names), len(CLASSES)) or bias.shape != (len(CLASSES),)
            or any(not np.isfinite(v).all() for v in (values, mean, scale, weights, bias))
            or np.any(scale <= 0)
            or any(isinstance(features[n], bool) for n in names)):
        raise ValueError('invalid_joint_values_or_parameters')
    logits = ((values-mean)/scale) @ weights + bias
    if not np.isfinite(logits).all():
        raise ValueError('nonfinite_joint_logits')
    exp = np.exp(logits-max(logits))
    probs = exp/exp.sum()
    return dict(zip(CLASSES, (float(p) for p in probs)))


def route_action(probabilities, snapshot, *, price_event=None, confirmation_probabilities=None):
    """Route causal observations, never use post-D1 contact as a global veto.

    Explicit full-bar confirmation can release a low learned entry score.
    Its side must agree with the model's relative LONG/SHORT evidence. At a
    distant confirming close use the author's optional proximity variant.
    Broader learned continuation/rejection patterns are not claimed to prove
    an exact entry trigger or a fully identified strategy family.
    """
    if (set(probabilities) != set(CLASSES)
            or any(isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p)
                   or not 0 <= p <= 1 for p in probabilities.values())
            or not math.isclose(sum(probabilities.values()), 1., abs_tol=1e-9)):
        raise ValueError('invalid_joint_probabilities')
    if price_event is not None:
        if (not isinstance(price_event, dict) or set(price_event) not in (
                {'price', 'observed_at_ms'}, {'previous_price', 'price', 'observed_at_ms'})
                or type(price_event['observed_at_ms']) is not int
                or not snapshot['cutoff_ms'] <= price_event['observed_at_ms'] < snapshot['cutoff_ms']+HOUR
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
                       for k, v in price_event.items() if k != 'observed_at_ms')):
            raise ValueError('invalid_joint_causal_price_event')
    direction = max(SIDES, key=lambda s: probabilities[s])
    action = max(CLASSES, key=lambda s: probabilities[s])
    state = snapshot['sides'][direction]['approach']
    confirmation = snapshot['sides'][direction]['confirmation']
    sign = 1 if direction == 'long' else -1
    incoming = sign*(snapshot['last_closed_price']-snapshot['level']) < 0
    current = confirmation['confirmation_event']
    active = confirmation['active_confirmation']
    # An active confirmation is a persistent, separately observable setup. It
    # is not an hourly repeated market-entry signal. Exact execution is separate.
    past_probs = (confirmation_probabilities or {}).get(direction)
    active_was_selected = (past_probs is not None and max(SIDES, key=lambda s: past_probs[s]) == direction)
    confirmed = current or (active if active_was_selected else None)
    result = dict(probabilities=probabilities, learned_action=action,
                  predicted_direction=direction, predicts_entry=False,
                  predicts_entry_window_readiness=False, execution_signal=False,
                  selected_setup='wait', reason='learned_wait', execution_trigger=None,
                  decision_time_ms=snapshot['cutoff_ms'], exact_fill_assumed=False,
                  strategy_family_fully_identified=False,
                  automatic_proximity_choice_is_research_convention=True,
                  research_only=True, automatic_order_execution_allowed=False)
    if confirmed is not None:
        distance = sign*(confirmed['observed_close']/snapshot['level']-1.)
        policy = 'wait_for_level_proximity' if distance > .003 else 'immediate_close'
        event = None if price_event is None else {
            k: price_event[k] for k in ('price', 'observed_at_ms')}
        execution = evaluate_confirmation_execution(
            confirmation, policy=policy, price_event=event if policy == 'wait_for_level_proximity' else None)
        ready = execution['setup_confirmed']
        if ready:
            return {**result, 'selected_setup':'full_bar_confirmation',
                    'reason':'causal_full_bar_beyond_level', 'predicts_entry':True,
                    'predicts_entry_window_readiness':True, 'execution_policy':policy,
                    'execution_signal':execution['trigger_met'], 'execution_trigger':execution,
                    'strategy_family_fully_identified':True}
    if action == 'wait':
        return result
    first = state['first_contact']
    if (first is not None and first['skipped'] and first['known_at_ms'] == snapshot['cutoff_ms']):
        return {**result, 'reason':'extended_first_breakout_just_closed'}
    if incoming and state['blocked']:
        return {**result, 'reason':'incoming_extended_approach_or_chop_not_released'}
    if incoming and state['repeat_touch_armed']:
        setup = 'post_chop_retouch'
    elif incoming and state['qualifying_pullback'] is not None:
        setup = 'breakout_after_half_ATR_body'
    elif incoming and state['trigger_armed']:
        distance = state['initial_distance_atr']
        setup = ('short_approach_first_breakout' if first is None and distance is not None and distance < .5
                 else 'learned_incoming_breakout')
    else:
        setup = 'learned_rejection_or_continuation_readiness'
    trigger = None
    if (price_event is not None and incoming and state['trigger_armed']
            and setup in ('post_chop_retouch', 'breakout_after_half_ATR_body', 'short_approach_first_breakout')
            and 'previous_price' in price_event):
        trigger = observe_trigger(state, **price_event)
    return {**result, 'selected_setup':setup, 'reason':'joint_model_entry_readiness',
            'predicts_entry':True, 'predicts_entry_window_readiness':True,
            'execution_trigger':trigger, 'execution_signal':bool(trigger and trigger['trigger_met']),
            'strategy_family_fully_identified':setup in (
                'post_chop_retouch', 'breakout_after_half_ATR_body', 'short_approach_first_breakout')}


def predict_unified(daily, hourly, level, cutoff, signal_daily_open, model, *,
                    level_bounds=None, price_event=None):
    features, snapshot = build_inputs(daily, hourly, level, cutoff, signal_daily_open,
                                      level_bounds=level_bounds, feature_schema=model.get('feature_schema'))
    return predict_from_inputs(features, snapshot, model, price_event=price_event)


def predict_from_inputs(features, snapshot, model, *, price_event=None):
    past = {side: action_probabilities(values, model) for side, values in
            snapshot.get('confirmation_feature_snapshots', {}).items()}
    return route_action(action_probabilities(features, model), snapshot, price_event=price_event,
                        confirmation_probabilities=past)
