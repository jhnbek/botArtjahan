"""Market reaction time versus later permission for the existing limit route.

This does not widen its PN/arrival/held-side admission conditions. Historical
ordinary movement may be inspected before the completed foreign-role proof,
but it supplies usable strength only when the entire proof is closed.
"""
from copy import deepcopy

from .independent_limit_foundation import (foreign_crossing_sources, scoped_params, closed_params,
    source_key)
from .level_structure import (confirming_contact, exact_price, level_profile,
    ordinary_held_departure, paranormal_bar, time_of)

DAY = 86_400_000
SCOPE = 'exact_own_limit_consumer_only_after_all_witnesses'


def prepare_recovered_limit_profile(profile, bars, params, atrs):
    """Copy and mark only independently verified current ordinary recovered roles.

    Historical ownership is retained verbatim. Any extra current owner, manual
    constraint, missing source or own LP/chop prevents the new clock permission.
    Existing fields/roles remain untouched apart from delayed reaction clocks.
    """
    proof = profile.get('independent_limit_foundation')
    if not proof and not any(e.get('independent_limit_reaction_clock') for e in profile.get('events',[])):
        return profile
    result = deepcopy(profile)
    # Revalidation must not preserve a permission copied from a different scope.
    for event in result.get('events', []):
        event.pop('independent_limit_reaction_clock', None)
    result.pop('independent_limit_clock_audit', None)
    unmarked=deepcopy(result)
    def refuse(reason):
        rejected=deepcopy(unmarked)
        rejected['independent_limit_clock_audit'] = {'permitted':False,'reason':reason}
        return rejected
    if not proof:
        return refuse('proof_missing_for_stale_marker')
    first, last, kind = proof.get('index'), proof.get('known_index'), proof.get('kind')
    if (proof.get('schema') != 'independent_own_limit_foreign_chop_scope_v1'
            or type(first) is not int or type(last) is not int
            or not 0 <= first < last < len(bars) or kind not in ('H','L')
            or profile.get('bsu_index') != first or profile.get('kind') != kind
            or not exact_price(profile.get('price',-1),proof.get('price',-2))
            or proof.get('known_at_ms') != bars[last].open_time+DAY
            or proof.get('confirmation_index') != last
            or proof.get('scope') != SCOPE
            or not all(proof.get(k) is True for k in ('PN_origin','strong_move_into','held_side_through_confirmation'))):
        return refuse('incomplete_or_future_proof_identity')
    price=profile['price']
    if not paranormal_bar(bars,first,atrs[first]):
        return refuse('existing_PN_condition_not_reproduced')
    recorded=proof.get('foreign_events_retained',[])
    if (not recorded or {tuple(x) for x in proof.get('scoped_source_keys',[])}!={source_key(x) for x in recorded}
            or any(x not in params.automatic_origin_events for x in recorded)):
        return refuse('missing_or_changed_current_owner')
    proven=[]
    for index in (first,last):
        owners=foreign_crossing_sources(bars,index,price,kind,params,atrs)
        if owners is None or any(x not in recorded for x in owners):
            return refuse('manual_or_orphan_or_additional_current_owner')
        proven.extend(x for x in owners if x not in proven)
    if any(x not in proven for x in recorded):
        return refuse('proof_source_not_bound_to_exact_endpoints')
    own=scoped_params(params,proven)
    sign=1 if kind=='H' else -1
    if any(sign*(v-price)>0 for b in bars[first+1:last+1] for v in (b.open,b.close)):
        return refuse('existing_held_side_condition_not_reproduced')
    prefix=bars[:last+1]
    prefix_own=scoped_params(closed_params(params,last+1),proven)
    contact=confirming_contact(prefix,last,price,kind,prefix_own,atrs[:last+1])
    departure=ordinary_held_departure(prefix,first,price,kind,prefix_own,atrs[:last+1])
    if (contact is None or contact.get('contact_rule')!='close_wick'
            or departure is None or departure['known_index']>=last
            or departure['known_index']!=proof.get('departure',{}).get('known_index')):
        return refuse('closed_original_departure_or_retest_not_reproduced')
    native=level_profile(bars,price,first,kind,own,atrs)
    forbidden={(i,e['kind']) for e in [*native['events'],*result['events']]
        if e.get('entry_context_only') or e.get('role')=='chop'
        for i in e.get('indices',[e['index']])}
    native_ordinary={(e['index'],e['kind']) for e in native['events']
        if e.get('confirms_level') and not e.get('entry_context_only')
        and e.get('contact_rule')=='close_wick'}
    if any((i,kind) in forbidden or (i,kind) not in native_ordinary for i in (first,last)):
        return refuse('current_own_LP_chop_or_nonordinary_endpoint')
    marked=[]
    for event in result['events']:
        index=event['index']
        if (index not in (first,last) or event['kind']!=kind
                or not event.get('confirms_level') or event.get('entry_context_only')
                or event.get('consumer_scope')!=SCOPE):
            continue
        geometry=event.get('own_geometry_known_index')
        if type(geometry) is not int or not index<=geometry<=event['known_index']<len(bars):
            return refuse('invalid_original_contact_clock')
        event['independent_limit_reaction_clock']={
            'schema':'independent_limit_reaction_availability_v1',
            'market_contact_known_index':geometry,'proof_known_index':last,
            'proof_known_at_ms':bars[last].open_time+DAY,
            'profile_price':price,'origin_index':first,'kind':kind,
            'current_owner_and_own_role_verified':True,
            'historical_trading_availability_claimed':False,
        }
        original=event.get('own_geometry_reaction_confirmed_index',event.get('reaction_confirmed_index'))
        if original is not None:
            event['own_geometry_reaction_confirmed_index']=original
            event['own_geometry_reaction_confirmed_time']=time_of(bars[original])
            event['reaction_confirmed_index']=max(original,event['known_index'],last)
            event['reaction_confirmed_time']=time_of(bars[event['reaction_confirmed_index']])
        marked.append(index)
    result['independent_limit_clock_audit']={'permitted':bool(marked),
        'indices':marked,'proof_known_index':last,'role_scope_preserved':True,
        'strong_arrival_PN_held_side_route_unchanged':True}
    return result


def reaction_clock(bars, price, event, context, *, attribution=None):
    """Return separate geometric and available clocks for a verified marker.

    A single-bar rejection/incoming stop is observed on its own contact close.
    A later clean-hold or other structural context keeps its original clock;
    no future holding group is borrowed to make an earlier reaction qualify.
    """
    marker=event.get('independent_limit_reaction_clock')
    if not marker:
        return None
    known,geometry=marker.get('proof_known_index'),marker.get('market_contact_known_index')
    if (marker.get('schema')!='independent_limit_reaction_availability_v1'
            or not marker.get('current_owner_and_own_role_verified')
            or event.get('consumer_scope')!=SCOPE or not event.get('confirms_level')
            or event.get('entry_context_only') or event.get('contact_rule')!='close_wick'
            or marker.get('kind')!=event.get('kind') or not exact_price(marker.get('profile_price',-1),price)
            or type(known) is not int or type(geometry) is not int
            or not event['index']<=geometry<=known<len(bars)
            or marker.get('proof_known_at_ms')!=bars[known].open_time+DAY
            or event.get('known_index',-1)<known):
        return None
    context_known=context.get('known_index',event['known_index']) if context is not None else event['known_index']
    # The existing attribution consumer requires contact/context availability
    # on the contact bar. Do not use this new delayed-clock permission to bypass
    # a known competing-boundary chain which that consumer cannot yet evaluate.
    identity=(event['index']+getattr(attribution,'offset',0),price,event['kind'])
    matched=(getattr(attribution,'lookup',{}).get(identity) if attribution is not None else None)
    if matched and (event['known_index']>event['index']
                    or context is None or context_known>event['index']):
        refusal={'reason':'matched_breakout_attribution_does_not_support_delayed_clock',
                 'contact_index':event['index'],'proof_known_index':known,
                 'event_known_index':event['known_index'],'context_known_index':context_known,
                 'legacy_reaction_clock_preserved':True}
        if context is not None:
            context['independent_limit_reaction_clock_refusal']=refusal
        if isinstance(getattr(attribution,'refused',None),dict):
            attribution.refused[identity]=refusal
        return None
    geometry_context_known=context_known
    if (context is None or (context.get('basis') in ('rejection_tail','incoming_stop')
            and context_known==event['known_index'])):
        geometry_context_known=geometry
    return {'market_ready_index':max(geometry,geometry_context_known),
            'available_index':max(known,event['known_index'],context_known)}
