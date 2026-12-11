"""Qualify an existing channel exception with its recorded boundary witness.

Visits are compressed geometric waves, not all contacts. Failure means this
exception is unproved; it does not delete the line or require continuous holding.
No author prices, dates, labels or new numeric thresholds are used.
"""
from math import isclose


def own_boundary_reaction(profile, episodes):
    for channel in profile.get('channels', []):
        price = profile['price']
        side = ('H' if isclose(price, channel['upper'], rel_tol=1e-12, abs_tol=1e-9)
                else 'L' if isclose(price, channel['lower'], rel_tol=1e-12, abs_tol=1e-9)
                else None)
        if side is None:
            continue
        visits = {(v['index'], v['side']) for v in channel.get('visits', [])}
        for episode in episodes:
            best = episode['best']
            if (best.get('kind') == side
                    and channel['start_index'] <= best['index'] <= channel['end_index']
                    and (best['index'], side) in visits):
                return True
    return False


def weak_boundary_exception(profile, details):
    internal=details.get('channel_context', [])
    episodes=details.get('reaction_episodes', [])
    if not internal or len(episodes)>=2:
        return None
    if not episodes:
        return dict(reason='local_channel_has_no_independent_stop_witness',
            recorded_boundary_exception_proved=False,
            raw_foundation_and_confirmations_unchanged=True,
            previously_rejected_neighbors_not_restored=True,
            scope='existing_weak_channel_interior_exception_only',new_numeric_threshold=False)
    if any(e['best'].get('stopping_context',{}).get('basis')=='clean_hold' for e in episodes):
        return None
    if not all(any(c['start_index']<=e['best']['index']<=c['end_index'] for c in internal) for e in episodes):
        return None
    if own_boundary_reaction(profile,episodes):
        return None
    return dict(reason='weak_local_reaction_without_recorded_own_boundary_wave',
        recorded_boundary_exception_proved=False,compressed_visits_not_all_contacts=True,
        raw_foundation_and_confirmations_unchanged=True,previously_rejected_neighbors_not_restored=True,
        scope='existing_weak_channel_interior_exception_only',new_numeric_threshold=False)
