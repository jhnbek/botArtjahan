"""Research-only LP roles at ALREADY causally verified historical boundaries.

This module neither discovers nor ranks origins. The caller must independently
establish every supplied origin and its known_index. A historical boundary is
not retired merely because price crossed it: subsequent LPs can occur on either
side. Only observations strictly after origin.known_index can be classified.

Important integration boundary: `participating_indices` includes both bars of a
two-bar event. `indices` and `suppressed_contacts` include only actually pierced
wick sides, as do the returned constraints. Consumers that assume all event
participants are forbidden structural contacts are incompatible until reviewed.
No production engine or automatic_origin_events connection is made here.
"""
from chop_context import separated_prebar, continues_crossing, qualifying_two_bar_return
from copy import deepcopy
from datetime import datetime, timezone
from math import isfinite

from knowledge_bot.scenario_author_piercing import classify_level_piercing

DAY = 86_400_000


def _get(bar, key):
    if isinstance(bar, dict):
        return bar.get('open_time_ms', bar.get('open_time')) if key == 'open_time' else bar[key]
    return getattr(bar, key)


def _time(timestamp):
    return datetime.fromtimestamp(timestamp / 1000, timezone.utc).isoformat()


def _closed_prefix(bars, as_of_ms, interval_ms):
    if type(interval_ms) is not int or interval_ms <= 0:
        raise ValueError('invalid_interval_ms')
    if as_of_ms is not None and (type(as_of_ms) is not int or as_of_ms < interval_ms):
        raise ValueError('invalid_as_of_ms')
    closed = []
    last_timestamp = None
    for bar in bars:
        stamp = _get(bar, 'open_time')
        if type(stamp) is not int or stamp < 0:
            raise ValueError('invalid_bar_timestamp')
        if last_timestamp is not None and stamp <= last_timestamp:
            raise ValueError('bars_not_strictly_chronological')
        last_timestamp = stamp
        # Unobserved OHLC may be deliberately poisoned; it cannot affect output.
        if as_of_ms is not None and stamp + interval_ms > as_of_ms:
            continue
        values = [_get(bar, key) for key in ('open', 'high', 'low', 'close')]
        if any(type(value) not in (int, float) or not isfinite(value) or value <= 0 for value in values):
            raise ValueError('invalid_closed_OHLC')
        opening, high, low, close = values
        if high < max(opening, close) or low > min(opening, close) or high < low:
            raise ValueError('invalid_closed_bar_geometry')
        if closed and stamp != _get(closed[-1], 'open_time') + interval_ms:
            raise ValueError('missing_closed_bar')
        closed.append(bar)
    return closed


def _pierced(bar, price, kind):
    value = _get(bar, 'high' if kind == 'H' else 'low')
    evidence = classify_level_piercing(price, value, 'long' if kind == 'H' else 'short')
    return evidence['breakout_confirmed'], value, evidence


def historical_false_breakouts(bars, origins, *, as_of_ms=None, interval_ms=DAY):
    """Return (exact-wick constraints, causal records), never an origin selector.

    `bars` must be closed bars. Passing as_of_ms additionally enforces a closed
    prefix using open+interval (ignoring any exchange-provided close timestamp).
    Each origin requires index, kind H/L, the actual wick price, and known_index.
    Optional origin.source_ref/source_sha256/evidence are copied as attribution,
    not interpreted as a proof of detection or future-independent validation.
    """
    closed = _closed_prefix(bars, as_of_ms, interval_ms)
    records, constraints = [], set()
    normalized = []
    for source in origins:
        index, known, kind, price = (source.get(k) for k in ('index', 'known_index', 'kind', 'price'))
        if type(index) is not int or type(known) is not int or index < 0 or known < index:
            raise ValueError('invalid_origin_indices')
        if kind not in ('H', 'L') or type(price) not in (int, float) or not isfinite(price) or price <= 0:
            raise ValueError('invalid_origin_price_or_side')
        if known >= len(closed):
            continue
        actual = _get(closed[index], 'high' if kind == 'H' else 'low')
        if price != actual:
            raise ValueError('origin_price_is_not_actual_wick')
        normalized.append(deepcopy(source))
    for origin in sorted(normalized, key=lambda o: (o['known_index'], o['index'], o['kind'], o['price'])):
        price = origin['price']
        current = origin['known_index'] + 1
        while current < len(closed):
            bar = closed[current]
            opening, close = _get(bar, 'open'), _get(bar, 'close')
            # The currently approached side determines the swept wick. An
            # ordinary crossing does not erase the historical boundary.
            kind = 'H' if opening < price else 'L' if opening > price else None
            if kind is None:
                current += 1
                continue
            sign = 1 if kind == 'H' else -1
            pierced, _, _ = _pierced(bar, price, kind)
            if not pierced:
                current += 1
                continue
            side_close = sign * (close - price)
            if continues_crossing(closed, current, price):
                role, participants, known = 'chop', [current], current
            elif side_close < 0 and separated_prebar(closed, current, price):
                role, participants, known = 'false_breakout', [current], current
            elif side_close > 0 and current + 1 < len(closed):
                returning = closed[current + 1]
                if (not separated_prebar(closed, current, price)
                        or sign * (_get(returning, 'close') - price) >= 0):
                    current += 1
                    continue
                role, participants, known = 'false_breakout_two_bar', [current, current + 1], current + 1
            else:
                # A close exactly on the line is not a confirmed return.
                current += 1
                continue
            suppressed = []
            for i in participants:
                hit, wick, geometry = _pierced(closed[i], price, kind)
                if not hit:
                    continue
                stamp = _get(closed[i], 'open_time')
                suppressed.append(dict(index=i, time=_time(stamp), timestamp=stamp,
                    kind=kind, price=wick, piercing=geometry))
                constraints.add((stamp, kind, wick))
            origin_stamp = _get(closed[origin['index']], 'open_time')
            known_stamp = _get(closed[known], 'open_time')
            records.append(dict(index=current, indices=[r['index'] for r in suppressed],
                participating_indices=participants, event_indices=participants,
                time=_time(_get(bar, 'open_time')), kind=kind, role=role,
                known_index=known, known_time=_time(known_stamp),
                known_at_ms=known_stamp + interval_ms,
                context_source='already_verified_historical_boundary',
                entry_context_only=role != 'chop', confirms_level=False, positive_strength_contribution=False,
                origin_index=origin['index'], origin_kind=origin['kind'],
                origin_time=_time(origin_stamp), origin_price=price,
                origin_known_index=origin['known_index'],
                origin_known_at_ms=_get(closed[origin['known_index']], 'open_time') + interval_ms,
                origin_status='externally_verified_not_detected_by_this_helper',
                origin_provenance={key: deepcopy(origin[key]) for key in ('source_ref', 'source_sha256', 'evidence') if key in origin},
                suppressed_contacts=suppressed,
                scan_policy='strictly_after_origin_known_dynamic_current_side',
                return_index=participants[-1] if len(participants) == 2 else None))
            current = known + 1
    records.sort(key=lambda r: (r['known_index'], r['index'], r['origin_known_index'], r['origin_price'], r['kind']))
    return tuple(sorted(constraints)), records


def discover_historical_origins(*args, **kwargs):
    """Explicitly unavailable: no future-profile or manually priced selector."""
    raise NotImplementedError('historical_origin_selector_not_implemented_use_independently_verified_origins')
