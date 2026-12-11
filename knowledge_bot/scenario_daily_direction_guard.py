"""Resolved D1 direction restricts every H1 entry family, symmetrically.

Use the distinct confirmed D1 majority at the original signal-day close.
A tie retains the existing H1 resolution rules. An exact source-bound author
review may resolve the deliberately partial registry without inventing votes.
This final guard only suppresses an opposite entry; it never reverses a trigger.
"""
from __future__ import annotations

import math
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_entry_execution import SCHEMA, _event
from .scenario_prerequisite_majority import count_prerequisites
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = 'reviewed_D1_direction_guard_v1'
RULE_VERSION = 'resolved_original_D1_direction_restricts_H1_entries_v1'


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _bar(value, opening):
    if (not isinstance(value, dict)
            or type(value.get('open_time_ms')) is not int or value['open_time_ms'] != opening
            or type(value.get('close_time_ms')) is not int or value['close_time_ms'] != opening+DAY
            or not all(_positive(value.get(key)) for key in ('open', 'high', 'low', 'close'))
            or value['high'] < max(value['open'], value['close'])
            or value['low'] > min(value['open'], value['close'])):
        raise ValueError('daily_direction_guard_invalid_source_D1')
    return {key: value[key] for key in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')}


def _review_context(review, daily, level, signal_daily_open, market_symbol, market_category):
    if review is None:
        return None
    if (not isinstance(review, dict) or review.get('schema') != REVIEW_SCHEMA
            or review.get('explicit_author_supervision') is not True
            or review.get('scope') != 'exact_reviewed_original_D1_episode'
            or review.get('confirmed_direction') not in ('long', 'short')):
        raise ValueError('invalid_daily_direction_guard_review_scope')
    if (not isinstance(market_symbol, str) or not market_symbol.strip()
            or not isinstance(market_category, str) or not market_category.strip()
            or review.get('market_symbol') != market_symbol
            or review.get('market_category') != market_category):
        raise ValueError('daily_direction_guard_market_mismatch')
    if not _positive(review.get('level')) or review['level'] != level:
        raise ValueError('daily_direction_guard_level_mismatch')
    known = signal_daily_open+DAY
    if type(review.get('known_at_ms')) is not int or review['known_at_ms'] != known:
        raise ValueError('daily_direction_guard_review_known_time_mismatch')
    if (not isinstance(review.get('source_ref'), str) or not review['source_ref'].strip()
            or not isinstance(review.get('source_sha256'), str)
            or re.fullmatch(r'[0-9a-fA-F]{64}', review['source_sha256']) is None
            or not isinstance(review.get('source_quote'), str) or not review['source_quote'].strip()):
        raise ValueError('daily_direction_guard_requires_source_and_quote')
    d = closed_prefix(daily, known, DAY)
    if _bar(d[-1], signal_daily_open) != _bar(review.get('signal_daily_bar'), signal_daily_open):
        raise ValueError('daily_direction_guard_source_D1_mismatch')
    return dict(confirmed_direction=review['confirmed_direction'], known_at_ms=known,
        source_ref=review['source_ref'], source_sha256=review['source_sha256'],
        source_quote=review['source_quote'], explicit_author_supervision=True,
        source_bytes_verification_required_by_caller=True,
        reviewed_context_does_not_create_prerequisite_votes=True)


def apply_daily_direction_guard(base, daily, level, cutoff, signal_daily_open, *,
        daily_direction_review=None, price_event=None, market_symbol=None, market_category=None):
    """Block any existing H1 entry opposite the resolved original D1 context."""
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open+DAY or not _positive(level)):
        raise ValueError('invalid_daily_direction_guard_time_or_level')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    if (not isinstance(base, dict) or base.get('schema') != SCHEMA
            or type(base.get('execution_signal')) is not bool
            or base.get('automatic_order_execution_allowed') is not False
            or type(base.get('decision_time_ms')) is not int or base['decision_time_ms'] != cutoff
            or type(base.get('observed_at_ms')) is not int or base['observed_at_ms'] != at
            or base.get('action') not in ('wait', 'long', 'short')
            or base.get('predicted_direction') not in ('long', 'short')):
        raise ValueError('daily_direction_guard_requires_exact_time_public_base')
    known = signal_daily_open+DAY
    ledger = base.get('daily_prerequisite_ledger')
    if (not isinstance(ledger, dict) or not isinstance(ledger.get('facts'), list)
            or type(ledger.get('cutoff_ms')) is not int or ledger['cutoff_ms'] != cutoff
            or type(ledger.get('context_known_at_ms')) is not int or ledger['context_known_at_ms'] != known
            or type(ledger.get('signal_daily_open_time_ms')) is not int
            or ledger['signal_daily_open_time_ms'] != signal_daily_open):
        raise ValueError('daily_direction_guard_requires_original_D1_ledger')
    # This call rejects malformed known facts and excludes future payloads.
    assessment = count_prerequisites(ledger['facts'], known)
    if any(fact.get('timeframe') != 'D1' for fact in assessment['votes']):
        raise ValueError('daily_direction_guard_rejects_H1_votes_in_D1_context')
    context = _review_context(daily_direction_review, daily, level, signal_daily_open,
                             market_symbol, market_category)
    chosen = context['confirmed_direction'] if context is not None else assessment['chosen_direction']
    # Existing retained-arm WAITs may preserve the original side's cycle
    # while showing a different model prediction. Reviewed adhesion uses a
    # distinct established cycle format. Bind both formats to this D1/level,
    # without rewriting their side or treating that side as a new signal.
    cycles = {f'{signal_daily_open}:{float(level).hex()}:{side}' for side in ('long', 'short')}
    if base.get('selected_setup') == 'no_reaction_breakout':
        cycles.update(f'{known}:{level:.12g}:{side}:reviewed_no_reaction_breakout'
                      for side in ('long', 'short'))
    cycle = base.get('setup_cycle')
    expiry = base.get('setup_expiry') or {}
    if (not isinstance(cycle, str) or cycle not in cycles or expiry.get('setup_cycle') != cycle
            or expiry.get('setup_known_at_ms') != known
            or expiry.get('deadline_ms') != known+SCENARIO_LIFETIME_MS
            or expiry.get('lifetime_ms') != SCENARIO_LIFETIME_MS
            or expiry.get('observed_at_ms') != at):
        raise ValueError('daily_direction_guard_requires_original_D1_cycle_and_lifetime')
    if at >= known+SCENARIO_LIFETIME_MS:
        return apply_setup_expiry(base, setup_known_at_ms=known, observed_at_ms=at)
    emits = (base['action'] in ('long', 'short') or base['execution_signal']
             or base.get('predicts_entry') is True)
    side = base['action'] if base['action'] in ('long', 'short') else base['predicted_direction']
    # No resolved direction -> retain all prior tie-resolution logic. A known
    # matching direction never constructs a new entry from an existing WAIT.
    if chosen is None or not emits or side == chosen:
        return dict(base)
    evidence = dict(rule_version=RULE_VERSION, blocked_existing_signal=True,
        confirmed_daily_direction=chosen, direction_source='explicit_author_D1_context'
            if context is not None else 'distinct_confirmed_D1_majority',
        daily_assessment=assessment, author_review=context,
        original_action=base['action'], original_selected_setup=base.get('selected_setup'),
        original_predicted_direction=base['predicted_direction'], original_reason=base.get('reason'),
        original_execution_signal=base['execution_signal'], original_setup_ready=base.get('setup_ready'),
        original_execution_condition=base.get('execution_condition'),
        original_D1_known_at_ms=known, deadline_ms=known+SCENARIO_LIFETIME_MS,
        all_H1_entry_families=True, prerequisite_votes_changed=False,
        opposite_trigger_reused_for_entry=False, model_prediction_changed=False,
        setup_cycle_changed=False, expiry_clock_reset=False, creates_entry_from_WAIT=False,
        correct_direction_still_requires_its_own_entry=True,
        automatic_order_execution_allowed=False)
    reason = 'H1_entry_opposes_resolved_D1_direction'
    return {**base, 'action': 'wait', 'execution_signal': False, 'predicts_entry': False,
        'setup_ready': False, 'reason': reason, 'daily_direction_guard': evidence,
        'execution_condition': {**(base.get('execution_condition') or {}),
            'execution_signal': False, 'trigger': None, 'trigger_met': False,
            'setup_ready': False, 'status': reason}}
