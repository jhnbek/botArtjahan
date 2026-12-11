"""Experimental context and departure boundaries for a supplied H1 group.

This is not an adhesion detector or an entry policy. The frozen prior-three
reference is a research convention selected after training-data analysis,
not an author-defined minimum, tolerance, or independently validated rule.
"""
from collections.abc import Mapping
from math import isclose, isfinite
from statistics import median

from .scenario_adhesion_boundary import describe_boundary_extension


DESCRIPTION_SCHEMA = 'causal_h1_adhesion_boundary_context_features_v1'
MODEL_SCHEMA = 'research_h1_adhesion_boundary_context_v1'
_HEAD_FEATURES = {
    'range_expansion': 'range_over_prior3_median',
    'level_departure': 'outgoing_close_over_prefix_span',
}
_REL_TOL = 1e-12
_ABS_TOL = 1e-12


def _nonnegative_number(value):
    try:
        return (not isinstance(value, bool) and isinstance(value, (int, float))
                and isfinite(value) and value >= 0)
    except OverflowError:
        return False


def _equal(left, right):
    return isclose(left, right, rel_tol=_REL_TOL, abs_tol=_ABS_TOL)


def describe_context_boundary(hourly, level, start_ms, prefix_end_ms, *, cutoff=None):
    """Describe the next closed H1 without changing pre-group reference/side.

    The range includes the full high-low span. Initial side is +1 for an
    initial close below the level and -1 above. It is anchored to the first
    prefix close, never the last prefix close. A close exactly on the level
    or a zero prefix span leaves departure undefined. No touch is required.
    """
    base = describe_boundary_extension(hourly, level, start_ms, prefix_end_ms,
                                       cutoff=cutoff)
    prior3 = base['prior24_bars'][-3:]
    reference_range = median(bar['high'] - bar['low'] for bar in prior3)
    prefix = base['prefix_bars']
    first_close = prefix[0]['close']
    initial_side = 1 if first_close < level else -1 if first_close > level else 0
    prefix_span = max(bar['high'] for bar in prefix) - min(bar['low'] for bar in prefix)
    next_bar = base['next_bar']
    next_range = next_bar['high'] - next_bar['low']
    missing = []

    def ratio(numerator, denominator, feature):
        if denominator == 0:
            missing.append(feature)
            return None
        value = numerator / denominator
        if not isfinite(value):
            missing.append(feature)
            return None
        return value

    size = ratio(next_range, reference_range, 'range_over_prior3_median')
    if initial_side == 0:
        departure = None
        missing.append('outgoing_close_over_prefix_span')
    else:
        departure = ratio(max(0., initial_side * (next_bar['close'] - level)),
                          prefix_span, 'outgoing_close_over_prefix_span')
    return dict(schema=DESCRIPTION_SCHEMA, base_description=base,
        known_at_ms=base['known_at_ms'], start_ms=start_ms, prefix_end_ms=prefix_end_ms,
        features=dict(range_over_prior3_median=size,
                      outgoing_close_over_prefix_span=departure,
                      initial_level_side=initial_side),
        reference=dict(prior3_bars=prior3, prior3_median_range=reference_range,
                       prefix_span=prefix_span, initial_prefix_close=first_close),
        missing_features=sorted(missing), research_only=True, validated=False,
        adhesion_confirmed=None, entry=None, automatic_order_execution_allowed=False,
        prior3_is_research_convention_not_author_rule=True,
        feature_conventions_selected_after_training_analysis=True,
        reason='conditional_context_boundary_features_not_adhesion_or_entry')


def _fit_head(samples, cause, feature):
    values = {'continue': [], 'stop': []}
    counts = {'continue': 0, 'stop': 0}
    missing = 0
    skipped = 0
    for sample in samples:
        label = sample['label']
        if label == 'stop' and sample['stop_reason'] != cause:
            skipped += 1
            continue
        counts[label] += 1
        value = sample['features'].get(feature)
        if value is None:
            missing += 1
        else:
            values[label].append(value)
    positive_max = max(values['continue']) if values['continue'] else None
    negative_min = min(values['stop']) if values['stop'] else None
    if missing:
        status = 'missing_training_features'
    elif positive_max is None or negative_min is None:
        status = 'both_boundary_classes_required'
    elif positive_max >= negative_min or _equal(positive_max, negative_min):
        status = 'training_boundaries_not_separable'
    else:
        status = 'separable_training_boundaries'
    feasible = status == 'separable_training_boundaries'
    return dict(feature=feature, stop_reason=cause, status=status,
        positive_max=positive_max, negative_min=negative_min,
        threshold=positive_max if feasible else None,
        feasible_interval=(dict(lower=positive_max, lower_inclusive=True,
                                upper=negative_min, upper_inclusive=False)
                           if feasible else None),
        training_counts=counts, skipped_other_stop_reason=skipped,
        missing_training_features=missing,
        threshold_convention='smallest_observed_limit_preserving_train_continuations',
        label_scope='continuation_or_this_cause_of_stopping_the_supplied_group',
        research_only=True, training_only=True, validated=False)


def fit_context_boundary(samples):
    """Fit two monotone heads using train continuations and cause-specific stops.

    All continue samples are relevant to both heads. A stop for the other
    cause is excluded from a head and never relabelled continue. Missing
    relevant features prevent fitting that whole head. Invalid numeric values
    or non-train records raise explicitly instead of silently being dropped.
    """
    samples = list(samples)
    for sample in samples:
        if not isinstance(sample, Mapping) or sample.get('split') != 'train':
            raise ValueError('adhesion_context_fit_requires_train_only')
        label = sample.get('label')
        if label not in ('continue', 'stop'):
            raise ValueError('adhesion_context_invalid_boundary_label')
        reason = sample.get('stop_reason')
        if ((label == 'stop' and reason not in _HEAD_FEATURES)
                or (label == 'continue' and reason is not None)):
            raise ValueError('adhesion_context_invalid_stop_reason')
        features = sample.get('features')
        if not isinstance(features, Mapping):
            raise ValueError('adhesion_context_missing_features_mapping')
        for feature in _HEAD_FEATURES.values():
            value = features.get(feature)
            if value is not None and not _nonnegative_number(value):
                raise ValueError('adhesion_context_invalid_training_feature')
    heads = {cause: _fit_head(samples, cause, feature)
             for cause, feature in _HEAD_FEATURES.items()}
    return dict(schema=MODEL_SCHEMA, heads=heads, training_sample_count=len(samples),
        numerical_equality_tolerance=dict(relative=_REL_TOL, absolute=_ABS_TOL,
            purpose='floating_point_equality_not_trading_margin'),
        combination_rule='stop_if_any_head_stops_continue_only_if_both_continue_else_unknown',
        other_cause_stops_are_not_continuation_labels=True,
        prior3_is_research_convention_not_author_rule=True,
        feature_conventions_selected_after_training_analysis=True,
        training_only=True, research_only=True, validated=False,
        adhesion_classifier=False, automatic_order_execution_allowed=False)


def _score_head(value, head, cause, feature):
    if (not isinstance(head, Mapping) or head.get('feature') != feature
            or head.get('stop_reason') != cause):
        raise ValueError('adhesion_context_invalid_model_head')
    threshold, stop_bound = head.get('threshold'), head.get('negative_min')
    for bound in (threshold, stop_bound):
        if bound is not None and not _nonnegative_number(bound):
            raise ValueError('adhesion_context_invalid_model_bound')
    if (head.get('status') != 'separable_training_boundaries'
            or threshold is None or stop_bound is None or threshold >= stop_bound
            or _equal(threshold, stop_bound)):
        decision, reason = 'unknown', 'no_separable_training_boundary_limit'
    elif value is None:
        decision, reason = 'unknown', 'missing_extension_feature'
    else:
        near_continue, near_stop = _equal(value, threshold), _equal(value, stop_bound)
        if near_continue and near_stop:
            decision, reason = 'unknown', 'overlapping_numerical_support'
        elif value <= threshold or near_continue:
            decision, reason = 'continue', 'within_observed_continuation_support'
        elif value >= stop_bound or near_stop:
            decision, reason = 'stop', 'within_observed_stop_support'
        else:
            decision, reason = 'unknown', 'between_observed_support_bounds'
    return dict(boundary_decision=decision, reason=reason, feature=feature,
                feature_value=value, threshold=threshold, stop_bound=stop_bound)


def score_context_boundary(description, model):
    """Combine conditional head decisions without inferring adhesion or entry."""
    if (not isinstance(description, Mapping) or description.get('schema') != DESCRIPTION_SCHEMA
            or not isinstance(description.get('features'), Mapping)):
        raise ValueError('adhesion_context_invalid_description')
    if (not isinstance(model, Mapping) or model.get('schema') != MODEL_SCHEMA
            or not isinstance(model.get('heads'), Mapping)
            or set(model['heads']) != set(_HEAD_FEATURES)):
        raise ValueError('adhesion_context_invalid_model')
    features = description['features']
    head_scores = {}
    for cause, feature in _HEAD_FEATURES.items():
        value = features.get(feature)
        if value is not None and not _nonnegative_number(value):
            raise ValueError('adhesion_context_invalid_scoring_feature')
        head_scores[cause] = _score_head(value, model['heads'][cause], cause, feature)
    stops = [cause for cause, score in head_scores.items() if score['boundary_decision'] == 'stop']
    if stops:
        decision, reason = 'stop', 'one_or_more_context_heads_stop'
        reason_type = '_and_'.join(stops)
    elif all(score['boundary_decision'] == 'continue' for score in head_scores.values()):
        decision, reason, reason_type = 'continue', 'both_context_heads_continue', None
    else:
        decision, reason, reason_type = ('unknown',
            'context_heads_do_not_jointly_support_continuation', None)
    return dict(boundary_decision=decision, reason=reason, reason_type=reason_type,
        head_scores=head_scores, known_at_ms=description.get('known_at_ms'),
        research_only=True, validated=False, adhesion_confirmed=None, entry=None,
        automatic_order_execution_allowed=False,
        label_scope='continuation_of_the_supplied_group_not_general_adhesion')
