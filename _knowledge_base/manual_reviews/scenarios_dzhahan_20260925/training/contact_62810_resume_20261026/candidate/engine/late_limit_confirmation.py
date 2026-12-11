"""Proposal: exact late ordinary confirmations of an existing native limit.

This is a contact-certificate adapter, not a discovery or strength rule. A
foreign singleton LP1 stays in its owner's ledger. Only the individually
proved association is scoped for this already existing quote. The same-side
stopping group may complete at this contact; it is not backdated. No PN or
uninterrupted holding is required. Consumers must separately validate reaction
attribution before promoting any changed working selection.
"""
from copy import deepcopy
from . import level_structure as geometry
from .independent_mirror_certificate import (
    closed_params, own_geometry_params, _ordinary, _foreign_sources)
from .mirror_group_admission import scoped_contacts_params
from .level_evidence_strength import separated_stopping_group

DAY = 86_400_000
SCHEMA = 'late_ordinary_confirmation_of_existing_limit_v1'


def _matching(params, bars, price, index, kind, atr):
    return [tuple(c) for c in params.automatic_origin_exclusions
            if c[0] == bars[index].open_time and c[1] == kind
            and abs(c[2]-price) <= params.merge_atr*atr]


def _contexts(bars, profile, atrs, discovery_params):
    # Runtime import avoids a selector/import cycle in a future native adapter.
    from .level_selection import interaction_chopping, stopping_contexts
    chop = interaction_chopping(bars, profile['price'], profile['events'], atrs, discovery_params)
    contexts = stopping_contexts(bars, profile['price'], profile['events'],
        discovery_params, chop['runs'], origin_index=profile['bsu_index'])
    return chop, contexts


def certificate_for_contact(bars, profile, params, atrs, discovery_params, index):
    """Return (certificate, refusal); all witnesses are closed at `index`.

    Existing raw identity is the caller's input. The pre-contact native profile
    must already qualify as a limit. No final-profile qualification is reused.
    Prior ordinary stops are taken from the still-masked native prefix, not
    from a fully unmasked history. Only the proposed new endpoint gets scoped.
    """
    price, seed, kind = profile.get('price'), profile.get('bsu_index'), profile.get('kind')
    if (kind not in ('H', 'L') or type(seed) is not int or type(index) is not int
            or not 0 <= seed < index < len(bars) or len(atrs) != len(bars)
            or not isinstance(price, (int, float)) or price <= 0
            or not atrs[index] or atrs[index] <= 0):
        return None, 'invalid_identity_or_unclosed_contact'
    if profile.get('independent_mirror_formation'):
        return None, 'existing_mirror_certificate_uses_its_separate_route'
    if 'limit_level' not in profile.get('basis_tags', []):
        return None, 'not_an_existing_native_limit'
    if not geometry.exact_price(price, getattr(bars[seed], 'high' if kind == 'H' else 'low')):
        return None, 'technical_quote_identity_mismatch'
    matching = _matching(params, bars, price, index, kind, atrs[index])
    if not matching:
        return None, 'no_automatic_contact_constraint'
    prefix, pa = bars[:index+1], atrs[:index+1]
    pfx = closed_params(params, index+1)
    sources, refusal = _foreign_sources(prefix, index, price, kind, pfx, pa, geometry)
    if refusal:
        return None, refusal
    if not sources or any(s.get('role') != 'false_breakout' for s in sources):
        return None, 'only_individually_proved_singleton_foreign_LP1_supported'
    # This earlier qualification cannot use the endpoint it is authorizing.
    prior = geometry.level_profile(bars[:index], price, seed, kind,
        closed_params(params, index), atrs[:index])
    ready = prior.get('qualified_index')
    if (not prior.get('strong') or 'limit_level' not in prior.get('basis_tags', [])
            or type(ready) is not int or not seed <= ready < index
            or prior.get('qualified_time') != geometry.time_of(bars[ready])):
        return None, 'limit_not_natively_qualified_before_contact'
    prior_ordinary, _ = _ordinary(prior)
    prior_same = [e for e in prior_ordinary if e['kind'] == kind]
    if not any(e['index'] == seed for e in prior_same):
        return None, 'existing_technical_origin_not_native_ordinary'
    # Diagnostic geometry only supplies the proposed endpoint, never all votes.
    own = geometry.level_profile(prefix, price, seed, kind, own_geometry_params(pfx), pa)
    own_contacts, _ = _ordinary(own)
    contact = next((e for e in own_contacts if e['index'] == index and e['kind'] == kind), None)
    if contact is None:
        return None, 'contact_not_ordinary_on_own_closed_prefix'
    scoped = scoped_contacts_params(params, [contact], sources, price, bars)
    if any(c in {tuple(q) for q in scoped.automatic_origin_exclusions} for c in matching):
        return None, 'additional_current_owner_not_in_closed_proof'
    scoped_prefix = scoped_contacts_params(pfx, [contact], sources, price, prefix)
    fresh = geometry.level_profile(prefix, price, seed, kind, scoped_prefix, pa)
    fresh_contacts, _ = _ordinary(fresh)
    visible = {(e['index'], e['kind']):e for e in fresh_contacts}
    if (index, kind) not in visible:
        return None, 'scoped_endpoint_still_not_native_ordinary'
    chop, contexts = _contexts(prefix, fresh, pa, discovery_params)
    groups = []
    for earlier in prior_same:
        if (earlier['index'], kind) not in visible:
            continue
        pair = [visible[earlier['index'], kind], visible[index, kind]]
        group = separated_stopping_group(pair, contexts, price, params.precision_atr,
            chop['runs'], bars=prefix, events=fresh['events'])
        if group and index in group['indices'] and group['known_index'] <= index:
            groups.append(group)
    if not groups:
        return None, 'no_independently_stopping_same_side_pair_at_contact_close'
    group = min(groups, key=lambda g:(g['known_index'], g['indices']))
    # A newer own role/manual exclusion on any witness may guard the current
    # use even though its earlier certificate remains historically meaningful.
    current = geometry.level_profile(bars, price, seed, kind, scoped, atrs)
    now, _ = _ordinary(current)
    identities = {(e['index'], e['kind']) for e in now}
    if any((i, kind) not in identities for i in [seed, *group['indices']]):
        return None, 'current_own_or_manual_role_guards_a_witness'
    for i in [seed, *group['indices']]:
        if any(bars[i].open_time == c[0] and kind == c[1]
               and abs(c[2]-price) <= params.merge_atr*atrs[i]
               for c in params.excluded_contacts):
            return None, 'current_manual_constraint_on_witness'
    return dict(schema=SCHEMA, price=price,
        technical_price_endpoint=dict(index=seed,kind=kind,price=price,
            unique_author_BSU_claimed=False), contact=deepcopy(contact),
        prior_limit_qualification=dict(known_index=ready,
            known_at_ms=bars[ready].open_time+DAY, basis_tags=prior['basis_tags'],
            ordinary_indices=[e['index'] for e in prior_same],
            reconstructed_without_current_contact=True),
        same_side_group=deepcopy(group), known_index=index,
        known_at_ms=bars[index].open_time+DAY,
        foreign_context_evidence=deepcopy(sources),
        all_current_contact_owners_verified=True,
        same_side_group_existed_before_contact=False,
        creates_new_price_or_author_origin=False,
        numerical_strength_bonus=0, ordinary_role_only=True,
        reaction_attribution_requires_separate_review=True), None


def certify_later_limit_contacts(bars, profile, params, atrs, discovery_params):
    """Bounded inventory over LP1 endpoints for one existing raw profile."""
    price, seed, kind = profile.get('price'), profile.get('bsu_index'), profile.get('kind')
    if (type(seed) is not int or kind not in ('H','L') or not isinstance(price,(int,float))
            or 'limit_level' not in profile.get('basis_tags', [])
            or profile.get('independent_mirror_formation')):
        return {'certificates': [], 'refusals': [], 'screened_contacts': []}
    present = {(e['index'],e['kind']) for e in profile.get('events',[]) if e.get('confirms_level')}
    indices = set()
    for source in params.automatic_origin_events:
        i = source.get('index')
        if (source.get('role') != 'false_breakout' or source.get('kind') != kind
                or type(i) is not int or not seed < i < len(bars)
                or (i,kind) in present or not atrs[i]):
            continue
        b=bars[i];wick=getattr(b,'high' if kind=='H' else 'low');sign=1 if kind=='H' else -1
        if (abs(wick-price) <= min(params.touch_atr*atrs[i],params.touch_price_fraction*price)
                and sign*(b.open-price) <= 0 and sign*(b.close-price) <= 0):
            indices.add(i)
    certificates=[];refusals=[]
    for i in sorted(indices):
        cert, refusal=certificate_for_contact(bars,profile,params,atrs,discovery_params,i)
        if cert is not None:certificates.append(cert)
        else:refusals.append(dict(index=i,kind=kind,reason=refusal))
    return dict(certificates=certificates,refusals=refusals,screened_contacts=sorted(indices))


def params_for_profile(params, profile, bars):
    """Replay stored exact scopes with current-owner and basic clock checks.

    Native integration should invoke certificate generation/verification before
    this transport adapter. This is not authentication of caller-forged proofs.
    It deliberately does not alter independent PN parents or manual exclusions.
    """
    result=params
    for cert in profile.get('later_limit_contact_certificates', []):
        if not isinstance(cert,dict) or cert.get('schema') != SCHEMA:continue
        contact=cert.get('contact',{});endpoint=cert.get('technical_price_endpoint',{})
        known=cert.get('known_index');prior=cert.get('prior_limit_qualification',{})
        group=cert.get('same_side_group',{})
        if (type(known) is not int or not 0 <= known < len(bars)
                or cert.get('known_at_ms') != bars[known].open_time+DAY
                or not geometry.exact_price(cert.get('price',-1),profile['price'])
                or endpoint.get('index') != profile['bsu_index'] or endpoint.get('kind') != profile['kind']
                or contact.get('index') != known or contact.get('known_index') != known
                or contact.get('kind') != profile['kind'] or contact.get('confirms_level') is not True
                or contact.get('entry_context_only') or contact.get('role') not in ('touch','near_touch')
                or contact.get('contact_rule') != 'close_wick'
                or type(prior.get('known_index')) is not int or not 0 <= prior['known_index'] < known
                or prior.get('known_at_ms') != bars[prior['known_index']].open_time+DAY
                or group.get('known_index') != known or known not in group.get('indices',[])):
            continue
        result=scoped_contacts_params(result,[contact],cert.get('foreign_context_evidence',[]),profile['price'],bars)
    return result


def rebuild_profile(bars, profile, params, atrs, discovery_params):
    """Proposal adapter; caller must handle cross-profile channel recomputation.

    Returns (profile, audit). No changes when there is no certificate. Original
    nongeometry metadata and channel evidence are retained for inspection; the
    explicit channel-context flag prevents presenting that as a fresh channel
    recomputation. No raw quote is added and no score/selection is calculated.
    """
    audit=certify_later_limit_contacts(bars,profile,params,atrs,discovery_params)
    if not audit['certificates']:return deepcopy(profile),audit
    result=deepcopy(profile)
    result['later_limit_contact_certificates']=audit['certificates']
    scoped=params_for_profile(params,result,bars)
    native=geometry.level_profile(bars,profile['price'],profile['bsu_index'],profile['kind'],scoped,atrs)
    channels=deepcopy(profile.get('channels',[]))
    result.update(native);result['channels']=channels
    result['late_limit_confirmation_scope']=dict(
        schema='existing_limit_late_contact_scoping_v1',
        foreign_owner_events_retained_in_certificates=True,
        prior_profile_events=deepcopy(profile['events']),
        original_qualification_known_index=profile.get('qualified_index'),
        structural_admission_unchanged=True,new_price_admitted=False,
        channel_context_requires_recomputation=True,
        numeric_bonus_added=0,reaction_attribution_review_required=True)
    return result,audit
