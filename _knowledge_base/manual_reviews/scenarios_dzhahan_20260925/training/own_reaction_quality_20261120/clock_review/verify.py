"""Independent bounded review of the relaxed-minimum availability adapter."""
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
from copy import deepcopy
import importlib.util,importlib,json,sys,hashlib,math
O=Path(__file__).resolve().parent;STAGE=O.parent;T=STAGE.parent;BASE=T/'own_strength_selection_20261120';ROOT=next(p for p in O.parents if (p/'knowledge_bot').is_dir());DAY=86400000
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()
def main():
 assert not (O/'report.json').exists(),'Completed independent report is immutable'
 sys.path.insert(0,str(BASE));spec=importlib.util.spec_from_file_location('_minimum_clock_loader',BASE/'replay_selection.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
 m=loader.package(STAGE/'candidate','_minimum_clock_review');d=m['engine.level_discovery'];s=m['engine.level_selection'];h=m['engine.level_history'];g=importlib.import_module('_minimum_clock_review.engine.level_structure');comp=importlib.import_module('_minimum_clock_review.engine.independent_strength');clock=importlib.import_module('_minimum_clock_review.engine.independent_limit_clock');adapter=importlib.import_module('_minimum_clock_review.engine.reaction_minimum_clock')
 paths=list((STAGE/'candidate').rglob('*.py'));before={rel(p):sha(p) for p in paths};checks={};diagnostics={}
 frame=read(BASE/'selector_input.json');snapshot=read(BASE/'public_result/snapshot.json');raw=read(BASE/'public_result/preselection.json');market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json';rows=[r for r in read(market)['bars'] if r['open_time_ms']+DAY<=snapshot['as_of_ms']];offset=frame['working_offset'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows][offset:]
 fields=frame['params']
 for name in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):fields[name]=tuple(tuple(v) if isinstance(v,list) else v for v in fields[name])
 for name in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):fields[name]=tuple(fields[name])
 p=d.DiscoveryParams(**fields);atrs=g.atr_series(bars,p.atr_period)
 for price in (114710.,116123.):
  lv=d.Level(**next(r for r in raw if r['price']==price));c=comp.IndependentStrengthComparator();v=c.calculate(bars,lv,p,as_of_ms=bars[-1].open_time+DAY,atrs=atrs);v=h.rebase_bar_indices(v,offset);old=next(r for r in snapshot['selection_audit'] if r['price']==price)['independent_strength'];checks[f'{price}_current_score_unchanged']=v['score']==old['score'];checks[f'{price}_current_episode_qualities_unchanged']=[e['best']['quality'] for e in v['reaction_episodes']]==[e['best']['quality'] for e in old['reaction_episodes']];diagnostics[str(price)]=v['reaction_episodes']
  if price==114710.:
   for index in (278,329,330):
    b=bars[:index-offset+1];q=c.calculate(b,lv,p,as_of_ms=b[-1].open_time+DAY,atrs=atrs[:len(b)]);q=h.rebase_bar_indices(q,offset);diagnostics[f'114710_prefix{index}']=q['reaction_episodes'];checks[f'prefix{index}_clock_correct']=(not q['reaction_episodes']) if index<330 else (q['reaction_episodes'][0]['best']['known_index']==330 and q['reaction_episodes'][0]['end_index']==278 and q['reaction_episodes'][0]['best']['reaction_end_index']==278 and q['reaction_episodes'][0]['best']['known_at_ms']==rows[330]['open_time_ms']+DAY)
 closes=[101.,101.6,101.7,99.,101.65,101.75,99.,99.]
 synthetic=[d.Bar(i*DAY,100.5,max(102.,x),min(99.5,x),x,0.) for i,x in enumerate(closes)]
 event=lambda i,kind='L':dict(index=i,kind=kind,price=100.,role='touch',confirms_level=True,entry_context_only=False,known_index=i,indices=[i],atr=1.)
 context=lambda i:dict(basis='rejection_tail',known_index=i,tail_atr=.5,arrival_atr=1.,formation_chop=[])
 profile=dict(clean_limit_group=dict(indices=[4,5],kind='L',known_index=5),reinforced_round_origin=None)
 minimum,proof=adapter.reaction_minimum(synthetic,profile,p)
 def run(bs=synthetic,ev=None,evidence=proof,limit=minimum):
  ev=[event(1)] if ev is None else ev;cx={(e['index'],e['kind']):context(e['index']) for e in ev};return s.ordinary_departures(bs,100.,ev,p,limit,contexts=cx,role_events=ev,minimum_evidence=evidence)
 v=run();checks['conditional_episode_end2_known5']=v[0]['end_index']==2 and v[0]['best']['known_index']==5 and v[0]['best']['reaction_end_index']==2
 reflected=[d.Bar(b.open_time,200-b.open,200-b.low,200-b.high,200-b.close,0.) for b in synthetic];vH=run(reflected,[event(1,'H')]);checks['H_L_symmetric_qualities_and_clocks']=vH[0]['best']['quality']==v[0]['best']['quality'] and vH[0]['end_index']==2 and vH[0]['best']['known_index']==5
 stronger=deepcopy(synthetic);stronger[1]=d.Bar(DAY,100.5,103.,99.5,102.5,0.);high=run(stronger);checks['default_threshold_no_late_group_dependency']=high[0]['best']['known_index']==1 and 'minimum_evidence' not in high[0]['best']
 two=run(ev=[event(1),event(4)]);checks['physical_end_preserves_separate_later_episode']=len(two)==2 and [x['end_index'] for x in two]==[2,5]
 original=clock.reaction_clock
 try:
  clock.reaction_clock=lambda *args,**kwargs:dict(market_ready_index=1,available_index=6)
  both=run();checks['composition_uses_later_existing_delay']=both[0]['best']['known_index']==6 and both[0]['best']['reaction_end_index']==2 and both[0]['best']['independent_limit_delayed_admission'] is True
  clock.reaction_clock=lambda *args,**kwargs:dict(market_ready_index=1,available_index=4)
  both=run();checks['composition_uses_later_minimum_proof']=both[0]['best']['known_index']==5 and both[0]['best']['reaction_end_index']==2
 finally:clock.reaction_clock=original
 invalid=[dict(indices=[4,5],kind='L',known_index=8),dict(indices=[4,5],kind='L',known_index=True),dict(indices=[4,5],kind='L',known_index=None),dict(indices=[4,6],kind='L',known_index=5),dict(indices=[],kind='L',known_index=5),dict(indices=[4,5],kind='X',known_index=5),dict(indices=[4,'5'],kind='L',known_index=5)]
 for n,q in enumerate(invalid):
  lo,ev=adapter.reaction_minimum(synthetic,dict(clean_limit_group=q),p);checks[f'malformed_or_future_group_{n}_uses_default']=(lo==2. and ev is None and not run(evidence=ev,limit=lo))
 lo,ev=adapter.reaction_minimum(synthetic[:5],profile,p);checks['proof_after_asof_unavailable']=lo==2. and ev is None
 bothprofiles=deepcopy(profile);bothprofiles['reinforced_round_origin']=dict(indices=[1,3],kind='H',known_index=3);lo,ev=adapter.reaction_minimum(synthetic,bothprofiles,p);checks['earliest_independently_enabling_native_proof_used']=ev['known_index']==3 and ev['basis']=='reinforced_round_origin'
 checks['candidate_sources_unchanged_during_review']=all(sha(ROOT/path)==value for path,value in before.items())
 oldhelpers=BASE/'candidate/engine';checks['existing_independent_limit_clock_source_unchanged']=(oldhelpers/'independent_limit_clock.py').read_bytes()==(STAGE/'candidate/engine/independent_limit_clock.py').read_bytes()
 sourcepaths=[Path(__file__),BASE/'selector_input.json',BASE/'public_result/snapshot.json',BASE/'public_result/preselection.json',market,STAGE/'episode_review/evidence.json',STAGE/'episode_review/report.json']
 report=dict(schema='independent_minimum_clock_review_v1',all_checks_passed=all(checks.values()),checks=checks,diagnostics=diagnostics,scope='Read-only candidate review with real114710 prefixes and synthetic consumer contracts. No PN/full selector replay.',recommendation='Bounded clock correction passes these controls. It preserves scores and physical episodes while delaying conditional evidence. Full population/public verification remains root scope.',required_corrections=[],limitations=['reaction_minimum is an adapter over trusted native clean_limit_group/reinforced_round_origin producers, not a public independent group-certification API. It checks index/side shape but does not reprove contact geometry or external timestamps. Do not pass arbitrary foreign/group payloads as admitted evidence.','The existing delayed-limit clock was not regenerated through PN discovery. Composition is tested at the consumer boundary using two controlled valid-clock returns; the underlying helper source is byte unchanged.','This corrects availability provenance. It does not resolve116123 versus114710 comparative reaction quality or authorize an entry.'],source_hashes={**before,**{rel(x):sha(x) for x in sourcepaths}})
 (O/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],sha256=sha(O/'report.json'),diagnostics=diagnostics),ensure_ascii=False,indent=2));assert report['all_checks_passed']
if __name__=='__main__':main()
