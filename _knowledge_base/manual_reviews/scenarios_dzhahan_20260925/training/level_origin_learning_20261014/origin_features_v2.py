"""Scale-free, current-closed-snapshot origin evidence; no author labels here.

This module does not claim earliest historical availability. Aggregate reaction
evidence must be rebuilt from the relevant prefix for an earlier decision.
No raw price, date, candidate ID, selection decision, legacy score or source text
is supplied to the learned scorer. Metadata stays outside the feature vector.
"""
from math import isfinite, log1p

FEATURES=(
    'origin_range_atr','origin_arriving_body_atr','origin_departing_body_atr',
    'origin_rejection_tail_atr','origin_pn','origin_ordinary_contact',
    'origin_incoming_stop','origin_rejection_stop','origin_held_stop',
    'origin_departure_atr','origin_departure_efficiency',
    'confirmed_inflection','reinforced_round_origin','held_limit_group',
    'ordinary_contacts','historical_stops_before','historical_stops_after',
    'historical_arriving_body_max_atr','historical_departing_body_max_atr',
    'historical_reaction_episodes','historical_reaction_max_atr',
    'mirror_contacts','contact_precision','interaction_chop_fraction',
)

def compress(value):
    value=float(value)
    if not isfinite(value) or value < 0:
        raise ValueError('nonfinite_or_negative_feature')
    return value/(1.0+value)

def _number(value):
    value=float(value)
    if not isfinite(value):raise ValueError('nonfinite_feature')
    return value

def extract(bars, level, detail, *, audit_index_offset=0):
    """Bars/profile indices are local; audit evidence uses explicit offset.

    Callers must already enforce closed bars and bind profile to this snapshot.
    LP/chop participants do not supply positive contact/body/reaction evidence.
    A binary presence flag describes observed evidence, not author approval.
    """
    if type(audit_index_offset) is not int or audit_index_offset<0:
        raise ValueError('invalid_audit_offset')
    if (float(level['price']),level['bsu_time']) != (float(detail['price']),detail['bsu_time']):
        raise ValueError('origin_identity_mismatch')
    profile=level['structure']; index=level['bsu_index']; price=float(level['price'])
    if not 0<=index<len(bars):raise ValueError('invalid_origin_index')
    if detail['bsu_index']-audit_index_offset != index:
        raise ValueError('audit_origin_index_mismatch')
    atr=_number(profile['atr_at_bsu'])
    if atr<=0:raise ValueError('missing_prior_author_atr')
    own_bar=bars[index];kind=profile['kind'];sign=1 if kind=='H' else -1
    if kind not in ('H','L'):raise ValueError('invalid_origin_side')
    wick=own_bar.high if kind=='H' else own_bar.low
    if float(wick)!=price:raise ValueError('origin_not_exact_observed_wick')
    events=profile['events']
    forbidden={j for e in events if e.get('entry_context_only') or e.get('role')=='chop'
               for j in e.get('indices',[e['index']])}
    contacts=[e for e in events if e.get('confirms_level') and e['index'] not in forbidden]
    contexts={}
    for c in detail['stopping_contacts']:
        i=c['index']-audit_index_offset;known=c['known_index']-audit_index_offset
        if not 0<=i<len(bars) or not 0<=known<len(bars):
            raise ValueError('context_outside_closed_snapshot')
        contexts[i,c['kind']]=c
    ordinary=[e for e in contacts if contexts.get((e['index'],e['kind']),{}).get('basis')]
    own=next((e for e in contacts if e['index']==index and e['kind']==kind),None)
    context=contexts.get((index,kind),{}) if own else {}
    old=[e for e in ordinary if e['index']!=index]
    arriving=[];departing=[]
    for e in old:
        i=e['index'];a=_number(e['atr'])
        if not 0<=i<len(bars) or a<=0:raise ValueError('invalid_ordinary_contact')
        signed=(1 if e['kind']=='H' else -1)*(bars[i].close-bars[i].open)/a
        arriving.append(max(0,signed));departing.append(max(0,-signed))
    own_reactions=[];other_reactions=[]
    for own_only,episode in (
            [(True,e) for e in detail['origin_evidence']['own_reactions']]
            + [(False,e) for e in detail['reaction_episodes']]):
        best=episode['best'];i=best['index']-audit_index_offset
        known=best['known_index']-audit_index_offset
        if not 0<=i<len(bars) or not i<=known<len(bars):
            raise ValueError('reaction_outside_closed_snapshot')
        if i in forbidden:continue
        if not any(e['index']==i and e['kind']==best['kind'] for e in ordinary):continue
        if own_only and i!=index:raise ValueError('own_reaction_from_other_origin')
        if not own_only and i==index:continue
        target=own_reactions if own_only else other_reactions
        target.append(best)
    from qualified_candidate.pn import paranormal_observation
    pn=paranormal_observation(bars,index,interval_ms=86_400_000)
    body=sign*(own_bar.close-own_bar.open)/atr
    tail=(own_bar.high-max(own_bar.open,own_bar.close) if kind=='H'
          else min(own_bar.open,own_bar.close)-own_bar.low)/atr
    group=detail['origin_evidence'].get('dense_group')
    # The corrected dense-group proof verifies uninterrupted holding. A mere
    # profile.clean_limit_group can have different chronological requirements.
    group_valid=bool(group and group.get('held_side_verified') and
                     detail['bsu_index'] in group['indices'])
    distances=[abs(e['price']-price)/e['atr'] for e in contacts if e.get('atr',0)>0]
    vals={
        'origin_range_atr':compress((own_bar.high-own_bar.low)/atr),
        'origin_arriving_body_atr':compress(max(0,body)),
        'origin_departing_body_atr':compress(max(0,-body)),
        'origin_rejection_tail_atr':compress(max(0,tail)),
        'origin_pn':float(pn['confirmed'] is True),
        'origin_ordinary_contact':float(own is not None),
        'origin_incoming_stop':float(context.get('basis')=='incoming_stop'),
        'origin_rejection_stop':float(context.get('basis')=='rejection_tail'),
        'origin_held_stop':float(context.get('basis')=='clean_hold'),
        'origin_departure_atr':compress(max((r['distance_atr'] for r in own_reactions),default=0)),
        'origin_departure_efficiency':max((r['efficiency'] for r in own_reactions),default=0),
        'confirmed_inflection':float(bool(level.get('inflection_check',{}).get('status')=='confirmed')),
        'reinforced_round_origin':float(bool(profile.get('reinforced_round_origin'))),
        'held_limit_group':float(group_valid),
        'ordinary_contacts':compress(len({e['index'] for e in contacts})),
        'historical_stops_before':compress(len({e['index'] for e in old if e['index']<index})),
        'historical_stops_after':compress(len({e['index'] for e in old if e['index']>index})),
        'historical_arriving_body_max_atr':compress(max(arriving,default=0)),
        'historical_departing_body_max_atr':compress(max(departing,default=0)),
        'historical_reaction_episodes':compress(len(other_reactions)),
        'historical_reaction_max_atr':compress(max((r['distance_atr'] for r in other_reactions),default=0)),
        'mirror_contacts':float({'H','L'} <= {e['kind'] for e in contacts}),
        'contact_precision':1/(1+sum(distances)/len(distances)) if distances else 0.,
        'interaction_chop_fraction':_number(detail['interaction_chopping']['fraction']),
    }
    result=[_number(vals[k]) for k in FEATURES]
    if any(not 0<=v<=1 for v in result):raise ValueError('feature_out_of_normalized_range')
    return result
