"""Validate a source-bound author review of a tied D1 / later H1 setup.

The original reviewed daily context supplies three distinct premises. The
version without PN supplies only the prior near-level close, alongside the
independently observed opposite-side D1 false breakout. The two H1 bars remain pending
supervision: this helper neither reads actual hourly history nor authorizes an
entry. Its caller must wait for their close and verify their market identity.
No distance, reaction-size or adhesion-duration threshold is inferred here.
"""
from copy import deepcopy
from math import isfinite
import re

from .prepare_market_training import DAY, HOUR, closed_prefix
from .scenario_prerequisites import analyze_prerequisites
from .scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from .scenario_author_atr import closed_author_atr


SCHEMA = 'author_no_reaction_breakout_review_v1'
SCHEMA_WITHOUT_PN = 'author_no_reaction_breakout_review_v2_without_PN'
_OHLC = ('open', 'high', 'low', 'close')


def _number(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def _bar(bar, opening, interval, name):
    if not isinstance(bar, dict):
        raise ValueError(f'no_reaction_{name}_requires_bar')
    if (type(bar.get('open_time_ms')) is not int or
            type(bar.get('close_time_ms')) is not int or
            bar['open_time_ms'] != opening or opening % interval or
            bar['close_time_ms'] != opening + interval):
        raise ValueError(f'no_reaction_{name}_invalid_time_boundary')
    if not all(_number(bar.get(key)) for key in _OHLC):
        raise ValueError(f'no_reaction_{name}_requires_finite_positive_OHLC')
    if (bar['high'] < max(bar['open'], bar['close']) or
            bar['low'] > min(bar['open'], bar['close'])):
        raise ValueError(f'no_reaction_{name}_invalid_OHLC_order')
    return {key: bar[key] for key in ('open_time_ms', 'close_time_ms', *_OHLC)}


def validate_no_reaction_review(review, daily, level, signal_daily_open, *,
                                market_symbol=None, market_category=None,
                                daily_scale_method='legacy_prior_TR14'):
    """Return validated manual context and version-specific D1 facts, or ``None``.

    Source bytes are verified by the caller. ``hourly_review`` contains the
    first two H1 bars after D1 close, explicitly labelled by the author. Their
    actual-history match and causal availability MUST be checked downstream;
    their OHLC never enters the D1 facts returned here.
    """
    if daily_scale_method not in ('legacy_prior_TR14', 'author_prior_closed_D1_ATR5'):
        raise ValueError('unknown_no_reaction_daily_scale_method')
    if review is None:
        return None
    if not isinstance(review, dict) or review.get('schema') not in (SCHEMA, SCHEMA_WITHOUT_PN):
        raise ValueError('invalid_no_reaction_review_schema')
    without_pn = review['schema'] == SCHEMA_WITHOUT_PN
    if review.get('explicit_author_supervision') is not True:
        raise ValueError('no_reaction_requires_explicit_author_supervision')
    if (not isinstance(market_symbol, str) or not market_symbol.strip() or
            not isinstance(market_category, str) or not market_category.strip() or
            review.get('market_symbol') != market_symbol or
            review.get('market_category') != market_category):
        raise ValueError('no_reaction_market_identity_mismatch')
    if not _number(level) or not _number(review.get('level')) or review['level'] != level:
        raise ValueError('no_reaction_level_mismatch')
    source, digest = review.get('source_ref'), review.get('source_sha256')
    if (not isinstance(source, str) or not source.strip() or
            not isinstance(digest, str) or re.fullmatch(r'[0-9a-fA-F]{64}', digest) is None):
        raise ValueError('no_reaction_requires_source_reference_and_SHA256')
    if type(signal_daily_open) is not int or signal_daily_open % DAY:
        raise ValueError('no_reaction_requires_exact_D1_open')
    known = signal_daily_open + DAY
    if type(review.get('known_at_ms')) is not int or review['known_at_ms'] != known:
        raise ValueError('no_reaction_D1_known_time_mismatch')
    direction = review.get('approach_direction')
    if direction not in ('long', 'short'):
        raise ValueError('no_reaction_invalid_approach_direction')
    if without_pn:
        counts = review.get('daily_counts')
        if (counts != {'long': 1, 'short': 1}
                or any(type(value) is not int for value in counts.values())):
            raise ValueError('no_reaction_without_PN_requires_reviewed_D1_one_to_one_tie')
        # Removing the PN premise also removes its dependent no-pullback
        # premise. False must be explicit, rather than omitted or inferred
        # from a numeric proxy that can disagree with an author review.
        for key in ('prior_PN_confirmed', 'no_pullback_after_PN_confirmed'):
            if review.get(key) is not False:
                raise ValueError(f'no_reaction_without_PN_requires_author_{key}_false')
        if review.get('prior_close_near_level_confirmed') is not True:
            raise ValueError('no_reaction_requires_author_prior_close_near_level_confirmed')
    else:
        if review.get('daily_counts') != {'long': 2, 'short': 2}:
            raise ValueError('no_reaction_requires_reviewed_D1_two_to_two_tie')
        for key in ('prior_PN_confirmed', 'no_pullback_after_PN_confirmed',
                    'prior_close_near_level_confirmed'):
            if review.get(key) is not True:
                raise ValueError(f'no_reaction_requires_author_{key}')

    # Filter before parsing OHLC: future prices cannot change daily facts.
    prefix = closed_prefix(daily, known, DAY)
    for row in prefix:
        _bar(row, row['open_time_ms'], DAY, 'market_D1')
    prior = _bar(prefix[-2], signal_daily_open - DAY, DAY, 'prior_D1')
    signal = _bar(prefix[-1], signal_daily_open, DAY, 'signal_D1')
    for key, observed, opening in (
            ('prior_daily_bar', prior, signal_daily_open - DAY),
            ('signal_daily_bar', signal, signal_daily_open)):
        reviewed = _bar(review.get(key), opening, DAY, key)
        if reviewed != observed:
            raise ValueError(f'no_reaction_{key}_OHLC_mismatch')
    sign = 1 if direction == 'long' else -1
    opposite = 'short' if direction == 'long' else 'long'
    if sign * (prior['close'] - prior['open']) <= 0:
        raise ValueError('no_reaction_prior_body_must_follow_approach_direction')
    if sign * (prior['close'] - level) >= 0:
        raise ValueError('no_reaction_prior_close_must_remain_on_incoming_side')
    geometry = (analyze_prerequisites(prefix, level)
                if daily_scale_method == 'legacy_prior_TR14'
                else analyze_prerequisites_with_author_atr(prefix, level))
    false_breakouts = [event for event in geometry['evidence'][opposite]
        if event['code'] in ('false_breakout', 'false_breakout_two_bar')
        and event.get('supports_direction') is True]
    if not false_breakouts:
        raise ValueError('no_reaction_requires_observed_opposite_D1_false_breakout')

    hourly = review.get('hourly_review')
    if not isinstance(hourly, dict) or hourly.get('direction') != direction:
        raise ValueError('no_reaction_hourly_direction_mismatch')
    if (hourly.get('adhesion_confirmed') is not True or
            hourly.get('no_false_breakout_reaction_confirmed') is not True):
        raise ValueError('no_reaction_requires_author_hourly_confirmation')
    if (type(hourly.get('known_at_ms')) is not int or
            hourly['known_at_ms'] != known + 2 * HOUR):
        raise ValueError('no_reaction_hourly_known_time_mismatch')
    adhesion_bars = hourly.get('adhesion_bars')
    if not isinstance(adhesion_bars, list) or len(adhesion_bars) != 2:
        raise ValueError('no_reaction_requires_first_two_reviewed_H1_bars')
    for index, row in enumerate(adhesion_bars):
        _bar(row, known + index * HOUR, HOUR, 'reviewed_H1')

    # The numeric observation never replaces the author's PN label. Each
    # scale is frozen before the assessed prior D1, excluding that D1 and the
    # subsequent signal D1. Keep exact legacy output for historical callers.
    prior_history = prefix[:-1]
    scale_evidence = None
    if daily_scale_method == 'legacy_prior_TR14':
        ranges = [max(row['high'] - row['low'], abs(row['high'] - previous['close']),
                      abs(row['low'] - previous['close']))
                  for previous, row in zip(prior_history, prior_history[1:])]
        prior_ranges = ranges[:-1][-14:]
        scale = sum(prior_ranges) / len(prior_ranges) if len(prior_ranges) >= 8 else None
    else:
        scale_evidence = closed_author_atr(prior_history[:-1], prior['open_time_ms'], interval_ms=DAY)
        scale = scale_evidence['value']
    body_atr = (abs(prior['close'] - prior['open']) / scale
                if scale is not None and isfinite(scale) and scale > 0 else None)
    numeric_PN = body_atr >= 1.6 if body_atr is not None else None
    observation = dict(prior_body_ATR=body_atr, prior_scale=scale,
        prior_scale_convention='existing_up_to14_prior_daily_TR_mean',
        prior_PN_author_confirmation=not without_pn, prior_PN_numeric_1_6_ATR=numeric_PN,
        prior_PN_label_disagrees_with_numeric_proxy=(numeric_PN is True if without_pn else numeric_PN is False),
        prior_close_distance_ATR=(abs(prior['close'] - level) / scale
            if scale is not None and isfinite(scale) and scale > 0 else None),
        automatic_PN_context_detector_implemented=False,
        universal_adhesion_threshold_defined=False)
    if scale_evidence is not None:
        observation.update(daily_scale_method=daily_scale_method,
            prior_scale_convention='author_ATR_at_previous_closed_D1_excluding_assessed_prior_D1',
            prior_scale_evidence=scale_evidence,
            freeze_timing_is_project_convention=True,
            author_PN_label_overridden_by_numeric_observation=False)
    # Deliberately exclude hourly_review from daily facts: the first two bars
    # of the next day are unavailable at the daily facts' knowledge timestamp.
    evidence = dict(source_ref=source, source_sha256=digest,
        source_bytes_verification_required_by_caller=True,
        explicit_author_supervision=True, generalization_validated=False,
        market_symbol=market_symbol, market_category=market_category, level=level,
        prior_daily_bar=prior, signal_daily_bar=signal,
        observed_false_breakout_events=false_breakouts, observation=observation)
    premises = (('D1.prior_approach_close_near_level', direction),) if without_pn else (
        ('D1.paranormal_approach', opposite),
        ('D1.no_pullback_after_paranormal_approach', direction),
        ('D1.prior_approach_close_near_level', direction),
    )
    facts = [dict(prerequisite_id=code, direction=side, confirmed=True,
        known_at_ms=known, timeframe='D1', explicit_author_supervision=True,
        evidence=deepcopy(evidence)) for code, side in premises]
    return dict(review=deepcopy(review), facts=facts, direction=direction,
        known_at_ms=known, observation=deepcopy(observation),
        observed_false_breakout_events=deepcopy(false_breakouts),
        hourly_market_validation_pending=True,
        hourly_confirmation_known_at_ms=hourly['known_at_ms'],
        automatic_detector_implemented=False)
