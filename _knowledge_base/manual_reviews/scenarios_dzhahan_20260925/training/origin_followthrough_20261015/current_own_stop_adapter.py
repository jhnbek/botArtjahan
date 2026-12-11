"""Diagnostic own-origin evidence using explicitly supplied current geometry.

Preserves the old15-bar/1.5-author-ATR engineering feature. Those parameters
are not author-defined stop/reversal rules. Transports only existing ready
foreign-origin contexts and retained PN origins in the supplied history frame.
No ranking, foundation admission, price veto or production/model change.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from math import isfinite
from types import SimpleNamespace

DAY = 86_400_000


def utc(stamp):
    return datetime.fromtimestamp(stamp / 1000, timezone.utc).isoformat()


def timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError('context_timestamp_requires_timezone')
    return int(parsed.timestamp() * 1000)


def closed_bars(daily, as_of_ms):
    if type(as_of_ms) is not int or as_of_ms < DAY:
        raise ValueError('invalid_as_of_ms')
    result = []
    for row in daily:
        opening = row.get('open_time_ms')
        if type(opening) is not int or opening < 0 or opening % DAY:
            raise ValueError('invalid_D1_timestamp')
        # Future or unfinished OHLC must not be inspected or validated.
        if opening + DAY > as_of_ms:
            continue
        values = [row.get(k) for k in ('open', 'high', 'low', 'close')]
        if any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in values):
            raise ValueError('invalid_closed_D1_OHLC')
        o, h, low, close = values
        if h < max(o, close) or low > min(o, close) or h < low:
            raise ValueError('invalid_closed_D1_geometry')
        if result and opening != result[-1].open_time + DAY:
            raise ValueError('noncontiguous_closed_D1')
        result.append(SimpleNamespace(open_time=opening, open=o, high=h,
                                      low=low, close=close, volume=0.0))
    return result


def _index(value, length, message):
    if type(value) is not int or not 0 <= value < length:
        raise ValueError(message)
    return value


def prefix_params(bars, context_events, geometry_module, *,
                  independent_confirmed_PN_origins=()):
    """Forward only closed, exactly framed existing context to explicit geometry.

    No index shifting is inferred. Callers must supply bars and producer records
    in the SAME coordinate frame. Timestamp checks reject silently mixed global
    and lifetime-window indices. This validates transport, not PN independence:
    retained PN origins must come from the existing verified context producer.
    Future context is skipped before its participant fields are inspected.
    """
    params = geometry_module.StructureParams()
    if not bars:
        return params
    ready, constraints, ready_pn = [], set(), []
    cutoff = bars[-1].open_time + DAY
    for event in context_events:
        known_at = timestamp(event['known_time']) + DAY
        if known_at > cutoff:
            continue
        known = _index(event['known_index'], len(bars),
                       'external_event_index_frame_mismatch')
        if bars[known].open_time + DAY != known_at:
            raise ValueError('external_event_known_time_mismatch')
        if event.get('known_at_ms', known_at) != known_at:
            raise ValueError('external_event_known_at_mismatch')
        i = _index(event['index'], known + 1, 'external_event_before_participant')
        if bars[i].open_time != timestamp(event['time']):
            raise ValueError('external_event_time_mismatch')
        origin_known = event.get('origin_known_index')
        if origin_known is not None:
            _index(origin_known, known + 1, 'external_origin_not_known_before_event')
            expected = bars[origin_known].open_time + DAY
            if event.get('origin_known_at_ms', expected) != expected:
                raise ValueError('external_origin_known_time_mismatch')
        elif event.get('origin_known_at_ms', known_at) > known_at:
            raise ValueError('external_origin_from_future')
        origin = event.get('origin_index')
        if origin is not None:
            _index(origin, known + 1, 'external_origin_index_frame_mismatch')
            if event.get('origin_time') is not None:
                if bars[origin].open_time != timestamp(event['origin_time']):
                    raise ValueError('external_origin_time_mismatch')
        for key in ('indices', 'participating_indices'):
            for participant in event.get(key, []):
                _index(participant, known + 1, 'external_participant_index_frame_mismatch')
        for contact in event['suppressed_contacts']:
            j = _index(contact['index'], known + 1,
                       'external_contact_index_frame_mismatch')
            if bars[j].open_time != contact['timestamp']:
                raise ValueError('external_contact_index_frame_mismatch')
            constraints.add((contact['timestamp'], contact['kind'], contact['price']))
        ready.append(event)
    for own in independent_confirmed_PN_origins:
        known_at = own.get('known_at_ms')
        if type(known_at) is not int:
            raise ValueError('PN_origin_requires_integer_known_at_ms')
        if known_at > cutoff:
            continue
        known = _index(own['known_index'], len(bars), 'PN_known_index_frame_mismatch')
        if bars[known].open_time + DAY != known_at:
            raise ValueError('PN_known_time_mismatch')
        origin = _index(own['index'], known + 1, 'PN_origin_index_frame_mismatch')
        if bars[origin].open_time != timestamp(own['time']):
            raise ValueError('PN_origin_time_mismatch')
        if own.get('PN_known_at_ms', bars[origin].open_time + DAY) != bars[origin].open_time + DAY:
            raise ValueError('PN_classification_known_time_mismatch')
        kind, price = own.get('kind'), own.get('price')
        if kind not in ('H', 'L') or price != getattr(bars[origin], 'high' if kind == 'H' else 'low'):
            raise ValueError('PN_origin_not_exact_own_wick')
        if own.get('lineage_status', 'retained_within_PN_subset') != 'retained_within_PN_subset':
            raise ValueError('PN_origin_not_retained')
        confirmation = own.get('evidence', {}).get('confirmation')
        if confirmation is not None:
            contact = _index(confirmation['index'], known + 1,
                             'PN_confirmation_index_frame_mismatch')
            contact_known = _index(confirmation['known_index'], known + 1,
                                   'PN_confirmation_from_future')
            if contact > contact_known or bars[contact].open_time != timestamp(confirmation['time']):
                raise ValueError('PN_confirmation_time_mismatch')
            if bars[contact_known].open_time + DAY != confirmation['known_at_ms']:
                raise ValueError('PN_confirmation_known_time_mismatch')
        ready_pn.append(own)
    return replace(params, automatic_origin_events=tuple(ready),
                   automatic_origin_exclusions=tuple(sorted(constraints)),
                   independent_confirmed_PN_origins=tuple(ready_pn))


def own_stop_feature(daily, as_of_ms, *, origin_time_ms, price, kind,
                     geometry_module, context_events=(),
                     independent_confirmed_PN_origins=()):
    """Return first historically known own evidence, without ranking/admission.

    Rebuild the exact ordinary contact and prior author ATR separately at every
    closed prefix of the helper's existing horizon. Later invalidation of an
    established level is a distinct problem: persistence is not asserted here.
    A missing feature is not an author rejection and does not reject a level.
    """
    bars = closed_bars(daily, as_of_ms)
    if kind not in ('H', 'L') or type(price) not in (int, float) or not isfinite(price) or price <= 0:
        raise ValueError('invalid_origin_identity')
    matches = [i for i, bar in enumerate(bars) if bar.open_time == origin_time_ms]
    base = dict(schema='research_current_own_held_departure_adapter_v1', price=price, kind=kind,
                origin_time_ms=origin_time_ms, origin_time_UTC=utc(origin_time_ms),
                score_changed=False, admission_changed=False,
                confirmed_inflection=False, author_threshold=False,
                production_promoted=False, persistence_claimed=False,
                historical_feature_only=True)
    if not matches:
        return {**base, 'status': 'origin_not_closed', 'witness': None,
                'prefixes_checked': 0}
    i = matches[0]
    if price != getattr(bars[i], 'high' if kind == 'H' else 'low'):
        raise ValueError('origin_not_exact_own_wick')
    g = geometry_module
    defaults = g.StructureParams()
    if (defaults.reaction_bars, defaults.strong_reaction_atr) != (15, 1.5):
        raise RuntimeError('frozen_engineering_defaults_changed')
    base.update(origin_index=i, engineering_reaction_bars=defaults.reaction_bars,
                engineering_reaction_ATR=defaults.strong_reaction_atr,
                scale='author_prior_closed_D1_ATR5',
                contact_geometry_rebuilt_on_closed_prefix=True,
                complete_origin_graph_recomputed=False,
                own_contact_participation_required=True)
    base.update(context_history_first_open_ms=bars[0].open_time,
                explicit_geometry_module=True,
                prefix_context_counts=[])
    tested, eligible = 0, 0
    for length in range(i + 1, min(len(bars), i + defaults.reaction_bars + 1) + 1):
        prefix = bars[:length]
        tested += 1
        params = prefix_params(prefix, context_events, g,
            independent_confirmed_PN_origins=independent_confirmed_PN_origins)
        base['prefix_context_counts'].append(dict(
            closed_count=length, cutoff_ms=prefix[-1].open_time + DAY,
            automatic_events=len(params.automatic_origin_events),
            independent_PN_origins=len(params.independent_confirmed_PN_origins)))
        atrs = g.atr_series(prefix, params.atr_period)
        contact = g.confirming_contact(prefix, i, price, kind, params, atrs)
        if contact is None or contact['known_index'] >= length:
            continue
        contextual = g.contextual_entry_events(prefix, price, params, atrs)
        if any(e['kind'] == kind and i in e.get('indices', [e['index']])
               for e in contextual):
            continue
        # Exact own contact, not another near contact's departure or body.
        if contact['role'] not in ('touch', 'near_touch'):
            continue
        eligible += 1
        witness = g.ordinary_held_departure(prefix, i, price, kind, params, atrs)
        if witness is None:
            continue
        known = max(witness['known_index'], contact['known_index'])
        if known != length - 1:
            # The first emitted evidence cannot be dated before the prefix on
            # which a newly known external observation changed its geometry.
            known = length - 1
        return {**base, 'status': 'observed', 'prefixes_checked': tested,
                'ordinary_own_contact_prefix_count': eligible,
                'witness': {**witness, 'known_index': known,
                    'known_after_bar_UTC': utc(prefix[known].open_time),
                    'known_at_ms': prefix[known].open_time + DAY,
                    'known_at_UTC': utc(prefix[known].open_time + DAY),
                    'origin_prior_author_ATR': atrs[i],
                    'own_contact': {**{k: contact[k] for k in
                                    ('role', 'known_index', 'contact_rule')},
                                    'gap_atr': 0.0},
                    'origin_is_participant': True,
                    'LP_positive_gain_counted': False}}
    return {**base, 'status': 'not_observed_in_existing_engineering_horizon',
            'witness': None, 'prefixes_checked': tested,
            'ordinary_own_contact_prefix_count': eligible,
            'author_rejection_inferred': False}
