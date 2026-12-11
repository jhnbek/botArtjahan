"""Observed one-H1-ATR entry after a source-reviewed chop family.

The review selects the family and direction, not an arming hour or H1 bars.
Closed market bars establish chop and the failure of the opposite D1 LP.
This is not an autonomous general no-reaction or nearby-retest selector.
The caller verifies source bytes before supplying source-bound supervision.
"""
from __future__ import annotations

from copy import deepcopy
import math
import re

from .daily_false_breakout_pipeline import assess_daily_false_breakout
from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_atr import closed_author_atr
from .scenario_breakout_state import replay_breakout_state
from .scenario_confirmation_zone_policy import POLICIES
from .scenario_entry_execution import SCHEMA, _event
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_prior_atr_chop import assess_prior_atr_chop
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = 'author_reviewed_chop_ATR_family_v2'
ENTRY_FAMILY = 'observed_one_H1_ATR_after_chop'
RULE_VERSION = 'reviewed_family_causal_chop_observed_H1_ATR_v2'
AUTHOR_SCALE = 'author_prior_closed_D1_ATR5'
AUTO_POLICY = 'auto_prior_ATR_chop_zone'
_OHLC = ('open', 'high', 'low', 'close')


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _daily_bar(bar, opening):
    if (not isinstance(bar, dict) or type(bar.get('open_time_ms')) is not int
            or type(bar.get('close_time_ms')) is not int
            or bar['open_time_ms'] != opening or bar['close_time_ms'] != opening+DAY
            or not all(_positive(bar.get(k)) for k in _OHLC)
            or bar['high'] < max(bar['open'], bar['close'])
            or bar['low'] > min(bar['open'], bar['close'])):
        raise ValueError('reviewed_chop_invalid_signal_D1_bar')
    return {k: bar[k] for k in ('open_time_ms', 'close_time_ms', *_OHLC)}


def _review(review, daily, level, bounds, signal, symbol, category):
    if (not isinstance(review, dict) or review.get('schema') != REVIEW_SCHEMA
            or review.get('entry_family') != ENTRY_FAMILY
            or review.get('explicit_author_supervision') is not True
            or review.get('direction') not in ('long', 'short')):
        raise ValueError('invalid_reviewed_chop_family_review')
    if any(k in review for k in ('known_at_ms', 'hourly_bars',
                                 'no_false_breakout_reaction_confirmed', 'no_reaction_confirmed')):
        raise ValueError('reviewed_chop_family_cannot_supply_H1_arming_or_reaction_facts')
    if (not isinstance(symbol, str) or not symbol.strip()
            or not isinstance(category, str) or not category.strip()
            or review.get('market_symbol') != symbol or review.get('market_category') != category):
        raise ValueError('reviewed_chop_market_identity_mismatch')
    if (not _positive(review.get('level')) or review['level'] != level
            or not isinstance(review.get('level_bounds'), (list, tuple))
            or len(review['level_bounds']) != 2
            or not all(_positive(v) for v in review['level_bounds'])
            or list(review['level_bounds']) != list(bounds)):
        raise ValueError('reviewed_chop_level_or_bounds_mismatch')
    if (not isinstance(review.get('source_ref'), str) or not review['source_ref'].strip()
            or not isinstance(review.get('source_sha256'), str)
            or re.fullmatch(r'[0-9a-fA-F]{64}', review['source_sha256']) is None):
        raise ValueError('reviewed_chop_requires_source_reference_and_SHA256')
    permission = signal+DAY
    if type(review.get('daily_known_at_ms')) is not int or review['daily_known_at_ms'] != permission:
        raise ValueError('reviewed_chop_original_D1_time_mismatch')
    d = closed_prefix(daily, permission, DAY)
    if _daily_bar(d[-1], signal) != _daily_bar(review.get('signal_daily_bar'), signal):
        raise ValueError('reviewed_chop_signal_D1_OHLC_mismatch')
    return d, dict(direction=review['direction'], daily_known_at_ms=permission,
        source_ref=review['source_ref'], source_sha256=review['source_sha256'],
        source_bytes_verification_required_by_caller=True, explicit_author_supervision=True,
        entry_family=ENTRY_FAMILY, H1_arming_time_supplied_by_review=False,
        automatic_family_selector=False, adds_D1_vote=False)


def _first_observed_chop(hourly, level, cutoff, permission, side):
    """Reuse the closed-bar detector; neither a minimum count nor clock gate."""
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    for bar in h:
        known = bar['close_time_ms']
        if known <= permission:
            continue
        state = replay_breakout_state(h, level, known, permission, side, pullback_measure='body')
        if state['chop_active']:
            return dict(known_at_ms=known, first_contact=state['first_contact'],
                        observation=state, latched_within_original_D1_lifetime=True)
    return None


def apply_reviewed_chop_atr(base, daily, hourly, level, cutoff, signal_daily_open, *,
                            chop_atr_review=None, level_bounds=None, price_event=None,
                            market_symbol=None, market_category=None, entry_policy=AUTO_POLICY):
    """Apply the selected family; full-H1 alone cannot bypass its ATR wait."""
    if chop_atr_review is None:
        return dict(base)
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open+DAY):
        raise ValueError('invalid_reviewed_chop_time')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(_positive(v) for v in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_reviewed_chop_level_or_bounds')
    if entry_policy not in (*POLICIES, AUTO_POLICY):
        raise ValueError('invalid_reviewed_chop_entry_policy')
    if (not isinstance(base, dict) or base.get('schema') != SCHEMA
            or type(base.get('execution_signal')) is not bool
            or base.get('automatic_order_execution_allowed') is not False):
        raise ValueError('invalid_reviewed_chop_base')
    for key in ('setup_expiry', 'daily_false_breakout', 'daily_breakout_continuation',
                'daily_prerequisite_ledger', 'prerequisite_majority', 'execution_condition',
                'confirmation_zone_policy', 'automatic_confirmation_zone_selection',
                'reviewed_confirmation_zone', 'prior_atr_chop'):
        if base.get(key) is not None and not isinstance(base[key], dict):
            raise ValueError('invalid_reviewed_chop_base_context')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    permission = signal_daily_open+DAY
    if (type(base.get('decision_time_ms')) is not int or base['decision_time_ms'] != cutoff
            or type(base.get('observed_at_ms')) is not int or base['observed_at_ms'] != at):
        raise ValueError('reviewed_chop_base_must_match_observation')
    cycles = {f'{signal_daily_open}:{float(level).hex()}:{side}' for side in ('long', 'short')}
    if base.get('setup_cycle') not in cycles:
        raise ValueError('reviewed_chop_requires_original_D1_level_cycle')
    expiry = base.get('setup_expiry')
    if expiry is not None and (expiry.get('setup_known_at_ms') != permission
            or expiry.get('deadline_ms') != permission+SCENARIO_LIFETIME_MS
            or expiry.get('lifetime_ms') != SCENARIO_LIFETIME_MS
            or expiry.get('observed_at_ms') != at
            or expiry.get('setup_cycle') != base.get('setup_cycle')):
        raise ValueError('reviewed_chop_requires_original_D1_lifetime')
    for key in ('daily_false_breakout', 'daily_breakout_continuation'):
        known = (base.get(key) or {}).get('daily_close_time_ms')
        if known is not None and known != permission:
            raise ValueError('reviewed_chop_requires_original_D1_context')
    d, context = _review(chop_atr_review, daily, level, bounds, signal_daily_open,
                         market_symbol, market_category)
    ledger = base.get('daily_prerequisite_ledger') or {}
    majority = base.get('prerequisite_majority') or {}
    if (ledger.get('cutoff_ms') != cutoff or ledger.get('context_known_at_ms') != permission
            or ledger.get('signal_daily_open_time_ms') != signal_daily_open
            or ledger.get('context_bar_open_times') != [b['open_time_ms'] for b in d[-4:]]
            or ledger.get('daily_scale_method') != AUTHOR_SCALE
            or majority.get('cutoff_ms') != permission):
        raise ValueError('reviewed_chop_requires_causal_author_ATR_D1_ledger')
    counted = count_prerequisites(ledger.get('facts', []), permission)
    if (majority.get('counts') != counted['counts'] or majority.get('votes') != counted['votes']
            or majority.get('chosen_direction') != counted['chosen_direction']
            or any(type(x) is not int for x in (majority.get('counts') or {}).values())):
        raise ValueError('reviewed_chop_D1_assessment_mismatch')
    side = context['direction']; opposite = 'short' if side == 'long' else 'long'
    result = apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    old = result.get('execution_condition') or {}
    rule = dict(rule_version=RULE_VERSION, applies=True, entry_family=ENTRY_FAMILY,
        direction=side, execution_signal=False, review=context, original_D1_known_at_ms=permission,
        deadline_ms=permission+SCENARIO_LIFETIME_MS, observed_at_ms=at,
        prerequisite_counts=counted['counts'], prerequisite_votes_changed=False,
        previous_action=base.get('action'), previous_selected_setup=base.get('selected_setup'),
        previous_execution_signal=base['execution_signal'], previous_predicted_direction=base.get('predicted_direction'),
        preserved_execution_obligation=deepcopy(old), general_family_selector_implemented=False,
        expiry_clock_reset=False, exact_fill_assumed=False, automatic_order_execution_allowed=False)

    def wait(reason, **details):
        evidence = {**rule, 'status': reason, **details}
        return {**result, 'action': 'wait', 'execution_signal': False, 'predicts_entry': False,
            'setup_ready': False, 'reason': reason, 'reviewed_chop_atr': evidence,
            'execution_condition': {**old, **evidence, 'trigger': None, 'trigger_met': False}}

    def preserve_obligation(reason):
        # This family must not replace a stricter, explicitly selected entry
        # policy. Its own successful zone/retest trigger remains executable;
        # an unsatisfied obligation stays WAIT exactly as the caller computed.
        return {**result, 'reviewed_chop_atr': {**rule, 'applies': False,
            'status': reason, 'higher_priority_family_preserved': True,
            'existing_obligation_execution_preserved': result['execution_signal']}}

    if not result['setup_expiry']['active']:
        return wait('original_D1_scenario_not_active')
    if result.get('duplicate_signal_suppressed'):
        return wait('already_consumed_signal_preserved')
    inherited = (base.get('confirmation_zone_policy') or {}).get('entry_policy')
    selected = (base.get('automatic_confirmation_zone_selection') or {}).get('selected_policy')
    if 'after_full_H1_zone' in (entry_policy, inherited, selected):
        return preserve_obligation('explicit_full_H1_zone_obligation_preserved')
    if (base.get('reviewed_confirmation_zone') or {}).get('applies'):
        return preserve_obligation('source_reviewed_full_H1_zone_obligation_preserved')
    inherited_prior = base.get('prior_atr_chop') or {}
    if (old.get('full_H1_or_ATR_alone_sufficient') is False
            or old.get('one_ATR_entry_permitted') is False):
        return preserve_obligation('existing_explicit_ATR_obligation_preserved')
    if inherited_prior.get('direction') in (None, side) and inherited_prior.get('block_ATR_entry'):
        return wait('existing_prior_ATR_obligation_preserved')
    if counted['counts'][side] == 0 or counted['counts'][side] < counted['counts'][opposite]:
        return wait('D1_votes_do_not_allow_reviewed_chop_direction')
    lp = assess_daily_false_breakout(daily, hourly, level, cutoff, signal_daily_open,
        near_close_fraction=.003, pn_timeframe='D1', level_bounds=bounds, price_event=event,
        daily_scale_method=AUTHOR_SCALE)
    if (lp.get('status') != 'daily_false_breakout_return_side_lost'
            or lp.get('former_direction') != opposite):
        return wait('reviewed_opposite_D1_LP_failure_not_observed')
    rule.update(original_LP_direction=opposite, original_LP_invalidated_at_ms=lp['invalidated_at_ms'],
                original_LP_trigger_reused=False, daily_scale_method=AUTHOR_SCALE)
    chop = _first_observed_chop(hourly, level, cutoff, permission, side)
    if chop is None:
        return wait('wait_causally_observed_chop')
    rule['observed_chop'] = chop
    prior = assess_prior_atr_chop(hourly, level, cutoff, signal_daily_open, side, level_bounds=bounds)
    rule['prior_atr_chop'] = prior
    if prior['block_ATR_entry']:
        return wait('wait_full_H1_after_prior_ATR_and_chop')
    if prior['applies']:
        return wait('prior_ATR_confirmation_obligation_preserved')
    atr = closed_author_atr(hourly, cutoff, interval_ms=HOUR)
    sign = 1 if side == 'long' else -1
    price = None if event is None else event['price']
    distance = None if price is None else sign*(price-level)
    reached = distance is not None and (distance >= atr['value']
                                         or math.isclose(distance, atr['value'], rel_tol=1e-12))
    held = price is not None and sign*(price-(bounds[1] if side == 'long' else bounds[0])) > 0
    rule.update(H1_ATR=atr, current_h1_atr=atr['value'], one_atr_price=level+sign*atr['value'],
        observed_price=price, observed_price_holds_beyond_band=held,
        ATR_uses_closed_prefix_at_ms=cutoff, ongoing_H1_high_low_used_for_signal=False,
        full_H1_alone_can_bypass_ATR=False)
    if not reached or not held:
        return wait('wait_observed_one_H1_ATR_after_chop')
    cycle = f'{signal_daily_open}:{float(level).hex()}:{side}'
    rule.update(execution_signal=True, trigger=ENTRY_FAMILY, status=ENTRY_FAMILY, setup_cycle=cycle)
    result = {**result, 'action': side, 'predicted_direction': side, 'chosen_direction': side,
        'chosen_direction_source': 'source_reviewed_chop_family_and_observed_ATR',
        'predicts_entry': True, 'execution_signal': True, 'execution_supported': True,
        'setup_ready': True, 'selected_setup': 'reviewed_chop_ATR', 'reason': ENTRY_FAMILY,
        'execution_condition': deepcopy(rule), 'reviewed_chop_atr': deepcopy(rule),
        'setup_cycle': cycle, 'observed_at_ms': at, 'research_only': True,
        'automatic_order_execution_allowed': False}
    return apply_setup_expiry(result, setup_known_at_ms=permission, observed_at_ms=at)
