"""Delayed own-mirror existence after a foreign two-bar false breakout.

The foreign LP2 and both of its endpoints remain untouched. A later ordinary
opposite contact may establish a different exact wick quote, on its own closed
geometry. This typed consumer does not turn the LP2 into a confirmation of its
parent, grant historical reaction strength, or authorize working selection.
"""
from copy import deepcopy
from dataclasses import fields, replace
import hashlib
import json

from . import independent_mirror_certificate as mirror

SCHEMA = 'independent_delayed_mirror_after_foreign_LP2_v1'
SCOPE = 'delayed_mirror_ordinary_endpoints_only_v1'
DAY = 86_400_000


def _key(c):
    return c['timestamp'], c['kind'], c['price']


def _lp2_owner(bars, index, price, kind, source, params, atrs, geometry):
    """Return endpoint only; an earlier mirror cannot license a new LP tail."""
    first = source.get('index')
    parent = source.get('origin_index')
    pk = source.get('origin_known_index')
    if (type(first) is not int or first < 1 or index != first+1
            or source.get('indices') != [first, index]
            or source.get('participating_indices') != [first, index]
            or source.get('event_indices', [first, index]) != [first, index]
            or source.get('kind') != kind or source.get('known_index') != index
            or source.get('entry_context_only') is not True
            or source.get('confirms_level') is not False
            or source.get('time') != geometry.time_of(bars[first])
            or type(parent) is not int or type(pk) is not int
            or not 0 <= parent <= pk < first
            or source.get('context_source') not in
                ('prior_origin', 'research_causally_retained_PN_subset')):
        return 'foreign_LP2_provenance_or_return_endpoint_mismatch'
    parent_kind, pp = source.get('origin_kind'), source.get('origin_price')
    if (parent_kind not in ('H', 'L') or not isinstance(pp, (int, float))
            or not geometry.exact_price(pp, getattr(bars[parent], 'high' if parent_kind == 'H' else 'low'))
            or geometry.exact_price(pp, price)
            or source.get('origin_time') != geometry.time_of(bars[parent])
            or source.get('known_at_ms', bars[index].open_time+DAY) != bars[index].open_time+DAY
            or source.get('origin_known_at_ms', bars[pk].open_time+DAY) != bars[pk].open_time+DAY
            or bars[pk].open_time+DAY > bars[first].open_time):
        return 'foreign_LP2_identity_or_clock_mismatch'
    contacts = source.get('suppressed_contacts', [])
    if len(contacts) != 2 or {c.get('index') for c in contacts} != {first, index}:
        return 'foreign_LP2_both_actual_endpoints_required'
    for contact in contacts:
        j = contact['index']
        if (contact.get('kind') != kind or contact.get('timestamp') != bars[j].open_time
                or not geometry.exact_price(contact.get('price', -1), getattr(bars[j], 'high' if kind == 'H' else 'low'))
                or _key(contact) not in {tuple(c) for c in params.automatic_origin_exclusions}):
            return 'foreign_LP2_endpoint_identity_or_constraint_missing'
    if source.get('context_source') == 'research_causally_retained_PN_subset':
        if not any(a.get('index') == parent and a.get('kind') == parent_kind
                   and a.get('known_index') == pk and geometry.exact_price(a.get('price', -1), pp)
                   for a in params.independent_confirmed_PN_origins):
            return 'retained_parent_missing'
    if (not geometry.separated_prebar(bars, first, pp)
            or not geometry.qualifying_two_bar_return(bars, first, pp, kind == 'H', index+1)):
        return 'foreign_LP2_prebar_or_return_geometry_mismatch'
    return None


def foreign_sources(bars, index, price, kind, params, atrs, geometry):
    """Every current matching owner must independently pass its own contract."""
    bar, atr = bars[index], atrs[index]
    matches = lambda c: (bar.open_time == c[0] and kind == c[1]
                         and abs(price-c[2]) <= params.merge_atr*atr)
    if any(matches(c) for c in params.excluded_contacts):
        return None, 'explicit_manual_constraint'
    sources = []
    for constraint in (tuple(c) for c in params.automatic_origin_exclusions if matches(c)):
        owners = [s for s in params.automatic_origin_events
                  if constraint in {_key(c) for c in s.get('suppressed_contacts', [])}]
        if not owners:
            return None, 'orphan_automatic_constraint'
        for source in owners:
            if source.get('role') == 'false_breakout_two_bar':
                reason = _lp2_owner(bars, index, price, kind, source, params, atrs, geometry)
            else:
                _, reason = mirror._foreign_sources(bars, index, price, kind,
                    replace(params, automatic_origin_events=(source,),
                            automatic_origin_exclusions=(constraint,)), atrs, geometry)
            if reason:
                return None, reason
            if source not in sources:
                sources.append(source)
    return sources, None


def _bar_view(bars):
    return tuple((b.open_time, b.open, b.high, b.low, b.close) for b in bars)


def _geometry_view(params):
    excluded = {'automatic_origin_events', 'automatic_origin_exclusions',
                'independent_confirmed_PN_origins', 'delayed_mirror_endpoint_scopes'}
    return {f.name: deepcopy(getattr(params, f.name)) for f in fields(params) if f.name not in excluded}


def _proof_hash(cert, bars, params, atrs):
    proof = deepcopy(cert)
    proof.pop('closed_proof_sha256', None)
    payload = dict(certificate=proof, bars=_bar_view(bars), atrs=tuple(atrs),
                   own_geometry_parameters=_geometry_view(params))
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def delayed_certificate_for_seed(bars, index, kind, params, atrs, *, geometry, profile=None, other_index=None):
    # A cheap provenance test avoids re-running own geometry for unrelated refusals.
    if type(index) is not int or not 0 <= index < len(bars) or kind not in ('H', 'L'):
        return None, 'invalid_delayed_seed'
    if not any(s.get('role') == 'false_breakout_two_bar' and s.get('known_index') == index
               and s.get('kind') == kind and s.get('index') == index-1
               for s in params.automatic_origin_events):
        return None, 'seed_is_not_foreign_LP2_return_endpoint'
    cert, reason = mirror.certificate_for_seed(bars, index, kind, params, atrs,
        geometry=geometry, profile=profile, other_index=other_index,
        foreign_validator=foreign_sources, later_opposite_only=True,
        required_seed_role='false_breakout_two_bar')
    if cert is None:
        return None, reason
    cert['schema'] = SCHEMA
    cert['delayed_scope_contract'] = dict(
        scope=SCOPE, later_opposite_ordinary_witness_required=True,
        original_foreign_events_preserved=True, original_foreign_constraints_preserved=True,
        own_LP_or_chop_promoted=False, historical_reaction_clock_granted=False,
        existing_strength_formula_only=True)
    ready = cert['formation_group']['known_index']
    cert['closed_proof_sha256'] = _proof_hash(cert, bars[:ready+1], params, atrs[:ready+1])
    return cert, None


def scoped_pair_params(params, cert, bars, geometry):
    """Install an endpoint-local projection; never delete a source or constraint."""
    if cert.get('schema') != SCHEMA:
        return params
    try:
        group = cert['formation_group']; ready = group['known_index']
        endpoint = cert['technical_price_endpoint']; price = cert['price']
        contacts = group['contacts']
        if (type(ready) is not int or not 0 <= endpoint['index'] < ready < len(bars)
                or group['known_at_ms'] != bars[ready].open_time+DAY
                or not geometry.exact_price(price, getattr(bars[endpoint['index']], 'high' if endpoint['kind'] == 'H' else 'low'))
                or len(contacts) != 2 or contacts[1]['index'] <= endpoint['index']):
            return params
        atrs = geometry.atr_series(bars, params.atr_period)
        if cert.get('closed_proof_sha256') != _proof_hash(cert, bars[:ready+1], params, atrs[:ready+1]):
            return params
        prefix_params = mirror.closed_params(params, ready+1)
        verified = []
        for contact in contacts:
            owners, reason = foreign_sources(bars[:ready+1], contact['index'], price,
                contact['kind'], prefix_params, atrs[:ready+1], geometry)
            if reason or owners is None:
                return params
            verified.extend(s for s in owners if s not in verified)
        if verified != cert['foreign_context_evidence']:
            return params
        scope = dict(schema=SCOPE, price=price, ready=ready,
            known_at_ms=group['known_at_ms'], contacts=deepcopy(contacts),
            sources=deepcopy(verified), bars_binding=_bar_view(bars[:ready+1]),
            atrs_binding=tuple(atrs[:ready+1]), geometry_binding=_geometry_view(params))
        return replace(params, delayed_mirror_endpoint_scopes=(scope,))
    except (KeyError, TypeError, ValueError, IndexError):
        return params


def _ready(scope, bars, price, params, atrs):
    ready = scope.get('ready')
    return (scope.get('schema') == SCOPE and scope.get('price') == price
        and type(ready) is int and 0 <= ready < len(bars)
        and scope['known_at_ms'] == bars[ready].open_time+DAY
        and scope['bars_binding'] == _bar_view(bars[:ready+1])
        and scope['atrs_binding'] == tuple(atrs[:ready+1])
        and scope['geometry_binding'] == _geometry_view(params)
        and all(s in params.automatic_origin_events
                and all(_key(c) in {tuple(q) for q in params.automatic_origin_exclusions}
                        for c in s.get('suppressed_contacts', []))
                for s in scope['sources'])
        and all(s.get('context_source') != 'research_causally_retained_PN_subset'
                or any(a.get('index') == s.get('origin_index')
                       and a.get('kind') == s.get('origin_kind')
                       and a.get('known_index') == s.get('origin_known_index')
                       and a.get('price') == s.get('origin_price')
                       for a in params.independent_confirmed_PN_origins)
                for s in scope['sources']))


def scoped_endpoint(bars, price, index, kind, source, params, atrs):
    if not params.delayed_mirror_endpoint_scopes:
        return False
    for scope in params.delayed_mirror_endpoint_scopes:
        if not _ready(scope, bars, price, params, atrs) or source not in scope['sources']:
            continue
        if not any(c['index'] == index and c['kind'] == kind for c in scope['contacts']):
            continue
        matching = [tuple(c) for c in params.automatic_origin_exclusions
                    if c[0] == bars[index].open_time and c[1] == kind
                    and abs(price-c[2]) <= params.merge_atr*atrs[index]]
        if not matching:
            continue
        # AND across owners: a later or altered owner can guard the endpoint again.
        valid = True
        for constraint in matching:
            owners = [s for s in params.automatic_origin_events
                      if constraint in {_key(c) for c in s.get('suppressed_contacts', [])}]
            if not owners or any(s not in scope['sources'] for s in owners):
                valid = False; break
        if valid:
            return True
    return False


def scoped_source(bars, price, source, params, atrs):
    """A projection only when *all* source endpoints near this quote are proved.

    Far endpoints remain under the intact foreign source at their own quotes.
    Own-price LP/chop detection still runs; this never assigns ordinary roles.
    """
    if not params.delayed_mirror_endpoint_scopes:
        return False
    relevant = [c for c in source.get('suppressed_contacts', [])
                if type(c.get('index')) is int and 0 <= c['index'] < len(bars)
                and abs(price-c['price']) <= params.merge_atr*(atrs[c['index']] or 0)]
    return bool(relevant) and all(scoped_endpoint(bars, price, c['index'], c['kind'], source, params, atrs)
                                  for c in relevant)
