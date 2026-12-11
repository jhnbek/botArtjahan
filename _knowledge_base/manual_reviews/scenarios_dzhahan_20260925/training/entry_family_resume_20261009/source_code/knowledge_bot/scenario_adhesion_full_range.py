"""Author-aligned full-bar descriptions; no automatic adhesion decision.

The author requires small complete High-Low bars near the level, relative to
other bars. Touching the level is not required. Reference lengths and the
nearest-rank upper quartile below are descriptive conventions, not approved
thresholds or alternative ways to pass an adhesion gate.
"""
from math import ceil, isfinite
from statistics import median

from .scenario_adhesion_features import describe_adhesion_window


SCHEMA = 'causal_h1_adhesion_full_range_v1'
REFERENCE_LENGTHS = (3, 5, 8, 12, 24)


def describe_adhesion_full_range(hourly, level, start_ms, end_ms, *, cutoff=None):
    """Describe closed bars using full ranges and whole-interval distances.

    Validation and exclusion of future observations reuse the existing causal
    descriptor. Its body and close features are not returned or used here.
    Every selected bar is retained; small median size cannot conceal a large
    member. The minimum gap is zero when the level is inside [Low, High], but
    this is a geometric observation and never an acceptance requirement.
    """
    source = describe_adhesion_window(hourly, level, start_ms, end_ms, cutoff=cutoff)
    selected = source['selected_bars']
    prior = source['prior24_bars']
    ranges = [bar['high'] - bar['low'] for bar in selected]
    selected_median, selected_max = median(ranges), max(ranges)
    prior24_median = median(bar['high'] - bar['low'] for bar in prior)
    missing = []

    def ratio(numerator, denominator, path):
        if denominator == 0:
            missing.append(path)
            return None
        value = numerator / denominator
        if not isfinite(value):
            missing.append(path)
            return None
        return value

    contexts = {}
    for count in REFERENCE_LENGTHS:
        widths = sorted(bar['high'] - bar['low'] for bar in prior[-count:])
        reference_median = median(widths)
        q75 = widths[ceil(.75 * count) - 1]
        context = dict(median_full_range=reference_median, q75_full_range=q75)
        for prefix, numerator in (('selected_median', selected_median), ('selected_max', selected_max)):
            for suffix, denominator in (('median', reference_median), ('q75', q75)):
                key = prefix + '_over_' + suffix
                context[key] = ratio(numerator, denominator, f'core.reference_contexts.{count}.{key}')
        contexts[str(count)] = context

    rows = []
    for index, bar in enumerate(selected):
        high, low = bar['high'], bar['low']
        # Distances depend on the entire interval, not its open or close.
        metrics = dict(full_range=high - low,
                       minimum_level_gap=max(low - level, level - high, 0.),
                       farthest_level_edge_distance=max(abs(high - level), abs(low - level)),
                       center_level_distance=abs(low + (high - low) / 2 - level))
        normalized = {key + '_over_prior24_median_range': ratio(
            value, prior24_median, f'core.selected_bars[{index}].{key}_over_prior24_median_range')
            for key, value in metrics.items()}
        rows.append(dict(open_time_ms=bar['open_time_ms'], close_time_ms=bar['close_time_ms'],
                         high=high, low=low, **metrics, **normalized))

    stats = dict(median_full_range=selected_median, max_full_range=selected_max,
                 max_minimum_level_gap=max(row['minimum_level_gap'] for row in rows),
                 max_farthest_level_edge_distance=max(row['farthest_level_edge_distance'] for row in rows),
                 max_center_level_distance=max(row['center_level_distance'] for row in rows))
    stats.update({key + '_over_prior24_median_range': ratio(
        value, prior24_median, f'core.statistics.{key}_over_prior24_median_range')
        for key, value in list(stats.items())})

    return dict(schema=SCHEMA, start_ms=source['start_ms'], known_at_ms=source['known_at_ms'],
                level=level, selected_bar_count=len(rows),
                core=dict(reference_contexts=contexts, selected_bars=rows, statistics=stats),
                missing_features=sorted(set(missing)),
                required_author_conditions=dict(level_touch_required=False,
                    all_selected_full_ranges_much_smaller_than_surrounding_bars=True,
                    selected_bars_very_near_level=True,
                    bar_size_definition='high_minus_low_including_both_wicks'),
                reference_contexts_are_descriptive_not_alternative_acceptance_rules=True,
                q75_convention='nearest_rank_sorted_ranges[ceil(0.75*n)-1]',
                reference_lengths_are_observation_conventions_not_author_thresholds=True,
                adhesion_confirmed=None, numeric_thresholds=None,
                research_only=True, automatic_order_execution_allowed=False,
                reason='author_conditions_recorded_numeric_detector_not_validated')
