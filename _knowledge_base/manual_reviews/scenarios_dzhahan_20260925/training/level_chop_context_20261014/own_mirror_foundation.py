"""Research-only own-participating ordinary mirror witness.

The caller supplies CLOSED D1 bars, local indices, existing StructureParams and
prior author ATRs. The full profile only proposes contact identities. Each
witness is rebuilt on its derived closed prefix. No labels, selected prices,
dates, scores or new tolerances enter the calculation. This module neither
changes admission nor assigns a score; it is not a global origin selector.

Ordinary mirror geometry follows level_structure.level_profile: opposite wick
sides with a subsequent close crossing to the other role. This is not the
stricter precise_mirror tag, a continuous held group or a fast own reversal.
The LP/chop mask is side-specific. A full-profile proposal set is not an
exhaustive streaming search: earliest availability/persistence is not claimed.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import importlib
import importlib.util
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
FROZEN = HERE / 'candidate'
DAY = 86_400_000
SOURCE = dict(
    path=(HERE.parent/'level_causal_lineage_20261014/source_107432_origin.json').relative_to(ROOT).as_posix(),
    sha256='00e2fcede77c0d7f522375ebed78a8784d609296efb0c85d592144785aff08b7',
    scope='ordinary own-participating mirror; research admission evidence only',
)


def _geometry():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    name = '_chop_own_mirror_geometry'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, FROZEN / '__init__.py', submodule_search_locations=[str(FROZEN)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    elif Path(sys.modules[name].__file__).resolve() != (FROZEN / '__init__.py').resolve():
        raise RuntimeError('frozen_package_collision')
    return importlib.import_module(name + '.engine.level_structure')


def _get(value, key):
    return value[key] if isinstance(value, dict) else getattr(value, key)


def _bar_time(bar):
    return bar.get('open_time_ms', bar.get('open_time')) if isinstance(bar, dict) else bar.open_time


def _ordinary(profile, length):
    blocked = set()
    for event in profile['events']:
        if event.get('entry_context_only') or event.get('role') == 'chop':
            blocked.update((j, event['kind']) for j in event.get('indices', [event['index']]))
    result = []
    for event in profile['events']:
        if event.get('confirms_level') is not True or event.get('role') not in ('touch', 'near_touch'):
            continue
        i, known, kind = event['index'], event['known_index'], event['kind']
        if type(i) is not int or type(known) is not int or kind not in ('H', 'L'):
            raise ValueError('invalid_contact_identity')
        if not 0 <= i <= known < length:
            raise ValueError('contact_outside_closed_prefix')
        if (i, kind) not in blocked:
            result.append(event)
    return result, blocked


def _prefix_params(params, length):
    """Prevent future two-bar provenance from suppressing an earlier prefix."""
    all_constraints, ready_constraints, ready_events = set(), set(), []
    for event in params.automatic_origin_events:
        known = event['known_index']
        if type(known) is not int or known < 0:
            raise ValueError('invalid_automatic_event_known_index')
        constraints = set()
        for contact in event['suppressed_contacts']:
            if not 0 <= contact['index'] <= known:
                raise ValueError('automatic_event_precedes_participant')
            constraints.add((contact['timestamp'], contact['kind'], contact['price']))
        all_constraints.update(constraints)
        if known < length:
            ready_events.append(event)
            ready_constraints.update(constraints)
    supplied = set(params.automatic_origin_exclusions)
    if not supplied <= all_constraints:
        raise ValueError('automatic_exclusion_missing_causal_provenance')
    return replace(params, automatic_origin_events=tuple(ready_events),
                   automatic_origin_exclusions=tuple(sorted(supplied & ready_constraints)))


def _crossing(bars, price, first, second, blocked, geometry):
    direction = 'long' if first['kind'] == 'H' else 'short'
    for j in range(first['index'] + 1, second['index'] + 1):
        if (j, first['kind']) not in blocked and geometry.piercing(price, bars[j].close, direction):
            return j
    return None


def find_own_mirror(bars, level, profile, params, atrs):
    """Return a freshly prefix-verified witness or None; never mutate inputs.

    Parameters use one local index frame. Automatic exclusions require their
    causal event provenance; explicit user exclusions are retained. No global
    historical LP suppression is authorized by this local mirror witness.
    """
    geometry = _geometry()
    bar_type = importlib.import_module(geometry.__package__ + '.scn002_strict_kb_backtest').Bar
    observed = []
    for bar in bars:
        timestamp = _bar_time(bar)
        values = [_get(bar, key) for key in ('open', 'high', 'low', 'close')]
        if type(timestamp) is not int or timestamp < 0 or timestamp % DAY:
            raise ValueError('invalid_closed_D1_time')
        if any(type(v) not in (int, float) or not isfinite(v) or v <= 0 for v in values):
            raise ValueError('invalid_closed_D1_OHLC')
        o, h, low, close = values
        if h < max(o, close) or low > min(o, close) or h < low:
            raise ValueError('invalid_closed_D1_geometry')
        if observed and timestamp != observed[-1].open_time + DAY:
            raise ValueError('noncontiguous_closed_D1')
        observed.append(bar_type(timestamp, o, h, low, close, 0.))
    i, price, kind = _get(level, 'bsu_index'), _get(level, 'price'), profile['kind']
    if type(i) is not int or not 0 <= i < len(observed) or kind not in ('H', 'L'):
        raise ValueError('invalid_origin')
    if (profile['bsu_index'], profile['price']) != (i, price):
        raise ValueError('profile_origin_mismatch')
    if price != getattr(observed[i], 'high' if kind == 'H' else 'low'):
        raise ValueError('origin_not_actual_wick')
    stamp = level.get('bsu_time') if isinstance(level, dict) else getattr(level, 'bsu_time', None)
    if stamp is not None:
        parsed = datetime.fromisoformat(stamp)
        if parsed.tzinfo is None or int(parsed.timestamp() * 1000) != observed[i].open_time:
            raise ValueError('origin_timestamp_mismatch')
    if len(atrs) != len(observed) or list(atrs) != geometry.atr_series(observed, params.atr_period):
        raise ValueError('prior_author_ATR_required')
    contacts, blocked = _ordinary(profile, len(observed))
    own = next((e for e in contacts if (e['index'], e['kind'], e['price']) == (i, kind, price)), None)
    if own is None:
        return None
    proposals = []
    for other in contacts:
        if other['kind'] == kind or other['index'] == i:
            continue
        first, second = sorted([own, other], key=lambda e: e['index'])
        cross = _crossing(observed, price, first, second, blocked, geometry)
        if cross is not None:
            proposals.append((max(first['known_index'], second['known_index'], cross), other))
    proposals.sort(key=lambda item: (item[0], item[1]['index'], item[1]['kind']))
    for proposed_known, other in proposals:
        known, checks = proposed_known, []
        while True:
            prefix = observed[:known + 1]
            local_params = _prefix_params(params, len(prefix))
            fresh = geometry.level_profile(prefix, price, i, kind, local_params, atrs[:known + 1])
            current, excluded = _ordinary(fresh, len(prefix))
            keys = {(i, kind), (other['index'], other['kind'])}
            pair = [e for e in current if (e['index'], e['kind']) in keys]
            checks.append(dict(closed_count=len(prefix), known_at_ms=prefix[-1].open_time + DAY,
                               contacts_confirmed=len(pair) == 2))
            if len(pair) != 2:
                break
            first, second = sorted(pair, key=lambda e: e['index'])
            cross = _crossing(prefix, price, first, second, excluded, geometry)
            if cross is None:
                break
            ready = max(first['known_index'], second['known_index'], cross)
            if ready < known:
                known = ready
                continue
            if ready != known:
                raise ValueError('contact_confirmation_not_in_prefix')
            fields = ('index', 'kind', 'price', 'role', 'known_index', 'contact_rule',
                      'atr', 'gap_atr', 'distance_limit_atr', 'distance_limit_price_fraction')
            return dict(
                schema='research_own_ordinary_mirror_witness_v1', origin_index=i,
                origin_kind=kind, price=price, origin_is_participant=True,
                indices=[first['index'], second['index']],
                contacts=[{k: deepcopy(e[k]) for k in fields if k in e} for e in [first, second]],
                ordinary_close_cross=dict(index=cross, close=prefix[cross].close,
                    wick_side=first['kind'], known_at_ms=prefix[cross].open_time + DAY),
                known_index=known, known_at_ms=prefix[known].open_time + DAY,
                precision_tag=abs(first['price'] - second['price']) <=
                    params.mirror_pair_precision_atr * min(first['atr'], second['atr']),
                prefix_checks=checks, fresh_prefix_validated=True,
                earliest_availability_claimed=False, future_aggregate_strength_used=False,
                LP_positive_strength_contribution=False, own_reaction_fabricated=False,
                research_admission_evidence_only=True, score_change_authorized=False,
                selected_origin_reassigned=False, global_origin_exclusion_authorized=False,
                production_promoted=False, source_binding=dict(SOURCE))
    return None
