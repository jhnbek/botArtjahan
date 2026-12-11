"""Independent lightweight clock/provenance controls; no selector or PN replay."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'mirror_native_integration_20261023'
BINDINGS = {}
CHECKS = []


def read(path):
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding='utf-8-sig'))


def bind(path):
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()


def check(name, value, details=None):
    CHECKS.append(dict(name=name, passed=bool(value), details=details))


def package(name, path):
    spec = importlib.util.spec_from_file_location(name, path/'__init__.py',
                                                 submodule_search_locations=[str(path)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return lambda suffix: importlib.import_module(name+'.engine.'+suffix)


sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'),
               str(T/'level_causal_lineage_20261014')]
get = package('_independent_clock_peer', STAGE/'candidate_clock')
old = package('_independent_clock_peer_base', BASE/'candidate')
d, g, s = (get(x) for x in ['level_discovery','level_structure','level_selection'])
c = get('independent_limit_clock')
history = get('level_history')
old_selection = old('level_selection')
for name in ['independent_limit_clock','independent_limit_foundation','level_selection',
             'level_history','level_structure','reaction_credit_context',
              'level_evidence_strength','fresh_retest_context','breakout_attribution']:
    bind(STAGE/f'candidate_clock/engine/{name}.py')
bind(BASE/'candidate/engine/level_selection.py')
bind(Path(__file__))
data = read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
rows = read(BASE/'integration/candidate/preselection.json')
bars = [d.Bar(**b) for b in data['bars']]
params = g.StructureParams(**data['structure_params'])
atrs = data['atrs']
profile = next(x for x in rows if x['price']==59081.4)['structure']
original = deepcopy(profile)
prepared = c.prepare_recovered_limit_profile(profile,bars,params,atrs)
check('input_profile_not_mutated', profile==original)
check('real_current_proof_permitted', prepared.get('independent_limit_clock_audit',{}).get('permitted'))
marked = [e for e in prepared['events'] if e.get('independent_limit_reaction_clock')]
check('only_actual_two_scoped_endpoints_marked', {e['index'] for e in marked}=={439,458})
check('event_admission_clock_not_backdated',
      all(e['known_index']==458 for e in marked))


def refused(name, sample=None, configuration=None, history_bars=None):
    q = deepcopy(profile if sample is None else sample)
    try:
        out = c.prepare_recovered_limit_profile(q, bars if history_bars is None else history_bars,
                                                params if configuration is None else configuration, atrs)
        markers = [e['index'] for e in out['events'] if e.get('independent_limit_reaction_clock')]
        passed = not markers and not out.get('independent_limit_clock_audit',{}).get('permitted',False)
        check(name, passed, dict(markers=markers,audit=out.get('independent_limit_clock_audit')))
    except Exception as ex:
        check(name, False, dict(exception=type(ex).__name__,message=str(ex)))


refused('before_complete_proof_close', history_bars=bars[:458])
for name, key, value in [('wrong_quote','price',59082.4),('wrong_kind','kind','H'),
                         ('wrong_origin','bsu_index',438)]:
    q=deepcopy(profile);q[key]=value;refused(name,q)
q=deepcopy(profile);q['independent_limit_foundation']['known_at_ms']+=1
refused('wrong_closed_proof_timestamp',q)
for index in [439,458]:
    event=next(e for e in profile['events'] if e['index']==index and e['kind']=='L')
    manual=replace(params,excluded_contacts=(*params.excluded_contacts,
                   (bars[index].open_time,'L',event['price'])))
    refused('manual_constraint_'+str(index),configuration=manual)
    owners=[x for x in params.automatic_origin_events if x['index']==index and x['kind']=='L']
    extra=deepcopy(owners[0]);extra['origin_price']+=0.25
    extra['role']='false_breakout';extra['entry_context_only']=True
    refused('additional_current_LP_owner_'+str(index),
            configuration=replace(params,automatic_origin_events=(*params.automatic_origin_events,extra)))
    stripped=tuple(x for x in params.automatic_origin_events if x not in owners)
    refused('orphan_or_missing_current_owner_'+str(index),
            configuration=replace(params,automatic_origin_events=stripped))
    for role in ['false_breakout','false_breakout_two_bar','chop']:
        q=deepcopy(profile)
        e=next(x for x in q['events'] if x['index']==index and x['kind']=='L')
        e['role']=role;e['entry_context_only']=role!='chop';e['confirms_level']=False
        refused('own_'+role+'_'+str(index),q)
q=deepcopy(profile)
next(e for e in q['events'] if e['index']==458 and e['kind']=='L')['own_geometry_known_index']=459
refused('invalid_second_clock_cannot_leave_first_permission',q)
q=deepcopy(prepared);q.pop('independent_limit_foundation')
refused('absent_proof_clears_stale_permission',q)

p=d.DiscoveryParams()
chop=s.interaction_chopping(bars,59081.4,prepared['events'],atrs,p)
contexts=s.stopping_contexts(bars,59081.4,prepared['events'],p,chop['runs'],origin_index=439)
episodes=s.ordinary_departures(bars,59081.4,prepared['events'],p,contexts=contexts)
old_context=s.stopping_contexts(bars,59081.4,profile['events'],p,chop['runs'],origin_index=439)
baseline=old_selection.ordinary_departures(bars,59081.4,profile['events'],p,contexts=old_context)
check('baseline_delayed_event_has_no_episode',not baseline)
check('current_recovered_real_ordinary_episode',len(episodes)==1)
if len(episodes)==1:
    best=episodes[0]['best']
    check('market_end449_available458',best.get('reaction_end_index')==449
          and best['known_index']==458 and episodes[0]['end_index']==449)
    check('actual_closed_availability',best['known_at_ms']==bars[458].open_time+86400000)
    check('no_real_LP_gain_in_recovered_episode',best['entry_gain_excluded_atr']==0)
    rebased=history.rebase_bar_indices(episodes,152)
    check('global_market_end601_available610',rebased[0]['end_index']==601
          and rebased[0]['best']['reaction_end_index']==601
          and rebased[0]['best']['known_index']==610)
    check('rebase_does_not_change_timestamps',rebased[0]['best']['known_at_ms']==best['known_at_ms']
          and rebased[0]['best']['reaction_end_time']==best['reaction_end_time'])
    event=next(e for e in marked if e['index']==439)
    rebased_event=history.rebase_bar_indices(event,152)
    check('all_nested_marker_and_original_reaction_indices_rebase',
          rebased_event['independent_limit_reaction_clock']['proof_known_index']==610
          and rebased_event['independent_limit_reaction_clock']['origin_index']==591
          and rebased_event['own_geometry_known_index']==591
          and rebased_event['own_geometry_reaction_confirmed_index']==593)

# Downstream episode clustering with legitimately shaped typed clock markers.
# This tests the consumer contract only; synthetic markers do not stand in for
# independent formation proofs in production or in the proof tests above.
DAY=86400000
closes=[102,103,105,99,101,102,105,99,101,101,101]
synthetic=[d.Bar(i*DAY,101,max(106,x),min(98,x),x,0) for i,x in enumerate(closes)]
def event_at(i):
    return dict(index=i,indices=[i],kind='L',price=100.0,atr=1.0,role='touch',
        confirms_level=True,entry_context_only=False,contact_rule='close_wick',known_index=10,
        consumer_scope=c.SCOPE,independent_limit_reaction_clock=dict(
            schema='independent_limit_reaction_availability_v1',market_contact_known_index=i,
            proof_known_index=10,proof_known_at_ms=11*DAY,profile_price=100.0,origin_index=0,
            kind='L',current_owner_and_own_role_verified=True,historical_trading_availability_claimed=False))
separate=s.ordinary_departures(synthetic,100.0,[event_at(0),event_at(5)],p)
check('separate_market_movements_not_merged_by_common_available_clock',
      len(separate)==2 and [x['end_index'] for x in separate]==[2,6]
      and all(x['best']['known_index']==10 for x in separate))
same=s.ordinary_departures(synthetic,100.0,[event_at(0),event_at(1)],p)
check('same_physical_movement_still_single_episode',len(same)==1 and same[0]['end_index']==2)
event=event_at(0)
clock=c.reaction_clock(synthetic,100.,event,{'basis':'clean_hold','known_index':10})
check('future_clean_hold_not_borrowed_for_old_movement',clock['market_ready_index']==10)
check('marker_wrong_quote_refused',c.reaction_clock(synthetic,101.,event,None) is None)
check('marker_before_proof_close_refused',c.reaction_clock(synthetic[:10],100.,event,None) is None)
lp=dict(index=2,indices=[2],kind='L',role='false_breakout',entry_context_only=True,confirms_level=False)
lp_bars=list(synthetic)
lp_bars[3]=d.Bar(3*DAY,105.,110.,104.,108.,0.)
lp_bars[4]=d.Bar(4*DAY,108.,109.,98.,99.,0.)
with_lp=s.ordinary_departures(lp_bars,100.,[event,lp],p)
check('synthetic_LP_positive_gain_remains_excluded',bool(with_lp)
      and with_lp[0]['best']['entry_gain_excluded_atr']==2
      and with_lp[0]['best']['distance_atr']==6
      and with_lp[0]['best']['reaction_end_index']==3)

# Use the actual native adjust method. A matched delayed contact returns None
# before partitioning because its context is not available on the contact bar.
# That None must not authorize newly recovered unpartitioned displacement.
Attribution = get('breakout_attribution').BreakoutAttribution
def native_attribution(identity):
    obj = Attribution.__new__(Attribution)
    obj.offset = 152
    obj.lookup = {identity: [{'synthetic_exact_match': True}]}
    obj.applied = {}
    obj.refused = {}
    return obj
matched = native_attribution((152,100.0,'L'))
check('actual_native_adjust_refuses_delayed_matched_contact',
      matched.adjust(event,None,100.,2,1.,{}) is None)
matched_episodes = s.ordinary_departures(synthetic,100.,[event],p,attribution=matched)
check('matched_chain_cannot_gain_unadjusted_delayed_reaction',not matched_episodes,
      matched_episodes)
matched_context = {'basis':'rejection_tail','known_index':10}
with_context = s.ordinary_departures(synthetic,100.,[event],p,
    contexts={(0,'L'):matched_context},attribution=matched)
check('matched_delayed_context_refusal_audited_without_role_change',not with_context
      and matched_context['basis']=='rejection_tail' and matched_context['known_index']==10
      and matched_context.get('independent_limit_reaction_clock_refusal')==matched.refused.get((152,100.,'L')))
refusal = history.rebase_bar_indices(matched_context.get('independent_limit_reaction_clock_refusal',{}),152)
check('new_refusal_metadata_indices_rebase',refusal.get('contact_index')==152
      and refusal.get('proof_known_index')==162 and refusal.get('event_known_index')==162
      and refusal.get('context_known_index')==162)
for name, identity in [('foreign_price',(152,100.5,'L')),
                       ('foreign_kind',(152,100.,'H')),
                       ('local_index_is_not_global_match',(0,100.,'L'))]:
    result = s.ordinary_departures(synthetic,100.,[event],p,
                                  attribution=native_attribution(identity))
    check('unrelated_attribution_'+name+'_does_not_block',len(result)==1
          and result[0]['best'].get('reaction_end_index')==2)
second_matched = native_attribution((157,100.,'L'))
second = s.ordinary_departures(synthetic,100.,[event_at(0),event_at(5)],p,
                               attribution=second_matched)
check('guard_matches_contact_not_marker_origin',len(second)==1 and second[0]['index']==0)
legacy_event = deepcopy(event)
legacy_event.pop('independent_limit_reaction_clock')
legacy_event['known_index'] = 0
legacy_before = old_selection.ordinary_departures(synthetic,100.,[legacy_event],p,
                                                 attribution=matched)
legacy_after = s.ordinary_departures(synthetic,100.,[legacy_event],p,attribution=matched)
check('unmarked_legacy_reaction_path_unchanged',legacy_before==legacy_after and bool(legacy_after))
check('all_source_hashes_still_match',all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v
                                          for k,v in BINDINGS.items()))
result=dict(schema='independent_delayed_limit_clock_lightweight_controls_v1',
    all_checks_passed=all(x['passed'] for x in CHECKS),checks=CHECKS,
    real_episodes_without_attribution=episodes,baseline_episodes=baseline,
    synthetic_separate_episodes=separate,synthetic_same_episode=same,
    synthetic_native_matched_delayed_episodes=matched_episodes,
    actual_native_adjust_and_matched_clock_guard_tested=True,
    native_attribution_and_full_pipeline_tested_here=False,
    no_native_admission_or_earliest_working_claim=True,
    source_hashes=BINDINGS)
(OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,
                                              allow_nan=False)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(CHECKS),
                      failures=[x for x in CHECKS if not x['passed']]),ensure_ascii=False))
