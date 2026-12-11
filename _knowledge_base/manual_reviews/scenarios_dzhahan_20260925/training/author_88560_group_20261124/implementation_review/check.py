"""Bounded exact-seed replay; saved PN frames only, no discovery/selection run."""
from probe import *
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib

CHECKS=[]
def check(name, result, detail=None):
    CHECKS.append(dict(name=name,passed=bool(result),detail=detail))
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def binding(path):return {path.relative_to(ROOT).as_posix():hashfile(path)}
def source_for(params):return next(s for s in params.automatic_origin_events if s.get('role')=='false_breakout_two_bar' and s.get('indices')==[161,162])
def mutated_source(params, change):
    original=source_for(params); changed=deepcopy(original);change(changed)
    return replace(params,automatic_origin_events=tuple(changed if s==original else s for s in params.automatic_origin_events))
def same_events(left,right,indices):
    return [e for e in left['events'] if e['index'] in indices]==[e for e in right['events'] if e['index'] in indices]
def transformed(value,pivot):
    if isinstance(value,dict):
        out={}
        for key,item in value.items():
            if key in ('kind','origin_kind') and item in ('H','L'):out[key]='L' if item=='H' else 'H'
            elif key in ('price','origin_price','protected_origin_price') and isinstance(item,(int,float)):out[key]=pivot-item
            else:out[key]=transformed(item,pivot)
        return out
    if isinstance(value,(list,tuple)):return type(value)(transformed(x,pivot) for x in value)
    return value

def main():
    before=deepcopy(p);barbefore=deepcopy(bars)
    cert,reason=x.delayed_certificate_for_seed(bars,162,'H',p,a,geometry=g)
    check('new_exact_seed_admitted',cert is not None,reason)
    if cert is None:raise RuntimeError(reason)
    old,why=m.certify_mirror_pair(bars,162,'H',393,p,a,geometry=g)
    check('old_singleton_contract_unchanged',old is None,why)
    pair=cert['formation_group']['contacts'];ready=cert['formation_group']['known_index']
    check('first_later_opposite_is_Nov19',[(c['index'],c['kind']) for c in pair]==[(162,'H'),(393,'L')])
    check('closed_formation_not_backdated',ready==393 and cert['formation_group']['known_at_ms']==bars[393].open_time+86400000)
    check('no_strength_working_or_PN_authority',all(cert[k] is False for k in ('strength_change_authorized','working_selection_authorized','native_PN_graph_changed','earliest_full_engine_availability_claimed')))
    scoped=f.pair_params(p,cert,bars)
    check('typed_scope_installed',len(scoped.delayed_mirror_endpoint_scopes)==1)
    check('foreign_events_preserved_verbatim',scoped.automatic_origin_events==p.automatic_origin_events)
    check('all_foreign_constraints_preserved',scoped.automatic_origin_exclusions==p.automatic_origin_exclusions)
    check('manual_constraints_preserved',scoped.excluded_contacts==p.excluded_contacts)
    check('own_comparison_unchanged',m.own_geometry_params(scoped)==m.own_geometry_params(p))
    source=source_for(p)
    check('return_endpoint_scope_positive',x.scoped_endpoint(bars,88560.1,162,'H',source,scoped,a))
    check('first_LP2_endpoint_not_scoped',not x.scoped_endpoint(bars,88560.1,161,'H',source,scoped,a))
    check('other_quote_not_scoped',not x.scoped_endpoint(bars,88560.2,162,'H',source,scoped,a))
    check('raw_origin_exclusion_retained',g.contact_is_excluded(bars[162],88560.1,'H',a[162],scoped))
    prof=g.level_profile(bars,88560.1,162,'H',scoped,a)
    own=g.level_profile(bars,88560.1,162,'H',m.own_geometry_params(p),a)
    check('pair_ordinary_at_own_quote',all(any(e['index']==i and e['kind']==k and e['confirms_level'] for e in prof['events']) for i,k in [(162,'H'),(393,'L')]))
    check('Dec5_Dec7_remain_own_LP',same_events(prof,own,{409,411}) and all(e['role']=='false_breakout' for e in prof['events'] if e['index'] in (409,411)))
    for count in (163,393):
        pp=m.closed_params(p,count)
        no,why=x.delayed_certificate_for_seed(bars[:count],162,'H',pp,a[:count],geometry=g)
        check('no_delayed_admission_at_closed_count_'+str(count),no is None,why)
        check('scope_inactive_on_earlier_prefix_'+str(count),not x.scoped_source(bars[:count],88560.1,source,scoped,a[:count]))
    yes,why=x.delayed_certificate_for_seed(bars[:394],162,'H',m.closed_params(p,394),a[:394],geometry=g)
    check('admitted_on_first_complete_pair',yes is not None and yes['formation_group']['known_index']==393,why)
    no,why=x.delayed_certificate_for_seed(bars,162,'H',p,a,geometry=g,other_index=154)
    check('preexisting_opposite_cannot_license_new_LP_tail',no is None,why)
    no,why=x.delayed_certificate_for_seed(bars,161,'H',p,a,geometry=g)
    check('first_LP2_bar_not_new_route',no is None,why)
    # Source geometry/provenance mutations; all use actual saved bars and exact endpoints.
    cases={
      'parent_wick_price':lambda s:s.update(origin_price=s['origin_price']+1),
      'parent_known_too_late':lambda s:s.update(origin_known_index=161),
      'wrong_source_time':lambda s:s.update(time=g.time_of(bars[162])),
      'wrong_closed_timestamp':lambda s:s.update(known_at_ms=bars[162].open_time),
      'wrong_origin_timestamp':lambda s:s.update(origin_known_at_ms=bars[132].open_time),
      'one_suppressed_endpoint':lambda s:s.update(suppressed_contacts=s['suppressed_contacts'][1:]),
      'wrong_first_wick':lambda s:s['suppressed_contacts'][0].update(price=s['suppressed_contacts'][0]['price']+1),
      'wrong_second_wick':lambda s:s['suppressed_contacts'][1].update(price=s['suppressed_contacts'][1]['price']+1),
      'nonadjacent_indices':lambda s:s.update(indices=[160,162]),
      'wrong_participant_indices':lambda s:s.update(participating_indices=[162]),
      'unsupported_source':lambda s:s.update(context_source='unproved'),
    }
    for name,change in cases.items():
        pp=mutated_source(p,change)
        owners,why=x.foreign_sources(bars,162,88560.1,'H',pp,a,g)
        check('refuse_'+name,owners is None,why)
        changedsource=pp.automatic_origin_events[list(p.automatic_origin_events).index(source)]
        check('stale_scope_refuse_'+name,not x.scoped_endpoint(bars,88560.1,162,'H',changedsource,replace(scoped,automatic_origin_events=pp.automatic_origin_events),a))
    manual=replace(p,excluded_contacts=tuple(p.excluded_contacts)+((bars[162].open_time,'H',88560.1),))
    no,why=x.delayed_certificate_for_seed(bars,162,'H',manual,a,geometry=g)
    check('actual_manual_constraint_blocks_own_proof',no is None,why)
    check('manual_mutation_invalidates_scope',not x.scoped_source(bars,88560.1,source,replace(scoped,excluded_contacts=manual.excluded_contacts),a))
    pp=replace(p,independent_confirmed_PN_origins=tuple(q for q in p.independent_confirmed_PN_origins if q.get('index')!=131))
    owners,why=x.foreign_sources(bars,162,88560.1,'H',pp,a,g)
    check('missing_retained_parent_refused',owners is None,why)
    check('missing_retained_parent_invalidates_scope',not x.scoped_source(bars,88560.1,source,replace(scoped,independent_confirmed_PN_origins=pp.independent_confirmed_PN_origins),a))
    orphan=replace(p,automatic_origin_events=tuple(s for s in p.automatic_origin_events if s!=source))
    owners,why=x.foreign_sources(bars,162,88560.1,'H',orphan,a,g)
    check('orphan_constraint_refused',owners is None,why)
    extra=deepcopy(source);extra['context_source']='unverified_extra_owner'
    pp=replace(scoped,automatic_origin_events=tuple(scoped.automatic_origin_events)+(extra,))
    check('all_current_owners_AND_not_OR',not x.scoped_source(bars,88560.1,source,pp,a))
    pp=replace(scoped,automatic_origin_exclusions=tuple(c for c in scoped.automatic_origin_exclusions
        if tuple(c)!=(bars[161].open_time,'H',bars[161].high)))
    check('first_LP2_constraint_removed_invalidates_live_scope',not x.scoped_source(bars,88560.1,source,pp,a))
    # Invalid prebar removes the separated-prebar condition; ATR is recomputed.
    altered=list(bars);oldbar=bars[160]
    altered[160]=replace(oldbar,high=source['origin_price']*1.001)
    aa=g.atr_series(altered,p.atr_period)
    owners,why=x.foreign_sources(altered,162,88560.1,'H',p,aa,g)
    check('LP2_prebar_crossing_refused',owners is None,why)
    check('OHLC_mutation_invalidates_scope',not x.scoped_source(altered,88560.1,source,scoped,aa))
    aa=list(a);aa[162]+=1
    check('ATR_mutation_invalidates_scope',not x.scoped_source(bars,88560.1,source,scoped,aa))
    check('geometry_parameter_mutation_invalidates_scope',not x.scoped_source(bars,88560.1,source,replace(scoped,touch_atr=p.touch_atr+0.01),a))
    bad=deepcopy(cert);bad['formation_group']['known_index']=162
    check('tampered_certificate_refused',not f.pair_params(p,bad,bars).delayed_mirror_endpoint_scopes)
    # Making the *other* foreign endpoint relevant never permits partial consumption.
    scope=deepcopy(scoped.delayed_mirror_endpoint_scopes[0])
    broad=replace(scoped,merge_atr=2.0)
    scope['geometry_binding']=x._geometry_view(broad)
    broad=replace(broad,delayed_mirror_endpoint_scopes=(scope,))
    check('second_near_unproved_source_endpoint_blocks_projection',not x.scoped_source(bars,88560.1,source,broad,a))
    # The scope is exact-price local: accepted other foundations and the LP parent are untouched.
    for price in (81787.,74900.,97963.2,117896.7,88565.5,85007.7):
        left=g.level_profile(bars,price,162,'H',p,a)
        right=g.level_profile(bars,price,162,'H',scoped,a)
        check('other_price_geometry_unchanged_'+str(price),left==right)
    # Reflected real OHLC and source descriptors exercise the lower-return endpoint.
    pivot=180000.
    rb=[replace(b,open=pivot-b.open,high=pivot-b.low,low=pivot-b.high,close=pivot-b.close) for b in bars]
    rp=replace(p,
        excluded_contacts=tuple((t,'L' if k=='H' else 'H',pivot-v) for t,k,v in p.excluded_contacts),
        automatic_origin_exclusions=tuple((t,'L' if k=='H' else 'H',pivot-v) for t,k,v in p.automatic_origin_exclusions),
        automatic_origin_events=transformed(p.automatic_origin_events,pivot),
        independent_confirmed_PN_origins=transformed(p.independent_confirmed_PN_origins,pivot))
    ra=g.atr_series(rb,rp.atr_period)
    rc,why=x.delayed_certificate_for_seed(rb,162,'L',rp,ra,geometry=g,other_index=393)
    check('symmetric_LP2_lower_return_mirror_positive',rc is not None,why)
    if rc:
        rs=f.pair_params(rp,rc,rb)
        rv=g.level_profile(rb,pivot-88560.1,162,'L',rs,ra)
        check('symmetric_native_pair_ordinary',all(any(e['index']==i and e['kind']==k and e['confirms_level'] for e in rv['events']) for i,k in [(162,'L'),(393,'H')]))
        check('symmetric_full_sources_preserved',rs.automatic_origin_events==rp.automatic_origin_events)
    # Existing production wrapper, restricted to one exact candidate, no new PN/discovery selection.
    bytime={b.open_time:i for i,b in enumerate(bars)}
    reserved={getattr(bars[bytime[c[0]]],'high' if c[1]=='H' else 'low')
              for c in p.automatic_origin_exclusions if c[0] in bytime}
    reserved.discard(88560.1)
    profiles=f.discover_mirror_groups(bars,p,a,existing_prices=sorted(reserved))
    native=next((q for q in profiles if q['price']==88560.1),None)
    check('existing_discovery_group_wrapper_admits_exact_seed',native is not None)
    if native:
        check('production_contact_availability_not_backdated',all(e['known_index']>=ready for e in native['events'] if e.get('confirms_level')))
        check('no_limit_reaction_clock_marker',all('independent_limit_reaction_clock' not in e for e in native['events']))
        sel=importlib.import_module('_delayed_lp2_bounded.engine.level_selection')
        reactions=sel.ordinary_departures(bars,88560.1,native['events'],d.DiscoveryParams(**config['params']))
        check('old_April_reaction_not_granted',not any(r['index']==162 for r in reactions),reactions)
        (OUT/'implementation_review/native_profile.json').write_text(json.dumps(native,ensure_ascii=False,indent=2)+'\n','utf-8')
    # January 22/23: own geometry only, no claim of freshly qualified later PN context.
    extended=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in market[:459]]
    ea=g.atr_series(extended,p.atr_period)
    left=g.level_profile(extended,88560.1,162,'H',m.own_geometry_params(p),ea)
    right=g.level_profile(extended,88560.1,162,'H',scoped,ea)
    check('Jan22_Jan23_own_chop_not_promoted',same_events(left,right,{457,458}) and all(e['role']=='chop' for e in right['events'] if e['index'] in (457,458)))
    check('input_params_and_bars_unchanged',p==before and bars==barbefore)
    sources={}
    for file in (T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',folder/'selection_params.json',folder/'snapshot.json',OUT/'author_reply.json',OUT/'source_review/report.json',Path(__file__),OUT/'implementation_review/probe.py'):
        sources.update(binding(file))
    for file in (OUT/'candidate').rglob('*.py'):sources.update(binding(file))
    report=dict(schema='delayed_mirror_LP2_bounded_review_v1',checks=CHECKS,passed=sum(c['passed'] for c in CHECKS),failed=sum(not c['passed'] for c in CHECKS),
        sources=sources,closed_count=len(bars),source_PN_frame='saved Jan14; not recomputed',
        first_admission=cert,production_native_profile='native_profile.json',
        limits=['No full discovery, selector, PN replay, backtest or live changes.',
                'Closed-prefix certificate proves own geometry plus the saved qualified foreign parent; it does not claim earliest full-engine PN availability.',
                'January22/23 control is own geometry with saved earlier context, not a new PN replay.',
                'Existing strength and working-selection decisions are separate and require parent full pipeline.'])
    (OUT/'implementation_review/report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({'passed':report['passed'],'failed':report['failed'],'failures':[c for c in CHECKS if not c['passed']]},ensure_ascii=False),flush=True)
    return report['failed']
if __name__=='__main__':raise SystemExit(main())
