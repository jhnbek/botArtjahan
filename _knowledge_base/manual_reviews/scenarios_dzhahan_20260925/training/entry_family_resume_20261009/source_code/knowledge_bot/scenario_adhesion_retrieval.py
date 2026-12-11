"""Research retrieval by full-bar size and whole-bar distance from a level.

This is a descriptive similarity convention, not an adhesion detector. All
five context lengths are retained, with equal weight within the size group;
the most favorable context cannot be selected as an acceptance condition.
Likewise, the larger of the size and proximity distances is reported, so
proximity cannot average away a disagreement about relative bar size.

No threshold, probability, direction, trade entry or author label is inferred.
Open/close, bodies, overlap and whether bars touch the level are not features.
"""
from collections.abc import Mapping
from math import isfinite
from statistics import mean

from .scenario_adhesion_full_range import REFERENCE_LENGTHS, SCHEMA as DESCRIPTION_SCHEMA


VECTOR_SCHEMA = 'adhesion_full_range_retrieval_vector_v1'
DISTANCE_SCHEMA = 'adhesion_full_range_retrieval_distance_v1'
RANK_SCHEMA = 'adhesion_full_range_retrieval_rank_v1'
SIZE_FEATURES = tuple(
    (f'prior{length}_{prefix}_over_{denominator}', str(length),
     f'{prefix}_over_{denominator}')
    for length in REFERENCE_LENGTHS
    for prefix in ('selected_median', 'selected_max')
    for denominator in ('median', 'q75')
)
PROXIMITY_FEATURES = tuple(
    'max_' + name + '_over_prior24_median_range'
    for name in ('farthest_level_edge_distance', 'center_level_distance',
                 'minimum_level_gap')
)
GROUP_FEATURES = {
    'size': tuple(item[0] for item in SIZE_FEATURES),
    'proximity': PROXIMITY_FEATURES,
}


def _mapping(value):
    return value if isinstance(value, Mapping) else {}


def _nonnegative_finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value) if isfinite(value) and value >= 0 else None
    except (OverflowError, ValueError):
        return None


def _metadata():
    return dict(research_only=True, adhesion_confirmed=None, probability=None,
                automatic_order_execution_allowed=False,
                numeric_thresholds=None)


def adhesion_vector(description):
    """Extract exactly 20 size and three proximity ratios from a descriptor.

    Missing, negative, boolean or nonfinite required values become ``None``;
    zero is valid. No imputation or omission from the metric is performed.
    Unrecognized schemas produce missing values, never a perfect similarity.
    """
    description = _mapping(description)
    valid_schema = description.get('schema') == DESCRIPTION_SCHEMA
    core = _mapping(description.get('core')) if valid_schema else {}
    contexts = _mapping(core.get('reference_contexts'))
    stats = _mapping(core.get('statistics'))
    groups = {
        'size': {name: _nonnegative_finite(_mapping(contexts.get(length)).get(key))
                 for name, length, key in SIZE_FEATURES},
        'proximity': {name: _nonnegative_finite(stats.get(name))
                      for name in PROXIMITY_FEATURES},
    }
    missing = [f'{group}.{name}' for group, features in groups.items()
               for name, value in features.items() if value is None]
    return dict(schema=VECTOR_SCHEMA, groups=groups, missing_features=sorted(missing),
                input_schema_valid=valid_schema, **_metadata())


def _as_vector(value):
    """Revalidate supplied vectors so invalid values cannot bypass extraction."""
    source = _mapping(value)
    if source.get('schema') != VECTOR_SCHEMA:
        return adhesion_vector(source)
    supplied = _mapping(source.get('groups'))
    groups = {group: {key: _nonnegative_finite(_mapping(supplied.get(group)).get(key))
                      for key in keys}
              for group, keys in GROUP_FEATURES.items()}
    missing = sorted(f'{group}.{name}' for group, features in groups.items()
                     for name, value in features.items() if value is None)
    return dict(schema=VECTOR_SCHEMA, groups=groups, missing_features=missing,
                input_schema_valid=True, **_metadata())


def distance(candidate, reference):
    """Compare descriptors or extracted vectors without deciding adhesion.

    For each ratio x use x/(1+x). Within each group take the mean absolute
    difference; the final distance is the maximum of both group distances.
    Any unavailable feature makes its group and final distance unavailable.
    A smaller distance means greater descriptive similarity only.
    """
    candidate, reference = _as_vector(candidate), _as_vector(reference)
    groups = {}
    for group, keys in GROUP_FEATURES.items():
        pairs = [(candidate['groups'][group][key], reference['groups'][group][key])
                 for key in keys]
        if any(left is None or right is None for left, right in pairs):
            groups[group] = None
        else:
            groups[group] = mean(abs(left / (1 + left) - right / (1 + right))
                                 for left, right in pairs)
    result = None if any(value is None for value in groups.values()) else max(groups.values())
    return dict(schema=DISTANCE_SCHEMA, distance=result, group_distances=groups,
                missing_features=dict(candidate=candidate['missing_features'],
                                      reference=reference['missing_features']),
                metric_convention='max_of_group_means_of_absolute_x_over_1_plus_x_differences',
                **_metadata())


def rank_adhesion(description, references):
    """Rank references for review; never convert nearest similarity to a label.

    References are mappings with a unique, nonempty string ``id`` and a
    ``description``. Ties use lexical IDs; incomplete comparisons sort last.
    With no complete comparison the nearest reference and distance are None.
    """
    candidate = _as_vector(description)
    rows, seen = [], set()
    for item in references:
        item = _mapping(item)
        identifier = item.get('id')
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise ValueError('adhesion_reference_requires_unique_nonempty_string_id')
        seen.add(identifier)
        rows.append(dict(reference_id=identifier, **distance(candidate, item.get('description'))))
    rows.sort(key=lambda row: (row['distance'] is None,
                               row['distance'] if row['distance'] is not None else 0.,
                               row['reference_id']))
    best = rows[0] if rows and rows[0]['distance'] is not None else None
    return dict(schema=RANK_SCHEMA,
                nearest_reference_id=best['reference_id'] if best else None,
                distance=best['distance'] if best else None,
                reference_distances=rows, candidate_missing_features=candidate['missing_features'],
                reference_count=len(rows),
                complete_reference_count=sum(row['distance'] is not None for row in rows),
                reason='descriptive_nearest_reference_not_validated_adhesion_detector',
                **_metadata())
