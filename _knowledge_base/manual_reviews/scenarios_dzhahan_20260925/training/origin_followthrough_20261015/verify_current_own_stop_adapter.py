
"""Smoke and causality checks for the explicit-geometry own-stop adapter."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import importlib,importlib.util,json,sys
D=Path(__file__).resolve().parent
T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(D),str(T/'level_chop_context_20261014'),str(R)]
import current_own_stop_adapter as a
def load(name,path,package=False):
 spec=importlib.util.spec_from_file_location(name,path,submodule_search_locations=[str(path.parent)] if package else None)
 module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
candidate=T/'local_chop_neighbor_20261015/candidate'
name='_own_stop_adapter_smoke_geometry'
load(name,candidate/'__init__.py',True)
g=importlib.import_module(name+'.engine.level_structure')
legacy=load('_own_stop_adapter_legacy_reference',T/'author_origin_stop_20261014/own_stop_feature.py')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(R).as_posix(),'sha256':sha(p)}
def main():
 context_path=D/'current_context_inputs.json';ctx=read(context_path);daily=ctx['daily'];cutoff=ctx['as_of_ms'];events=ctx['context_events'];origins=ctx['independent_confirmed_PN_origins']
 context_copy=deepcopy(ctx);checks=[]
 protected=[*sorted((R/'knowledge_bot').glob('*.py')),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
 protected_sha={str(p):sha(p) for p in protected}
 def check(n,v):checks.append({'name':n,'pass':bool(v)});assert v,n
 def raises(n,call,error):
  try:call()
  except ValueError as exc:check(n,str(exc)==error);return
  except RuntimeError as exc:check(n,str(exc)==error);return
  raise AssertionError(n)
 def evaluate(price,kind,date,when=cutoff,rows=daily,ev=events,pn=origins,geo=g):
  return a.own_stop_feature(rows,when,origin_time_ms=a.timestamp(date),price=price,kind=kind,geometry_module=geo,context_events=ev,independent_confirmed_PN_origins=pn)
 may_identity=(107134.3,'H','2025-05-19T00:00:00+00:00')
 aug_identity=(107432.6,'L','2025-08-29T00:00:00+00:00')
 may=evaluate(*may_identity);aug=evaluate(*aug_identity)
 check('history_frame_matches_capture',daily[0]['open_time_ms']==ctx['history_start_time'] and ctx['history_start_index']==152)
 check('engineering_defaults_remain15_and1point5',g.StructureParams().reaction_bars==15 and g.StructureParams().strong_reaction_atr==1.5)
 check('May19_not_observed_not_a_negative_label',may['witness'] is None and may['author_rejection_inferred'] is False)
 check('Aug29_first_known_after_Sep11_close',aug['witness']['known_at_ms']==a.timestamp('2025-09-12T00:00:00+00:00'))
 check('Aug29_exact_ATR_and_excluded_LP_gain',abs(aug['witness']['origin_prior_author_ATR']-3595.5)<1e-8 and abs(aug['witness']['LP_positive_gain_excluded']-1417.2)<1e-8)
 check('Aug29_ordinary_displacement_independent',abs(aug['witness']['ordinary_reaction_atr']-(115440.1-107432.6-1417.2)/3595.5)<1e-10)
 for identity,current in [(may_identity,may),(aug_identity,aug)]:
  price,kind,date=identity
  old=legacy.own_stop_feature(daily,cutoff,origin_time_ms=a.timestamp(date),price=price,kind=kind,context_events=events)
  check('legacy_feature_same_witness_'+str(price),old['status']==current['status'] and old['witness']==current['witness'])
  for point in current['prefix_context_counts']:
   now=point['cutoff_ms']
   check('prefix_counts_'+str(price)+'_'+str(point['closed_count']),point['automatic_events']==sum(a.timestamp(e['known_time'])+a.DAY<=now for e in events) and point['independent_PN_origins']==sum(e['known_at_ms']<=now for e in origins))
 full=a.closed_bars(daily,cutoff);params=a.prefix_params(full,events,g,independent_confirmed_PN_origins=origins)
 check('all386_events38_PN_forwarded',len(params.automatic_origin_events)==386 and len(params.independent_confirmed_PN_origins)==38)
 check('all_current_exclusions_preserved',set(params.automatic_origin_exclusions)==set(map(tuple,ctx['automatic_origin_exclusions'])))
 proof=aug['witness']['known_at_ms']
 prefix_evidence=[]
 for when in range(a.timestamp(aug_identity[2])+a.DAY,proof+2*a.DAY+1,a.DAY):
  found=evaluate(*aug_identity,when=when);prefix_evidence.append({'as_of_UTC':a.utc(when),'status':found['status'],'witness':found['witness']})
  check('closed_prefix_'+a.utc(when),found['witness'] is None if when<proof else found['witness']==aug['witness'])
 check('origin_unclosed_before_Aug30',evaluate(*aug_identity,when=a.timestamp(aug_identity[2])+a.DAY-1)['status']=='origin_not_closed')
 future_event={'known_time':a.utc(proof+a.DAY),'known_index':'unvalidated_future','suppressed_contacts':None}
 future_PN={'known_at_ms':proof+a.DAY,'known_index':'unvalidated_future','index':None}
 check('future_event_and_PN_not_consumed',evaluate(*aug_identity,when=proof,ev=[*events,future_event],pn=[*origins,future_PN])==evaluate(*aug_identity,when=proof))
 poisoned=[r for r in daily if r['open_time_ms']<proof]+[{'open_time_ms':proof,'open':float('nan'),'high':-1,'low':9e99,'close':None}]
 check('unfinished_invalid_OHLC_not_consumed',evaluate(*aug_identity,when=proof,rows=poisoned)==evaluate(*aug_identity,when=proof))
 wrong=deepcopy(origins[0]);wrong['known_index']+=152
 raises('PN_mixed_global_frame_rejected',lambda:a.prefix_params(full,[],g,independent_confirmed_PN_origins=[wrong]),'PN_known_time_mismatch')
 wrong=deepcopy(origins[0]);wrong['price']+=1
 raises('PN_wrong_exact_wick_rejected',lambda:a.prefix_params(full,[],g,independent_confirmed_PN_origins=[wrong]),'PN_origin_not_exact_own_wick')
 wrong=deepcopy(origins[0]);wrong['known_at_ms']+=a.DAY
 raises('PN_known_close_mismatch_rejected',lambda:a.prefix_params(full,[],g,independent_confirmed_PN_origins=[wrong]),'PN_known_time_mismatch')
 wrong=deepcopy(origins[0]);wrong['lineage_status']='pending'
 raises('pending_PN_not_forwarded',lambda:a.prefix_params(full,[],g,independent_confirmed_PN_origins=[wrong]),'PN_origin_not_retained')
 wrong=deepcopy(origins[0]);wrong['evidence']['confirmation']['known_index']=wrong['known_index']+1
 raises('future_PN_confirmation_rejected',lambda:a.prefix_params(full,[],g,independent_confirmed_PN_origins=[wrong]),'PN_confirmation_from_future')
 wrong=deepcopy(events[0]);wrong['known_index']+=152
 raises('event_mixed_global_frame_rejected',lambda:a.prefix_params(full,[wrong],g),'external_event_known_time_mismatch')
 wrong=deepcopy(events[0]);wrong['known_time']=wrong['known_time'][:19]
 raises('naive_context_time_rejected',lambda:a.prefix_params(full,[wrong],g),'context_timestamp_requires_timezone')
 raises('unrelated_own_price_rejected',lambda:evaluate(107432.7,*aug_identity[1:]),'origin_not_exact_own_wick')
 fake=SimpleNamespace(StructureParams=lambda:replace(g.StructureParams(),reaction_bars=16))
 raises('changed_engineering_horizon_rejected',lambda:evaluate(*aug_identity,geo=fake),'frozen_engineering_defaults_changed')
 check('inputs_not_mutated',ctx==context_copy)
 check('runtime_and_models_unchanged',all(sha(Path(path))==digest for path,digest in protected_sha.items()))
 report={'schema':'current_own_stop_adapter_smoke_v1','checks':checks,'all_passed':True,'passed':len(checks),'May19':may,'Aug29':aug,'Aug29_closed_prefixes':prefix_evidence,'context_counts':{'daily':len(daily),'history_offset':ctx['history_start_index'],'events':len(events),'retained_PN_origins':len(origins)},'comparison':'For these two identities the updated explicit-current geometry plus causal PN transport reproduces the old measured own-held witness/status. This is a plumbing validation, not a new ranking improvement.','limits':['No full discovery or retraining performed.','Existing retrospective context proposals are filtered by known closed times; complete streaming origin-graph discovery is not claimed.','15 bars and1.5ATR remain engineering defaults, not an author definition of reversal.','No interpretation of unanswered Aug30/Sep1 author questions is encoded.','A missing feature is not an author rejection; observed held departure is not a universal trend reversal.'],'bindings':[bind(p) for p in [D/'current_own_stop_adapter.py',D/'verify_current_own_stop_adapter.py',context_path,T/'author_origin_stop_20261014/own_stop_feature.py',candidate/'engine/level_structure.py',candidate/'author_scale.py',candidate/'pn.py',D/'capture_context.py']],'runtime_or_model_changed':False,'score_or_admission_changed':False}
 (D/'current_own_stop_smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'checks':len(checks),'pass':True,'May19':may['status'],'Aug29_known':aug['witness']['known_at_UTC'],'Aug29_ATR':aug['witness']['ordinary_reaction_atr']}))
if __name__=='__main__':main()
