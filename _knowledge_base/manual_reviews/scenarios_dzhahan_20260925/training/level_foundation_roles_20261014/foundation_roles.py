"""Separate observed origin types, confirmations and working selection.

This is an evidence ledger, not a new voting rule, score, label or selector.
Existing detector geometry is attributed as an engineering observation. A PN
bar's class uses the canonical prior author ATR and applies to either real end.
An entry-only wick is still not made into structural evidence by its PN class.
"""
from datetime import datetime, timezone
from math import isfinite

DAY = 86_400_000


def _stamp(bar):
    return bar['open_time_ms'] if isinstance(bar, dict) else bar.open_time


def _field(bar, name):
    return bar[name] if isinstance(bar, dict) else getattr(bar, name)


def describe_origin(bars, level, profile, detail, *, audit_index_offset=0, interval_ms=DAY):
    from qualified_candidate.pn import paranormal_observation
    if type(audit_index_offset) is not int or audit_index_offset < 0:
        raise ValueError('invalid_index_offset')
    i = level['bsu_index']; price = float(level['price']); kind = profile['kind']
    if kind not in ('H', 'L') or not 0 <= i < len(bars):
        raise ValueError('invalid_origin')
    if (float(detail['price']), detail['bsu_time']) != (price, level['bsu_time']):
        raise ValueError('origin_identity_mismatch')
    if detail['bsu_index'] != i + audit_index_offset or profile['bsu_index'] != i:
        raise ValueError('origin_index_frame_mismatch')
    if not isfinite(price) or price <= 0 or price != float(_field(bars[i], 'high' if kind == 'H' else 'low')):
        raise ValueError('origin_is_not_observed_wick')

    def observation(index):
        if type(index) is not int or not 0 <= index < len(bars):
            raise ValueError('observation_outside_closed_prefix')
        return dict(index=index + audit_index_offset, open_time_ms=_stamp(bars[index]),
                    known_at_ms=_stamp(bars[index]) + interval_ms)

    events = profile['events']
    forbidden = {(j, e['kind']) for e in events if e.get('entry_context_only') or e.get('role') == 'chop'
                 for j in e.get('indices', [e['index']])}
    contacts = [e for e in events if e.get('confirms_level') and (e['index'], e['kind']) not in forbidden]
    own = next((e for e in contacts if e['index'] == i and e['kind'] == kind and float(e['price']) == price), None)
    contexts = {(c['index']-audit_index_offset, c['kind']):c for c in detail['stopping_contacts']}
    pn = paranormal_observation(bars, i, interval_ms=interval_ms)
    own_pn = dict(confirmed=pn['confirmed'], criterion=pn['criterion'],
                  prior_author_atr=pn['scale']['value'], **observation(i))
    own_pn['structural_role_allowed_by_current_event_geometry'] = bool(own) if pn['confirmed'] is True else False
    own_pn['class_does_not_imply_working_selection'] = True
    inflection = level.get('inflection_check') or {}
    inflection_fact = dict(detector_confirmed=inflection.get('status') == 'confirmed',
                           detector_parameters_are_engineering=True)
    if inflection_fact['detector_confirmed']:
        inflection_fact.update(observation(inflection['confirmation_index']))
    historical = []
    for e in contacts:
        if e['index'] == i and e['kind'] == kind: continue
        context = contexts.get((e['index'], e['kind']), {})
        known = max(e['index'], e.get('known_index', e['index']))
        contact = dict(index=e['index']+audit_index_offset, kind=e['kind'], price=e['price'],
                       role='ordinary_contact', known_at_ms=observation(known)['known_at_ms'],
                       same_origin=False, contact_geometry_from_existing_detector=True)
        if context.get('basis'):
            ck = context['known_index'] - audit_index_offset
            contact['stopping_context'] = dict(basis=context['basis'],
                                              known_at_ms=observation(max(known, ck))['known_at_ms'])
        reaction = e.get('reaction_confirmed_index')
        if reaction is not None:
            contact['ordinary_reaction_known_at_ms'] = observation(reaction)['known_at_ms']
        historical.append(contact)
    pair = profile.get('mirror_pair')
    mirror = None
    if pair:
        participants = [e for e in contacts if e['index'] in pair]
        if len({e['kind'] for e in participants}) == 2 and set(pair) <= {e['index'] for e in participants}:
            known = max(max(e['index'], e.get('known_index', e['index'])) for e in participants)
            mirror = dict(indices=[j+audit_index_offset for j in pair],
                          origin_is_participant=i in pair,
                          known_at_ms=observation(known)['known_at_ms'],
                          geometry_from_existing_detector=True, proves_independent_origin_selection=False)
    held = detail['origin_evidence'].get('dense_group')
    held_fact = None
    if held and held.get('held_side_verified'):
        k = held['known_index']-audit_index_offset
        held_fact = dict(indices=held['indices'], origin_is_participant=i+audit_index_offset in held['indices'],
                         known_at_ms=observation(k)['known_at_ms'], geometry_from_existing_detector=True)
    return dict(
        origin=dict(price=price, date=level['bsu_time'][:10], kind=kind, index=i+audit_index_offset),
        as_of_closed_ms=_stamp(bars[-1])+interval_ms,
        own_bar=dict(PN=own_pn, ordinary_wick=own is not None,
                     entry_or_chop_wick=(i,kind) in forbidden,
                     ordinary_reaction_count=len(detail['origin_evidence']['own_reactions'])),
        foundation_type_observations=dict(inflection=inflection_fact, mirror=mirror, held_limit=held_fact),
        historical_confirmations=historical,
        working_selection=dict(decision=detail['decision'], reasons=detail['reasons'],
                               score=detail['strength_score'], score_is_not_foundation_label=True),
        interpretation=dict(no_universal_fast_reaction_required_by_this_ledger=True,
                            missing_type_is_not_author_negative=True,
                            historical_contacts_do_not_reassign_BSU=True,
                            observations_do_not_override_author_selection=True),
    )
