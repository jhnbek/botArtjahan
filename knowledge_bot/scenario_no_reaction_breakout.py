"""Observed breakout after source-bound closed-H1 adhesion/no-reaction review.

The reviewed example supplies qualitative adhesion, not universal thresholds.
Daily facts remain frozen separately. A new opposite-side entry uses its own
observed crossing condition and cycle, never a relabelled false-breakout trigger.
"""
from copy import deepcopy

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_entry_execution import _event
from .scenario_full_bar_confirmation import price_within_breakout_limit
from .scenario_setup_expiry import apply_setup_expiry


def apply_reviewed_no_reaction_breakout(base, ledger, assessment, hourly, level,
        cutoff, signal_daily_open, *, level_bounds=None, price_event=None):
    context = ledger.get('author_no_reaction_context')
    if context is None:
        return base
    counts = assessment['counts']
    if counts['long'] != counts['short'] or counts['long'] == 0:
        return base
    formation = signal_daily_open + DAY
    event = _event(price_event, cutoff)
    at = event['observed_at_ms'] if event else cutoff
    side = context['direction']
    rule = dict(schema='reviewed_adhesion_observed_breakout_v1', direction=side,
        execution_signal=False, trigger=None, status='waiting_for_closed_adhesion_bars',
        explicit_author_supervision=True, automatic_adhesion_detector_implemented=False,
        source_ref=context['review']['source_ref'],
        source_sha256=context['review']['source_sha256'],
        original_entry_trigger_reused=False, exact_fill_assumed=False)

    def waiting(status):
        rule['status'] = status
        return apply_setup_expiry({**base, 'action': 'wait', 'predicts_entry': False,
            'execution_signal': False, 'setup_ready': False, 'reason': status,
            'chosen_direction': None, 'observed_at_ms': at,
            'execution_condition': deepcopy(rule), 'no_reaction_breakout': deepcopy(rule)},
            setup_known_at_ms=formation, observed_at_ms=at)

    if at >= formation + 30 * HOUR:
        return waiting('scenario_expired_after_30h')
    # Do not inspect reviewed future H1 values before their close time.
    review = context['review']['hourly_review']
    if cutoff < review['known_at_ms']:
        return waiting('waiting_for_closed_adhesion_bars')
    history = closed_prefix(hourly, cutoff, HOUR)
    by_time = {b['open_time_ms']: b for b in history}
    for expected in review['adhesion_bars']:
        actual = by_time.get(expected['open_time_ms'])
        if actual is None or any(actual.get(k) != expected[k] for k in (
                'open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')):
            raise ValueError('reviewed_adhesion_H1_market_data_mismatch')
    bounds = (level, level) if level_bounds is None else level_bounds
    if (len(bounds) != 2 or not 0 < bounds[0] <= level <= bounds[1]):
        raise ValueError('invalid_no_reaction_level_bounds')
    sign = 1 if side == 'long' else -1
    trigger_price = bounds[1] if side == 'long' else bounds[0]
    # Both reviewed bars must actually precede a breakout from the approach side.
    if any(sign * (b['close'] - trigger_price) >= 0 for b in review['adhesion_bars']):
        raise ValueError('reviewed_adhesion_must_precede_directional_breakout')
    rule.update(adhesion_known_at_ms=review['known_at_ms'],
        adhesion_bars=deepcopy(review['adhesion_bars']), trigger_price=trigger_price,
        level_bounds=list(bounds), H1_prerequisite='H1.adhesion_without_false_breakout_reaction',
        daily_vote_counts_unchanged=True)
    if event is None:
        return waiting('waiting_for_observed_breakout_price')
    previous = (price_event.get('previous_price', history[-1]['close'])
                if price_event else history[-1]['close'])
    price = event['price']
    crossed = sign * (previous - trigger_price) <= 0 < sign * (price - trigger_price)
    distance = abs(price - level) / level
    rule.update(observed_price=price, previous_observed_price=previous,
        observed_at_ms=at, observed_crossing=crossed, distance_fraction=distance,
        maximum_entry_distance_fraction=.003)
    if not crossed:
        return waiting('waiting_for_observed_directional_level_crossing')
    if not price_within_breakout_limit(price, level):
        return waiting('observed_breakout_price_too_far_from_level')
    rule.update(execution_signal=True, trigger='observed_breakout_after_reviewed_adhesion',
        status='reviewed_no_reaction_breakout_entry')
    cycle = f'{formation}:{level:.12g}:{side}:reviewed_no_reaction_breakout'
    result = {**base, 'action': side, 'predicts_entry': True, 'execution_signal': True,
        'setup_ready': True, 'reason': rule['status'], 'setup': 'no_reaction_breakout',
        'selected_setup': 'no_reaction_breakout',
        'chosen_direction': side, 'chosen_direction_source': 'D1_tie_H1_adhesion_observed_breakout',
        'observed_at_ms': at, 'setup_cycle': cycle, 'previous_setup_cycle': base.get('setup_cycle'),
        'execution_condition': deepcopy(rule), 'no_reaction_breakout': deepcopy(rule),
        'research_only': True, 'automatic_order_execution_allowed': False}
    return apply_setup_expiry(result, setup_known_at_ms=formation, observed_at_ms=at)
