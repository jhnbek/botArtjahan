"""Pure research admission certificates for ordinary own mirror formations.

An external role remains attached to its own reference line. Only independently
ordinary endpoints of another exact historical quote may form a certificate.
No PN, strong reaction, unique formative bar, working-selection vote, or LP
strength bonus is required or supplied. All numerical geometry is injected
from the existing engine. This is not a PN-lineage extension.
"""
from copy import deepcopy
from dataclasses import replace

DAY = 86_400_000


def _key(contact):
    return contact['timestamp'], contact['kind'], contact['price']


def _clock(bars, index):
    return bars[index].open_time + DAY


def own_geometry_params(params):
    """Diagnostic own-line view; explicit manual constraints stay in force."""
    return replace(params, automatic_origin_events=(), automatic_origin_exclusions=(),
                   independent_confirmed_PN_origins=(), delayed_mirror_endpoint_scopes=())


def closed_params(params, count):
    """Only documented valid future evidence is removed; orphan guards remain."""
    valid = [e for e in params.automatic_origin_events
             if type(e.get('known_index')) is int and e['known_index'] >= 0]
    ready = tuple(e for e in params.automatic_origin_events
                  if e not in valid or e['known_index'] < count)
    future_keys = {_key(c) for e in valid if e['known_index'] >= count
                   for c in e.get('suppressed_contacts', [])}
    ready_keys = {_key(c) for e in ready for c in e.get('suppressed_contacts', [])}
    return replace(params, automatic_origin_events=ready,
                   automatic_origin_exclusions=tuple(c for c in params.automatic_origin_exclusions
                       if tuple(c) not in future_keys or tuple(c) in ready_keys),
                   independent_confirmed_PN_origins=tuple(a for a in params.independent_confirmed_PN_origins
                       if type(a.get('known_index')) is int and 0 <= a['known_index'] < count))


def _foreign_sources(bars, index, price, kind, params, atrs, geometry):
    """Validate every matching foreign association; never waive orphan/manual.

    Current bounded coverage: singleton LP1 or non-returning continuation chop.
    LP2/returning chop and malformed/unproven owners are explicit refusals.
    Known-index clocks may be normalized from the actual closed OHLC sequence;
    a supplied inconsistent timestamp is refused, never silently replaced.
    """
    bar, atr = bars[index], atrs[index]
    matches = lambda c: (bar.open_time == c[0] and kind == c[1]
                         and abs(price-c[2]) <= params.merge_atr*atr)
    if any(matches(c) for c in params.excluded_contacts):
        return None, 'explicit_manual_constraint'
    constraints = [tuple(c) for c in params.automatic_origin_exclusions if matches(c)]
    sources = []
    for constraint in constraints:
        owners = [e for e in params.automatic_origin_events
                  if any(_key(c) == constraint for c in e.get('suppressed_contacts', []))]
        if not owners:
            return None, 'orphan_automatic_constraint'
        for source in owners:
            parent, parent_known = source.get('origin_index'), source.get('origin_known_index')
            if (source.get('index') != index or source.get('kind') != kind
                    or source.get('indices') != [index]
                    or source.get('participating_indices', [index]) != [index]
                    or source.get('known_index') != index
                    or source.get('time') != geometry.time_of(bar)
                    or type(parent) is not int or type(parent_known) is not int
                    or not 0 <= parent <= parent_known < index
                    or source.get('context_source') not in
                        ('prior_origin', 'research_causally_retained_PN_subset')):
                return None, 'unsupported_or_invalid_foreign_provenance'
            parent_kind = source.get('origin_kind', kind)
            parent_price = source.get('origin_price')
            if (parent_kind not in ('H', 'L') or not isinstance(parent_price, (int, float))
                    or not geometry.exact_price(parent_price, getattr(bars[parent], 'high' if parent_kind == 'H' else 'low'))
                    or geometry.exact_price(parent_price, price)
                    or source.get('origin_time') != geometry.time_of(bars[parent])
                    or source.get('known_at_ms', _clock(bars, index)) != _clock(bars, index)
                    or source.get('origin_known_at_ms', _clock(bars, parent_known)) != _clock(bars, parent_known)
                    or _clock(bars, parent_known) > bar.open_time):
                return None, 'foreign_identity_or_clock_mismatch'
            for c in source.get('suppressed_contacts', []):
                if (c.get('index') != index or c.get('kind') != kind
                        or c.get('timestamp') != bar.open_time
                        or not geometry.exact_price(c.get('price', -1), getattr(bar, 'high' if kind == 'H' else 'low'))):
                    return None, 'foreign_endpoint_identity_mismatch'
            if source.get('context_source') == 'research_causally_retained_PN_subset':
                if not any(a.get('index') == parent and a.get('kind') == parent_kind
                           and a.get('known_index') == parent_known
                           and geometry.exact_price(a.get('price', -1), parent_price)
                           for a in params.independent_confirmed_PN_origins):
                    return None, 'retained_parent_missing'
            sign = 1 if kind == 'H' else -1
            if source.get('role') == 'chop':
                if (not geometry.continues_crossing(bars, index, parent_price)
                        or sign*(bar.open-parent_price) >= 0
                        or sign*(bar.close-parent_price) <= 0):
                    return None, 'foreign_chop_not_nonreturning_cross'
            elif source.get('role') == 'false_breakout':
                if (not geometry.separated_prebar(bars, index, parent_price)
                        or sign*(bar.open-parent_price) >= 0 or sign*(bar.close-parent_price) >= 0
                        or not geometry.wick_is_piercing(bars, index, parent_price, kind, atr,
                                                       own_geometry_params(params), atrs)):
                    return None, 'foreign_LP1_geometry_mismatch'
            else:
                return None, 'foreign_LP2_or_other_role_not_supported'
            if source not in sources:
                sources.append(source)
    return sources, None


def _ordinary(profile):
    forbidden = {(i, e['kind']) for e in profile['events']
                 if e.get('entry_context_only') or e.get('role') == 'chop'
                 for i in e.get('indices', [e['index']])}
    contacts = [e for e in profile['events'] if e.get('confirms_level') is True
                and e.get('role') in ('touch', 'near_touch')
                and e.get('contact_rule') == 'close_wick'
                and e.get('known_index') == e['index']
                and (e['index'], e['kind']) not in forbidden]
    return contacts, forbidden


def _crossing(bars, price, first, second, blocked, geometry):
    direction = 'long' if first['kind'] == 'H' else 'short'
    return next((j for j in range(first['index']+1, second['index']+1)
                 if (j, first['kind']) not in blocked
                 and geometry.piercing(price, bars[j].close, direction)), None)


def certificate_for_seed(bars, index, kind, params, atrs, *, geometry, profile=None, other_index=None,
                         foreign_validator=None, later_opposite_only=False, required_seed_role=None):
    """One exact historical price coordinate; formation belongs to the pair."""
    if not (type(index) is int and 0 <= index < len(bars) and kind in ('H', 'L')
            and len(atrs) == len(bars) and atrs[index] and atrs[index] > 0):
        return None, 'invalid_seed_or_ATR'
    price = getattr(bars[index], 'high' if kind == 'H' else 'low')
    profile = profile or geometry.level_profile(bars, price, index, kind, own_geometry_params(params), atrs)
    contacts, blocked = _ordinary(profile)
    own = next((e for e in contacts if e['index'] == index and e['kind'] == kind
                and geometry.exact_price(e['price'], price)), None)
    if own is None:
        return None, 'seed_is_not_ordinary_at_own_quote'
    proposals = []
    refusals = []
    for other in contacts:
        if (other['kind'] == kind or other['index'] == index
                or (later_opposite_only and other['index'] <= index)):
            continue
        if other_index is not None and other['index'] != other_index:
            continue
        first, second = sorted((own, other), key=lambda e: e['index'])
        crossing = _crossing(bars, price, first, second, blocked, geometry)
        if crossing is None:
            continue
        known = max(first['known_index'], second['known_index'], crossing)
        proposals.append((known, other['index'], first, second, crossing))
    for known, _, first, second, crossing in sorted(proposals, key=lambda x: (x[0], x[1])):
        prefix = bars[:known+1]
        prefix_params = closed_params(params, known+1)
        fresh = geometry.level_profile(prefix, price, index, kind,
                                       own_geometry_params(prefix_params), atrs[:known+1])
        fresh_contacts, fresh_blocked = _ordinary(fresh)
        keys = {(first['index'], first['kind']), (second['index'], second['kind'])}
        pair = [e for e in fresh_contacts if (e['index'], e['kind']) in keys]
        if len(pair) != 2:
            refusals.append('pair_not_ordinary_on_closed_prefix'); continue
        pair.sort(key=lambda e: e['index'])
        fresh_cross = _crossing(prefix, price, pair[0], pair[1], fresh_blocked, geometry)
        if fresh_cross is None:
            refusals.append('prefix_own_crossing_missing'); continue
        sources = []
        valid = True
        seed_sources = []
        for endpoint in pair:
            owners, reason = (foreign_validator or _foreign_sources)(prefix, endpoint['index'], price, endpoint['kind'],
                                              prefix_params, atrs[:known+1], geometry)
            if owners is None:
                refusals.append(reason); valid = False; break
            if endpoint['index'] == index and endpoint['kind'] == kind:
                seed_sources = owners
            sources.extend(e for e in owners if e not in sources)
        if not valid:
            continue
        if not seed_sources:
            refusals.append('seed_has_no_verified_foreign_exclusion'); continue
        if required_seed_role and not any(e.get('role') == required_seed_role for e in seed_sources):
            refusals.append('required_seed_foreign_role_missing'); continue
        # Reaction fields are deliberately absent from the existence certificate.
        fields = ('index', 'time', 'kind', 'price', 'role', 'known_index', 'known_time',
                  'contact_rule', 'atr', 'gap_atr', 'distance_limit_atr', 'distance_limit_price_fraction')
        certificate = {
            'schema': 'independent_ordinary_mirror_formation_v1', 'price': price,
            'technical_price_endpoint': {'index': index, 'kind': kind, 'price': price,
                                         'time': geometry.time_of(bars[index])},
            'formation_group': {'contacts': [{k: deepcopy(e[k]) for k in fields if k in e} for e in pair],
                                'crossing_index': fresh_cross, 'known_index': known,
                                'known_at_ms': _clock(bars, known),
                                'unique_formative_bar_required': False,
                                'price_endpoint_is_not_author_BSU_assignment': True},
            'foreign_context_evidence': deepcopy(sources),
            'normalized_foreign_clocks': [{'index': e['index'], 'known_index': e['known_index'],
                'known_at_ms': _clock(bars, e['known_index']), 'origin_index': e['origin_index'],
                'origin_known_index': e['origin_known_index'],
                'origin_known_at_ms': _clock(bars, e['origin_known_index']),
                'normalized_from_verified_OHLC_indices': 'origin_known_at_ms' not in e} for e in sources],
            'prefix_checks': [{'closed_count': known+1, 'pair_ordinary': True,
                               'crossing_known': True, 'all_foreign_provenance_known': True}],
            'existence_admission': True, 'strength_change_authorized': False,
            'working_selection_authorized': False, 'native_PN_graph_changed': False,
            'original_foreign_roles_preserved': True, 'PN_required': False,
            'strong_reaction_required': False, 'continuous_holding_required': False,
            'future_reinforcement_used_for_formation': False,
            'earliest_full_engine_availability_claimed': False,
        }
        return certificate, None
    return None, sorted(set(refusals)) if refusals else 'no_independent_opposite_ordinary_pair'


def certify_mirror_pair(bars, price_endpoint_index, price_endpoint_kind, other_index,
                        params, atrs, *, geometry):
    """Check a supplied pair with the same generic proof, without choosing dates.

    Intended for source evaluation and prefix controls. It does not alter the
    inventory's automatic choice of its first qualifying own mirror witness.
    """
    if type(other_index) is not int or not 0 <= other_index < len(bars):
        return None, 'invalid_other_endpoint'
    return certificate_for_seed(bars, price_endpoint_index, price_endpoint_kind,
                                params, atrs, geometry=geometry, other_index=other_index)


def discover_independent_mirrors(bars, params, atrs, *, existing_prices, geometry):
    """Bounded inventory of previously excluded actual H/L seeds; no mutation."""
    by_time = {b.open_time: i for i, b in enumerate(bars)}
    seeds = sorted({(by_time[c[0]], c[1]) for c in params.automatic_origin_exclusions
                    if c[0] in by_time and c[1] in ('H', 'L')})
    certificates, profiles, refusals = [], {}, []
    reserved = set(existing_prices)
    for index, kind in seeds:
        price = getattr(bars[index], 'high' if kind == 'H' else 'low')
        if any(geometry.exact_price(price, x) for x in reserved):
            continue
        profile = geometry.level_profile(bars, price, index, kind, own_geometry_params(params), atrs)
        certificate, reason = certificate_for_seed(bars, index, kind, params, atrs,
                                                  geometry=geometry, profile=profile)
        if certificate is None:
            from .delayed_mirror_lp2 import delayed_certificate_for_seed
            certificate, delayed_reason = delayed_certificate_for_seed(
                bars, index, kind, params, atrs, geometry=geometry, profile=profile)
            if certificate is None:
                reason = {'ordinary_route': reason, 'delayed_LP2_route': delayed_reason}
        if certificate is None:
            refusals.append({'index': index, 'kind': kind, 'price': price, 'reason': reason})
            continue
        certificates.append(certificate)
        profiles[str(price)] = profile
        reserved.add(price)
    return {'certificates': certificates, 'profiles_by_price': profiles,
            'refusals': refusals, 'seed_count': len(seeds),
            'profiles_scope': 'own_geometry_diagnostic_not_native_strength',
            'strength_change_authorized': False, 'working_selection_authorized': False}
