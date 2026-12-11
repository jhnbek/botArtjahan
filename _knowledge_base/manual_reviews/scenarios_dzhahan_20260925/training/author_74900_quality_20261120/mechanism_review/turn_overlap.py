"""Data-only relation between two supplied native reaction intervals.

Overlap is not causal ownership, a failed foundation, or a trading decision.
The feature neither creates nor revalidates the supplied native reactions.
"""
from math import isfinite

DAY_MS = 86_400_000


def observe_turn_overlap(subject_episode, boundary_episode, *, closed_bars, as_of_ms):
    """Use physical ends for overlap and availability clocks for observation.

    All indices are in the one supplied bar frame. A legacy episode without an
    explicit reaction_end_index uses known_index as its physical end, and this
    limitation is reported. A caller must not omit a delayed episode's existing
    physical-end field. No source price, H/L preference, or proximity gate is used.
    """
    result = dict(schema='native_reaction_interval_overlap_observation_v1',
        status='refused', as_of_ms=as_of_ms, overlap_observed=None,
        causal_ownership_proved=False, foundation_validity_changed=False,
        score_change_authorized=False, selection_change_authorized=False,
        overlap_absence_proves_independence=False,
        supplied_native_reactions_revalidated=False)

    def refuse(reason):
        return dict(result, reason=reason)

    if type(as_of_ms) is not int or not isinstance(closed_bars, list) or not closed_bars:
        return refuse('missing_closed_frame')
    clocks = []
    for bar in closed_bars:
        if not isinstance(bar, dict):
            return refuse('invalid_bar')
        time = bar.get('open_time_ms')
        close = bar.get('close')
        if (type(time) is not int or time + DAY_MS > as_of_ms
                or type(close) not in (float, int) or not isfinite(close) or close <= 0):
            return refuse('invalid_or_unclosed_bar')
        clocks.append(time)
    if any(b - a != DAY_MS for a, b in zip(clocks, clocks[1:])):
        return refuse('noncontiguous_daily_frame')

    def interval(episode):
        if not isinstance(episode, dict) or not isinstance(episode.get('best'), dict):
            return None
        best = episode['best']
        start, known = best.get('index'), best.get('known_index')
        physical = best.get('reaction_end_index', known)
        kind = best.get('kind')
        if (not all(type(x) is int for x in (start, physical, known))
                or not 0 <= start <= physical <= known < len(closed_bars)
                or kind not in ('H', 'L')):
            return None
        # Confirmed context cannot be available after the episode claiming it.
        context = best.get('stopping_context')
        if isinstance(context, dict) and 'known_index' in context:
            ck = context['known_index']
            if type(ck) is not int or not 0 <= ck <= known:
                return None
        return dict(contact_index=start, physical_end_index=physical, known_index=known,
            known_at_ms=clocks[known] + DAY_MS, kind=kind,
            physical_end_source='explicit_reaction_end_index' if 'reaction_end_index' in best else 'legacy_known_index',
            contact_close=closed_bars[start]['close'], physical_end_close=closed_bars[physical]['close'])

    subject, boundary = interval(subject_episode), interval(boundary_episode)
    if subject is None or boundary is None:
        return refuse('invalid_missing_or_future_episode_clock')
    start = max(subject['contact_index'], boundary['contact_index'])
    end = min(subject['physical_end_index'], boundary['physical_end_index'])
    overlap = start <= end
    same_direction = subject['kind'] == boundary['kind']
    same_end = subject['physical_end_index'] == boundary['physical_end_index']
    relation = ('same_direction_shared_physical_end' if overlap and same_direction and same_end
        else 'same_direction_intervals_overlap' if overlap and same_direction
        else 'opposite_direction_intervals_overlap' if overlap
        else 'physical_intervals_disjoint')
    return dict(result, status='observed', reason=None, subject=subject, boundary=boundary,
        overlap_observed=overlap, same_reaction_direction=same_direction,
        same_physical_end=same_end, overlap_indices=list(range(start, end + 1)) if overlap else [],
        known_index=max(subject['known_index'], boundary['known_index']),
        known_at_ms=max(subject['known_at_ms'], boundary['known_at_ms']),
        relation=relation,
        interpretation='Shared price-path evidence may be non-independent. Overlap alone does not assign the movement to either level or invalidate another good level.')
