"""Typed observations AFTER an independently proven ordinary mirror formation.

This consumer cannot form/admit a level, nominate a BSU, change a native event,
award a numeric bonus or establish a successful trade. Own-price profiles are
diagnostic geometry; foreign-line events retain their separate provenance.
"""
from copy import deepcopy
from math import isclose, isfinite

from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY = 86_400_000
CERTIFICATE_SCHEMA = 'independent_ordinary_mirror_formation_v1'
ORDINARY_ROLES = frozenset(('touch', 'near_touch', 'long_tail_rejection'))
LP_ROLES = frozenset(('false_breakout', 'false_breakout_two_bar'))


def _value(bar, key):
    return bar[key] if isinstance(bar, dict) else getattr(bar, key)


def _open_time(bar):
    if isinstance(bar, dict):
        return bar.get('open_time_ms', bar.get('open_time'))
    return bar.open_time


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def _same(first, second):
    return (_number(first) and _number(second)
            and isclose(first, second, rel_tol=1e-12, abs_tol=1e-9))


def _index(index, bars):
    return type(index) is int and 0 <= index < len(bars)


def _wick(bar, kind):
    return _value(bar, 'high' if kind == 'H' else 'low')


def _spans_level(bar, price):
    """Same prior-bar crossing semantics as the existing chop-context helper."""
    if not _value(bar, 'low') < price < _value(bar, 'high'):
        return False
    side = _value(bar, 'open') - price
    if side == 0:
        side = _value(bar, 'close') - price
    if side > 0:
        return classify_level_piercing(price, _value(bar, 'low'), 'short')['breakout_confirmed']
    if side < 0:
        return classify_level_piercing(price, _value(bar, 'high'), 'long')['breakout_confirmed']
    return (classify_level_piercing(price, _value(bar, 'low'), 'short')['breakout_confirmed']
            and classify_level_piercing(price, _value(bar, 'high'), 'long')['breakout_confirmed'])


def _formation(certificate, bars, as_of_ms, interval_ms):
    """Validate the certificate contract, without discovering a formation."""
    if (not isinstance(certificate, dict)
            or certificate.get('schema') != CERTIFICATE_SCHEMA
            or certificate.get('existence_admission') is not True):
        return None, 'no_independently_proven_mirror_certificate'
    price = certificate.get('price')
    group = certificate.get('formation_group', {})
    known = group.get('known_index')
    if (not _number(price) or price <= 0 or not _index(known, bars)
            or group.get('unique_formative_bar_required') is not False):
        return None, 'invalid_formation_identity_or_clock'
    known_at = _open_time(bars[known]) + interval_ms
    if group.get('known_at_ms') != known_at or known_at > as_of_ms:
        return None, 'formation_close_clock_mismatch'
    pair = group.get('contacts', [])
    if (len(pair) != 2 or {e.get('kind') for e in pair} != {'H', 'L'}
            or len({e.get('index') for e in pair}) != 2):
        return None, 'invalid_mirror_pair'
    for contact in pair:
        i, k = contact.get('index'), contact.get('known_index')
        if (not _index(i, bars) or type(k) is not int or not i <= k <= known
                or contact.get('role') not in ORDINARY_ROLES
                or contact.get('contact_rule') != 'close_wick'
                or not _same(contact.get('price'), _wick(bars[i], contact['kind']))):
            return None, 'formation_contact_identity_or_clock_mismatch'
    crossing = group.get('crossing_index')
    if (type(crossing) is not int
            or not min(e['index'] for e in pair) < crossing <= known):
        return None, 'formation_crossing_clock_mismatch'
    endpoint = certificate.get('technical_price_endpoint', {})
    i, kind = endpoint.get('index'), endpoint.get('kind')
    if (not _index(i, bars) or kind not in ('H', 'L') or i > known
            or not _same(endpoint.get('price'), price)
            or not _same(_wick(bars[i], kind), price)
            or not any(e['index'] == i and e['kind'] == kind for e in pair)):
        return None, 'technical_endpoint_identity_mismatch'
    if not any(check.get('closed_count') == known + 1
               and all(check.get(key) is True for key in
                       ('pair_ordinary', 'crossing_known', 'all_foreign_provenance_known'))
               for check in certificate.get('prefix_checks', [])):
        return None, 'independent_prefix_proof_missing'
    return dict(price=price, known_index=known, known_at_ms=known_at), None


def existing_level_confirmation_evidence(bars, certificate, profile, *, as_of_ms,
                                         interval_ms=DAY):
    """Return qualitative, closed-time observations; never mutate the inputs.

    Indices are local to the provided chronological bars, as in the certificate
    and profile. Callers must supply CLOSED bars, including the pre-pattern bar.
    Future-dependent reaction statistics in a profile are deliberately ignored.
    """
    if type(as_of_ms) is not int or type(interval_ms) is not int or interval_ms <= 0:
        raise ValueError('integer as_of_ms and positive interval_ms required')
    previous_time = None
    for bar in bars:
        opened = _open_time(bar)
        values = [_value(bar, key) for key in ('open', 'high', 'low', 'close')]
        if (type(opened) is not int or opened + interval_ms > as_of_ms
                or (previous_time is not None and opened != previous_time + interval_ms)
                or not all(_number(value) and value > 0 for value in values)
                or values[2] > min(values[0], values[3])
                or values[1] < max(values[0], values[3])):
            raise ValueError('closed contiguous chronological valid OHLC bars required')
        previous_time = opened
    result = dict(schema='existing_mirror_postformation_observations_v1',
                  status='unavailable', evidence=[], refusals=[],
                  creates_formation=False, native_roles_modified=False,
                  strength_change_authorized=False, working_selection_authorized=False,
                  new_BSU_assigned=False, numeric_strength_bonus=None,
                  successful_trade=None, outcome_evaluation_performed=False)
    formation, reason = _formation(certificate, bars, as_of_ms, interval_ms)
    if reason:
        result['reason'] = reason
        return result
    price = formation['price']
    if not isinstance(profile, dict) or not _same(profile.get('price'), price):
        result['reason'] = 'own_profile_price_mismatch'
        return result
    events = profile.get('events', [])
    result.update(status='observations_only', price=price, formation=formation)
    result['foreign_formation_context_preserved'] = deepcopy(
        certificate.get('foreign_context_evidence', []))
    # A known chop must not be laundered by a duplicate positive event.
    chopped = {(i, e.get('kind')) for e in events if e.get('role') == 'chop'
               and _index(e.get('known_index'), bars)
               for i in e.get('indices', [e.get('index')])}
    entries = {(i, e.get('kind')) for e in events if e.get('role') in LP_ROLES
               and _index(e.get('known_index'), bars)
               for i in e.get('indices', [e.get('index')])}
    emitted = set()
    for event in events:
        i, kind, known = event.get('index'), event.get('kind'), event.get('known_index')
        role = event.get('role')
        indices = event.get('indices', [i])

        def refuse(why):
            result['refusals'].append(dict(index=i, kind=kind, role=role, reason=why))

        if (not _index(i, bars) or kind not in ('H', 'L') or not _index(known, bars)
                or not isinstance(indices, (list, tuple)) or not indices
                or any(not _index(j, bars) for j in indices)
                or known < max(indices) or i != min(indices)):
            refuse('event_identity_or_closed_clock_invalid'); continue
        if i <= formation['known_index']:
            refuse('event_not_after_proven_formation'); continue
        known_at = _open_time(bars[known]) + interval_ms
        if event.get('known_at_ms', known_at) != known_at:
            refuse('event_close_clock_mismatch'); continue
        references = [event[key] for key in ('origin_price', 'protected_origin_price', 'level_price')
                      if event.get(key) is not None]
        if (any(not _same(reference, price) for reference in references)
                or (event.get('context_source') in ('prior_origin', 'research_causally_retained_PN_subset')
                    and not references)):
            refuse('foreign_or_unresolved_reference_line'); continue
        if not _same(event.get('price'), _wick(bars[i], kind)):
            refuse('event_wick_identity_mismatch'); continue
        if role == 'chop' or any((j, kind) in chopped for j in indices):
            refuse('chop_is_not_positive_validation'); continue
        ordinary = (role in ORDINARY_ROLES and event.get('confirms_level') is True
                    and not event.get('entry_context_only'))
        if ordinary:
            if list(indices) != [i] or (i, kind) in entries:
                refuse('entry_pattern_is_not_ordinary_confirmation'); continue
            evidence_type = 'ordinary_confirmation'
        elif role in LP_ROLES and event.get('entry_context_only') is True and event.get('confirms_level') is False:
            sign = 1 if kind == 'H' else -1
            bar = bars[i]
            if i == 0 or _spans_level(bars[i-1], price) or sign*(_value(bar, 'open')-price) >= 0:
                refuse('own_LP_prebar_or_open_geometry_invalid'); continue
            if role == 'false_breakout':
                valid = (list(indices) == [i] and sign*(_value(bar, 'close')-price) < 0
                         and classify_level_piercing(price, _wick(bar, kind),
                              'long' if kind == 'H' else 'short')['breakout_confirmed'])
            else:
                valid = (list(indices) == [i, i+1] and i+1 < len(bars) and known >= i+1
                         and sign*(_value(bar, 'close')-price) > 0
                         and sign*(_value(bars[i+1], 'close')-price) < 0)
            if not valid:
                refuse('own_LP_geometry_or_return_clock_invalid'); continue
            evidence_type = 'existing_level_false_breakout_validation'
        else:
            refuse('not_an_ordinary_contact_or_own_LP'); continue
        identity = (evidence_type, i, kind, tuple(indices))
        if identity in emitted:
            refuse('duplicate_observation'); continue
        emitted.add(identity)
        result['evidence'].append(dict(
            type=evidence_type, index=i, kind=kind, indices=list(indices),
            known_index=known, known_at_ms=known_at, level_price=price,
            observed_extreme=event['price'], native_role=role,
            native_confirms_level=event.get('confirms_level') is True,
            native_entry_context_only=event.get('entry_context_only') is True,
            ordinary_structural_vote_added=False, new_BSU_assigned=False,
            numeric_strength_bonus=None, successful_trade=None,
            interpretation='qualitative_validation_of_preexisting_mirror'))
    result['evidence'].sort(key=lambda item: (item['known_index'], item['index'], item['kind']))
    return result
