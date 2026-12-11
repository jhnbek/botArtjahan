"""Unwired observation prototype: closed native mirror boundary at a late contact.

No prices, dates, labels, selection changes, or new numerical thresholds.
The existing close-proximity and path partition remain engineering hypotheses.
Existence of a mirror boundary is not proof that it caused the entire next move.
"""
from dataclasses import replace
from math import isfinite

from . import level_discovery as discovery
from . import level_structure as geometry
from .historical_PN_context import build_historical_PN_context
from .breakout_path import observe_next_close_cross, breakout_path_partition
from own_mirror_foundation import find_own_mirror

DAY = 86400000


def boundaries_before_contact(bars, contact_index, kind, wick_price, atr,
                              discovery_params, close_near_atr, *, as_of_ms):
    """Fresh independent prefix ends before the disputed contact opens.

    The contact's close may screen nearby candidates, but cannot participate
    in their formation. Every candidate price is an actual earlier H/L wick.
    All native foreign guards remain enabled; no own-geometry unmask is used.
    """
    if (type(contact_index) is not int or not 0 < contact_index < len(bars)
            or kind not in ('H', 'L') or not isfinite(atr) or atr <= 0
            or type(as_of_ms) is not int or bars[contact_index].open_time+DAY>as_of_ms
            or any(b.open_time-a.open_time != DAY for a,b in zip(bars,bars[1:]))):
        raise ValueError('invalid_closed_contact_frame')
    prefix = bars[:contact_index]
    direction = 1 if kind == 'L' else -1
    close = bars[contact_index].close
    seeds = [(i,k,getattr(b,'high' if k=='H' else 'low'))
             for i,b in enumerate(prefix) for k in ('H','L')
             if direction*(getattr(b,'high' if k=='H' else 'low')-wick_price)>0
             and direction*(getattr(b,'high' if k=='H' else 'low')-close)>=0
             and abs(getattr(b,'high' if k=='H' else 'low')-close)/atr<=close_near_atr]
    # Recreate automatic provenance on this prefix; explicit restrictions stay.
    clean = replace(discovery_params, automatic_origin_events=(),
                    automatic_origin_exclusions=(), research_PN_lineage_origins=(),
                    current_leg_inflection=False, own_current_leg_evidence=())
    history = build_historical_PN_context(prefix,prefix,{'start_index':0},clean)
    if history['full_history_resolution'].get('blocked_external_late_reclassification'):
        return [], {'reason':'unresolved_native_PN_prefix','seed_count':len(seeds)}
    sp = discovery.structure_params(clean)
    atrs = geometry.atr_series(prefix,clean.atr_period)
    anchors = discovery.inflection_anchors(prefix,clean)
    origins = discovery.pending_reversal_origins(prefix,clean,sp,
        lambda i,k,a:discovery.inflection_context(prefix,i,k,a,clean),
        lambda i,k,a:discovery.historical_mirror_confirmation(prefix,i,k,a,clean),anchors,atrs)
    constraints,events = discovery.prior_origin_false_breakouts(prefix,origins,sp,atrs)
    guarded = replace(clean,
        research_PN_lineage_origins=tuple(history['retained_origins']),
        automatic_origin_exclusions=tuple(sorted(set(constraints)|set(map(tuple,history['constraints'])))),
        automatic_origin_events=tuple([*events,*history['events']]))
    params = discovery.structure_params(guarded)
    certificates,refusals = [],[]
    for index,seed_kind,price in seeds:
        native = geometry.level_profile(prefix,price,index,seed_kind,params,atrs)
        level = {'price':price,'bsu_index':index,'bsu_time':geometry.time_of(prefix[index])}
        try:
            witness = find_own_mirror(prefix,level,native,params,atrs)
        except ValueError as exc:
            refusals.append(dict(index=index,kind=seed_kind,price=price,reason=str(exc)))
            continue
        if witness is None:
            refusals.append(dict(index=index,kind=seed_kind,price=price,reason='no_native_ordinary_mirror_witness'))
            continue
        certificates.append(dict(price=price,origin_index=index,origin_kind=seed_kind,
            known_index=witness['known_index'],proof_indices=sorted(set(witness['indices']+[witness['ordinary_close_cross']['index']])),
            source_field='fresh_native_guarded_ordinary_mirror_before_contact',
            source_closed_count=len(prefix),verification_known_index=len(prefix)-1,
            evaluated_for_contact_index=contact_index,
            candidate_screen_known_index=contact_index,
            native_mirror_witness=witness,currently_chopped=native['currently_chopped'],
            native_profile_strong=native['strong'],working_selection_proved=False,
            causal_move_attribution_proved=False,author_price_assignment=False))
    return certificates,dict(seed_count=len(seeds),certificate_count=len(certificates),
        closed_count=len(prefix),prefix_end_close_ms=prefix[-1].open_time+DAY,
        current_saved_PN_used=False,all_foreign_masks_preserved=True,
        guarded_PN_parent_count=len(history['retained_origins']),refusals=refusals,
        default_working_population_changed=False)


class ConditionalMirrorPartition:
    """Use unchanged native arithmetic; a conditional experiment, not admission.

    Certificates are bound to ONE replayed contact prefix. Other contacts and
    delayed-contact cases keep the old behavior. No implicit historical reuse.
    """
    def __init__(self,full_bars,boundaries,*,offset,close_near_atr,as_of_ms):
        self.rows=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in full_bars]
        self.boundaries=boundaries;self.offset=offset;self.close_near_atr=close_near_atr;self.as_of_ms=as_of_ms
        self.lookup={};self.applied={};self.refused={}

    def adjust(self,event,context,price,last,atr,excluded):
        contact=event['index']+self.offset;end=last+self.offset
        if (type(self.as_of_ms) is not int or not 0<=contact<end<len(self.rows)
                or self.rows[end]['open_time_ms']+DAY>self.as_of_ms
                or not event.get('confirms_level') or event.get('entry_context_only')
                or event.get('known_index')!=event['index'] or not context
                or context.get('basis')!='rejection_tail'
                or context.get('known_index')!=event['index'] or end<=contact):
            return None
        boundaries=[b for b in self.boundaries if b['evaluated_for_contact_index']==contact
                    and b['verification_known_index']==contact-1 and b['known_index']<contact]
        observations=observe_next_close_cross(self.rows[:end+1],contact,event['kind'],price,atr,
                                             boundaries,self.close_near_atr)
        observations=[o for o in observations if o['eligible_for_attribution_review']]
        if not observations:return None
        selected=observations[0]
        result=breakout_path_partition(self.rows,contact,end,event['kind'],price,atr,selected,
                                      {i+self.offset:v for i,v in excluded.items()})
        if not result['applied']:return None
        self.applied[contact,end]={'boundary':selected['boundary'],'partition':result}
        return result
