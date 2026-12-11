"""Separate daily rule geometry; never modifies the frozen feature extractor.

The existing prior-D1 exclusion is retained with the supplied indicator.
Timestamp selection is a recorded project convention. This module exposes
rule evidence, not replacement features for the already trained models.
"""
from types import SimpleNamespace
from .scenario_author_atr import closed_author_atr
from .scenario_author_piercing import classify_level_piercing, METHOD
from .scenario_prerequisites import _closed_prefix
from .level_structure import StructureParams, level_events


def analyze_prerequisites_with_author_atr(bars, level, *, decision_index=None,
                                         interval_ms=86_400_000):
    if interval_ms not in (3_600_000, 86_400_000) or type(interval_ms) is not int:
        raise ValueError('author_rule_geometry_requires_H1_or_D1_interval')
    timeframe = 'D1' if interval_ms == 86_400_000 else 'H1'
    observed, level, index = _closed_prefix(bars, level, decision_index)
    prefix = bars[:index+1]
    day = interval_ms
    if len(prefix) < 11:
        raise ValueError('author_rule_ATR_requires_ten_prior_closed_'+timeframe)
    for i, bar in enumerate(prefix):
        start, end = bar.get('open_time_ms'), bar.get('close_time_ms')
        if (type(start) is not int or type(end) is not int or start % day
                or end != start+day or (i and prefix[i-1]['close_time_ms'] != start)):
            raise ValueError('author_rule_ATR_requires_contiguous_UTC_'+timeframe)
        # The frozen feature helper uses synthetic coordinates internally.
        # This rule API exports source events, so bind their actual bar times.
        observed[i].open_time = start
    scales, sources = [None]*10, []
    for i in range(10, len(prefix)):
        source = closed_author_atr(prefix[i-10:i], prefix[i]['open_time_ms'], interval_ms=day)
        scales.append(source['value'])
        sources.append(dict(subject_bar_open_time_ms=prefix[i]['open_time_ms'], **source))
    # Enumerate every monotone partition of the observed uncertain depths.
    # Just all-luft/all-breakout would miss an LP after a shallower uncertain
    # neighbour: a boundary between their depths makes only the later bar LP.
    # A stable LP must survive every partition, including wick-sweep chop.
    # Body-close LP2 remains a separate structural rule, not wick luft.
    depth_cache = {(getattr(bar, extreme), direction):
        classify_level_piercing(level, getattr(bar, extreme), direction)
        for bar in observed[10:] for extreme,direction in (('high','long'),('low','short'))}
    possible_cuts = {float('inf')} | {p['penetration_fraction']
        for p in depth_cache.values() if p['status']=='uncertain'}
    alternatives = []
    for cut in sorted(possible_cuts):
        def classifier(price, extreme, direction):
            depth = depth_cache[extreme, direction]
            return depth['status'] == 'breakout' or (
                depth['status'] == 'uncertain' and depth['penetration_fraction'] >= cut)
        params = SimpleNamespace(**vars(StructureParams()), wick_piercing_classifier=classifier)
        alternatives.append({(e['kind'], e['role'], tuple(e['indices'])): e
            for e in level_events(observed, level, params, scales)
            if e['known_index'] == index and e['role'].startswith('false_breakout')})
    stable = set.intersection(*(set(a) for a in alternatives))
    possible = set.union(*(set(a) for a in alternatives))
    events = [alternatives[0][key] for key in sorted(stable)]
    uncertain = [dict(direction='long' if key[0]=='L' else 'short',
                      role=key[1], bar_indices=list(key[2]), confirmed=None)
        for key in sorted(possible - stable)]
    evidence = {'long': [], 'short': []}
    for e in events:
        side = 'long' if e['kind'] == 'L' else 'short'
        evidence[side].append(dict(code=e['role'], bar_indices=e['indices'],
            known_index=index, supports_direction=True, confirms_level=False,
            known_at_ms=prefix[e['known_index']]['close_time_ms'],
            source_event={**e, 'known_at_ms':prefix[e['known_index']]['close_time_ms'],
                          'time_and_known_time_are_bar_open_times':True},
            scale_method='author_prior_closed_'+timeframe+'_ATR5',
            piercing=classify_level_piercing(level,e['price'],'long' if e['kind']=='H' else 'short')))
    return dict(feature_schema_version='rule_evidence_'+timeframe+'_author_prior_closed_ATR5_v1',
        evidence=evidence, decision_index=index, scale_prior_tr=None, scale_value=scales[-1],
        scale_method='author_prior_closed_'+timeframe+'_ATR5', scale_evidence=sources[-1],
        scale_series_evidence=sources, compatible_with_frozen_trained_features=False,
        piercing_method=METHOD, uncertain_false_breakouts=uncertain,
        piercing_admissible_partitions=len(alternatives),
        piercing_observations=[dict(bar_index=i, bar_open_time_ms=prefix[i]['open_time_ms'],
            **classify_level_piercing(level, getattr(observed[i],extreme),direction))
            for i in range(max(10,index-1),index+1)
            for extreme,direction in (('high','long'),('low','short'))],
        freeze_convention='Pine_value_at_previous_closed_'+timeframe+'_frozen_before_subject_'+timeframe+'_open',
        freeze_convention_is_project_choice=True)
