"""Partial, data-only formation catalog; never a working/entry admission route.

The existing selected identities and newly proved delayed limit groups are
different datasets. A proof is not a Level and its diagnostic profile is never
returned to discovery. Native scoring, owner masks and selection stay intact.
"""
from collections import Counter
from copy import deepcopy
from math import isfinite

from .delayed_limit_group import certificate_for_seed
from .held_PN_limit_group import (certificate_for_seed as held_PN_certificate,
                                  NativePNOwnerReplay)

DAY = 86_400_000


def empty_catalog(*, as_of_ms=None, working_selection=False):
    return dict(
        schema='formation_catalog_v1', data_only=True, reference_only=True,
        partial_coverage=True, complete_formation_catalog_claimed=False,
        coverage=['existing_native_working_selection_identities',
                  'independently_proved_limit_groups_under_delayed_prior_origin_chop',
                  'independently_proved_held_limit_groups_under_native_PN_chop'],
        status='unavailable_insufficient_discovery_history',
        requested_as_of_ms=as_of_ms, observed_closed_cutoff_ms=None,
        index_coordinates='local_discovery_window', local_window_offset=0,
        count_coordinates='local_discovery_window_counts',
        native_selection_requested=bool(working_selection), native_selection_evaluated=False,
        native_observed_count=0, native_working_records=[],
        proved_formation_records=[], pending_candidates=[],
        enumeration={}, entry_eligibility_evaluated=False,
        working_selection_authorized=False, strength_change_authorized=False,
        automatic_orders_allowed=False,
        limitations=[
            'Raw observed profiles are not declared valid formations.',
            'A technical endpoint is not a unique author-assigned formative bar.',
            'Proof availability is separate from working quality and entry readiness.',
            'Current native selection does not establish historical selection availability.',
            'Raw mode does not run the native working selector for catalog identities.',
            'Catalog records do not enter nearest-level, channel, score or entry consumers.'])


def _number(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def delayed_chop_seeds(bars, params, atrs):
    """Cheap generic proposal scan; the unchanged proof validates every owner.

    Only the exact suppressed OHLC endpoint of a singleton delayed prior-origin
    chop is proposed. Other event families and malformed proposals are counted,
    not silently converted into formation evidence.
    """
    seeds, skipped = {}, Counter()
    events = params.automatic_origin_events
    for event in events:
        if not isinstance(event, dict):
            skipped['malformed_event'] += 1
            continue
        index, known, kind = (event.get(k) for k in ('index', 'known_index', 'kind'))
        if (event.get('context_source') != 'prior_origin' or event.get('role') != 'chop'
                or event.get('indices') != [index]):
            skipped['unsupported_event_family'] += 1
            continue
        if (type(index) is not int or type(known) is not int
                or not 0 <= index < known < len(bars) or kind not in ('H', 'L')):
            skipped['not_closed_delayed_single_endpoint'] += 1
            continue
        if index >= len(atrs) or not _number(atrs[index]):
            skipped['seed_ATR_unavailable'] += 1
            continue
        bar = bars[index]
        price = getattr(bar, 'high' if kind == 'H' else 'low')
        if not _number(price) or not any(
                isinstance(c, dict) and type(c.get('index')) is int and c['index'] == index
                and c.get('timestamp') == bar.open_time and c.get('kind') == kind
                and _number(c.get('price')) and c['price'] == price
                for c in event.get('suppressed_contacts', [])):
            skipped['no_exact_suppressed_OHLC_endpoint'] += 1
            continue
        seeds[index, kind] = dict(index=index, kind=kind, price=price,
                                 open_time_ms=bar.open_time)
    return [seeds[k] for k in sorted(seeds)], dict(
        automatic_event_count=len(events), proposed_seed_count=len(seeds),
        skipped_event_counts=dict(sorted(skipped.items())))


def _identity(seed):
    # A timestamp identity does not become stale when index coordinates rebase.
    return f"delayed-limit:{seed['open_time_ms']}:{seed['kind']}:{seed['price']}"


def held_PN_chop_seeds(bars, params, atrs):
    """Propose actual PN-owned singleton chop endpoints, never author quotes."""
    seeds, skipped = {}, Counter()
    for event in params.automatic_origin_events:
        if not isinstance(event, dict):
            skipped['malformed_event'] += 1
            continue
        index, known, kind = (event.get(k) for k in ('index', 'known_index', 'kind'))
        if (event.get('context_source') != 'research_causally_retained_PN_subset'
                or event.get('role') != 'chop'):
            skipped['unsupported_event_family'] += 1
            continue
        if (type(index) is not int or type(known) is not int
                or not 0 <= index == known < len(bars) or kind not in ('H','L')
                or event.get('indices') != [index]
                or event.get('participating_indices') != [index]
                or event.get('event_indices') != [index]):
            skipped['not_closed_single_endpoint'] += 1
            continue
        if index >= len(atrs) or not _number(atrs[index]):
            skipped['seed_ATR_unavailable'] += 1
            continue
        bar = bars[index]
        price = getattr(bar, 'high' if kind=='H' else 'low')
        if not _number(price) or not any(isinstance(c,dict)
                and type(c.get('index')) is int and c['index']==index
                and c.get('timestamp')==bar.open_time and c.get('kind')==kind
                and c.get('price')==price for c in event.get('suppressed_contacts',[])):
            skipped['no_exact_suppressed_OHLC_endpoint'] += 1
            continue
        seeds[index,kind] = dict(index=index,kind=kind,price=price,open_time_ms=bar.open_time)
    return [seeds[k] for k in sorted(seeds)], dict(
        automatic_event_count=len(params.automatic_origin_events), proposed_seed_count=len(seeds),
        skipped_event_counts=dict(sorted(skipped.items())))


def build_formation_catalog(bars, params, atrs, discovery_params, *, as_of_ms=None,
                            is_daily=True, native_selected=None, native_returned=(),
                            native_observed_count=0, full_bars=None, window_offset=0):
    """Observe existing results and independent proofs without mutating inputs.

    ``native_selected`` is supplied only after the unchanged native selector.
    Its absence in raw mode means not evaluated, never rejected or approved.
    Returned proof records deliberately omit the scoped profile and its score.
    """
    catalog = empty_catalog(as_of_ms=as_of_ms,
                            working_selection=native_selected is not None)
    catalog['native_observed_count'] = native_observed_count
    if not bars:
        return catalog
    cutoff = bars[-1].open_time + DAY
    if (not is_daily or len(atrs) != len(bars)
            or any(type(b.open_time) is not int or b.open_time % DAY for b in bars)
            or any(b.open_time-a.open_time != DAY for a, b in zip(bars, bars[1:]))
            or (as_of_ms is not None and (type(as_of_ms) is not int or cutoff > as_of_ms))):
        catalog['status'] = 'unavailable_nonclosed_or_unsupported_daily_input'
        return catalog
    catalog.update(status='partial_catalog_available', observed_closed_cutoff_ms=cutoff,
                   native_selection_evaluated=native_selected is not None)
    returned = {(v.bsu_index, v.price) for v in native_returned}
    for level in native_selected or ():
        catalog['native_working_records'].append(dict(
            price=level.price, bsu_index=level.bsu_index, bsu_time=level.bsu_time,
            kind=level.structure.get('kind'), basis_tags=list(level.basis_tags),
            working_status='selected_by_existing_native_selector',
            returned_in_snapshot_levels=(level.bsu_index, level.price) in returned,
            evaluated_at_index=len(bars)-1, evaluated_after_close_ms=cutoff,
            entry_status='not_evaluated_by_catalog', entry_eligibility_evaluated=False,
            automatic_orders_allowed=False))
    seeds, enumeration = delayed_chop_seeds(bars, params, atrs)
    for seed in seeds:
        certificate, scoped_profile, diagnostic = certificate_for_seed(
            bars, seed['index'], seed['kind'], params, atrs, discovery_params,
            as_of_ms=as_of_ms)
        if certificate is None:
            catalog['pending_candidates'].append(dict(
                record_id=_identity(seed), seed=deepcopy(seed),
                formation_status='not_proved_by_supported_catalog_route',
                reason=diagnostic['reason'], diagnostic=deepcopy(diagnostic),
                entry_status='not_authorized_catalog_only',
                entry_eligibility_evaluated=False, working_selection_authorized=False,
                automatic_orders_allowed=False))
            continue
        # This is descriptive own geometry, not a new chop/entry policy. No
        # score, reaction credit or native admission follows from this flag.
        catalog['proved_formation_records'].append(dict(
            record_id=_identity(seed), price=certificate['price'],
            formation_status='independently_proved_group',
            certificate=deepcopy(certificate),
            observed_current_chop=bool(scoped_profile.get('currently_chopped')),
            native_selected_same_price=(None if native_selected is None else
                any(v.price == certificate['price'] for v in native_selected)),
            entry_status='not_authorized_catalog_only', entry_eligibility_evaluated=False,
            working_selection_authorized=False, strength_change_authorized=False,
            automatic_orders_allowed=False))
    held_seeds, held_enumeration = held_PN_chop_seeds(bars, params, atrs)
    owner_replay = NativePNOwnerReplay(bars, discovery_params,
        full_bars=full_bars, window_offset=window_offset)
    held_proved = 0
    for seed in held_seeds:
        certificate, diagnostic = held_PN_certificate(
            bars, seed['index'], seed['kind'], params, atrs, discovery_params,
            as_of_ms=cutoff if as_of_ms is None else as_of_ms, owner_replay=owner_replay)
        identity = f"held-PN-limit:{seed['open_time_ms']}:{seed['kind']}:{seed['price']}"
        if certificate is None:
            catalog['pending_candidates'].append(dict(
                record_id=identity, seed=deepcopy(seed),
                formation_status='not_proved_by_supported_catalog_route',
                reason=diagnostic['reason'], diagnostic=deepcopy(diagnostic),
                entry_status='not_authorized_catalog_only', entry_eligibility_evaluated=False,
                working_selection_authorized=False, automatic_orders_allowed=False))
            continue
        held_proved += 1
        catalog['proved_formation_records'].append(dict(
            record_id=identity, price=certificate['price'],
            formation_status='independently_proved_group', certificate=deepcopy(certificate),
            observed_current_chop=certificate['observed_current_chop'],
            native_selected_same_price=(None if native_selected is None else
                any(v.price==certificate['price'] for v in native_selected)),
            entry_status='not_authorized_catalog_only', entry_eligibility_evaluated=False,
            working_selection_authorized=False, strength_change_authorized=False,
            automatic_orders_allowed=False))
    held_enumeration.update(proof_attempt_count=len(held_seeds), proved_count=held_proved,
        pending_count=len(held_seeds)-held_proved,
        authoritative_local_owner_closed_counts=sorted(k+1 for k in owner_replay.prefixes),
        authoritative_full_owner_closed_counts=sorted(window_offset+k+1 for k in owner_replay.prefixes),
        source_scope='native_local_PN_chop_with_full_history_owner_replay',
        prewindow_parents_added_as_local_masks=False)
    enumeration.update(delayed_prior_origin=deepcopy(enumeration),
        proposed_seed_count=len(seeds)+len(held_seeds),
        proof_attempt_count=len(seeds)+len(held_seeds),
        held_PN_chop=held_enumeration,
        proved_count=len(catalog['proved_formation_records']),
        pending_count=len(catalog['pending_candidates']))
    catalog['enumeration'] = enumeration
    return catalog
