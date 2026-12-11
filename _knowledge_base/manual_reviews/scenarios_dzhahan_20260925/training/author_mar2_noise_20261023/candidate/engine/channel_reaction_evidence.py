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
