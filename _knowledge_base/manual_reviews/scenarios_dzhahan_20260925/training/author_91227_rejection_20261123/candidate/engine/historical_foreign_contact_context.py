"""Typed read-only full-PN owner associations for native ordinary contacts.

No role, mask, origin, score, selection or author label is changed. Global
coordinates deliberately use *_ordinal names: native rebase_bar_indices must
never shift them. Only contact.index is a rebasable native input coordinate.
The ledger conditions a CURRENT retained resolution on saved causal clocks;
it is not an earliest historical discovery/working-selection replay.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
from math import isfinite

DAY = 86400000
ROLES = {'false_breakout', 'false_breakout_two_bar', 'chop'}


def _get(bar, key):
    return bar[key] if isinstance(bar, dict) else getattr(bar, key)


def _open(bar):
    if isinstance(bar, dict):
        return int(bar['open_time_ms'] if 'open_time_ms' in bar else bar['open_time'])
    return int(getattr(bar, 'open_time_ms', getattr(bar, 'open_time', None)))


def _time(value):
    try:
        return int(datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()*1000)
    except (AttributeError,TypeError,ValueError,OverflowError):
        return None


def _integer(value):
    return type(value) is int


def _number(value):
    return type(value) in (float, int) and isfinite(value)


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def build_foreign_role_ledger(*, full_bars, local_bars, offset, resolution, as_of_ms, profiles):
    """Return associations/refusals/inventory without mutating any argument.

    profiles is an iterable of native structure dictionaries (local indices).
    All exact owners are kept, including owners inside the working window.
    Records whose role was known only after the subject contact close are
    explicitly refused; in LP2 this distinguishes the first and return bars.
    """
    if (not _integer(offset) or offset < 0 or not _integer(as_of_ms)
            or offset+len(local_bars)>len(full_bars)):
        raise ValueError('invalid_working_window')
    for i, bar in enumerate(local_bars):
        full=full_bars[offset+i]
        if _open(bar)!=_open(full) or any(_get(bar,k)!=_get(full,k) for k in ('open','high','low','close')):
            raise ValueError('working_window_bar_identity_mismatch')
    times=[_open(b) for b in full_bars]
    if any(b<=a or (b-a)%DAY for a,b in zip(times,times[1:])):
        raise ValueError('non_daily_or_unordered_full_history')
    if not isinstance(resolution,dict) or not isinstance(resolution.get('retained_origins'),list) or not isinstance(resolution.get('events'),list):
        raise ValueError('full_retained_resolution_required')
    if resolution.get('blocked_external_late_reclassification') is not False:
        raise ValueError('unresolved_full_PN_resolution')
    if not _integer(resolution.get('as_of_ms')):
        raise ValueError('full_PN_resolution_cutoff_required')
    parents={}
    for parent in resolution['retained_origins']:
        key=(parent.get('index'),parent.get('kind'),parent.get('price'))
        parents.setdefault(key,[]).append(parent)
    by_contact={}
    malformed_source_events=[]
    for ordinal,event in enumerate(resolution['events']):
        contacts=event.get('suppressed_contacts')
        if not isinstance(contacts,list):
            malformed_source_events.append(dict(source_event_ordinal=ordinal,reason='missing_suppressed_contacts'))
            continue
        for contact in contacts:
            i=contact.get('index');kind=contact.get('kind')
            if not _integer(i) or kind not in ('H','L'):
                malformed_source_events.append(dict(source_event_ordinal=ordinal,reason='malformed_suppressed_contact_identity'))
                continue
            by_contact.setdefault((i,kind),[]).append((ordinal,event,contact))
    def ready(i):return _integer(i) and 0<=i<len(full_bars)
    def quote(i,kind):return _get(full_bars[i],'high' if kind=='H' else 'low')
    def validate(event, suppressed, subject):
        i=subject['full_bar_ordinal'];kind=subject['kind'];close=times[i]+DAY
        oi=event.get('origin_index');ok=event.get('origin_kind');price=event.get('origin_price')
        matches=parents.get((oi,ok,price),[])
        if len(matches)!=1:return None,'orphan_or_ambiguous_retained_parent'
        parent=matches[0];pk=parent.get('known_index');ek=event.get('known_index');ei=event.get('index')
        if not ready(oi) or ok not in ('H','L') or not _number(price) or quote(oi,ok)!=price:
            return None,'parent_OHLC_identity_mismatch'
        if not ready(pk) or pk<oi or parent.get('known_at_ms')!=times[pk]+DAY:
            return None,'invalid_parent_known_clock'
        if _time(parent['time'])!=times[oi] or event.get('origin_time')!=parent['time']:
            return None,'parent_time_identity_mismatch'
        if event.get('origin_known_index')!=pk or event.get('origin_known_at_ms')!=times[pk]+DAY:
            return None,'event_parent_clock_mismatch'
        if not ready(ei) or not ready(ek) or ei>ek or pk>=ei:
            return None,'parent_not_independently_known_before_event'
        if (parent.get('PN',{}).get('confirmed') is not True or parent.get('PN_known_at_ms')!=times[oi]+DAY
                or parent.get('lineage_status')!='retained_within_PN_subset'):
            return None,'unverified_parent_PN_origin'
        proof=parent.get('evidence') or {};confirmation=proof.get('confirmation') or {}
        ci=confirmation.get('index');ck=confirmation.get('known_index');side=confirmation.get('kind')
        if (not ready(ci) or not ready(ck) or not oi<ci<=ck<=pk or side not in ('H','L')
                or confirmation.get('price')!=quote(ci,side) or confirmation.get('role') not in ('touch','near_touch')
                or confirmation.get('known_at_ms')!=times[ck]+DAY or _time(confirmation['time'])!=times[ci]):
            return None,'invalid_parent_ordinary_confirmation'
        if proof.get('context_completion_known_index')!=pk:
            return None,'parent_context_completion_clock_mismatch'
        deferred=proof.get('contact_LP2_resolution_deferred')
        if type(deferred) is not bool or (deferred and not (pk>ck and proof.get('reconsideration_retimed') is True)):
            return None,'unresolved_parent_confirmation_LP2_context'
        prefix=proof.get('prefix_checks') or []
        if not any(_integer(x.get('closed_count')) and ck+1<=x['closed_count']<=pk+1
                   and x.get('cutoff_ms')==times[x['closed_count']-1]+DAY and x.get('contact_found') is True for x in prefix):
            return None,'missing_parent_closed_prefix_proof'
        inds=event.get('indices')
        if (event.get('role') not in ROLES or event.get('kind')!=kind
                or not isinstance(inds,list) or not inds or len(set(inds))!=len(inds)
                or any(not ready(j) or j>ek for j in inds) or ei!=min(inds) or i not in inds):
            return None,'invalid_foreign_event_shape'
        if any(event.get(k,inds)!=inds for k in ('participating_indices','event_indices')):
            return None,'inconsistent_foreign_participants'
        if (event.get('known_at_ms')!=times[ek]+DAY or _time(event['known_time'])!=times[ek]
                or _time(event['time'])!=times[ei]):
            return None,'invalid_foreign_event_clock'
        if times[ek]+DAY>min(as_of_ms,resolution['as_of_ms']) or times[ek]+DAY>close:
            return None,'foreign_role_not_known_by_contact_close_or_asof'
        if (suppressed.get('price')!=quote(i,kind) or suppressed.get('timestamp')!=times[i]
                or _time(suppressed['time'])!=times[i] or subject['observed_price']!=quote(i,kind)):
            return None,'suppressed_contact_OHLC_time_mismatch'
        if event['role']=='false_breakout_two_bar' and (len(inds)!=2 or inds[1]!=inds[0]+1 or event.get('return_index')!=inds[1] or ek!=inds[1]):
            return None,'invalid_LP2_return_clock'
        owner=dict(full_parent_ordinal=oi,kind=ok,price=price,open_time_ms=times[oi],
            full_known_ordinal=pk,known_at_ms=times[pk]+DAY,
            window_relation='prewindow' if oi<offset else 'within_working_window',
            lineage_node_id=parent.get('lineage_node_id'),
            proof=dict(basis=proof.get('basis'),full_confirmation_ordinal=ci,
                full_confirmation_known_ordinal=ck,known_at_ms=times[ck]+DAY,
                observed_price=confirmation['price'],kind=side,role=confirmation['role'],
                closed_prefix_proof_present=True),
            author_working_selection_claimed=False)
        typed_event=dict(role=event['role'],kind=kind,full_bar_ordinal=ei,full_bar_ordinals=list(inds),
            full_known_ordinal=ek,known_at_ms=times[ek]+DAY,open_time_ms=times[ei],
            full_return_ordinal=event.get('return_index'),context_source=event.get('context_source'))
        return dict(owner=owner,event=typed_event),None
    associations=[];refusals=list(malformed_source_events);seen=set();ordinary_count=0;empty_profiles=0
    for profile in profiles:
        if not profile:
            empty_profiles+=1
            continue
        pp=profile.get('price');origin=profile.get('bsu_index');pkind=profile.get('kind')
        if not _number(pp) or not _integer(origin) or not 0<=origin<len(local_bars) or pkind not in ('H','L'):
            refusals.append(dict(reason='invalid_native_profile_identity'));continue
        if pp!=quote(offset+origin,pkind) or _time(profile.get('bsu_time'))!=times[offset+origin]:
            refusals.append(dict(profile_price=pp,reason='native_profile_origin_OHLC_time_mismatch'));continue
        for contact in profile.get('events',[]):
            if not contact.get('confirms_level') or contact.get('entry_context_only'):continue
            ci=contact.get('index');kind=contact.get('kind');known=contact.get('known_index')
            if not _integer(ci) or not 0<=ci<len(local_bars) or kind not in ('H','L'):
                refusals.append(dict(profile_price=pp,reason='invalid_native_contact_identity'));continue
            gi=offset+ci;ordinary_count+=1
            subject=dict(index=ci,index_semantics='native_sequence_rebasable',full_bar_ordinal=gi,
                kind=kind,observed_price=contact.get('price'),open_time_ms=times[gi],
                closed_at_ms=times[gi]+DAY,ordinary_role=contact.get('role'),
                relation_to_technical_origin=('technical_origin' if ci==origin and kind==pkind else
                    'later_contact' if ci>origin else 'earlier_or_opposite_contact'),
                author_unique_BSU_claimed=False)
            ref=dict(profile_price=pp,profile_full_origin_ordinal=origin+offset,profile_kind=pkind,contact=subject)
            if (not _integer(known) or not ci<=known<len(local_bars) or times[offset+known]+DAY>as_of_ms
                    or times[gi]+DAY>as_of_ms or contact.get('role') not in ('touch','near_touch')
                    or contact.get('price')!=quote(gi,kind) or _time(contact.get('time'))!=times[gi]):
                refusals.append({**ref,'reason':'native_contact_not_closed_or_identity_invalid'});continue
            subject['full_native_known_ordinal']=offset+known
            subject['native_known_at_ms']=times[offset+known]+DAY
            subject['native_contact_role_known_by_contact_close']=known==ci
            subject['historical_profile_availability_established']=False
            for event_ordinal,event,suppressed in by_contact.get((gi,kind),[]):
                try:typed,reason=validate(event,suppressed,subject)
                except (KeyError,TypeError,ValueError,OverflowError):typed,reason=None,'malformed_source_proof'
                if reason:
                    refusals.append({**ref,'source_event_ordinal':event_ordinal,'reason':reason});continue
                key=_hash([pp,origin,pkind,gi,kind,typed])
                if key in seen:continue
                seen.add(key)
                associations.append({**ref,**typed,'association_id':key,
                    'known_at_ms':typed['event']['known_at_ms'],
                    'known_clock_scope':'foreign_role_only; native_admission_clock_is_separate',
                    'owner_relationship':'same_quote_other_foundation' if typed['owner']['price']==pp else 'foreign_quote',
                    'association_role':'ordinary_own_contact_with_separate_foreign_PN_context',
                    'ordinary_role_changed':False,'strength_change_authorized':False,'origin_veto_authorized':False})
    associations.sort(key=lambda a:(a['profile_price'],a['contact']['full_bar_ordinal'],a['contact']['kind'],a['association_id']))
    return dict(schema='full_PN_foreign_contact_association_audit_v1',associations=associations,refusals=refusals,
        inventory=dict(profile_count=len(profiles),ordinary_contacts_examined=ordinary_count,
            unstructured_profiles_preserved_without_annotation=empty_profiles,
            association_count=len(associations),matching_profiles=len({a['profile_price'] for a in associations}),
            distinct_contacts=len({(a['contact']['full_bar_ordinal'],a['contact']['kind']) for a in associations}),
            distinct_parents=len({(a['owner']['full_parent_ordinal'],a['owner']['kind']) for a in associations}),
            profiles_with_prewindow_associations=len({a['profile_price'] for a in associations if a['owner']['window_relation']=='prewindow'}),
            associations_by_parent_scope=dict(Counter(a['owner']['window_relation'] for a in associations)),
            refusals_by_reason=dict(Counter(a['reason'] for a in refusals))),
        scope=dict(as_of_ms=as_of_ms,working_window_offset=offset,full_bar_count=len(full_bars),
            local_bar_count=len(local_bars),all_exact_fullPN_owners_preserved=True,
            full_namespace_coordinate_keys='*_ordinal / *_ordinals; never native *_index',
            only_contact_index_is_native_rebasable=True,
            input_resolution_as_of_ms=resolution.get('as_of_ms'),
            conditional_prefix_evidence_using_current_retained_ledger=True,
            earliest_historical_engine_availability_claimed=False,
            source_scope_complete_for_all_foundation_types=False,
            manual_constraints_or_existing_roles_overridden=False,
            ordinary_mask_changed=False,origin_veto_changed=False,score_changed=False,
            author_labels_used=False))


def context_for_profile(ledger, profile):
    """Copy a profile's diagnostic context, including refused owner proofs.

    The caller may store this under structure['historical_foreign_contact_context'].
    This helper neither attaches it nor changes any source or native object.
    """
    from copy import deepcopy
    price=profile.get('price');ordinal=profile.get('bsu_index')
    if not _integer(ordinal):
        return None
    ordinal+=ledger['scope']['working_window_offset']
    def matches(row):
        return row.get('profile_price')==price and row.get('profile_full_origin_ordinal')==ordinal and row.get('profile_kind')==profile.get('kind')
    return deepcopy(dict(schema='native_profile_fullPN_contact_context_v1',
        scope=ledger['scope'],associations=[r for r in ledger['associations'] if matches(r)],
        refusals=[r for r in ledger['refusals'] if matches(r)],
        unassigned_source_refusals=[r for r in ledger['refusals'] if 'profile_price' not in r],
        strength_change_authorized=False,ordinary_role_changed=False,origin_veto_authorized=False))
