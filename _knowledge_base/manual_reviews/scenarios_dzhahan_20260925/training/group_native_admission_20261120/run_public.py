"""Fresh public 701-D1 pipeline; immutable source-bound PN prefix reuse."""
from dataclasses import asdict
import importlib
import time
from common import *
from replay_final import params_from_dict


def main():
    out=OUT/'public_result'
    assert not (out/'snapshot.json').exists()
    reference=read(BASE/'public_result/snapshot.json')
    active=read(ACTIVE/'confirmations_result/snapshot.json')
    frame_paths=[BASE/'public_result/guarded_frames.json',
        OUT/'historical_consumer/closed_459_guarded_frame.json',
        PREV/'historical_episode/closed_460_guarded_frame.json']
    sources=[Path(__file__),OUT/'common.py',OUT/'replay_final.py',MARKET,PREFS,
        BASE/'public_result/snapshot.json',BASE/'public_result/preselection.json',
        ACTIVE/'confirmations_result/snapshot.json',
        ACTIVE/'confirmations_result/historical_PN_context.json',
        OUT/'final_selector_result/snapshot.json',*frame_paths,
        *(OUT/'candidate_validated').rglob('*.py')]
    bindings={rel(p):sha(p) for p in sources}
    frames={}
    for path in frame_paths:
        saved=read(path);assert saved['source_market_sha256']==sha(MARKET)
        for f in saved.get('frames',[saved]):frames[f['closed_count']]=f['params']
    name='_group_native_public';m=package(OUT/'candidate_validated',name)
    d,s=m['engine.level_discovery'],m['engine.level_selection']
    g=importlib.import_module(name+'.engine.level_structure')
    pn=importlib.import_module(name+'.engine.historical_PN_context')
    late=importlib.import_module(name+'.engine.late_contact_attribution')
    old_select,old_pn,old_init=s.select_working_levels,pn.build_historical_PN_context,late.LateContactAttribution.__init__
    captured={};pn_calls=[];reuse=[]
    def cached_init(self,owner,params):
        old_init(self,owner,params)
        if len(owner.full)!=701 or owner.offset!=152:return
        for count,values in frames.items():
            gp=params_from_dict(d,values)
            assert asdict(late.clean_params(gp))==asdict(self.params)
            self.guarded_discovery_params[count]=gp
            self.prefixes[count]=(d.structure_params(gp),g.atr_series(owner.full[:count],gp.atr_period))
            reuse.append(count)
        captured['late_owner']=self
    def capture(bars,levels,params,audit=None,**kwargs):
        captured['raw']=[asdict(x) for x in levels]
        print('Raw geometry ready:',len(levels),'native selection starts',flush=True)
        return old_select(bars,levels,params,audit=audit,**kwargs)
    def capture_pn(full,local,history,params):
        begin=time.perf_counter();print('PN closed prefix:',len(full),flush=True)
        result=old_pn(full,local,history,params)
        pn_calls.append(dict(full_count=len(full),local_count=len(local),seconds=round(time.perf_counter()-begin,3)))
        if len(full)==701 and len(local)==549 and 'PN' not in captured:captured['PN']=result
        return result
    s.select_working_levels=capture;pn.build_historical_PN_context=capture_pn;late.LateContactAttribution.__init__=cached_init
    started=time.perf_counter()
    try:after=m['snapshot'].discover_author_daily_levels(read(MARKET)['bars'],reference['as_of_ms'])
    finally:s.select_working_levels=old_select;pn.build_historical_PN_context=old_pn;late.LateContactAttribution.__init__=old_init
    for filename,value in [('snapshot.json',after),('preselection.json',captured['raw']),('historical_PN_context.json',captured['PN'])]:save(out/filename,value)
    owner=captured['late_owner']
    save(out/'guarded_frames.json',dict(source_market_sha256=sha(MARKET),
        frames=[dict(closed_count=c,params=asdict(p)) for c,p in sorted(owner.guarded_discovery_params.items())]))
    after=read(out/'snapshot.json')
    kept=[r for r in after['selection_audit'] if r['decision']=='kept']
    save(out/'working_selection.json',dict(as_of_ms=after['as_of_ms'],selection=kept,selection_count=len(kept)))
    before_map={(r['price'],r['bsu_index']):r for r in reference['selection_audit']}
    after_map={(r['price'],r['bsu_index']):r for r in after['selection_audit']}
    old_kept={r['price'] for r in before_map.values() if r['decision']=='kept'}
    new_kept={r['price'] for r in kept}
    changes=[dict(price=k[0],origin=k[1],old_decision=before_map[k]['decision'],
        new_decision=after_map[k]['decision'],changed_fields=sorted(f for f in before_map[k].keys()|after_map[k].keys()
        if before_map[k].get(f)!=after_map[k].get(f))) for k in before_map if before_map[k]!=after_map[k]]
    checks=dict(raw687_exact=read(out/'preselection.json')==read(BASE/'public_result/preselection.json') and len(captured['raw'])==687,
        full701_PN_exact=read(out/'historical_PN_context.json')==read(ACTIVE/'confirmations_result/historical_PN_context.json'),
        all687_identities_equal=before_map.keys()==after_map.keys(),
        own_strength_all687_equal=all(before_map[k]['independent_strength']==after_map[k]['independent_strength'] for k in before_map),
        own_scores_all687_equal=all(before_map[k]['strength_score']==after_map[k]['strength_score'] for k in before_map),
        catalog_proved_equal=after['formation_catalog']['proved_formation_records']==active['formation_catalog']['proved_formation_records'],
        catalog_pending_equal=after['formation_catalog']['pending_candidates']==active['formation_catalog']['pending_candidates'],
        selector_replay_equal=after['selection_audit']==read(OUT/'final_selector_result/snapshot.json')['selection_audit'],
        sources_unchanged=all(sha(ROOT/p)==h for p,h in bindings.items()),
        trading_disabled=after['automatic_orders_allowed'] is False and after['active_model_connected'] is False)
    save(out/'changes.json',dict(rows=changes,added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept)))
    report=dict(schema='group_native_full_pipeline_v1',checks=checks,all_checks_passed=all(checks.values()),
        source_hashes=bindings,PN_calls=pn_calls,closed_frames_reused=reuse,
        closed_frames_available=sorted(owner.guarded_discovery_params),
        added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept),working_count=len(kept),
        seconds=round(time.perf_counter()-started,3),active_promoted=False,model_retrained=False)
    save(out/'verification.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','closed_frames_reused','closed_frames_available')},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
