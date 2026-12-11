"""Research-only, causal extension boundaries for an already selected H1 group.

This module does not discover adhesion, decide proximity to a level, infer an
entry, or choose a trade direction. A learned extension limit is conditional
on the supplied prefix and on the small set of explicitly labelled boundaries.
One to 24 prefix bars and 24 reference bars are observation conventions.
"""
from collections.abc import Mapping
from math import isclose, isfinite
from statistics import median

from .prepare_market_training import HOUR


DESCRIPTION_SCHEMA = 'causal_h1_adhesion_boundary_features_v1'
MODEL_SCHEMA = 'research_h1_adhesion_boundary_limit_v1'
# Ratios formed from price subtraction can drift at their observed endpoints
# after unit scaling or mirroring. This tolerance addresses floating-point
# equality only; it is not a trading margin or a fitted pattern tolerance.
_EQUALITY_REL_TOL = 1e-12
_EQUALITY_ABS_TOL = 1e-12
_OHLC = ('open', 'high', 'low', 'close')
_FEATURES = (
    'range_over_prefix_max', 'range_over_prefix_median',
    'union_span_over_prefix_span', 'union_span_expansion_over_prior24_median',
    'farthest_level_distance_over_prefix_max', 'range_over_prior24_median',
)


def _number(value, *, positive=False):
    try:
        return (not isinstance(value, bool) and isinstance(value, (int, float))
                and isfinite(value) and (value > 0 if positive else value >= 0))
    except OverflowError:
        return False


def _numerically_equal(left, right):
    return isclose(left, right, rel_tol=_EQUALITY_REL_TOL, abs_tol=_EQUALITY_ABS_TOL)


def describe_boundary_extension(hourly, level, start_ms, prefix_end_ms, *, cutoff=None):
    """Describe a closed prefix plus the immediately following closed H1.

    Pre-group references remain frozen at ``start_ms``. Price and close-time
    fields outside the required interval are never read. ``cutoff`` must be at
    or after the next bar closes; a later cutoff exposes no later evidence.
    Undefined ratios are None, never zero or a synthetic class label.
    """
    if (type(start_ms) is not int or type(prefix_end_ms) is not int
            or start_ms < 24 * HOUR or start_ms % HOUR or prefix_end_ms % HOUR
            or not 1 <= (prefix_end_ms - start_ms) // HOUR <= 24):
        raise ValueError('adhesion_boundary_requires_exact_1_to_24_H1_prefix')
    known_at = prefix_end_ms + HOUR
    cutoff = known_at if cutoff is None else cutoff
    if type(cutoff) is not int or cutoff < known_at:
        raise ValueError('adhesion_boundary_requires_closed_next_H1')
    if not _number(level, positive=True):
        raise ValueError('adhesion_boundary_invalid_level')
    required_start = start_ms - 24 * HOUR
    by_open = {}
    for bar in hourly:
        if not isinstance(bar, Mapping) or type(bar.get('open_time_ms')) is not int:
            raise ValueError('adhesion_boundary_invalid_open_timestamp')
        opened = bar['open_time_ms']
        if opened < required_start or opened >= known_at:
            continue
        if (opened % HOUR or type(bar.get('close_time_ms')) is not int
                or bar['close_time_ms'] != opened + HOUR):
            raise ValueError('adhesion_boundary_requires_exact_H1_boundaries')
        if opened in by_open:
            raise ValueError('adhesion_boundary_duplicate_H1')
        if 'closed' in bar and bar['closed'] is not True:
            raise ValueError('adhesion_boundary_unclosed_H1')
        if any(not _number(bar.get(key), positive=True) for key in _OHLC):
            raise ValueError('adhesion_boundary_invalid_OHLC')
        if not bar['low'] <= min(bar['open'], bar['close']) <= max(bar['open'], bar['close']) <= bar['high']:
            raise ValueError('adhesion_boundary_invalid_OHLC')
        by_open[opened] = dict(open_time_ms=opened, close_time_ms=opened + HOUR,
                               **{key: bar[key] for key in _OHLC}, closed=True)
    expected = list(range(required_start, known_at, HOUR))
    if set(by_open) != set(expected):
        raise ValueError('adhesion_boundary_requires_contiguous_prior24_prefix_and_next')
    history = [by_open[opened] for opened in expected]
    prior, prefix, next_bar = history[:24], history[24:-1], history[-1]
    reference = median(bar['high'] - bar['low'] for bar in prior)
    ranges = [bar['high'] - bar['low'] for bar in prefix]
    prefix_high = max(bar['high'] for bar in prefix)
    prefix_low = min(bar['low'] for bar in prefix)
    span = prefix_high - prefix_low
    union_span = max(prefix_high, next_bar['high']) - min(prefix_low, next_bar['low'])
    next_range = next_bar['high'] - next_bar['low']
    prefix_far = max(abs(prefix_high - level), abs(prefix_low - level))
    next_far = max(abs(next_bar['high'] - level), abs(next_bar['low'] - level))
    missing = []

    def ratio(numerator, denominator, key):
        if denominator == 0:
            missing.append(key)
            return None
        value = numerator / denominator
        if not isfinite(value):
            missing.append(key)
            return None
        return value

    numeric = {
        'range_over_prefix_max': (next_range, max(ranges)),
        'range_over_prefix_median': (next_range, median(ranges)),
        'union_span_over_prefix_span': (union_span, span),
        'union_span_expansion_over_prior24_median': (union_span - span, reference),
        'farthest_level_distance_over_prefix_max': (next_far, prefix_far),
        'range_over_prior24_median': (next_range, reference),
    }
    features = {key: ratio(*values, key) for key, values in numeric.items()}
    return dict(schema=DESCRIPTION_SCHEMA, start_ms=start_ms,
        prefix_end_ms=prefix_end_ms, known_at_ms=known_at, level=level,
        prefix_bar_count=len(prefix), prior24_bars=prior, prefix_bars=prefix,
        next_bar=next_bar, prior24_median_range=reference, features=features,
        missing_features=sorted(missing), research_only=True,
        adhesion_confirmed=None, automatic_order_execution_allowed=False,
        references_are_observation_conventions_not_author_thresholds=True,
        reason='conditional_group_extension_features_not_adhesion_or_entry')


def fit_boundary_limit(samples, *, feature='range_over_prefix_max'):
    """Fit a conservative, smaller-is-accepted boundary on train labels only.

    Each sample supplies ``split='train'``, ``label='continue'|'stop'`` and
    ``features``. Training labels mean membership in this particular author's
    group; a stopped extension is not a general non-adhesion window label.
    The smallest threshold preserving all continue samples is their maximum.
    It is exposed only when both classes exist, every feature is available,
    and the stop minimum exceeds the continue maximum beyond numerical
    equality (relative and absolute tolerance 1e-12). Neither a
    separable interval nor perfect training fit establishes general validity.
    """
    if feature not in _FEATURES:
        raise ValueError('adhesion_boundary_unknown_feature')
    counts = {'continue': 0, 'stop': 0}
    values = {'continue': [], 'stop': []}
    missing = 0
    for sample in samples:
        if not isinstance(sample, Mapping) or sample.get('split') != 'train':
            raise ValueError('adhesion_boundary_fit_requires_train_only')
        label = sample.get('label')
        if label not in counts:
            raise ValueError('adhesion_boundary_invalid_boundary_label')
        features = sample.get('features')
        if not isinstance(features, Mapping):
            raise ValueError('adhesion_boundary_missing_features_mapping')
        counts[label] += 1
        value = features.get(feature)
        if value is None:
            missing += 1
        elif not _number(value):
            raise ValueError('adhesion_boundary_invalid_training_feature')
        else:
            values[label].append(value)
    positive_max = max(values['continue']) if values['continue'] else None
    negative_min = min(values['stop']) if values['stop'] else None
    if missing:
        status = 'missing_training_features'
    elif positive_max is None or negative_min is None:
        status = 'both_boundary_classes_required'
    elif positive_max >= negative_min or _numerically_equal(positive_max, negative_min):
        status = 'training_boundaries_not_separable'
    else:
        status = 'separable_training_boundaries'
    feasible = status == 'separable_training_boundaries'
    return dict(schema=MODEL_SCHEMA, feature=feature, status=status,
        threshold=positive_max if feasible else None,
        positive_max=positive_max, negative_min=negative_min,
        feasible_interval=(dict(lower=positive_max, lower_inclusive=True,
                                upper=negative_min, upper_inclusive=False)
                           if feasible else None),
        training_counts=counts, missing_training_features=missing,
        threshold_convention='smallest_observed_limit_preserving_train_continuations',
        numerical_equality_tolerance=dict(relative=_EQUALITY_REL_TOL,
            absolute=_EQUALITY_ABS_TOL, purpose='floating_point_equality_not_trading_margin'),
        training_only=True, research_only=True, validated=False,
        adhesion_classifier=False, automatic_order_execution_allowed=False,
        label_scope='continuation_of_the_supplied_group_not_general_adhesion')


def score_boundary_extension(description, model):
    """Score observed support bounds, leaving their unseen gap unknown.

    Values at or below the train continue maximum have continuation support;
    values at or above the train stop minimum have stop support. No midpoint,
    margin, or forced rejection is invented between those observed classes.
    The same 1e-12 numerical equality used at fit time protects endpoints from
    floating-point drift and makes numerically coincident bounds unseparable.
    A value numerically equal to both distinct bounds remains unknown, so
    overlapping arithmetic tolerances cannot favor a class by branch order.
    """
    if (not isinstance(description, Mapping)
            or description.get('schema') != DESCRIPTION_SCHEMA
            or not isinstance(description.get('features'), Mapping)):
        raise ValueError('adhesion_boundary_invalid_description')
    if (not isinstance(model, Mapping) or model.get('schema') != MODEL_SCHEMA
            or model.get('feature') not in _FEATURES):
        raise ValueError('adhesion_boundary_invalid_model')
    value = description['features'].get(model['feature'])
    threshold = model.get('threshold')
    stop_bound = model.get('negative_min')
    if value is not None and not _number(value):
        raise ValueError('adhesion_boundary_invalid_scoring_feature')
    if threshold is not None and not _number(threshold):
        raise ValueError('adhesion_boundary_invalid_model_threshold')
    if stop_bound is not None and not _number(stop_bound):
        raise ValueError('adhesion_boundary_invalid_model_stop_bound')
    if (model.get('status') != 'separable_training_boundaries'
            or threshold is None or stop_bound is None or threshold >= stop_bound
            or _numerically_equal(threshold, stop_bound)):
        decision, reason = 'unknown', 'no_separable_training_boundary_limit'
    elif value is None:
        decision, reason = 'unknown', 'missing_extension_feature'
    else:
        near_continue = _numerically_equal(value, threshold)
        near_stop = _numerically_equal(value, stop_bound)
        if near_continue and near_stop:
            decision, reason = 'unknown', 'overlapping_numerical_support'
        elif value <= threshold or near_continue:
            decision, reason = 'continue', 'within_observed_continuation_support'
        elif value >= stop_bound or near_stop:
            decision, reason = 'stop', 'within_observed_stop_support'
        else:
            decision, reason = 'unknown', 'between_observed_support_bounds'
    return dict(boundary_decision=decision, reason=reason, feature=model['feature'],
        feature_value=value, threshold=threshold, stop_bound=stop_bound,
        known_at_ms=description.get('known_at_ms'),
        research_only=True, validated=False, adhesion_confirmed=None,
        entry=None, automatic_order_execution_allowed=False,
        label_scope='continuation_of_the_supplied_group_not_general_adhesion')
