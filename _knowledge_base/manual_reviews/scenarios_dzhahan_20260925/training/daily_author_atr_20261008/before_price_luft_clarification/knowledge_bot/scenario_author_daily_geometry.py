"""Separate daily rule geometry; never modifies the frozen feature extractor.

The existing prior-D1 exclusion is retained with the supplied indicator.
Timestamp selection is a recorded project convention. This module exposes
rule evidence, not replacement features for the already trained models.
"""
from .scenario_author_atr import closed_author_atr
from .scenario_prerequisites import _closed_prefix
from .level_structure import StructureParams, level_events


def analyze_prerequisites_with_author_atr(bars, level, *, decision_index=None):
    observed, level, index = _closed_prefix(bars, level, decision_index)
    prefix = bars[:index+1]
    day = 86_400_000
    if len(prefix) < 11:
        raise ValueError('author_daily_ATR_requires_ten_prior_closed_D1')
    for i, bar in enumerate(prefix):
        start, end = bar.get('open_time_ms'), bar.get('close_time_ms')
        if (type(start) is not int or type(end) is not int or start % day
                or end != start+day or (i and prefix[i-1]['close_time_ms'] != start)):
            raise ValueError('author_daily_ATR_requires_contiguous_UTC_D1')
        # The frozen feature helper uses synthetic coordinates internally.
        # This rule API exports source events, so bind their actual bar times.
        observed[i].open_time = start
    scales, sources = [None]*10, []
    for i in range(10, len(prefix)):
        source = closed_author_atr(prefix[i-10:i], prefix[i]['open_time_ms'], interval_ms=day)
        scales.append(source['value'])
        sources.append(dict(subject_bar_open_time_ms=prefix[i]['open_time_ms'], **source))
    events = [e for e in level_events(observed, level, StructureParams(), scales)
              if e['known_index'] == index and e['role'].startswith('false_breakout')]
    evidence = {'long': [], 'short': []}
    for e in events:
        side = 'long' if e['kind'] == 'L' else 'short'
        evidence[side].append(dict(code=e['role'], bar_indices=e['indices'],
            known_index=index, supports_direction=True, confirms_level=False,
            known_at_ms=prefix[e['known_index']]['close_time_ms'],
            source_event={**e, 'known_at_ms':prefix[e['known_index']]['close_time_ms'],
                          'time_and_known_time_are_bar_open_times':True},
            scale_method='author_prior_closed_D1_ATR5'))
    return dict(feature_schema_version='rule_evidence_D1_author_prior_closed_ATR5_v1',
        evidence=evidence, decision_index=index, scale_prior_tr=None, scale_value=scales[-1],
        scale_method='author_prior_closed_D1_ATR5', scale_evidence=sources[-1],
        scale_series_evidence=sources, compatible_with_frozen_trained_features=False,
        freeze_convention='Pine_value_at_previous_closed_D1_frozen_before_subject_D1_open',
        freeze_convention_is_project_choice=True)
