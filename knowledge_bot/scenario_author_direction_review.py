"""Explicit author supervision of D1 premises and a closed-H1 tie resolution.

These reviewed examples are not autonomous prerequisite detection accuracy.
There are no scenario IDs in this path. The surrounding accumulation review
binds the author input to its market, closed D1 and exact OHLC. Source bytes
must be verified by the caller, as for that surrounding review.
"""
import re

from .prepare_market_training import DAY, HOUR
from .scenario_prerequisite_majority import apply_prerequisite_majority
from .scenario_hourly_false_breakout import assess_closed_hourly_false_breakout


def reviewed_daily_direction_facts(bar, level, extreme):
    binding = extreme.get('intraday_accumulation_review')
    review = binding.get('daily_direction_review') if binding else None
    if review is None:
        return [], None
    if (not isinstance(review, dict) or review.get('schema') != 'author_D1_direction_review_v1'
            or review.get('level') != level
            or review.get('tie_policy') != 'closed_H1_false_breakout_after_D1'
            or review.get('explicit_author_supervision') is not True
            or not isinstance(review.get('source_ref'), str) or not review['source_ref'].strip()
            or not isinstance(review.get('source_sha256'), str)
            or re.fullmatch(r'[0-9a-fA-F]{64}', review['source_sha256']) is None):
        raise ValueError('invalid_author_daily_direction_review')
    side = extreme['direction']
    beyond = (bar['open'] < level < bar['close'] if side == 'long'
              else bar['close'] < level < bar['open'])
    # The new reviewed example is a crossing D1 PN approach without inner
    # accumulation. Other geometries require their own author interpretation.
    if not beyond or not extreme['paranormal'] or binding['accumulation_present'] is not False:
        raise ValueError('author_direction_review_does_not_match_PN_crossing_without_accumulation')
    opposing = 'short' if side == 'long' else 'long'
    if review.get('premises') != [
            {'prerequisite_id': 'D1.close_beyond_level', 'direction': side},
            {'prerequisite_id': 'D1.paranormal_approach', 'direction': opposing}]:
        raise ValueError('author_direction_review_premises_do_not_match_geometry')
    facts = [dict(**premise, confirmed=True, known_at_ms=bar['close_time_ms'],
                  timeframe='D1', evidence=dict(source_ref=review['source_ref'],
                  source_sha256=review['source_sha256'], explicit_author_supervision=True,
                  level=level, OHLC=extreme['OHLC'], body_prior_ATR=extreme['body_prior_ATR'],
                  range_prior_ATR=extreme['range_prior_ATR'],
                  paranormal_criterion=extreme['paranormal_criterion'],
                  paranormal_minimum_range_ATR=extreme['paranormal_minimum_range_ATR'],
                  body_used_for_PN_classification=False))
             for premise in review['premises']]
    return facts, dict(review)


def apply_reviewed_daily_tie(base, ledger, assessment, hourly, level, cutoff,
                             signal_daily_open, *, level_bounds=None):
    result = apply_prerequisite_majority(base, assessment)
    review = ledger.get('author_daily_direction_review')
    if review is None:
        return result
    counts = assessment['counts']
    tied = counts['long'] == counts['short'] and counts['long'] > 0
    side = base.get('action')
    # Preserve WAIT/expiry/distance controls; never manufacture an entry or
    # reuse a trigger for the opposite direction. No-evidence 0:0 stays WAIT.
    if (not tied or side not in ('long', 'short') or base.get('execution_signal') is not True
            or cutoff < signal_daily_open + DAY + HOUR):
        return {**result, 'daily_tie_H1_review': dict(applied=False, explicit_author_supervision=True)}
    hourly_rule = assess_closed_hourly_false_breakout(hourly, level, cutoff, side,
        signal_daily_open + DAY, level_bounds=level_bounds,
        daily_scale_method=ledger.get('daily_scale_method','legacy_prior_TR14'))
    fresh = any(e['known_at_ms'] == cutoff for e in hourly_rule['events'])
    if not hourly_rule['applies'] or not fresh:
        return {**result, 'daily_tie_H1_review': dict(applied=False, assessment=hourly_rule,
                                                    explicit_author_supervision=True)}
    guard = {**result['prerequisite_majority_guard'], 'blocked_existing_signal': False,
             'daily_tie_resolved_by_closed_H1': True}
    return {**base, 'chosen_direction': side,
            'chosen_direction_source': 'reviewed_D1_tie_and_closed_H1_false_breakout',
            'prerequisite_majority': assessment, 'prerequisite_majority_guard': guard,
            'daily_tie_H1_review': dict(applied=True, assessment=hourly_rule,
                explicit_author_supervision=True, source_ref=review['source_ref'],
                daily_votes_unchanged=True, entry_created_from_WAIT=False)}
