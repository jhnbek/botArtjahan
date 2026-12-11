"""Descriptive evidence from retained closed history; never a selection veto.

Prices and dates come from discovered candidates. No author labels, target
prices, author-selected intervals, learned cutoffs or score weights enter here.
Geometric intersections are not ordinary confirmations, LPs or strength.
"""
from math import isfinite

DAY = 86_400_000


def closed_history(rows, as_of_ms):
    if type(as_of_ms) is not int or as_of_ms < DAY:
        raise ValueError('invalid as_of_ms')
    result = []
    last_time = None
    for row in rows:
        opening = row.get('open_time_ms')
        if type(opening) is not int or opening < 0 or opening % DAY:
            raise ValueError('invalid D1 timestamp')
        if last_time is not None and opening != last_time + DAY:
            raise ValueError('noncontiguous retained history')
        last_time = opening
        if opening + DAY > as_of_ms:
            continue
        values = [row.get(k) for k in ('open', 'high', 'low', 'close')]
        if any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in values):
            raise ValueError('invalid closed OHLC')
        o, h, low, close = values
        if h < max(o, close) or low > min(o, close):
            raise ValueError('invalid closed OHLC geometry')
        result.append(row)
    return result


def geometric_window(bars, price, start, end):
    """Summarize [start, end), retaining evidence rather than classifying quality."""
    hits = [i for i in range(start, end) if bars[i]['low'] <= price <= bars[i]['high']]
    switches = [i for i in range(start + 1, end)
                if (bars[i-1]['close'] - price) * (bars[i]['close'] - price) < 0]
    runs = []
    for i in hits:
        if runs and i == runs[-1][-1] + 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return {
        'start_index': start, 'end_index_exclusive': end, 'bar_count': end - start,
        'first_open_ms': bars[start]['open_time_ms'] if start < end else None,
        'last_close_ms': bars[end-1]['open_time_ms'] + DAY if start < end else None,
        'range_intersection_count': len(hits), 'range_intersection_indices': hits,
        'consecutive_close_side_switch_count': len(switches), 'switch_indices': switches,
        'consecutive_range_intersection_runs': [run for run in runs if len(run) > 1],
        'LP_or_chop_classification_performed': False,
        'ordinary_confirmation_or_strength_inferred': False,
    }


def historical_strength_context(bars, price, origin_index, local_start_index):
    """Call with validated closed_history output and a discovered global origin."""
    if type(price) not in (int, float) or not isfinite(price) or price <= 0:
        raise ValueError('invalid price')
    if (type(origin_index) is not int or type(local_start_index) is not int
            or not 0 <= local_start_index <= origin_index < len(bars)):
        raise ValueError('origin must be within the retained local candidate window')
    pre_origin = geometric_window(bars, price, 0, origin_index)
    pre_local = geometric_window(bars, price, 0, local_start_index)
    visible_prior = geometric_window(bars, price, local_start_index, origin_index)
    assert (pre_origin['range_intersection_count'] == pre_local['range_intersection_count']
            + visible_prior['range_intersection_count'])
    return {
        'price': price, 'origin_index': origin_index,
        'origin_open_ms': bars[origin_index]['open_time_ms'],
        'local_start_index': local_start_index,
        'pre_origin_history_cutoff_ms': bars[origin_index]['open_time_ms'],
        'origin_quote_closed_bar_lower_bound_ms': bars[origin_index]['open_time_ms'] + DAY,
        'candidate_conditioned_retrospective_observation': True,
        'actual_candidate_availability_established': False,
        'origin_extreme_known_at_origin_open_claimed': False,
        'full_retained_pre_origin': pre_origin,
        'earlier_than_local_candidate_window': pre_local,
        'visible_pre_origin_in_local_window': visible_prior,
        'observation_only': True, 'score_contribution': 0.0,
        'foundation_or_working_selection_decision': None,
        'entire_exchange_history_claimed': False,
    }


def separate_origin_and_later_evidence(record):
    """Keep the existing engine's evidence separate without inventing a new score."""
    origin = record['bsu_index']
    evidence = record.get('origin_evidence', {})
    episodes = record.get('reaction_episodes', [])
    own = [item for item in episodes if item['best']['index'] == origin]
    later = [item for item in episodes if item['best']['index'] > origin]
    earlier = [item for item in episodes if item['best']['index'] < origin]
    bodies = evidence.get('body_strength_evidence', [])
    return {
        'original_foundation_valid': evidence.get('original_foundation_valid'),
        'confirmed_PN_research_route': evidence.get('confirmed_PN_research_route', False),
        'own_mirror_research_route': evidence.get('own_mirror_research_route', False),
        'confirmed_inflection': record.get('confirmed_inflection', False),
        'own_independent_limit_basis': bool(record.get('independent_held_limit_basis')
                                           or record.get('independent_limit_foundation')),
        'own_origin_reaction_episodes': own,
        'later_confirmation_reaction_episodes': later,
        'earlier_reaction_episodes': earlier,
        'body_evidence_at_origin': [v for v in bodies if v['index'] == origin],
        'body_evidence_away_from_origin': [v for v in bodies if v['index'] != origin],
        'existing_aggregate_strength_score': record.get('strength_score'),
        'working_decision': record['decision'],
        'aggregate_strength_formula_changed': False,
        'own_stop_absence_is_universal_veto': False,
    }
