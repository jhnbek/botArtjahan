"""Earlier physical reaction, usable only after a validated mirror formation.

This consumes the existing delayed LP2 certificate, without widening its own
contact or foreign-owner permissions. No old reaction authorizes an old trade.
"""
from copy import deepcopy
from . import level_structure as geometry
from . import delayed_mirror_lp2 as delayed
from .mirror_group_admission import known_formation, pair_params

DAY = 86400000
SCOPE = 'independent_mirror_pair_only_after_complete_formation'
MARKER = 'delayed_mirror_reaction_clock'


def prepare_profile(profile, bars, params, atrs):
    result = deepcopy(profile)
    for event in result.get('events', []):
        event.pop(MARKER, None)
    result.pop('delayed_mirror_clock_audit', None)

    def refuse(reason):
        result['delayed_mirror_clock_audit'] = dict(permitted=False, reason=reason)
        return result

    try:
        cert = known_formation(result, bars)
        if cert is None or cert.get('schema') != delayed.SCHEMA:
            return refuse('missing_supported_closed_certificate')
        scoped = pair_params(params, cert, bars)
        ready = cert['formation_group']['known_index']
        price = result['price']
        if not any(delayed._ready(s, bars, price, scoped, atrs)
                   for s in scoped.delayed_mirror_endpoint_scopes):
            return refuse('current_owner_or_closed_proof_not_revalidated')
        fresh = geometry.level_profile(bars, price, result['bsu_index'], result['kind'], scoped, atrs)
        ordinary = {(e['index'], e['kind']): e for e in fresh['events']
                    if e.get('role') in ('touch', 'near_touch') and e.get('confirms_level')
                    and not e.get('entry_context_only')}
        endpoints = [(e['index'], e['kind']) for e in cert['formation_group']['contacts']]
        marked = []
        pending = []
        for key in endpoints:
            observed = ordinary.get(key)
            events = [e for e in result['events'] if (e['index'], e['kind']) == key]
            if (observed is None or len(events) != 1
                    or observed.get('contact_rule') != 'close_wick'):
                return refuse('current_endpoint_is_not_independent_ordinary_contact')
            event = events[0]
            physical = observed['known_index']
            if (event.get('role') != observed['role'] or event.get('confirms_level') is not True
                    or event.get('entry_context_only') or event.get('consumer_scope') != SCOPE
                    or event.get('contact_rule') != observed['contact_rule']
                    or event.get('own_geometry_known_index') != physical
                    or event.get('known_index') != max(physical, ready)
                    or event.get('known_time') != geometry.time_of(bars[event['known_index']])
                    or event.get('price') != observed['price'] or event.get('atr') != observed['atr']):
                return refuse('endpoint_geometry_or_availability_mismatch')
            pending.append((event, dict(schema='delayed_mirror_reaction_availability_v1',
                market_contact_known_index=physical, proof_known_index=ready,
                proof_known_at_ms=bars[ready].open_time+DAY,
                contact_index=key[0], kind=key[1], profile_price=price,
                current_owner_and_own_role_verified=True,
                historical_trading_availability_claimed=False)))
        for event, marker in pending:
            event[MARKER] = marker
            marked.append(dict(index=event['index'], kind=event['kind']))
        result['delayed_mirror_clock_audit'] = dict(permitted=True, endpoints=marked,
            proof_known_index=ready, foreign_roles_preserved=True,
            reaction_strength_not_guaranteed=True)
        return result
    except (KeyError, TypeError, ValueError, IndexError):
        return refuse('malformed_proof_or_profile')


def reaction_clock(bars, price, event, context, *, attribution=None):
    marker = event.get(MARKER)
    if not isinstance(marker, dict):
        return None
    known = marker.get('proof_known_index')
    physical = marker.get('market_contact_known_index')
    index = event.get('index')
    if (marker.get('schema') != 'delayed_mirror_reaction_availability_v1'
            or marker.get('current_owner_and_own_role_verified') is not True
            or event.get('consumer_scope') != SCOPE or event.get('confirms_level') is not True
            or event.get('entry_context_only') or event.get('role') not in ('touch', 'near_touch')
            or event.get('contact_rule') != 'close_wick'
            or marker.get('contact_index') != index or marker.get('kind') != event.get('kind')
            or marker.get('profile_price') != price
            or any(type(x) is not int for x in (index, known, physical))
            or not 0 <= index <= physical <= known < len(bars)
            or marker.get('proof_known_at_ms') != bars[known].open_time+DAY
            or event.get('known_index') != known):
        return None
    context_known = context.get('known_index', known) if context is not None else known
    if type(context_known) is not int or not index <= context_known < len(bars):
        return None
    identity = (index+getattr(attribution, 'offset', 0), price, event['kind'])
    matched = getattr(attribution, 'lookup', {}).get(identity) if attribution is not None else None
    if matched and (known > index or context is None or context_known > index):
        refusal = dict(reason='matched_breakout_attribution_does_not_support_delayed_clock',
            contact_index=index, proof_known_index=known, legacy_reaction_clock_preserved=True)
        if context is not None:
            context['delayed_mirror_reaction_clock_refusal'] = refusal
        if isinstance(getattr(attribution, 'refused', None), dict):
            attribution.refused[identity] = refusal
        return None
    physical_context = context_known
    if context is None or (context.get('basis') in ('rejection_tail', 'incoming_stop')
                           and context_known == known):
        physical_context = physical
    return dict(market_ready_index=max(physical, physical_context),
        available_index=max(known, context_known), scope='delayed_mirror')
