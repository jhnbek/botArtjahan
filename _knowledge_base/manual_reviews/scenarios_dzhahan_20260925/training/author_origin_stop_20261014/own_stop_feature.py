"""Isolated own-origin held-departure evidence; never a selector or trading rule.

The unchanged Q helper uses engineering defaults: 15 bars and 1.5 author ATR.
Those numbers are NOT an author definition of a stop or reversal. Candidate
identities and external origin observations may come from a retrospective Q
snapshot; only observations available at each closed prefix are consumed. This
does not rerun the complete origin discovery graph or claim streaming coverage.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import importlib
import importlib.util
from math import isfinite
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
Q = HERE.parent / 'level_chop_context_20261014'
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
DAY = 86_400_000


def utc(stamp):
    return datetime.fromtimestamp(stamp / 1000, timezone.utc).isoformat()


def timestamp(value):
    return int(datetime.fromisoformat(value).timestamp() * 1000)


def geometry():
    """Import the unchanged isolated Q code, not the production engine."""
    for path in (Q, ROOT):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    name = '_author_own_stop_frozen_Q'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Q / 'candidate/__init__.py',
            submodule_search_locations=[str(Q / 'candidate')])
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    elif Path(sys.modules[name].__file__).resolve() != Q / 'candidate/__init__.py':
        raise RuntimeError('frozen_package_collision')
    return importlib.import_module(name + '.engine.level_structure')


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


def prefix_params(bars, events, geometry_module):
    """Retain Q's foreign-origin policy, with closed-time provenance gates.

    Index coordinates must match supplied daily rows. No author annotations or
    newly inferred foreign-origin exceptions are introduced by this adapter.
    """
    params = geometry_module.StructureParams()
    ready, constraints = [], set()
    cutoff = bars[-1].open_time + DAY
    for event in events:
        known_at = timestamp(event['known_time']) + DAY
        if known_at > cutoff:
            continue
        known = event['known_index']
        if type(known) is not int or not 0 <= known < len(bars):
            raise ValueError('external_event_index_frame_mismatch')
        if bars[known].open_time + DAY != known_at:
            raise ValueError('external_event_known_time_mismatch')
        origin_known = event.get('origin_known_index')
        if origin_known is not None and not 0 <= origin_known <= known:
            raise ValueError('external_origin_not_known_before_event')
        if event.get('known_at_ms', known_at) != known_at:
            raise ValueError('external_event_known_at_mismatch')
        if event.get('origin_known_at_ms', known_at) > known_at:
            raise ValueError('external_origin_from_future')
        if not 0 <= event['index'] <= known:
            raise ValueError('external_event_before_participant')
        if bars[event['index']].open_time != timestamp(event['time']):
            raise ValueError('external_event_time_mismatch')
        for contact in event['suppressed_contacts']:
            j = contact['index']
            if not 0 <= j <= known or bars[j].open_time != contact['timestamp']:
                raise ValueError('external_contact_index_frame_mismatch')
            constraints.add((contact['timestamp'], contact['kind'], contact['price']))
        ready.append(event)
    return replace(params, automatic_origin_events=tuple(ready),
                   automatic_origin_exclusions=tuple(sorted(constraints)))


def own_stop_feature(daily, as_of_ms, *, origin_time_ms, price, kind,
                     context_events=()):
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
    base = dict(schema='research_own_held_departure_v1', price=price, kind=kind,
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
    g = geometry()
    defaults = g.StructureParams()
    if (defaults.reaction_bars, defaults.strong_reaction_atr) != (15, 1.5):
        raise RuntimeError('frozen_engineering_defaults_changed')
    base.update(origin_index=i, engineering_reaction_bars=defaults.reaction_bars,
                engineering_reaction_ATR=defaults.strong_reaction_atr,
                scale='author_prior_closed_D1_ATR5',
                contact_geometry_rebuilt_on_closed_prefix=True,
                complete_origin_graph_recomputed=False,
                own_contact_participation_required=True)
    tested, eligible = 0, 0
    for length in range(i + 1, min(len(bars), i + defaults.reaction_bars + 1) + 1):
        prefix = bars[:length]
        tested += 1
        params = prefix_params(prefix, context_events, g)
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
