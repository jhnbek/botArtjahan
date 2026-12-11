"""Resolve a positive D1 premise tie with closed H1 evidence, preserving entry gates.

The author's 145 explanation permits examining H1 when opposing D1 counts
tie. Source examples146/272 explicitly use full H1/closed LP, respectively.
This research policy recognizes these two families without scenario IDs;
it is not a universal implementation of every H1 direction-selection setup.
"""
from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_author_direction_review import apply_reviewed_daily_tie
from .scenario_hourly_false_breakout import assess_closed_hourly_false_breakout


def apply_daily_tie_confirmation(base, ledger, assessment, hourly, level, cutoff,
                                  signal_daily_open, *, level_bounds=None):
    result = apply_reviewed_daily_tie(base, ledger, assessment, hourly, level,
        cutoff, signal_daily_open, level_bounds=level_bounds)
    if (result.get('daily_tie_H1_review') or {}).get('applied'):
        return result
    counts = assessment['counts']
    side = base.get('action')
    if (counts['long'] != counts['short'] or counts['long'] == 0
            or side not in ('long', 'short') or base.get('execution_signal') is not True
            or cutoff < signal_daily_open + DAY + HOUR):
        return result
    # Shared LP classifier validates the closed prefix and supplied line band.
    lp = assess_closed_hourly_false_breakout(hourly, level, cutoff, side,
        signal_daily_open + DAY, level_bounds=level_bounds,
        daily_scale_method=ledger.get('daily_scale_method','legacy_prior_TR14'))
    h = closed_prefix(hourly, cutoff, HOUR)
    last = h[-1]
    bounds = (level, level) if level_bounds is None else level_bounds
    full = last['low'] > bounds[1] if side == 'long' else last['high'] < bounds[0]
    condition = base.get('execution_condition') or {}
    # A whole bar on one side is not necessarily a NEW fixation event. In a
    # proximity-only family it may merely repeat an already established side.
    # Reuse only a fresh full-H1 confirmation actually selected by the entry
    # engine; a closed LP has its own separately verified fresh event below.
    full_time = condition.get('full_H1_known_at_ms', condition.get('confirmation_known_at_ms'))
    full = (full and condition.get('trigger') in (
            'full_closed_H1', 'closed_h1_confirmation',
            'full_closed_H1_ending_chop', 'full_closed_H1_ending_pre_D1_chop')
            and full_time == cutoff)
    fresh_lp = lp['applies'] and any(e['known_at_ms'] == cutoff for e in lp['events'])
    if not full and not fresh_lp:
        return result
    evidence = dict(applied=True, direction=side,
        kind='closed_H1_false_breakout' if fresh_lp else 'closed_full_H1_beyond_level',
        known_at_ms=cutoff, bar=last, level_bounds=list(bounds),
        false_breakout=lp if fresh_lp else None,
        daily_votes_unchanged=True, explicit_author_supervision=False,
        entry_created_from_WAIT=False, policy_is_research_candidate=True)
    return {**base, 'chosen_direction': side,
        'chosen_direction_source': 'positive_D1_tie_resolved_by_closed_H1',
        'prerequisite_majority': assessment,
        'prerequisite_majority_guard': {**result['prerequisite_majority_guard'],
            'blocked_existing_signal': False, 'daily_tie_resolved_by_closed_H1': True},
        'daily_tie_H1_confirmation': evidence}
