"""Data-only own held-limit proof under independently replayed foreign PN chop.

The caller supplies the local closed sequence and native parameter context;
optional full history is used only to revalidate its native PN owners. All
certificate indices remain local until the catalog's existing single rebase.
No local-window widening, working admission,
reaction bonus or foreign-event rewrite is performed.
"""
from copy import deepcopy
from dataclasses import replace
from math import isfinite

from . import level_discovery as discovery
from . import level_structure as geometry
from . import level_selection as selection
from .historical_PN_context import build_historical_PN_context
from .independent_mirror_certificate import own_geometry_params
from .delayed_limit_group import _owners_for_endpoint, _scoped_params, _ordinary

DAY = 86400000


def _contexts(bars, profile, atrs, params):
    chop = selection.interaction_chopping(bars, profile['price'], profile['events'], atrs, params)
    return selection.stopping_contexts(bars, profile['price'], profile['events'], params,
                                      chop['runs'], origin_index=profile['bsu_index'])


class NativePNOwnerReplay:
    """Reusable private native-prefix cache, bound to an immutable input copy."""
    def __init__(self, bars, discovery_params, *, full_bars=None, window_offset=0):
        self.bars = deepcopy(bars)
        self.params = deepcopy(discovery_params)
        self.full_bars = deepcopy(bars if full_bars is None else full_bars)
        self.window_offset = window_offset
        self.valid_coordinates = (type(window_offset) is int and window_offset >= 0
            and len(self.full_bars) == window_offset+len(bars)
            and self.full_bars[window_offset:] == bars)
        self.prefixes = {}

    def matches_input(self, bars, params):
        return self.valid_coordinates and self.bars == bars and self.params == params

    def prefix(self, known):
        if known not in self.prefixes:
            bars = self.bars[:known+1]
            full_prefix = self.full_bars[:self.window_offset+known+1]
            params = replace(self.params, automatic_origin_exclusions=(),
                             automatic_origin_events=(), research_PN_lineage_origins=())
            # Resolve PN provenance on full history, then use the same native
            # local projection. Returned source records have local indices.
            self.prefixes[known] = build_historical_PN_context(
                full_prefix, bars, {'start_index': self.window_offset}, params)
        return self.prefixes[known]

    def validate(self, source, endpoint, kind):
        bars = self.bars
        parent, pk, known = (source.get(k) for k in ('origin_index', 'origin_known_index', 'known_index'))
        if (source.get('context_source') != 'research_causally_retained_PN_subset'
                or source.get('role') != 'chop' or source.get('index') != endpoint
                or source.get('kind') != kind or source.get('indices') != [endpoint]
                or source.get('participating_indices') != [endpoint]
                or source.get('event_indices') != [endpoint]
                or known != endpoint or type(known) is not int
                or not 0 <= endpoint < len(bars)
                or type(parent) is not int or type(pk) is not int
                or not 0 <= parent <= pk < endpoint
                or source.get('origin_kind') not in ('H', 'L')):
            return 'unsupported_foreign_role_or_clock'
        if (source.get('time') != geometry.time_of(bars[endpoint])
                or source.get('known_at_ms') != bars[known].open_time+DAY
                or source.get('origin_time') != geometry.time_of(bars[parent])
                or source.get('origin_known_at_ms') != bars[pk].open_time+DAY
                or bars[pk].open_time+DAY > bars[endpoint].open_time
                or source.get('origin_price') != getattr(bars[parent], 'high' if source['origin_kind']=='H' else 'low')):
            return 'foreign_identity_or_timestamp_mismatch'
        contacts = source.get('suppressed_contacts', [])
        if not contacts or any(c.get('index') != endpoint or c.get('kind') != kind
                               or c.get('timestamp') != bars[endpoint].open_time
                               or c.get('time') != geometry.time_of(bars[endpoint])
                               or c.get('price') != getattr(bars[endpoint], 'high' if kind=='H' else 'low')
                               for c in contacts):
            return 'foreign_endpoint_identity_mismatch'
        try:
            result = self.prefix(known)
        except (ValueError, RuntimeError) as exc:
            return 'native_prefix_not_resolved:' + type(exc).__name__
        # A type string is not evidence. Require the actual producer's complete
        # record, including its retained parent proof and all suppressed roles.
        if sum(e == source for e in result['events']) != 1:
            return 'foreign_PN_event_not_reproduced_on_closed_prefix'
        if not any(a['index']==parent and a['kind']==source['origin_kind']
                   and a['price']==source['origin_price'] and a['known_index']==pk
                   for a in result['retained_origins']):
            return 'native_retained_parent_missing'
        return None


def certificate_for_seed(bars, index, kind, params, atrs, discovery_params, *,
                         as_of_ms, owner_replay=None):
    """Return (certificate, diagnostic); the price is the historical H/L seed."""
    diagnostic = {'scope':'data_only_single_seed_own_held_limit', 'refusals':[]}
    def refuse(reason):
        diagnostic['reason'] = reason
        return None, diagnostic
    if (type(index) is not int or not 0 <= index < len(bars) or kind not in ('H','L')
            or len(atrs)!=len(bars) or type(as_of_ms) is not int
            or any(type(b.open_time) is not int or b.open_time % DAY for b in bars)
            or any(b.open_time-a.open_time != DAY for a,b in zip(bars,bars[1:]))
            or bars[-1].open_time+DAY > as_of_ms):
        return refuse('invalid_or_unclosed_input')
    if any(not all(type(v) in (int,float) and isfinite(v) and v>0
                   for v in (b.open,b.high,b.low,b.close))
           or b.high<max(b.open,b.close) or b.low>min(b.open,b.close) for b in bars):
        return refuse('invalid_OHLC')
    if not atrs[index] or not isfinite(atrs[index]) or atrs[index]<=0:
        return refuse('seed_ATR_unavailable')
    price = getattr(bars[index], 'high' if kind=='H' else 'low')
    own_params = own_geometry_params(params)
    own = geometry.level_profile(bars,price,index,kind,own_params,atrs)
    group = own.get('clean_limit_group')
    contacts = {e['index']:e for e in _ordinary(own) if e['kind']==kind}
    if not group or group['kind']!=kind or index not in group['indices']:
        return refuse('native_clean_limit_group_missing_or_seed_not_member')
    if any(i not in contacts for i in group['indices']):
        return refuse('group_member_not_own_ordinary')
    contexts = _contexts(bars,own,atrs,discovery_params)
    basis = selection.independent_held_limit_basis(bars,own,contexts,own_params,atrs)
    if (not basis or basis.get('basis')!='independently_confirmed_held_limit_group'
            or basis.get('indices')!=group['indices']):
        return refuse('native_independent_held_limit_basis_missing')
    replay = owner_replay or NativePNOwnerReplay(bars,discovery_params)
    if type(replay) is not NativePNOwnerReplay or not replay.matches_input(bars,discovery_params):
        return refuse('owner_cache_input_mismatch')
    sources=[]
    for participant in group['indices']:
        owners,reason = _owners_for_endpoint(bars,participant,price,kind,params,atrs,replay)
        if reason:
            diagnostic['refusals'].append({'index':participant,'reason':reason})
            return refuse('group_owner_not_proved')
        sources.extend(e for e in owners if e not in sources)
    if not sources:
        return refuse('no_foreign_PN_chop_association_to_scope')
    # Every source is a singleton exact-contact association. Other owners,
    # orphan restrictions, explicit manual constraints and other bars survive.
    scoped = _scoped_params(params,sources)
    known = max(group['known_index'],basis['known_index'],*(e['known_index'] for e in sources))
    if not index <= known < len(bars):
        return refuse('invalid_group_clock')
    prefix = bars[:known+1]
    fresh = geometry.level_profile(prefix,price,index,kind,scoped,atrs[:known+1])
    fresh_group = fresh.get('clean_limit_group')
    fresh_contacts = {e['index']:e for e in _ordinary(fresh) if e['kind']==kind}
    fresh_contexts = _contexts(prefix,fresh,atrs[:known+1],discovery_params)
    fresh_basis = selection.independent_held_limit_basis(prefix,fresh,fresh_contexts,scoped,atrs[:known+1])
    if (not fresh_group or fresh_group['indices']!=group['indices'] or not fresh_basis
            or fresh_basis.get('basis')!=basis['basis'] or fresh_basis.get('indices')!=group['indices']
            or fresh_basis['known_index']>known
            or any(i not in fresh_contacts for i in group['indices'])):
        return refuse('scoped_native_proof_not_reproduced_at_group_close')
    current = geometry.level_profile(bars,price,index,kind,scoped,atrs)
    if (current.get('clean_limit_group')!=fresh_group
            or any(i not in {e['index'] for e in _ordinary(current) if e['kind']==kind} for i in group['indices'])):
        return refuse('group_not_current_under_remaining_guards')
    fields=('index','time','kind','price','role','known_index','known_time','contact_rule','atr','gap_atr')
    certificate = dict(schema='independent_ordinary_held_limit_under_foreign_PN_chop_v1',
        price=price,technical_price_endpoint=dict(index=index,kind=kind,price=price,
            time=geometry.time_of(bars[index]),author_BSU_assignment=False),
        formation_group=deepcopy(fresh_group), independent_held_limit_basis=deepcopy(fresh_basis),
        ordinary_contacts=[{k:deepcopy(fresh_contacts[i][k]) for k in fields if k in fresh_contacts[i]}
                           for i in group['indices']],
        stopping_contexts=[dict(index=i,kind=kind,**deepcopy(fresh_contexts[i,kind])) for i in group['indices']],
        foreign_context_evidence=deepcopy(sources),known_index=known,
        known_at_ms=bars[known].open_time+DAY,current_evaluated_after_close_ms=bars[-1].open_time+DAY,
        prefix_checks=dict(closed_count=known+1,owner_closed_counts=sorted({e['known_index']+1 for e in sources}),
            authoritative_full_owner_closed_counts=sorted({replay.window_offset+e['known_index']+1 for e in sources}),
            count_coordinates='local_counts_except_explicit_full_counts',
            exact_native_owner_replay=True,all_current_owners_checked=True,scoped_native_group_reproduced=True),
        index_coordinates='inherit_containing_formation_catalog',
        observed_current_chop=bool(current.get('currently_chopped')),
        existence_proof_only=True,working_selection_authorized=False,strength_change_authorized=False,
        entry_eligibility_evaluated=False,automatic_orders_allowed=False,
        foreign_roles_preserved=True,PN_origin_required=False,single_strong_origin_required=False,
        new_numeric_threshold=False,working_window_changed=False,earliest_full_engine_availability_claimed=False,
        engineering_prototype=True)
    diagnostic.update(reason=None,full_unmasked_profile_returned=False,
                      native_owner_closed_counts=sorted(k+1 for k in replay.prefixes))
    return certificate, diagnostic
