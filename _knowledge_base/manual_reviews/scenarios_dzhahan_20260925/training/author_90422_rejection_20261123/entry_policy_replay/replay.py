"""Two conditional J0233 windows through the public active entry executor."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,sys
from collections import Counter

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
sys.path.insert(0,str(ROOT))
from knowledge_bot.active_scenario_model import predict_active_scenario,load_active_model
from knowledge_bot.scenario_automatic_confirmation_zone import AUTO_POLICY

DAY=86400000;HOUR=3600000;PRICE=87521.9
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iso(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def bind(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def save(name,x):(OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def hash_obj(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

state_path=T/'TRAINING_STATE.json';state_bytes=state_path.read_bytes();state=read(state_path)
state_keys=['current_model','active_model_manifest','runtime_model_selection','current_model_components','primary_pipeline']
state_view={k:state[k] for k in state_keys}
manifest=T/state['active_model_manifest'];manifest_obj=read(manifest)
model_path=ROOT/manifest_obj['model_path'];model=load_active_model(manifest)
checks={
 'state_model_is_manifest_model':(T/state['current_model']).resolve()==model_path.resolve(),
 'state_primary_model_matches':state['primary_pipeline']['model']==state['current_model'],
 'state_primary_api_matches':state['primary_pipeline']['runtime_entry_function']=='knowledge_bot.active_scenario_model.predict_active_scenario',
 'strict_loader_schema_hash_compatible':model['feature_schema']==manifest_obj['feature_schema']==state['primary_pipeline']['feature_schema'] and sha(model_path)==manifest_obj['model_sha256'],
 'no_historical_fallback':manifest_obj['historical_models_automatic_fallback_allowed'] is False,
 'author_ATR_formula_binding_matches':sha(ROOT/manifest_obj['formula_source'])==manifest_obj['formula_source_sha256'],
}
assert all(checks.values()),checks
save('state_binding.json',{'state_file_SHA256_at_read':hashlib.sha256(state_bytes).hexdigest(),'current_entry_view':state_view,
 'view_sha256':hash_obj(state_view),'manifest':bind(manifest),'model':bind(model_path),'compatible':True})
market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
cache=T/'bybit_history/bybit_linear_BTCUSDT_1h_1762905600000_1767484800000.json'
prior=OUT.parent/'entry_quality_review/report.json'
daily=[dict(b,close_time_ms=b['open_time_ms']+DAY) for b in read(market)['bars']]
hourly=read(cache)['bars']
code_paths=sorted((ROOT/'knowledge_bot').rglob('*.py'))
code_before={p.relative_to(ROOT).as_posix():sha(p) for p in code_paths}
input_before=hash_obj([daily,hourly]);summary=[];windows=[];invariance=[]

def call(d,h,at,signal):
 return predict_active_scenario(d,h,PRICE,at,signal,manifest_path=manifest,
    entry_policy=AUTO_POLICY,market_symbol='BTCUSDT',market_category='linear')

def compact(r):
 ledger=r['daily_prerequisite_ledger'];majority=r['prerequisite_majority'];condition=r.get('execution_condition') or {}
 return {'observed_UTC':iso(r['observed_at_ms']),
    **{k:r.get(k) for k in ['action','execution_signal','predicted_direction','selected_setup','reason','setup_ready','execution_supported','setup_cycle','strategy_family_selection_validated','majority_registry_complete']},
    'D1_prerequisite_counts':majority['counts'],'D1_vote_ids':[{'id':v['prerequisite_id'],'direction':v['direction'],'known_at_ms':v['known_at_ms']} for v in majority['votes']],
    'complete_author_checklist':ledger['complete_author_checklist'],'ledger_limitations':ledger['limitations'],
    'unknown_prerequisites_are_not_false':ledger['unknown_prerequisites_are_not_false'],
    'automatic_D1_approach':ledger.get('automatic_daily_uninterrupted_approach'),
    'model_readiness':r['model_readiness'],
    'full_H1_known_at_ms':condition.get('full_H1_known_at_ms'),'execution_trigger':condition.get('trigger'),
    'daily_LP_status':(r.get('daily_false_breakout') or {}).get('status'),
    'daily_LP_invalidated_at_ms':(r.get('daily_false_breakout') or {}).get('invalidated_at_ms'),
    'prior_ATR_chop':r.get('prior_atr_chop'),
    'automatic_chop_ATR':{k:(r.get('automatic_chop_atr') or {}).get(k) for k in ['applies','status','execution_signal','prerequisite_counts']},
    'automatic_confirmation_zone':r['automatic_confirmation_zone_selection'],
    'direction_guard_blocked':r['prerequisite_majority_guard']['blocked_existing_signal'],
    'expiry':r['setup_expiry'],'result_sha256':hash_obj(r)}

with (OUT/'full_public_trace.jsonl').open('w',encoding='utf-8') as trace:
 for last in [420,428]:
    signal=daily[last]['open_time_ms'];start=signal+DAY;deadline=start+30*HOUR
    points=[]
    for n in range(31):
        at=start+n*HOUR
        d=[b for b in daily if b['close_time_ms']<=at]
        h=[b for b in hourly if b['close_time_ms']<=at]
        assert len(h)>=10 and h[-1]['close_time_ms']==at
        result=call(d,h,at,signal)
        trace.write(json.dumps({'signal_D1_index':last,'hours_after_setup':n,'input_closed_D1_count':len(d),'input_closed_H1_count':len(h),'result':result},ensure_ascii=False,separators=(',',':'))+'\n')
        point={'signal_D1_index':last,'hours_after_setup':n,**compact(result)}
        points.append(point);summary.append(point)
        if n in [0,2,30]:
            full=call(daily,hourly,at,signal)
            future_d=[{**b,**{k:b[k]*10 for k in ['open','high','low','close']}} if b['close_time_ms']>at else b for b in daily]
            future_h=[{**b,**{k:b[k]*10 for k in ['open','high','low','close']}} if b['close_time_ms']>at else b for b in hourly]
            poisoned=call(future_d,future_h,at,signal)
            inv={'signal_D1_index':last,'hours_after_setup':n,'prefix_equals_full_saved_input':result==full,'prefix_equals_future_poisoned_input':result==poisoned}
            invariance.append(inv)
    positive=[p for p in points if p['execution_signal']]
    windows.append({'signal_D1_index':last,'setup_known_UTC':iso(start),'deadline_exclusive_UTC':iso(deadline),
        'boundary_count':len(points),'conditional_signal_count':len(positive),'conditional_signals':positive,
        'action_counts':dict(Counter(p['action'] for p in points)),
        'reason_counts':dict(Counter(p['reason'] for p in points)),
        'counts_at_formation':points[0]['D1_prerequisite_counts'],
        'votes_at_formation':points[0]['D1_vote_ids'],
        'approach_at_formation':points[0]['automatic_D1_approach'],
        'expiry_at_deadline':points[-1]['expiry'],
        'signal_count_is_not_trade_count':True})

checks.update({
 'exactly_62_boundary_predictions':len(summary)==62,
 'all_six_full_prefix_and_future_poison_comparisons_pass':len(invariance)==6 and all(x['prefix_equals_full_saved_input'] and x['prefix_equals_future_poisoned_input'] for x in invariance),
 'expiry_denies_signal_at_both_30h_deadlines':all(x['expiry_at_deadline']['expired'] and not summary[i*31+30]['execution_signal'] for i,x in enumerate(windows)),
 'original_setup_deadlines_not_reset':all(p['expiry']['deadline_ms']==daily[p['signal_D1_index']]['close_time_ms']+30*HOUR and p['expiry']['setup_known_at_ms']==daily[p['signal_D1_index']]['close_time_ms'] and p['expiry']['confirmation_or_zone_resets_clock'] is False for p in summary),
 'no_SHORT_against_observed_LONG_majority':all(p['action']!='short' for p in summary),
 'input_OHLC_not_mutated':input_before==hash_obj([daily,hourly]),
 'runtime_Python_sources_unchanged':code_before=={p.relative_to(ROOT).as_posix():sha(p) for p in code_paths},
 'active_model_hash_unchanged':sha(model_path)==manifest_obj['model_sha256'],
 'active_manifest_unchanged':read(manifest)==manifest_obj,
 'entry_STATE_view_unchanged':{k:read(state_path)[k] for k in state_keys}==state_view,
})
save('boundary_summary.json',summary)
save('prefix_invariance.json',invariance)
save('runtime_source_bindings.json',code_before)
module_sources=[]
for name,module in sorted(sys.modules.items()):
 path=getattr(module,'__file__',None)
 if name.startswith('knowledge_bot') and path and Path(path).suffix=='.py':module_sources.append(bind(Path(path)))
report={'schema':'J0233_active_public_policy_two_conditional_windows_v1',
 'created_UTC':datetime.now(timezone.utc).isoformat(),
 'scope':'Full current PUBLIC entry executor, conditional on supplied 87521.9 level and explicit dated D1 setup; two 30h H1 windows only, no downloads or outcome/portfolio replay.',
 'API':'knowledge_bot.active_scenario_model.predict_active_scenario','entry_policy':AUTO_POLICY,
 'source_bindings':[bind(p) for p in [manifest,model_path,market,cache,prior,Path(__file__)]],
 'state_binding':bind(OUT/'state_binding.json'),'imported_runtime_sources':module_sources,
 'optional_source_review_overrides':None,'author_qualitative_features_invented':False,
 'level':PRICE,'symbol':'BTCUSDT','category':'linear','windows':windows,
 'full_trace':bind(OUT/'full_public_trace.jsonl'),'boundary_summary':bind(OUT/'boundary_summary.json'),
 'prefix_invariance':bind(OUT/'prefix_invariance.json'),'runtime_source_bindings':bind(OUT/'runtime_source_bindings.json'),
 'interpretation':[
   'Every saved result was obtained through the strict manifest-bound public API, including its learned model, daily prerequisite direction, available automatic approach/chop policy, confirmation-zone selection, original expiry and final direction guards. No single D1-LP function substituted for the chain.',
   'No optional scenario-specific reviewed context was supplied. The executor reports its D1 checklist/registry incomplete: absent automatic evidence is not proof that qualitative rounding/accumulation/adhesion/retest facts are absent.',
   'This is conditional entry-policy inference at an externally supplied level. The public entry API does not discover or historically admit levels; earliest full historical working selection of this group remains unproved. Geometrically known 395H/418L mirror is not a historical final-selection certificate.',
   'H1 boundary observations do not rule out an earlier within-hour execution. The first event has possible zone reachability before the first H1 closes, but no observed intrabar quote was fabricated for this replay.',
   'Conditional signals are not actual orders or profitable trades. No slippage, stop/target outcome, repeated-entry portfolio state or win rate was calculated. A later signal from another family within the same original 30h window, if present, is retained in the trace rather than hidden.',
   'Current level research rejects the original J0233 group. This replay cannot promote it or overturn the saved author refusal merely because a conditional entry exists.'
 ],
 'specific_remaining_blockers':[
   'No historical working-level selection snapshot/certificate has been reproduced for the two setup cutoffs.',
   'The complete CURRENT implemented entry chain is replayed, but its own qualitative prerequisite registry is not complete; no new source-reviewed context exists for these two events.',
   'No minute/tick execution observation used to resolve the first within-H1 zone crossing; H1 reachability alone is not an executed trade.',
   'No established executed entry with specified stop/target and event ordering; profitability remains uncomputed.'
 ],'runtime_modified':False,'model_retrained':False,'candidate_modified':False,
 'historical_trade_eligibility_proved':False,'actual_executed_trades':None,'profitable_trades':None,
 'author_question_needed_now':False,'checks':checks,'all_checks_pass':all(checks.values())}
save('report.json',report)
print(json.dumps({'all_checks_pass':report['all_checks_pass'],'checks':len(checks),'report_sha256':sha(OUT/'report.json'),
 'windows':[{'signal_D1_index':x['signal_D1_index'],'actions':x['action_counts'],'signals':[{'time':y['observed_UTC'],'action':y['action'],'setup':y['selected_setup'],'reason':y['reason']} for y in x['conditional_signals']]} for x in windows]},ensure_ascii=False))
assert all(checks.values()),checks
