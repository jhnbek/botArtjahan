"""Scan saved598 identities; reconstruct only three screened structural prefixes."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'weak_68839_continuation_20261020'
DAY = 86400000
HASHES, CHECKS = {}, {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def module(path,name,package=False):
    spec=importlib.util.spec_from_file_location(name,bind(path),submodule_search_locations=[str(path.parent)] if package else None)
    obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj);return obj


def check(name,value):
    CHECKS[name]=bool(value)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def closed_event_context(events,bars):
    """No clockless tuple is accepted. Malformed in-scope source aborts certification."""
    kept, invalid, future = [], [], 0
    for ordinal,event in enumerate(events):
        known,origin_known=event.get('known_index'),event.get('origin_known_index')
        if type(known) is not int or type(origin_known) is not int:
            invalid.append(dict(ordinal=ordinal,reason='missing_known_clock'));continue
        if known >= len(bars) or origin_known >= len(bars):
            future+=1;continue
        i,origin,kind=event.get('index'),event.get('origin_index'),event.get('kind')
        valid=(type(i) is int and type(origin) is int and kind in ('H','L')
               and 0 <= origin <= origin_known <= known < len(bars) and 0 <= i <= known
               and event.get('confirms_level') is False)
        if valid:
            origin_kind=event.get('origin_kind',kind)
            valid=(origin_kind in ('H','L') and event.get('origin_price') == getattr(bars[origin],
                    'high' if origin_kind=='H' else 'low'))
        contacts=event.get('suppressed_contacts',[])
        valid &= bool(contacts)
        for contact in contacts:
            j,side=contact.get('index'),contact.get('kind')
            good=(type(j) is int and 0 <= j <= known and side in ('H','L'))
            if good:
                good=(contact.get('timestamp') == bars[j].open_time
                      and contact.get('price') == getattr(bars[j],'high' if side=='H' else 'low'))
            valid &= good
        for key,idx in (('known_at_ms',known),('origin_known_at_ms',origin_known)):
            if key in event:
                valid &= event[key] == bars[idx].open_time+DAY
        if not valid:
            invalid.append(dict(ordinal=ordinal,reason='invalid_closed_source_identity_or_clock'));continue
        kept.append(deepcopy(event))
    constraints=tuple(sorted({(c['timestamp'],c['kind'],c['price'])
                              for e in kept for c in e['suppressed_contacts']}))
    return kept,constraints,dict(known_events=len(kept),future_events_ignored=future,
                                invalid_sources=invalid,complete=not invalid)


def reconstruct_boundaries(prefix,d,pn_ledger):
    start=time.perf_counter()
    # This independent pass starts with no current-cutoff exclusion tuples,
    # no teacher prices, no own-current-leg promotion and no full PN discovery.
    p=replace(d.DiscoveryParams(),current_leg_inflection=False)
    params=d.structure_params(p);atrs=d.atr_series(prefix,p.atr_period)
    initial=d.inflection_anchors(prefix,p)
    origins=d.pending_reversal_origins(prefix,p,params,
        lambda i,k,a:d.inflection_context(prefix,i,k,a,p),
        lambda i,k,a:d.historical_mirror_confirmation(prefix,i,k,a,p),initial,atrs)
    _,native_events=d.prior_origin_false_breakouts(prefix,origins,params,atrs)
    events,constraints,audit=closed_event_context([*native_events,*pn_ledger['events']],prefix)
    retained=tuple(o for o in pn_ledger['retained_origins'] if
        type(o.get('index')) is int and type(o.get('known_index')) is int
        and 0 <= o['index'] <= o['known_index'] < len(prefix)
        and o.get('known_at_ms') == prefix[o['known_index']].open_time+DAY
        and o.get('price') == getattr(prefix[o['index']], 'high' if o.get('kind')=='H' else 'low'))
    guarded=replace(p,automatic_origin_events=tuple(events),automatic_origin_exclusions=constraints,
                    research_PN_lineage_origins=retained)
    guarded_anchors=d.inflection_anchors(prefix,guarded) if audit['complete'] else {}
    out=[]
    for (index,kind),anchor in guarded_anchors.items():
        known=anchor['confirmation_index']
        if anchor.get('status')!='confirmed' or not index<=known<len(prefix):continue
        proof={index,known}
        for key in ('held_retests','limit_confirmations'):
            for hit in anchor.get(key,[]):proof.update((hit['index'],hit['known_index']))
        for pair in anchor.get('two_bar_false_breakouts',[]):proof.update((pair['breakout_index'],pair['return_index']))
        out.append(dict(price=anchor['price'],origin_index=index,kind=kind,known_index=known,
            proof_indices=sorted(proof),source_field='native_confirmed_inflection_on_closed_pre_PN_prefix',
            verification_known_index=len(prefix)-1,source_closed_count=len(prefix),
            source_prefix_sha256=digest([dict(time=b.open_time,open=b.open,high=b.high,low=b.low,close=b.close) for b in prefix]),
            causal_verification=dict(passed=True,method='fresh_prefix_inflections_then_fresh_native_origin_events_and_known_saved_PN_subset_guard',
                current_cutoff_exclusion_tuples_used=False,guard_sources_complete=True,
                full_historical_PN_graph_reconstructed=False,full_working_selection_established=False),
            native_anchor=anchor))
    return out,dict(closed_count=len(prefix),verification_known_index=len(prefix)-1,
        initial_anchors=len(initial),guarded_anchors=len(guarded_anchors),confirmed_boundaries=len(out),
        native_origin_events_reconstructed=len(native_events),guard=audit,constraint_count=len(constraints),
        retained_PN_known_subset=len(retained),elapsed_seconds=time.perf_counter()-start,
        saved_current_retained_PN_subset_not_complete_historical_graph=True,
        current_cutoff_exclusion_tuples_used=False,manual_prices_or_author_labels_used=False)


def main():
    bind(Path(__file__))
    sys.path[:0]=[str(ROOT),str(OUT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
    observer=module(OUT/'observer.py','_sep20_typed_chain_observer')
    name='_sep20_chain_candidate';module(BASE/'candidate/__init__.py',name,True)
    d=importlib.import_module(name+'.engine.level_discovery')
    raw=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    snap=read(BASE/'result/snapshot.json');rows=read(BASE/'result/preselection.json')
    lineage=read(BASE/'result/historical_PN_context.json')['full_history_resolution']
    closed=[b for b in raw['bars'] if b['open_time_ms']+DAY<=snap['as_of_ms']]
    bars=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in closed]
    audit={r['price']:r for r in snap['selection_audit']}
    for path in (BASE/'candidate').rglob('*.py'):bind(path)
    for path in [ROOT/'knowledge_bot/scenario_author_atr.py',ROOT/'knowledge_bot/paranormal_scale.py',
                 ROOT/'knowledge_bot/scenario_author_piercing.py',ROOT/'knowledge_bot/detector_prototype.py',
                 T/'level_chop_context_20261014/chop_context.py',
                 T/'directional_reaction_resume_20261020/causal_boundary/discover_prefix.py']:bind(path)
    before=digest([rows,lineage,closed]);screened=[];identities=[]
    for row in rows:
        i=audit[row['price']]['bsu_index']
        kind=row['structure'].get('kind') or ('H' if abs(row['price']-bars[i].high)<=abs(row['price']-bars[i].low) else 'L')
        identities.append(dict(origin_index=i,origin_price=row['price'],kind=kind))
        screen=observer.screen_origin(bars,i,row['price'],kind)
        if screen:screened.append(screen)
    prefixes={};certificates={};observations=[];unmatched=[]
    for row in screened:
        cutoff=row['PN_index']
        if cutoff not in certificates:
            certificates[cutoff],prefixes[cutoff]=reconstruct_boundaries(bars[:cutoff],d,lineage)
        matches=observer.observe_chain(bars,row['origin_index'],row['origin_price'],row['kind'],certificates[cutoff])
        for match in matches:
            old=audit[match['origin_price']]
            match['current_native_annotation']=dict(decision=old['decision'],reasons=old['reasons'],
                origin_stopping_contacts=[x for x in old['stopping_contacts'] if x['index']==match['origin_index']],
                own_reaction_episodes=old['origin_evidence']['own_reactions'])
        observations.extend(matches)
        if not matches:unmatched.append(dict(**row,reason='no_independently_confirmed_opposite_boundary_in_required_geometry',
                                            prefix_guard_complete=prefixes[cutoff]['guard']['complete']))
        print(json.dumps(dict(prefix_closed=cutoff,screened_price=row['origin_price'],matches=len(matches),
                              boundaries=len(certificates[cutoff]),guard_complete=prefixes[cutoff]['guard']['complete'])),flush=True)
    check('all598_raw_origins_scanned',len(identities)==598)
    check('all_boundary_guards_closed_and_complete',all(p['guard']['complete'] for p in prefixes.values()))
    check('no_original_inputs_mutated',before==digest([rows,lineage,closed]))
    check('all_matches_known_only_after_following_close',all(x['observation_known_index']==x['origin_index']+1
          and x['observation_known_at_ms']==bars[x['origin_index']+1].open_time+DAY for x in observations))
    check('all_boundary_verifications_before_PN',all(x['boundary']['verification_known_index']<x['PN_index'] for x in observations))
    controls=[]
    for match in observations:
        i,q,kind=match['origin_index'],match['origin_price'],match['kind'];b=match['boundary']
        call=lambda seq,cert:observer.observe_chain(seq,i,q,kind,cert)
        no_future=call(bars[:i+1],[b])==[]
        changed=deepcopy(b);changed['known_index']=i-2
        late=call(bars,[changed])==[]
        changed=deepcopy(b);changed['verification_known_index']=i-2;changed['source_closed_count']=i-1
        late_verification=call(bars,[changed])==[]
        future=deepcopy(bars)
        for j in range(i+2,len(future)):future[j].open=future[j].high=future[j].low=future[j].close=-1
        future_equal=call(future,[b])==call(bars,[b])
        no_pn=deepcopy(bars);no_pn[i-2].high=max(no_pn[i-2].open,no_pn[i-2].close)
        no_pn[i-2].close=no_pn[i-2].open;no_pn[i-2].high=no_pn[i-2].low=no_pn[i-2].open
        missing_pn=call(no_pn,[b])==[]
        no_lp=deepcopy(bars)
        if kind=='L':no_lp[i-1].high=max(no_lp[i-1].open,no_lp[i-1].close)
        else:no_lp[i-1].low=min(no_lp[i-1].open,no_lp[i-1].close)
        missing_lp=call(no_lp,[b])==[]
        ceiling=3*max(x.high for x in bars)
        reflected=[d.Bar(x.open_time,ceiling-x.open,ceiling-x.low,ceiling-x.high,ceiling-x.close,0.) for x in bars]
        rb=deepcopy(b);rb.update(price=ceiling-b['price'],kind='L' if b['kind']=='H' else 'H')
        mirror=observer.observe_chain(reflected,i,ceiling-q,'H' if kind=='L' else 'L',[rb])
        reflected_ok=len(mirror)==1 and mirror[0]['observation_known_index']==i+1
        controls.append(dict(origin_price=q,boundary_price=b['price'],empty_boundaries=call(bars,[])==[],
            unfinished_following_refused=no_future,future_boundary_refused=late,
            late_verification_refused=late_verification,later_OHLC_ignored=future_equal,
            missing_PN_refused=missing_pn,missing_LP_refused=missing_lp,
            mirrored_HL_pattern_matches=reflected_ok))
    check('positive_matches_exist',bool(observations))
    check('actual_chain_empty_future_HL_controls',bool(controls) and all(all(v for k,v in row.items()
          if k not in ('origin_price','boundary_price')) for row in controls))
    if prefixes:
        cutoff=min(prefixes);native_event=next(e for e in lineage['events'] if e['known_index']<cutoff)
        future_event=deepcopy(native_event);future_event['known_index']=cutoff
        _,constraints,ctx=closed_event_context([future_event],bars[:cutoff])
        check('future_event_cannot_create_clockless_exclusion_tuple',not constraints and ctx['future_events_ignored']==1)
        broken=deepcopy(native_event);broken.pop('known_index')
        _,constraints,ctx=closed_event_context([broken],bars[:cutoff])
        check('missing_event_clock_abstains_boundary_certification',not constraints and not ctx['complete'])
    check('all_source_bindings_unchanged',all(sha(ROOT/k)==v for k,v in HASHES.items()))
    check('every_screen_has_match_or_explicit_refusal',len(screened)==len(unmatched)+len({
        (x['origin_index'],x['origin_price']) for x in observations}))
    result=dict(schema='causal_PN_LP_fresh_origin_breakout_chain_observer_v1',observations=observations,
        screened_origins=screened,unmatched_screened_origins=unmatched,prefix_audits=prefixes,
        independent_boundaries_by_prefix=certificates,all_raw_origin_identities=identities,
        counts=dict(raw_origins=len(rows),closed_bars=len(bars),geometric_screens=len(screened),
                    structural_prefixes=len(prefixes),matching_chains=len(observations),
                    distinct_matching_origins=len({(x['origin_index'],x['origin_price']) for x in observations})),
        known_controls=controls,all_checks_passed=all(CHECKS.values()),checks=CHECKS,
        observer_only=True,score_consumer_implemented=False,research_promotion_allowed=False,production_promotion_allowed=False,
        unresolved_counterexamples=[dict(origin_price=x['origin_price'],kind=x['kind'],origin_index=x['origin_index'],
            boundary_price=x['boundary']['price'],author_label_inferred=False,
            issue='A typed geometric match does not establish that this origin must lose independent strength.') for x in observations],
        scope_notes=[
            'Adjacent PN->LP->origin->next-body-cross and closes held relative to PN close are an explicit engineering hypothesis, not a universal author definition.',
            'All598 current raw origins are subjects; boundary seed prices come only from closed-prefix native inflections.',
            'Boundary verification uses fresh native origin context plus the known subset of saved currently-retained full PN events. It is not a complete historical PN graph or earliest working-selection reconstruction.',
            'Saved current automatic exclusion tuples are never inherited; exclusions are rebuilt only from validated closed source events.',
            'Only three screened prefixes are structurally searched. No new full working selector or PN recomputation.',
            'Existing close-near ATR distance is reported as a continuous value. No threshold is applied by this observer.',
            'A foreign LP does not rename an ordinary contact at another quote. No low-to-long, mirror, arrival or PN blanket veto.',
            'No historical author approval or rejection is inferred for other matching origins.'],source_hashes=HASHES)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'ledger.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(counts=result['counts'],checks=len(CHECKS),all_checks_passed=all(CHECKS.values()),
                         failed=[k for k,v in CHECKS.items() if not v],bindings=len(HASHES))),flush=True)


if __name__=='__main__':main()
