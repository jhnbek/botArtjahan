"""Supplement a positive D1 tie with a causally observed chop/one-H1-ATR entry.

The author explicitly confirmed this general route on 2026-10-08: a positive
D1 prerequisite tie, observed H1 chop, and a current quote one H1 ATR beyond
the level in the direction of movement. Neither an original D1 false breakout
nor loss of its return side is required. Direction comes from the current
observed price, never from an LP, model prediction or reviewed teacher side.
No reaction/retest classification, case ID, selected direction or per-case
review is supplied. Existing executable entries and higher-priority zone,
retest and prior-ATR obligations retain their own decisions.

This adds no D1 vote. The caller MUST apply the final daily-direction guard,
including independently confirmed daily direction, after this helper. A
second/third attempt remains separate research; canonical consume-once and
the original 30h expiry are not relaxed here. No orders are placed.
"""
from __future__ import annotations

from copy import deepcopy
import math

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_atr import closed_author_atr
from .scenario_breakout_state import replay_breakout_state
from .scenario_confirmation_zone_policy import POLICIES
from .scenario_entry_execution import SCHEMA, _event
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


RULE_VERSION = 'automatic_positive_D1_tie_chop_observed_H1_ATR_v2'
ENTRY_FAMILY = 'observed_one_H1_ATR_after_chop'
AUTO_POLICY = 'auto_prior_ATR_chop_zone'
AUTHOR_SCALE = 'author_prior_closed_D1_ATR5'
SOURCE_PATH = ('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/'
               'automatic_reaction_context_20261008/author_general_chop_rule.json')
SOURCE_SHA256 = '2fef717ff6bd3a4cf2962bdeb56e8829f847f15de9ec6d413360c53730480331'
SCOPE_APPLICATION_PATH = ('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/'
                          'automatic_reaction_context_20261008/general_scope_application.json')
SCOPE_APPLICATION_SHA256 = '7e795cecffc8c9b6eaae389597756ba0337212ffd34829f372cb02bb125d81ad'


def _positive(value):
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _observe_directional_chop(hourly, level, cutoff, signal_daily_open, direction, *, level_bounds):
    """Measure existing closed-bar chop for the current observed quote side.

    No LP geometry, reaction classifier or manual H1 arming time participates.
    This helper is observational: entry authorization belongs to the caller.
    """
    permission = signal_daily_open+DAY
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    state = replay_breakout_state(h, level, cutoff, permission, direction, pullback_measure='body')
    first = state['first_contact']
    later = next((bar for bar in h if first is not None
        and bar['open_time_ms'] >= permission
        and bar['open_time_ms'] > first['bar_open_time_ms']
        and bar['low'] <= level <= bar['high']), None)
    known = None if later is None else later['close_time_ms']
    prior = assess_prior_atr_chop(h, level, cutoff, signal_daily_open, direction, level_bounds=level_bounds)
    return dict(schema='closed_post_D1_directional_chop_observation_v1',
        direction=direction, observed_price_direction=direction, cutoff_ms=cutoff,
        original_D1_close_time_ms=permission, level=level, level_bounds=list(level_bounds),
        first_contact=deepcopy(first), first_post_D1_chop_known_at_ms=known,
        first_post_D1_chop=None if later is None else dict(known_at_ms=known,
            bar_open_time_ms=later['open_time_ms'], range_low=later['low'], range_high=later['high'],
            first_contact=deepcopy(first), exact_intrabar_time_unknown=True),
        chop_latched_within_original_D1_lifetime=known is not None and known < permission+SCENARIO_LIFETIME_MS,
        current_breakout_state=state, current_closed_H1_author_ATR=closed_author_atr(h, cutoff, interval_ms=HOUR),
        prior_ATR_chop=prior, measurement_only=True, authorizes_entry=False,
        original_LP_or_return_loss_used_as_entry_gate=False)


def apply_automatic_chop_atr(base, daily, hourly, level, cutoff, signal_daily_open, *,
                            entry_policy=AUTO_POLICY, level_bounds=None, price_event=None,
                            market_symbol=None, market_category=None):
    """Preserve existing decisions; supplement WAIT only in the confirmed scope.

    Market identity arguments are accepted for the shared wrapper interface,
    but cannot select a family or direction. Only OHLC, a validated original
    D1 ledger and an actual price observation participate in this route.
    """
    if (type(cutoff) is not int or cutoff < 0 or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open < 0
            or signal_daily_open % DAY or cutoff < signal_daily_open+DAY):
        raise ValueError('automatic_chop_invalid_original_D1_or_H1_boundary')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_positive(value) for value in bounds)
            or not bounds[0] <= level <= bounds[1]):
        raise ValueError('automatic_chop_invalid_level_or_bounds')
    if entry_policy not in (*POLICIES, AUTO_POLICY):
        raise ValueError('automatic_chop_invalid_entry_policy')
    if (not isinstance(base, dict) or base.get('schema') != SCHEMA
            or type(base.get('execution_signal')) is not bool
            or base.get('action') not in ('long', 'short', 'wait')
            or base.get('automatic_order_execution_allowed') is not False):
        raise ValueError('automatic_chop_invalid_base_execution')
    for key in ('setup_expiry', 'daily_false_breakout', 'daily_breakout_continuation',
                'daily_prerequisite_ledger', 'prerequisite_majority', 'execution_condition',
                'confirmation_zone_policy', 'automatic_confirmation_zone_selection',
                'reviewed_confirmation_zone', 'prior_atr_chop', 'extended_confirmation_retest'):
        if base.get(key) is not None and not isinstance(base[key], dict):
            raise ValueError('automatic_chop_invalid_base_context')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    permission = signal_daily_open+DAY
    if (type(base.get('decision_time_ms')) is not int or base['decision_time_ms'] != cutoff
            or type(base.get('observed_at_ms')) is not int or base['observed_at_ms'] != at):
        raise ValueError('automatic_chop_base_observation_mismatch')
    cycles = {f'{signal_daily_open}:{float(level).hex()}:{side}' for side in ('long', 'short')}
    ordinary_cycle = base.get('setup_cycle') in cycles
    if base.get('selected_setup') == 'no_reaction_breakout':
        cycles.update(f'{permission}:{level:.12g}:{side}:reviewed_no_reaction_breakout'
                      for side in ('long', 'short'))
    if base.get('setup_cycle') not in cycles:
        raise ValueError('automatic_chop_requires_original_D1_level_cycle')
    expiry = base.get('setup_expiry')
    if expiry is not None and (expiry.get('setup_known_at_ms') != permission
            or expiry.get('deadline_ms') != permission+SCENARIO_LIFETIME_MS
            or expiry.get('lifetime_ms') != SCENARIO_LIFETIME_MS
            or expiry.get('observed_at_ms') != at
            or expiry.get('setup_cycle') != base.get('setup_cycle')):
        raise ValueError('automatic_chop_requires_original_30h_lifetime')
    for key in ('daily_false_breakout', 'daily_breakout_continuation'):
        known = (base.get(key) or {}).get('daily_close_time_ms')
        if known is not None and known != permission:
            raise ValueError('automatic_chop_requires_original_D1_context')
    d = closed_prefix(daily, permission, DAY)
    ledger = base.get('daily_prerequisite_ledger') or {}
    majority = base.get('prerequisite_majority') or {}
    if (d[-1]['open_time_ms'] != signal_daily_open
            or ledger.get('cutoff_ms') != cutoff or ledger.get('context_known_at_ms') != permission
            or ledger.get('signal_daily_open_time_ms') != signal_daily_open
            or ledger.get('context_bar_open_times') != [bar['open_time_ms'] for bar in d[-4:]]
            or ledger.get('daily_scale_method') != AUTHOR_SCALE
            or majority.get('cutoff_ms') != permission):
        raise ValueError('automatic_chop_requires_original_causal_author_ATR_D1_ledger')
    counted = count_prerequisites(ledger.get('facts', []), permission)
    if any(fact.get('timeframe') != 'D1' for fact in counted['votes']):
        raise ValueError('automatic_chop_rejects_H1_votes_in_D1_context')
    if (majority.get('counts') != counted['counts'] or majority.get('votes') != counted['votes']
            or majority.get('chosen_direction') != counted['chosen_direction']
            or any(type(value) is not int for value in (majority.get('counts') or {}).values())):
        raise ValueError('automatic_chop_D1_recount_mismatch')
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    old = result.get('execution_condition') or {}
    rule = dict(rule_version=RULE_VERSION, applies=False, execution_signal=False,
        original_D1_known_at_ms=permission, deadline_ms=permission+SCENARIO_LIFETIME_MS,
        observed_at_ms=at, entry_family=ENTRY_FAMILY, direction=None,
        source=dict(path=SOURCE_PATH, sha256=SOURCE_SHA256, scope='confirmed_general_author_rule'),
        scope_application_source=dict(path=SCOPE_APPLICATION_PATH, sha256=SCOPE_APPLICATION_SHA256),
        application_scope='positive_D1_tie_post_D1_chop_and_observed_one_H1_ATR_in_price_direction',
        original_LP_or_return_loss_required=False,
        prerequisite_counts=deepcopy(counted['counts']), prerequisite_votes_changed=False,
        previous_action=base.get('action'), previous_selected_setup=base.get('selected_setup'),
        previous_predicted_direction=base.get('predicted_direction'),
        automatic_family_selection=True, per_case_family_review_required=False,
        additional_no_reaction_or_nearby_retest_classification_required=False,
        final_daily_direction_guard_required=True, attempt_policy='unchanged_consume_once',
        expiry_clock_reset=False, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)

    def preserve(status, **details):
        return {**result, 'automatic_chop_atr': {**rule, 'status': status, **details}}

    if not result['setup_expiry']['active']:
        return preserve('original_D1_scenario_not_active')
    if result.get('duplicate_signal_suppressed'):
        return preserve('already_consumed_signal_preserved')
    if result['execution_signal']:
        return preserve('existing_execution_preserved', existing_execution_preserved=True)
    if not ordinary_cycle:
        return preserve('existing_reviewed_cycle_and_deduplication_preserved')
    if result['action'] != 'wait':
        return preserve('only_explicit_WAIT_can_be_supplemented')
    if counted['counts']['long'] == 0 or counted['counts']['long'] != counted['counts']['short']:
        return preserve('requires_positive_equal_D1_prerequisite_counts')
    inherited = (base.get('confirmation_zone_policy') or {}).get('entry_policy')
    selected = (base.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')
    if 'after_full_H1_zone' in (entry_policy, inherited, selected):
        return preserve('full_H1_zone_obligation_preserved')
    if (base.get('reviewed_confirmation_zone') or {}).get('applies'):
        return preserve('source_reviewed_full_H1_zone_obligation_preserved')
    if (old.get('full_H1_or_ATR_alone_sufficient') is False
            or old.get('one_ATR_entry_permitted') is False
            or (base.get('extended_confirmation_retest') or {}).get('applies')):
        return preserve('existing_explicit_confirmation_or_retest_obligation_preserved')

    if event is None:
        return preserve('wait_observed_price_to_determine_movement_direction')
    side = 'long' if event['price'] > level else 'short' if event['price'] < level else None
    if side is None:
        return preserve('observed_price_is_at_level')
    observation = _observe_directional_chop(hourly, level, cutoff, signal_daily_open, side,
                                             level_bounds=bounds)
    rule.update(market_observation=observation, direction=side)
    if not observation['chop_latched_within_original_D1_lifetime']:
        return preserve('wait_causally_observed_post_D1_chop')
    inherited_prior = base.get('prior_atr_chop') or {}
    if (inherited_prior.get('direction') in (None, side)
            and (inherited_prior.get('applies') or inherited_prior.get('block_ATR_entry'))):
        return preserve('existing_prior_ATR_confirmation_obligation_preserved')
    prior = observation['prior_ATR_chop']
    if prior['applies']:
        # Release of old chop does not establish that its required full-H1
        # zone was filled. Both blocked and released/pending cases retain
        # their already selected entry policy instead of being revived here.
        return preserve('prior_ATR_confirmation_obligation_preserved', prior_ATR_chop=prior)
    atr = observation['current_closed_H1_author_ATR']['value']
    sign = 1 if side == 'long' else -1
    distance = sign*(event['price']-level)
    ratio = distance/atr
    target = level+sign*atr
    if not all(math.isfinite(value) for value in (distance, ratio, target)):
        raise ValueError('automatic_chop_nonfinite_quote_measurement')
    quote = dict(observed_at_ms=at, observed_price=event['price'], observed_price_direction=side,
        H1_ATR=atr, H1_ATR_known_at_ms=cutoff, signed_distance=distance, distance_H1_ATR=ratio,
        threshold_price=target, threshold_met=distance >= atr or math.isclose(distance, atr, rel_tol=1e-12),
        band_held=sign*(event['price']-(bounds[1] if side == 'long' else bounds[0])) > 0,
        exact_fill_assumed=False, measurement_only=True, authorizes_entry=False)
    rule.update(applies=True, quote_comparison=quote,
                ongoing_H1_high_low_used_for_signal=False,
                original_LP_trigger_reused=False, daily_scale_method=AUTHOR_SCALE)
    if not quote['threshold_met'] or not quote['band_held']:
        return preserve('wait_observed_one_H1_ATR_after_chop')

    cycle = f'{signal_daily_open}:{float(level).hex()}:{side}'
    rule.update(execution_signal=True, trigger=ENTRY_FAMILY, status=ENTRY_FAMILY, setup_cycle=cycle)
    result = {**result, 'action': side, 'predicted_direction': side, 'chosen_direction': side,
        'chosen_direction_source': 'positive_D1_tie_and_observed_chop_ATR',
        'predicts_entry': True, 'execution_signal': True, 'execution_supported': True,
        'setup_ready': True, 'selected_setup': 'automatic_tied_D1_chop_ATR', 'reason': ENTRY_FAMILY,
        'execution_condition': deepcopy(rule), 'automatic_chop_atr': deepcopy(rule),
        'setup_cycle': cycle, 'observed_at_ms': at, 'research_only': True,
        'automatic_order_execution_allowed': False}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)
