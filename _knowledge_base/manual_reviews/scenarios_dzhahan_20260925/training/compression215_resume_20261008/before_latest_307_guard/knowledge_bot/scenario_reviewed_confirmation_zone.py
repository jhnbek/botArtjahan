"""Source-bound distance filter for an author's reviewed full-H1 episode.

This only removes an existing same-direction confirmation signal outside the
reviewed zone. It never creates an entry, chooses direction, counts a premise,
uses a future bar extreme as a quote, or restarts the original D1 lifetime.
The caller must verify review source bytes before supplying this supervision.
"""
from __future__ import annotations

import math
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_confirmation_zone_policy import ZONE_MIN, ZONE_MAX
from .scenario_entry_execution import SCHEMA, _event
from .scenario_setup_expiry import SCENARIO_LIFETIME_MS, apply_setup_expiry


REVIEW_SCHEMA = 'reviewed_full_H1_zone_execution_v1'
RULE_VERSION = 'source_reviewed_full_H1_zone_episode_v1'
FAMILIES = ('full_bar_confirmation', 'post_chop_full_bar_confirmation',
            'pre_daily_chop_full_bar_confirmation', 'daily_breakout_continuation',
            'confirmed_H1_zone_entry', 'retained_D1_chop_breakout')


def _positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def _bar(value, opening, interval):
    if (not isinstance(value, dict)
            or type(value.get('open_time_ms')) is not int
            or type(value.get('close_time_ms')) is not int
            or value['open_time_ms'] != opening or opening % interval
            or value['close_time_ms'] != opening + interval
            or not all(_positive(value.get(key)) for key in ('open', 'high', 'low', 'close'))
            or value['high'] < max(value['open'], value['close'])
            or value['low'] > min(value['open'], value['close'])):
        raise ValueError('reviewed_confirmation_zone_invalid_source_bar')
    return {key: value[key] for key in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')}


def _context(review, daily, hourly, level, bounds, cutoff, signal_daily_open,
             market_symbol, market_category):
    if (not isinstance(review, dict) or review.get('schema') != REVIEW_SCHEMA
            or review.get('explicit_author_supervision') is not True
            or review.get('decision') != 'wait_observed_0_2_to_0_3_percent_after_full_H1'
            or review.get('scope') != 'exact_reviewed_D1_confirmation_episode'
            or review.get('direction') not in ('long', 'short')):
        raise ValueError('invalid_reviewed_confirmation_zone_scope')
    if (not isinstance(market_symbol, str) or not market_symbol.strip()
            or not isinstance(market_category, str) or not market_category.strip()
            or review.get('market_symbol') != market_symbol
            or review.get('market_category') != market_category):
        raise ValueError('reviewed_confirmation_zone_market_mismatch')
    declared_bounds = review.get('level_bounds')
    if (not _positive(review.get('level')) or review['level'] != level
            or not isinstance(declared_bounds, (tuple, list)) or len(declared_bounds) != 2
            or not all(_positive(x) for x in declared_bounds)
            or list(declared_bounds) != list(bounds)):
        raise ValueError('reviewed_confirmation_zone_level_or_bounds_mismatch')
    if (not isinstance(review.get('source_ref'), str) or not review['source_ref'].strip()
            or not isinstance(review.get('source_sha256'), str)
            or re.fullmatch(r'[0-9a-fA-F]{64}', review['source_sha256']) is None
            or not isinstance(review.get('source_quote'), str) or not review['source_quote'].strip()):
        raise ValueError('reviewed_confirmation_zone_requires_source_and_quote')
    permission = signal_daily_open + DAY
    known = review.get('known_at_ms')
    if (type(review.get('daily_known_at_ms')) is not int or review['daily_known_at_ms'] != permission
            or type(known) is not int or known % HOUR
            or not permission + HOUR <= known < permission + SCENARIO_LIFETIME_MS):
        raise ValueError('reviewed_confirmation_zone_invalid_known_time')
    d = closed_prefix(daily, permission, DAY)
    if _bar(d[-1], signal_daily_open, DAY) != _bar(review.get('signal_daily_bar'), signal_daily_open, DAY):
        raise ValueError('reviewed_confirmation_zone_D1_mismatch')
    rows = review.get('hourly_bars')
    if not isinstance(rows, list) or len(rows) != (known - permission) // HOUR:
        raise ValueError('reviewed_confirmation_zone_requires_complete_H1_context')
    context = dict(direction=review['direction'], known_at_ms=known, daily_known_at_ms=permission,
        source_ref=review['source_ref'], source_sha256=review['source_sha256'],
        source_quote=review['source_quote'], explicit_author_supervision=True,
        source_bytes_verification_required_by_caller=True, hourly_bars_verified=False)
    if cutoff < known:
        # Future reviewed H1 prices have no effect before their closing time.
        return context
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    by_open = {bar['open_time_ms']: bar for bar in h}
    checked = []
    for i, declared in enumerate(rows):
        opening = permission + i * HOUR
        expected = _bar(declared, opening, HOUR)
        if _bar(by_open.get(opening), opening, HOUR) != expected:
            raise ValueError('reviewed_confirmation_zone_H1_mismatch')
        checked.append(expected)
    side = review['direction']
    full = next((bar for bar in checked if
                 (bar['low'] > bounds[1] if side == 'long' else bar['high'] < bounds[0])), None)
    if full is None or full['close_time_ms'] != known:
        raise ValueError('reviewed_confirmation_zone_first_full_H1_mismatch')
    distance = (1 if side == 'long' else -1) * (full['close'] / level - 1)
    if distance <= ZONE_MAX or math.isclose(distance, ZONE_MAX, abs_tol=1e-12):
        raise ValueError('reviewed_confirmation_zone_requires_distant_confirmation')
    return {**context, 'hourly_bars_verified': True, 'confirmation_bar': full,
            'confirmation_distance_fraction': distance}


def apply_reviewed_confirmation_zone(base, daily, hourly, level, cutoff, signal_daily_open, *,
        confirmation_zone_review=None, level_bounds=None, price_event=None,
        market_symbol=None, market_category=None):
    """Preserve all unreviewed output and existing guards; restrict far signals."""
    if confirmation_zone_review is None:
        return dict(base)
    if (type(cutoff) is not int or cutoff % HOUR
            or type(signal_daily_open) is not int or signal_daily_open % DAY
            or cutoff < signal_daily_open + DAY):
        raise ValueError('invalid_reviewed_confirmation_zone_time')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (not _positive(level) or not isinstance(bounds, (tuple, list)) or len(bounds) != 2
            or not all(_positive(x) for x in bounds) or not bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_reviewed_confirmation_zone_bounds')
    event = _event(price_event, cutoff)
    at = cutoff if event is None else event['observed_at_ms']
    if (not isinstance(base, dict) or base.get('schema') != SCHEMA
            or type(base.get('execution_signal')) is not bool
            or base.get('automatic_order_execution_allowed') is not False
            or type(base.get('decision_time_ms')) is not int or base['decision_time_ms'] != cutoff
            or type(base.get('observed_at_ms')) is not int or base['observed_at_ms'] != at):
        raise ValueError('reviewed_confirmation_zone_requires_exact_time_base')
    context = _context(confirmation_zone_review, daily, hourly, level, bounds, cutoff,
                       signal_daily_open, market_symbol, market_category)
    if cutoff < context['known_at_ms']:
        return dict(base)
    permission = signal_daily_open + DAY
    expiry = base.get('setup_expiry') or {}
    if (expiry.get('setup_known_at_ms') != permission
            or expiry.get('deadline_ms') != permission + SCENARIO_LIFETIME_MS
            or expiry.get('lifetime_ms') != SCENARIO_LIFETIME_MS
            or expiry.get('observed_at_ms') != at
            or expiry.get('setup_cycle') != base.get('setup_cycle')):
        raise ValueError('reviewed_confirmation_zone_requires_original_D1_lifetime')
    if at >= permission + SCENARIO_LIFETIME_MS:
        return apply_setup_expiry(base, setup_known_at_ms=permission, observed_at_ms=at)
    side = context['direction']
    evidence = dict(rule_version=RULE_VERSION, review=context, applies=False,
        creates_entry_from_WAIT=False, changes_direction_votes=False,
        confirmation_or_zone_resets_clock=False, zone_fraction=[ZONE_MIN, ZONE_MAX],
        first_confirmation_latched=True, exact_fill_assumed=False,
        automatic_order_execution_allowed=False)
    def unchanged(status):
        return {**base, 'reviewed_confirmation_zone': {**evidence, 'status': status}}
    if (base.get('predicted_direction') != side
            or base.get('setup_cycle') != f'{signal_daily_open}:{float(level).hex()}:{side}'):
        return unchanged('different_direction_or_cycle_preserved')
    if base.get('selected_setup') not in FAMILIES:
        return unchanged('independent_execution_family_preserved')
    h = closed_prefix(hourly, cutoff, HOUR, limit=len(hourly))
    last = _bar(h[-1], cutoff-HOUR, HOUR)
    price = last['close'] if event is None else event['price']
    distance = (1 if side == 'long' else -1) * (price / level - 1)
    inside = ((distance >= ZONE_MIN or math.isclose(distance, ZONE_MIN, abs_tol=1e-12))
              and (distance <= ZONE_MAX or math.isclose(distance, ZONE_MAX, abs_tol=1e-12)))
    evidence.update(applies=True, observed_price=price, observed_at_ms=at,
        distance_fraction=distance, inside_zone=inside, original_action=base.get('action'),
        original_reason=base.get('reason'), original_selected_setup=base.get('selected_setup'),
        original_D1_known_at_ms=permission, deadline_ms=permission+SCENARIO_LIFETIME_MS)
    if not base['execution_signal']:
        return unchanged('existing_WAIT_preserved')
    if base.get('action') != side:
        raise ValueError('reviewed_confirmation_zone_signal_direction_mismatch')
    if inside:
        return unchanged('observed_zone_after_reviewed_full_H1')
    reason = 'wait_observed_zone_after_reviewed_full_H1'
    return {**base, 'action': 'wait', 'execution_signal': False, 'predicts_entry': False,
        'reason': reason, 'reviewed_confirmation_zone': {**evidence, 'blocked': True, 'status': reason},
        'execution_condition': {**(base.get('execution_condition') or {}),
            'execution_signal': False, 'trigger': None, 'trigger_met': False, 'status': reason}}
