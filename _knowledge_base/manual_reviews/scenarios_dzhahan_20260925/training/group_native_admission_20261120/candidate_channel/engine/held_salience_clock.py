"""Temporal applicability of a historical held-contact salience exemption.

Only the fragile own-mirror admission route consumes this restriction. A later
closed own chop run does not erase the old reaction or geometric foundation;
it prevents that old held proof from silently waiving current working quality.
The barrier has no age expiry. A later independently proved ordinary contact
can support the exemption again. No distance, strength or reaction threshold.
"""
from math import isclose, isfinite


def _ready(index, closed_count):
    return type(index) is int and 0 <= index < closed_count


def latest_closed_own_chop(profile, events, closed_count, *, expected_price=None):
    """Read an existing native run whose members are all closed own chop roles.

    Native unannotated events belong to the supplied profile's own geometry.
    Annotated context must identify this same owner explicitly. Foreign-only
    events, orphan annotated contexts, entry patterns and future roles cannot
    manufacture the barrier. The native classifier supplies the run itself.
    """
    if not isinstance(profile, dict) or type(closed_count) is not int or closed_count <= 0:
        return None
    price = profile.get('price')
    if type(price) not in (int, float) or not isfinite(price) or price <= 0:
        return None
    if expected_price is not None and (type(expected_price) not in (int, float)
            or not isfinite(expected_price)
            or not isclose(price, expected_price, rel_tol=1e-12, abs_tol=1e-9)):
        return None
    own = {}
    for event in events:
        index, known = event.get('index'), event.get('known_index')
        if (event.get('role') != 'chop' or event.get('entry_context_only')
                or not _ready(index, closed_count) or not _ready(known, closed_count)
                or known < index):
            continue
        owners = [event[key] for key in ('origin_price', 'protected_origin_price') if key in event]
        if any(type(owner) not in (int, float) or not isfinite(owner)
               or not isclose(owner, price, rel_tol=1e-12, abs_tol=1e-9) for owner in owners):
            continue
        if event.get('context_source') and not owners:
            continue
        own[index] = max(known, own.get(index, known))
    proven = []
    for run in profile.get('chopping_runs', []):
        indices = run.get('indices', [])
        if (not isinstance(indices, (list, tuple)) or len(indices) < 2
                or any(not _ready(i, closed_count) for i in indices)
                or any(right != left+1 for left, right in zip(indices, indices[1:]))
                or any(i not in own for i in indices)):
            continue
        known = max(own[i] for i in indices)
        proven.append(dict(indices=list(indices), physical_end_index=indices[-1],
                           known_index=known, source='native_profile_run_and_own_chop_roles'))
    return max(proven, key=lambda proof: (proof['physical_end_index'], proof['known_index'])) if proven else None


def held_proof_is_current(indices, known_index, barrier, closed_count):
    """The real support contact must follow the chop, not merely a retimed clock.

    Positive ordinary/contact/owner checks remain the native producer's job.
    A future or delayed availability timestamp is never a fresh market contact.
    """
    if barrier is None:
        return True
    return (isinstance(indices, (list, tuple)) and bool(indices)
            and _ready(known_index, closed_count)
            and all(_ready(i, closed_count) and i <= known_index for i in indices)
            and max(indices) > barrier['physical_end_index'])
