"""Bounded own-OHLC episode review; no selector, PN or foreign attribution."""
from pathlib import Path
from dataclasses import replace
from datetime import datetime,timezone
import importlib.util,json,sys,hashlib,time,math
OUT=Path(__file__).resolve().parent;T=OUT.parents[1];BASE=T/'own_strength_selection_20261120';ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir());DAY=86400000

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def main():
 assert not (OUT/'evidence.json').exists(),'Review outputs are immutable'
 sys.path.insert(0,str(BASE));spec=importlib.util.spec_from_file_location('_episode_review_package',BASE/'replay_selection.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
 modules=loader.package(BASE/'candidate','_own_episode_quality_review');d=modules['engine.level_discovery'];s=modules['engine.level_selection'];h=modules['engine.level_history'];g=importlib.import_module('_own_episode_quality_review.engine.level_structure');m=importlib.import_module('_own_episode_quality_review.engine.independent_mirror_certificate');term=importlib.import_module('_own_episode_quality_review.engine.reaction_termination');credit=importlib.import_module('_own_episode_quality_review.engine.reaction_credit_context');clock=importlib.import_module('_own_episode_quality_review.engine.independent_limit_clock');own=importlib.import_module('_own_episode_quality_review.engine.independent_strength')
 snapshot=read(BASE/'public_result/snapshot.json');frame=read(BASE/'selector_input.json');offset=frame['working_offset'];market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json';market_rows=[r for r in read(market)['bars'] if r['open_time_ms']+DAY<=snapshot['as_of_ms']];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ['open','high','low','close']),0.) for r in market_rows][offset:]
 fields=frame['params']
 for name in ['excluded_level_prices','excluded_contacts','automatic_origin_exclusions']:fields[name]=tuple(tuple(v) if isinstance(v,list) else v for v in fields[name])
 for name in ['automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence']:fields[name]=tuple(fields[name])
 p=d.DiscoveryParams(**fields);raw=read(BASE/'public_result/preselection.json');result={};checks={};prefixes={};trace_cases={};started=time.perf_counter()
 for price,cutoffs in [(116123.,[355,356,359,360,370,371,373,376,378,381]),(114710.,[276,278,329,330,331,335])]:
  level=d.Level(**next(r for r in raw if r['price']==price));row=next(r for r in snapshot['selection_audit'] if r['price']==price);comparator=own.IndependentStrengthComparator();atrs=g.atr_series(bars,p.atr_period)
  current=comparator.calculate(bars,level,p,as_of_ms=bars[-1].open_time+DAY,atrs=atrs);global_current=h.rebase_bar_indices(current,offset);result[str(price)]=global_current
  checks[f'{price}_current_own_episodes_reproduced_exact']=global_current['reaction_episodes']==row['independent_strength']['reaction_episodes']
  checks[f'{price}_current_own_score_reproduced_exact']=global_current['score']==row['independent_strength']['score']
  prefixes[str(price)]=[]
  for cutoff in cutoffs:
   prefix=bars[:cutoff-offset+1];v=comparator.calculate(prefix,level,p,as_of_ms=prefix[-1].open_time+DAY,atrs=atrs[:len(prefix)]);v=h.rebase_bar_indices(v,offset)
   prefixes[str(price)].append(dict(cutoff_index=cutoff,as_of_ms=prefix[-1].open_time+DAY,as_of_UTC=utc(prefix[-1].open_time+DAY),score=v['score'],own_reaction_episodes=v['reaction_episodes'],clean_limit_group=v['profile']['clean_limit_group'],origin_valid=v['origin_strength_evidence']['valid'],origin_own_reactions=v['origin_strength_evidence']['own_reactions'],contexts=v['stopping_contexts']))
  profile=current['profile'];events=profile['events'];contexts={(r['index'],r['kind']):{k:v for k,v in r.items() if k not in ('index','kind')} for r in current['stopping_contexts']};witnesses=term.prior_closed_own_lp_witnesses(bars,price,events)
  for contact in ([356,371] if price==116123. else [276,329,330]):
   i=contact-offset;event=next(e for e in events if e['index']==i and e.get('confirms_level'));context=contexts[(i,event['kind'])];minimum=1.5 if profile.get('clean_limit_group') else p.working_min_reaction_atr
   forbidden={j for e in events if e.get('entry_context_only') for j in e.get('indices',[e['index']])};patterns=[set(e.get('indices',[e['index']])) for e in events if e.get('entry_context_only')];pattern_clocks=[e.get('known_index') for e in events if e.get('entry_context_only')]
   sign=1 if event['kind']=='L' else -1;previous=price;path=0.;entry_gain=0.;seen=set();started_reaction=False;best=None;steps=[];stop=None
   for j in range(i,min(len(bars),i+p.working_reaction_bars+1)):
    termination=term.prior_entry_termination_at(witnesses,patterns,i,j,context,pattern_known_indices=pattern_clocks)
    if termination:stop=dict(reason='prior_entry_termination',index=j+offset,proof=h.rebase_bar_indices(termination,offset));break
    close=bars[j].close;disp=sign*(close-price);step=sign*(close-previous);path+=abs(close-previous);previous=close
    if j in forbidden:
     entry_gain+=max(0.,step);seen.update(n for n,indices in enumerate(patterns) if j in indices)
     if len(seen)>1 and not(context['basis']=='clean_hold' and context['known_index']<=j):stop=dict(reason='repeated_entry_patterns',index=j+offset);break
     steps.append(dict(index=j+offset,date=market_rows[j+offset]['open_time'][:10],entry_pattern=True,entry_gain=entry_gain));continue
    if disp<0:stop=dict(reason='own_level_close_reclaim',index=j+offset);break
    ordinary=max(0.,disp-entry_gain);ordinary_path=max(0.,path-entry_gain);distance=ordinary/event['atr'];efficiency=ordinary/ordinary_path if ordinary_path else 0.
    if distance>=p.working_reaction_start_atr:started_reaction=True
    if context['basis']!='clean_hold' and not started_reaction and j-i>=p.working_reaction_start_bars:stop=dict(reason='no_fast_start',index=j+offset);break
    eligible=distance>=minimum and efficiency>=p.working_min_reaction_efficiency and j>=event['known_index'] and j>=context['known_index'];quality=min(distance,4.)*efficiency
    if eligible and (best is None or quality>best['quality']):best=dict(index=contact,known_index=j+offset,quality=quality,distance_atr=distance,efficiency=efficiency)
    steps.append(dict(index=j+offset,date=market_rows[j+offset]['open_time'][:10],close=close,step_in_reaction_direction=step,displacement=ordinary,distance_atr=distance,path=ordinary_path,efficiency=efficiency,quality_if_eligible=quality,eligible=eligible,best_known_index=best['known_index'] if best else None,entry_gain_excluded=entry_gain))
   actual=s.ordinary_departures(bars,price,[event]+[e for e in events if e.get('entry_context_only')],replace(p,automatic_origin_events=(),automatic_origin_exclusions=(),research_PN_lineage_origins=(),working_breakout_attribution=False),minimum,contexts=contexts,attribution=None,role_events=events);actual=h.rebase_bar_indices(actual,offset)
   actual_best=actual[0]['best'] if actual else None
   checks[f'{price}_{contact}_step_trace_matches_native_best']=((best is None and actual_best is None) or best is not None and actual_best is not None and all(best[k]==actual_best[k] for k in ('index','known_index','quality','distance_atr','efficiency')))
   key=f'{price}:{contact}';trace_cases[key]=dict(price=price,contact_index=contact,event=h.rebase_bar_indices(event,offset),context=h.rebase_bar_indices(context,offset),current_minimum=minimum,continuation_credit_exclusion=credit.excluded_reaction_credit(bars,price,event,events,context),delayed_clock=clock.reaction_clock(bars,price,event,context,attribution=None),historical_termination_witnesses=h.rebase_bar_indices(witnesses,offset),within_forward_window_role_events=h.rebase_bar_indices([e for e in events if i<=e['index']<=i+p.working_reaction_bars],offset),prior_role_events=h.rebase_bar_indices([e for e in events if i-2<=e['index']<i],offset),steps=steps,termination=stop,best=best,actual_native_result=actual,OHLC=[dict(index=j,**{k:market_rows[j][k] for k in ('open_time','open_time_ms','open','high','low','close')}) for j in range(max(0,contact-3),min(len(market_rows),contact+p.working_reaction_bars+1))])
 paths=[BASE/'public_result/snapshot.json',BASE/'public_result/preselection.json',BASE/'selector_input.json',market,Path(__file__),*[BASE/'candidate/engine'/f for f in ('level_selection.py','independent_strength.py','level_evidence_strength.py','reaction_termination.py','reaction_credit_context.py','independent_limit_clock.py','continuation_context.py','level_structure.py')],T/'author_116123_rejection_20261120/author_instruction.json',T/'author_116123_rejection_20261120/local_status_reply.json']
 evidence=dict(schema='own_reaction_episode_closed_prefix_audit_v1',all_checks_passed=all(checks.values()),checks=checks,scope='Two own level computations and16 historical own-geometry prefixes; no PN discovery, no population selector, no foreign attribution, no code mutation.',elapsed_seconds=time.perf_counter()-started,offset=offset,current_recomputed=result,closed_prefixes=prefixes,episodes=trace_cases,source_hashes={rel(x):sha(x) for x in paths})
 (OUT/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(all_checks_passed=evidence['all_checks_passed'],checks=checks,elapsed_seconds=evidence['elapsed_seconds'],prefixes={k:[dict(cutoff=x['cutoff_index'],episodes=[(q['index'],q['end_index'],q['best']['quality']) for q in x['own_reaction_episodes']],group=x['clean_limit_group']) for x in v] for k,v in prefixes.items()}),ensure_ascii=False,indent=2))
 assert evidence['all_checks_passed']
if __name__=='__main__':main()
