"""Pure enumeration of independently evidenced native prefix foundations.

Coordinates are explicit: snapshot.selection_audit, full PN and bars are global;
raw_levels are the local preselection rows captured before the working selector.
This function discovers no prices and reads no files, labels or cached ledgers.
Structural qualification is not a working-quality verdict or strength transfer.
"""
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict, is_dataclass

DAY = 86400000


def _field(bar, name):
    if isinstance(bar, Mapping):
        return bar[name] if name != 'open_time_ms' else bar.get(name, bar.get('open_time'))
    return getattr(bar, name if name != 'open_time_ms' else 'open_time')


def _rebase_local(value, offset, key=''):
    """Native index convention, used only for LOCAL raw inflection evidence."""
    if key == 'history_window':
        return deepcopy(value)
    if isinstance(value, dict):
        return {k: _rebase_local(v, offset, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        indices = (key == 'indices' or key.endswith('_indices')
                   or key in ('mirror_pair', 'recent_close_switches', 'lifetime_close_switches'))
        return [v + offset if indices and type(v) is int else _rebase_local(v, offset) for v in value]
    if type(value) is int and (key == 'index' or key.endswith('_index')):
        return value + offset
    return deepcopy(value)


def enumerate_foundation_certificates(snapshot, raw_levels, full_PN_context,
                                      bars, *, working_offset=0):
    """Return certificates in snapshot audit order, using its actual cutoff.

    Fail on mismatched input coordinates/cutoffs. A malformed or future route
    supplies no certificate; a valid independent route for that origin can
    still survive. No current full-history parent subset is substituted.
    """
    n = len(bars)
    if type(working_offset) is not int or not 0 <= working_offset <= n:
        raise ValueError('invalid_foundation_working_offset')
    if snapshot.get('closed_D1_count') != n:
        raise ValueError('foundation_snapshot_closed_count_mismatch')
    if not n:
        if raw_levels or snapshot.get('selection_audit'):
            raise ValueError('foundation_rows_without_closed_history')
        return []
    openings = [_field(b, 'open_time_ms') for b in bars]
    if any(type(t) is not int for t in openings) or any(b-a != DAY for a,b in zip(openings, openings[1:])):
        raise ValueError('foundation_requires_contiguous_closed_D1')
    cutoff = openings[-1] + DAY
    asof = snapshot.get('as_of_ms')
    if type(asof) is not int or not cutoff <= asof < cutoff + DAY:
        raise ValueError('foundation_snapshot_cutoff_mismatch')
    resolved = full_PN_context.get('full_history_resolution', {})
    if (resolved.get('closed_count') != n or resolved.get('as_of_ms') != cutoff
            or resolved.get('blocked_external_late_reclassification')):
        raise ValueError('foundation_requires_matching_resolved_full_prefix_PN')
    raw = {}
    for supplied in raw_levels:
        lv = asdict(supplied) if is_dataclass(supplied) else supplied
        local = lv.get('bsu_index')
        if type(local) is not int or not 0 <= local < n-working_offset:
            raise ValueError('foundation_raw_origin_outside_local_window')
        identity = (lv['price'], local+working_offset)
        if identity in raw:
            raise ValueError('duplicate_foundation_raw_origin')
        raw[identity] = lv
    audit = snapshot.get('selection_audit', [])
    if {(r['price'], r['bsu_index']) for r in audit} != set(raw) or len(audit) != len(raw):
        raise ValueError('foundation_raw_audit_identity_or_coordinate_mismatch')
    retained = {(r['index'], r['price'], r['kind']): r for r in resolved.get('retained_origins', [])}
    records = []
    for row in audit:
        origin, price = row['bsu_index'], row['price']
        lv = raw[price, origin]
        kinds = [kind for kind, field in (('H', 'high'), ('L', 'low'))
                 if _field(bars[origin], field) == price]
        native_kind = (lv.get('structure') or {}).get('kind')
        kind = kinds[0] if len(kinds) == 1 else native_kind if native_kind in kinds else None
        if kind not in ('H', 'L'):
            continue
        proofs = []
        def add(route, known, indices, evidence):
            if (type(known) is not int or not origin <= known < n or not indices
                    or any(type(i) is not int or not 0 <= i <= known for i in indices)):
                return
            proofs.append(dict(route=route, price=price, origin_index=origin, kind=kind,
                known_index=known, known_at_ms=openings[known]+DAY,
                proof_indices=sorted(set(indices)), verified_prefix_closed_count=n,
                excludes_disputed_contact=True, origin_participates=origin in indices,
                evidence=deepcopy(evidence), does_not_authorize_strength_transfer=True))
        parent = retained.get((origin, price, kind))
        if parent:
            known = parent.get('known_index')
            confirmation = parent.get('evidence', {}).get('confirmation', {})
            if (type(known) is int and 0 <= known < n
                    and parent.get('known_at_ms') == openings[known]+DAY):
                add('confirmed_own_PN', known, [origin, known, confirmation.get('index')], parent)
        anchor = _rebase_local(lv.get('inflection_check') or {}, working_offset)
        if anchor.get('status') == 'confirmed':
            known = anchor.get('confirmation_index')
            add('confirmed_own_inflection', known, [origin, known], anchor)
        held = row.get('independent_held_limit_basis')
        if held:
            indices = [*held.get('indices', []), held.get('known_index')]
            if 'ordinary_departure' in held:
                indices.append(held['ordinary_departure'].get('known_index'))
            add('independent_held_limit', held.get('known_index'), indices, held)
        for reaction in row.get('origin_evidence', {}).get('own_reactions', []):
            if reaction.get('index') != origin:
                continue
            best = reaction.get('best', {})
            known = best.get('known_index')
            if best.get('kind') not in (None, kind):
                continue
            add('closed_ordinary_own_reaction', known, [origin, known], reaction)
        if not proofs:
            continue
        known = max(p['known_index'] for p in proofs)
        records.append(dict(price=price, origin_index=origin, kind=kind,
            known_index=known, verification_known_index=n-1, source_closed_count=n,
            proof_indices=sorted({i for p in proofs for i in p['proof_indices']}),
            source_field='fresh_public_closed_prefix_independent_native_foundation',
            quality_certificate=dict(fresh_closed_prefix=True, independent_foundation_established=True,
                prefix_last_index=n-1, types=sorted({p['route'] for p in proofs}),
                working_selected=row['decision']=='kept', selection_reasons=deepcopy(row['reasons']),
                native_strength_score=row['strength_score'],
                structural_qualification_not_equal_working_quality=True,
                original_valid_flag_alone_not_used=True),
            causal_verification=dict(passed=True, full_historical_PN_graph_reconstructed=True,
                full_working_selection_recomputed=True, verification_known_index=n-1,
                current_saved_PN_subset_used=False, earliest_availability_claimed=False),
            individual_foundation_proofs=proofs))
    return records
