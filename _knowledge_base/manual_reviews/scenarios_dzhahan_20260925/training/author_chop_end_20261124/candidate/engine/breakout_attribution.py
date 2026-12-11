"""Recompute a bounded PN/LP chain before attributing an origin's departure.

The adjacent pattern is an engineering subset of the author's qualitative
explanation, not a universal no-pullback or near-retest definition. No labels,
saved observation ledger, market prices or dates are read by this module.
"""
from copy import deepcopy
from dataclasses import replace
from .breakout_chain import screen_origin, observe_chain
from .breakout_path import observe_next_close_cross, breakout_path_partition
from .detector_prototype import BREAKOUT_CLOSE_NEAR_LEVEL_ATR

DAY=86400000


def clean_history_params(params):
    return replace(params,current_leg_inflection=False,own_current_leg_evidence=(),
        excluded_level_prices=(),excluded_contacts=(),automatic_origin_events=(),
        automatic_origin_exclusions=(),research_PN_lineage_origins=())


def closed_guard(events,bars):
    """Derive exclusions from verified closed sources, never clockless tuples."""
    kept=[];invalid=[]
    for ordinal,e in enumerate(events):
        i,k,o,ok=(e.get(key) for key in ('index','known_index','origin_index','origin_known_index'))
        kind=e.get('kind');origin_kind=e.get('origin_kind',kind)
        valid=(all(type(v) is int for v in (i,k,o,ok)) and kind in ('H','L')
               and origin_kind in ('H','L') and 0<=i<=k<len(bars) and 0<=o<=ok<=k
               and e.get('confirms_level') is False)
        if valid:
            valid=e.get('origin_price')==getattr(bars[o],'high' if origin_kind=='H' else 'low')
        contacts=e.get('suppressed_contacts',[])
        valid=valid and bool(contacts)
        for c in contacts:
            j,side=c.get('index'),c.get('kind')
            good=type(j) is int and type(k) is int and 0<=j<=k<len(bars) and side in ('H','L')
            if good:
                good=(c.get('timestamp')==bars[j].open_time
                      and c.get('price')==getattr(bars[j],'high' if side=='H' else 'low'))
            valid=valid and good
        if valid:
            for field,idx in (('known_at_ms',k),('origin_known_at_ms',ok)):
                if field in e:valid=valid and e[field]==bars[idx].open_time+DAY
        if not valid:invalid.append(dict(ordinal=ordinal,reason='invalid_closed_source_identity_or_clock'))
        else:kept.append(deepcopy(e))
    constraints=tuple(sorted({(c['timestamp'],c['kind'],c['price'])
                              for e in kept for c in e['suppressed_contacts']}))
    return kept,constraints,invalid


def boundary_certificates(prefix,params):
    from . import level_discovery as d
    from .historical_PN_context import build_historical_PN_context
    clean=clean_history_params(params)
    try:
        history=build_historical_PN_context(prefix,prefix,{'start_index':0},clean)
    except RuntimeError as error:
        if str(error)!='historical_PN_graph_unresolved_do_not_use_proposed_retained':raise
        return [],dict(status='unresolved_historical_PN',closed_count=len(prefix),
                       no_proposed_retained_used=True)
    resolved=history['full_history_resolution']
    if resolved.get('blocked_external_late_reclassification'):
        return [],dict(status='unresolved_historical_PN',closed_count=len(prefix))
    sources=[*history['external_origin_events'],*resolved['events']]
    events,constraints,invalid=closed_guard(sources,prefix)
    if invalid:
        return [],dict(status='invalid_closed_guard',closed_count=len(prefix),invalid=invalid)
    guarded=replace(clean,automatic_origin_events=tuple(events),
        automatic_origin_exclusions=constraints,
        research_PN_lineage_origins=tuple(resolved['retained_origins']))
    anchors=d.inflection_anchors(prefix,guarded)
    certificates=[]
    for (index,kind),anchor in anchors.items():
        known=anchor['confirmation_index']
        if anchor.get('status')!='confirmed' or not 0<=index<=known<len(prefix):continue
        proof={index,known}
        for field in ('held_retests','limit_confirmations'):
            for hit in anchor.get(field,[]):proof.update((hit['index'],hit['known_index']))
        for pair in anchor.get('two_bar_false_breakouts',[]):
            proof.update((pair['breakout_index'],pair['return_index']))
        certificates.append(dict(price=anchor['price'],origin_index=index,kind=kind,
            known_index=known,proof_indices=sorted(proof),
            verification_known_index=len(prefix)-1,source_closed_count=len(prefix),
            source_field='native_inflection_after_full_closed_prefix_PN_resolution',
            causal_verification=dict(passed=True,full_historical_PN_graph_reconstructed=True,
                current_cutoff_exclusion_tuples_used=False,full_working_selection_established=False),
            native_anchor=anchor))
    return certificates,dict(status='verified',closed_count=len(prefix),
        confirmed_boundaries=len(certificates),PN_retained=len(resolved['retained_origins']),
        guard_source_count=len(events),guard_constraint_count=len(constraints),
        full_closed_prefix_PN_recomputed=True,current_saved_PN_subset_used=False)


class BreakoutAttribution:
    def __init__(self,bars,levels,params,*,full_bars=None,working_offset=0):
        self.full=list(bars if full_bars is None else full_bars)
        self.offset=working_offset
        if type(working_offset) is not int or working_offset<0:
            raise ValueError('invalid_breakout_history_offset')
        if len(self.full)!=working_offset+len(bars) or any(
                a!=b for a,b in zip(self.full[working_offset:],bars)):
            raise ValueError('breakout_history_must_match_the_same_closed_window')
        self.rows=[dict(open_time_ms=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close)
                   for b in self.full]
        self.lookup={};self.applied={};self.refused={}
        self.subject_levels={(level.bsu_index,level.price):level for level in levels}
        self.historical_subjects={}
        self.current_mirror_subjects={}
        self.reaction_bars=params.working_reaction_bars
        self.report=dict(schema='native_PN_LP_breakout_attribution_v1',raw_origin_count=len(levels),
            closed_count=len(self.full),working_offset=working_offset,screened=[],prefixes=[],
            observations=[],no_teacher_or_saved_chain_inputs=True,
            full_historical_working_selection_established=False,
            pattern_is_bounded_engineering_hypothesis=True)
        cache={}
        for level in levels:
            index=level.bsu_index+working_offset
            if not 0<=index<len(self.full):raise ValueError('origin_outside_attribution_history')
            bar=self.full[index]
            kind='H' if abs(bar.high-level.price)<=abs(bar.low-level.price) else 'L'
            screen=screen_origin(self.full,index,level.price,kind)
            if not screen:continue
            self.report['screened'].append(screen)
            cutoff=screen['PN_index']
            if cutoff not in cache:
                certificates,diagnostic=boundary_certificates(self.full[:cutoff],params)
                cache[cutoff]=certificates
                self.report['prefixes'].append(diagnostic)
            observations=observe_chain(self.full,index,level.price,kind,cache[cutoff])
            if observations:
                self.lookup[index,level.price,kind]=observations
                self.report['observations'].extend(observations)

        from .late_contact_attribution import LateContactAttribution
        self.late_contacts = LateContactAttribution(self, params)

    def for_subject(self, origin_index, price, kind=None):
        base=self.late_contacts.for_subject(origin_index,price,kind)
        level=self.subject_levels.get((origin_index,price))
        if level is None or not level.structure.get('independent_mirror_formation'):
            return base
        identity=(origin_index,price,base.origin_kind)
        if identity not in self.historical_subjects:
            from .historical_second_crossing import HistoricalSecondCrossingSubject
            self.historical_subjects[identity]=HistoricalSecondCrossingSubject(
                base,level.structure,self.reaction_bars)
        if identity not in self.current_mirror_subjects:
            from .retrospective_current_transition import CurrentMirrorReactionSubject
            self.current_mirror_subjects[identity]=CurrentMirrorReactionSubject(
                self.historical_subjects[identity],base,level.structure,self.reaction_bars)
        return self.current_mirror_subjects[identity]

    def adjust(self,event,context,price,last,atr,excluded):
        identity=(event['index']+self.offset,price,event['kind'])
        rows=self.lookup.get(identity,[])
        if not rows:return None
        contact=identity[0];end=last+self.offset
        if (not event.get('confirms_level') or event.get('entry_context_only')
                or type(event.get('known_index')) is not int or event['known_index']>event['index']
                or not context or context.get('basis')!='rejection_tail'
                or type(context.get('known_index')) is not int or context['known_index']>event['index']
                or end<=contact):return None
        choices=[]
        for row in rows:
            if row['observation_known_index']>end:continue
            observations=observe_next_close_cross(self.rows[:end+1],contact,event['kind'],price,atr,
                [row['boundary']],BREAKOUT_CLOSE_NEAR_LEVEL_ATR)
            choices.extend((o,row) for o in observations if o['eligible_for_attribution_review'])
        if not choices:return None
        observation,row=min(choices,key=lambda pair:(pair[0]['distance_close_to_boundary_atr'],
            pair[1]['boundary']['price'],pair[1]['boundary']['origin_index']))
        result=breakout_path_partition(self.rows,contact,end,event['kind'],price,atr,observation,
            {i+self.offset:gain for i,gain in excluded.items()})
        if not result['applied']:return None
        self.applied[identity+(end,)]=dict(origin_index=contact,origin_price=price,kind=event['kind'],
            evaluated_through_index=end,boundary=row['boundary'],partition=result)
        return result

    def export(self):
        return dict(self.report,applied_paths=list(self.applied.values()),
                    matched_origin_count=len(self.lookup),applied_origin_count=len({k[:3] for k in self.applied}),
                    late_ordinary_contacts=self.late_contacts.export(),
                    historical_mirror_second_crossing=[dict(
                        origin_index=k[0]+self.offset,price=k[1],kind=k[2],
                        prepared=list(subject.prepared.values()),
                        applied=list(subject.applied.values()),
                        cache_scope_refusals=list(subject.cache_scope_refusals.values()))
                        for k,subject in sorted(self.historical_subjects.items())],
                    current_mirror_retrospective_quality=[dict(
                        origin_index=k[0]+self.offset,price=k[1],kind=k[2],
                        prepared=list(subject.prepared.values()),
                        applied=list(subject.applied.values()),
                        input_refusals=list(subject.input_refusals.values()))
                        for k,subject in sorted(self.current_mirror_subjects.items())])
