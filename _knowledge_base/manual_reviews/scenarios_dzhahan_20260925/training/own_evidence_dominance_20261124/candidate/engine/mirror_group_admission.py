"""Typed mirror existence admission, separate from ordinary reaction strength.

Only validated pair endpoints and independently prefix-proved later ordinary
endpoints are scoped in this price's native profile. Other foreign constraints,
manual exclusions and PN owners survive. The diagnostic own profile enumerates
proof candidates and qualitative observations; it is never scored wholesale.
"""
from copy import deepcopy
from dataclasses import replace
from . import level_structure as geometry
from .independent_mirror_certificate import (discover_independent_mirrors,
    closed_params, own_geometry_params, _ordinary, _foreign_sources)
from .mirror_confirmation_evidence import existing_level_confirmation_evidence

DAY = 86_400_000

def mirror_group_reinforcement(bars, profile, details):
    """Existing separated stops plus a later ordinary reaction support a group.

    This qualifies only the hard weak-interior check. It supplies no score,
    removes no channel penalty, and needs neither an own LP nor a strong sole
    formative endpoint. Existing group construction owns numerical criteria.
    """
    cert=known_formation(profile,bars)
    evidence=details.get('origin_evidence',{})
    if (cert is None or not evidence.get('mirror_group_current_pair_available')
            or evidence.get('independent_mirror_group_admission')!=cert):return None
    group=evidence.get('separated_stopping_group')
    if not group or not group.get('independent_stopping_contexts_verified'):return None
    kind=group.get('kind');indices=group.get('indices',[]);ready=cert['formation_group']['known_index']
    valid=lambda i:type(i) is int and 0<=i<len(bars)
    if kind not in ('H','L') or not indices or not valid(group.get('known_index')):return None
    forbidden={(j,e['kind']) for e in profile['events'] if e.get('entry_context_only') or e.get('role')=='chop'
               for j in e.get('indices',[e['index']])}
    ordinary={(e['index'],e['kind']):e for e in profile['events']
              if e.get('confirms_level') and not e.get('entry_context_only')
              and e.get('role') in ('touch','near_touch')}
    contexts={(c['index'],c['kind']):c for c in details.get('stopping_contacts',[])}
    clocks=[ready,group['known_index']]
    for i in indices:
        event=ordinary.get((i,kind));context=contexts.get((i,kind),{})
        if (not valid(i) or (i,kind) in forbidden or event is None
                or not valid(event.get('known_index')) or event['known_index']<i
                or context.get('basis') not in ('rejection_tail','incoming_stop','clean_hold')
                or context.get('formation_chop') or context.get('continuation_context')
                or not valid(context.get('known_index')) or context['known_index']<i):return None
        clocks.extend((event['known_index'],context['known_index']))
    witnesses=[]
    for episode in details.get('reaction_episodes',[]):
        reaction=episode.get('best',{});i=reaction.get('index');k=reaction.get('known_index')
        if (i not in indices or reaction.get('kind')!=kind or i<=ready
                or not valid(k) or k<max(clocks) or k<i):continue
        witnesses.append(dict(schema='independent_mirror_group_reinforced_by_separated_ordinary_stops_v1',
            price=profile['price'],formation_known_index=ready,group_indices=list(indices),kind=kind,
            reaction_index=i,reaction_known_index=k,known_index=max(*clocks,k),
            unique_strong_formative_bar_required=False,own_LP_required=False,
            independent_ordinary_reaction=reaction,channel_penalty_preserved=True,
            numeric_strength_bonus=0,scope='hard_channel_interior_rejection_only',
            engineering_conjunction=True))
    return min(witnesses,key=lambda w:(w['known_index'],w['reaction_index'])) if witnesses else None

def known_formation(profile, bars):
    cert = profile.get('independent_mirror_formation')
    if not cert or not bars:
        return None
    endpoint = cert['technical_price_endpoint']
    group = cert['formation_group']
    known = group['known_index']
    if (cert.get('existence_admission') is not True
            or not geometry.exact_price(cert['price'], profile['price'])
            or endpoint['index'] != profile['bsu_index']
            or type(known) is not int or not 0 <= known < len(bars)
            or group['known_at_ms'] != bars[known].open_time+DAY
            or group['known_at_ms'] > bars[-1].open_time+DAY):
        return None
    return cert

def scoped_contacts_params(params, contacts, proved, price, bars):
    """Scope only exact pair constraints with every current owner certified.

    The contextual-role producer must receive the same scoped event view;
    original events remain unchanged in the certificate and discovery audit.
    Orphans, additional owners and owners changed since proof stay guarded.
    """
    def key(contact): return contact['timestamp'], contact['kind'], contact['price']
    def allowed(constraint):
        if not any(constraint[0] == bars[e['index']].open_time
                   and constraint[1] == e['kind']
                   and abs(constraint[2]-price) <= params.merge_atr*e['atr']
                   for e in contacts): return False
        owners = [e for e in params.automatic_origin_events
                  if tuple(constraint) in {key(c) for c in e.get('suppressed_contacts', [])}]
        return bool(owners) and all(e in proved for e in owners)
    removed = {tuple(c) for c in params.automatic_origin_exclusions if allowed(c)}
    retained = tuple(e for e in params.automatic_origin_events
                     if not (e in proved and e.get('suppressed_contacts')
                             and all(key(c) in removed for c in e['suppressed_contacts'])))
    return replace(params, automatic_origin_events=retained,
                   automatic_origin_exclusions=tuple(c for c in params.automatic_origin_exclusions
                                                     if tuple(c) not in removed))

def pair_params(params, certificate, bars):
    from .delayed_mirror_lp2 import SCHEMA, scoped_pair_params
    if certificate.get('schema') == SCHEMA:
        return scoped_pair_params(params, certificate, bars, geometry)
    return scoped_contacts_params(params, certificate['formation_group']['contacts'],
        certificate['foreign_context_evidence'], certificate['price'], bars)

def params_for_profile(params, profile, bars):
    from .independent_limit_foundation import params_for_profile as limit_params
    cert = known_formation(profile, bars)
    if cert is None:
        return limit_params(params, profile, bars)
    scoped = pair_params(params, cert, bars)
    for proof in profile.get('later_ordinary_contact_certificates', []):
        contact = proof['contact']; known = proof['known_index']
        if (type(known) is not int or not cert['formation_group']['known_index'] < known < len(bars)
                or proof['known_at_ms'] != bars[known].open_time+DAY
                or contact['index'] != known or contact['known_index'] != known):
            continue
        scoped = scoped_contacts_params(scoped, [contact], proof['foreign_context_evidence'],cert['price'],bars)
    return scoped

def later_ordinary_proofs(bars, params, atrs, certificate, own):
    """Individually prove later own contacts, never promote an own LP role.

    Price is conditioned on the already certified formation. A fresh closed
    prefix validates every later endpoint; a current additional owner still
    blocks scoping. Qualitative LP observations do not enter this function.
    """
    price=certificate['price'];ready=certificate['formation_group']['known_index']
    proofs=[];refusals=[]
    ordinary,_=_ordinary(own)
    endpoint=certificate['technical_price_endpoint']
    for contact in ordinary:
        i=contact['index'];kind=contact['kind']
        if i <= ready:continue
        matching=[c for c in params.automatic_origin_exclusions if c[0]==bars[i].open_time
                  and c[1]==kind and abs(c[2]-price)<=params.merge_atr*contact['atr']]
        if not matching:continue
        prefix=bars[:i+1];pfx=closed_params(params,i+1)
        fresh=geometry.level_profile(prefix,price,endpoint['index'],endpoint['kind'],
                                     own_geometry_params(pfx),atrs[:i+1])
        observed,_=_ordinary(fresh)
        current=next((e for e in observed if e['index']==i and e['kind']==kind),None)
        if current is None:
            refusals.append(dict(index=i,kind=kind,reason='not_ordinary_on_own_closed_prefix'));continue
        sources,reason=_foreign_sources(prefix,i,price,kind,pfx,atrs[:i+1],geometry)
        if sources is None:
            refusals.append(dict(index=i,kind=kind,reason=reason));continue
        trial=scoped_contacts_params(params,[current],sources,price,bars)
        if any(tuple(c) in {tuple(q) for q in trial.automatic_origin_exclusions} for c in matching):
            refusals.append(dict(index=i,kind=kind,reason='additional_current_owner_not_in_closed_proof'));continue
        proofs.append(dict(schema='ordinary_confirmation_after_mirror_group_v1',
            price=price,contact=deepcopy(current),known_index=i,known_at_ms=bars[i].open_time+DAY,
            prior_formation_known_index=ready,foreign_context_evidence=deepcopy(sources),
            ordinary_on_own_closed_prefix=True,ordinary_strength_uses_existing_formula=True,
            creates_new_formation=False,own_LP_converted_to_ordinary=False,numeric_bonus_added=0))
    return proofs,refusals

def discover_mirror_groups(bars, params, atrs, *, existing_prices):
    inventory = discover_independent_mirrors(bars, params, atrs,
        existing_prices=existing_prices, geometry=geometry)
    profiles = []
    for cert in inventory['certificates']:
        endpoint = cert['technical_price_endpoint']
        ready = cert['formation_group']['known_index']
        scoped = pair_params(params, cert, bars)
        profile = geometry.level_profile(bars, cert['price'], endpoint['index'],
                                         endpoint['kind'], scoped, atrs)
        own = inventory['profiles_by_price'][str(cert['price'])]
        identities = {(e['index'], e['kind']) for e in cert['formation_group']['contacts']}
        present = {(e['index'],e['kind']) for e in profile['events']
                   if e.get('confirms_level') and not e.get('entry_context_only')}
        # A later owner can add a current guard after the historical formation.
        # Keep that role; existence does not authorize present ordinary credit.
        profile['mirror_pair_current_ordinary_scope'] = dict(
            all_endpoints_ordinary=identities <= present,
            guarded_endpoints=[dict(index=i,kind=k) for i,k in sorted(identities-present)],
            later_foreign_roles_preserved=True)
        scope_status=profile['mirror_pair_current_ordinary_scope']
        later,refusals=(later_ordinary_proofs(bars,params,atrs,cert,own)
                        if scope_status['all_endpoints_ordinary'] else
                        ([],[dict(reason='current_formation_pair_is_guarded')]))
        if later:
            for proof in later:
                scoped=scoped_contacts_params(scoped,[proof['contact']],
                    proof['foreign_context_evidence'],cert['price'],bars)
            profile=geometry.level_profile(bars,cert['price'],endpoint['index'],endpoint['kind'],scoped,atrs)
        profile['mirror_pair_current_ordinary_scope']=scope_status
        profile['later_ordinary_contact_certificates']=later
        profile['later_ordinary_scoping_refusals']=refusals
        for event in profile['events']:
            if event.get('confirms_level'):
                event['own_geometry_known_index'] = event['known_index']
                event['known_index'] = max(event['known_index'], ready)
                event['known_time'] = geometry.time_of(bars[event['known_index']])
                event['consumer_scope'] = 'independent_mirror_pair_only_after_complete_formation'
                if event.get('reaction_confirmed_index') is not None:
                    event['own_geometry_reaction_confirmed_index'] = event['reaction_confirmed_index']
                    event['reaction_confirmed_index'] = max(event['reaction_confirmed_index'], ready)
                    event['reaction_confirmed_time'] = geometry.time_of(bars[event['reaction_confirmed_index']])
        # Native sub-proofs retain their geometric bars but cannot supply a
        # positive availability clock earlier than this admitted price group.
        for name in ('clean_limit_group','precise_mirror','reinforced_round_origin'):
            proof = profile.get(name)
            if isinstance(proof, dict) and type(proof.get('known_index')) is int:
                proof['own_geometry_known_index'] = proof['known_index']
                proof['known_index'] = max(proof['known_index'], ready)
        if profile.get('qualified_index') is not None:
            profile['qualified_index'] = max(profile['qualified_index'], ready)
            profile['qualified_time'] = geometry.time_of(bars[profile['qualified_index']])
        profile['independent_mirror_formation'] = deepcopy(cert)
        profile['existence_known_index'] = ready
        profile['existence_known_at_ms'] = cert['formation_group']['known_at_ms']
        profile['technical_price_endpoint_is_not_unique_author_BSU'] = True
        profile['foreign_context_scope'] = 'pair_and_individually_proved_later_ordinary_endpoints_other_exclusions_preserved'
        profile['postformation_confirmations'] = existing_level_confirmation_evidence(
            bars, cert, own, as_of_ms=bars[-1].open_time+DAY)
        profiles.append(profile)
    return profiles
