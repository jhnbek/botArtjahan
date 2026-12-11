"""Use full closed history for PN provenance, retaining the working window.

Earlier bars establish what an in-window PN wick was. They do not create new
out-of-window working levels or new old-price vetoes in the local selector.
The independently resolved PN subset is projected to the existing window;
dependent nodes and admission times must come from the full-history resolver.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from .level_history import rebase_bar_indices

DAY = 86_400_000


def project_retained_origins(origins, *, offset, full_bars, local_bars, cutoff_ms):
    if type(offset) is not int or offset < 0 or offset+len(local_bars)>len(full_bars):
        raise ValueError('invalid_PN_history_projection_window')
    if any(a.open_time!=b.open_time for a,b in zip(full_bars[offset:offset+len(local_bars)],local_bars)):
        raise ValueError('PN_projection_not_same_bar_sequence')
    projected=[]
    for original in origins:
        i,k=original['index'],original['known_index']
        if not (0<=i<=k<len(full_bars)) or original['known_at_ms']!=full_bars[k].open_time+DAY:
            raise ValueError('invalid_full_history_PN_known_time')
        if full_bars[i].open_time!=int(datetime.fromisoformat(original['time']).timestamp()*1000):
            raise ValueError('PN_origin_time_identity_mismatch')
        if original['price']!=getattr(full_bars[i],'high' if original['kind']=='H' else 'low'):
            raise ValueError('PN_origin_price_identity_mismatch')
        if not offset<=i<offset+len(local_bars):
            continue
        if k>=offset+len(local_bars) or original['known_at_ms']>cutoff_ms:
            raise ValueError('future_PN_admission_in_projection')
        item=rebase_bar_indices(deepcopy(original),-offset)
        item['historical_provenance']={
            'origin_open_time_ms':full_bars[i].open_time,
            'admission_known_at_ms':original['known_at_ms'],
            'full_history_supplied_closed_bars':len(full_bars),
            'working_window_offset':offset,
            'role_resolved_before_window_projection':True,
            'lineage_id_scope':'opaque_original_full_history_coordinates_do_not_parse',
            'prefix_check_closed_counts_scope':'full_history_prefix_not_local_window',
            'older_origin_projected_as_new_working_level':False}
        projected.append(item)
    return projected


def build_historical_PN_context(full_bars, local_bars, history, params):
    from . import level_discovery as d
    from .historical_PN_lineage import discover_PN_lineage, scanner
    if not full_bars or not local_bars:
        return dict(retained_origins=[],constraints=(),events=[],diagnostics={})
    cutoff=local_bars[-1].open_time+DAY
    closed=[b for b in full_bars if b.open_time+DAY<=cutoff]
    p=replace(params,current_leg_inflection=False)
    structural=d.structure_params(p)
    atrs=d.atr_series(closed,p.atr_period)
    anchors=d.inflection_anchors(closed,p)
    origins=d.pending_reversal_origins(closed,p,structural,
        lambda i,kind,atr:d.inflection_context(closed,i,kind,atr,p),
        lambda i,kind,atr:d.historical_mirror_confirmation(closed,i,kind,atr,p),
        anchors,atrs)
    _,external_events=d.prior_origin_false_breakouts(closed,origins,structural,atrs)
    resolved=discover_PN_lineage(closed,as_of_ms=cutoff,external_origin_events=external_events)
    if resolved['blocked_external_late_reclassification']:
        raise RuntimeError('historical_PN_graph_unresolved_do_not_use_proposed_retained')
    projected=project_retained_origins(resolved['retained_origins'],offset=history['start_index'],
        full_bars=closed,local_bars=local_bars,cutoff_ms=cutoff)
    constraints,events=scanner.historical_false_breakouts(local_bars,projected,as_of_ms=cutoff)
    for event in events:
        event.update(context_source='research_causally_retained_PN_subset',
            origin_status='locally_verified_PN_subset_not_global_level_proof',
            scope_complete_for_all_foundation_types=False)
    return dict(retained_origins=projected,constraints=constraints,events=events,
        full_history_resolution=resolved,external_origin_events=external_events,
        diagnostics=dict(full_closed_count=len(closed),working_window_count=len(local_bars),
            full_retained=len(resolved['retained_origins']),projected_retained=len(projected),
            outside_origins_not_added_as_local_vetoes=True,
            working_window_ATR_unchanged=True,provenance_ATR_uses_full_history=True,
            closed_cutoff_ms=cutoff,role_and_admission_resolved_before_projection=True))
