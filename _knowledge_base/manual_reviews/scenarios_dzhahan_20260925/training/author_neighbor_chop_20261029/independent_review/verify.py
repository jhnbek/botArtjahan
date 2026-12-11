"""Independent bounded guards; no selector or PN replay and no candidate writes."""
from pathlib import Path
import copy
import hashlib
import importlib
import json
import sys
import types

ROOT=Path(r'C:/Projects/bot_treiding/botArtjahan')
T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
CAND=STAGE/'candidate'
BASE=T/'foundation_quality_20261027'
checks={}
def check(name,value):checks[name]=bool(value)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

package=types.ModuleType('independent_clock_engine')
package.__path__=[str(CAND/'engine')]
sys.modules[package.__name__]=package
clock=importlib.import_module(package.__name__+'.held_salience_clock')
salience=importlib.import_module(package.__name__+'.origin_salience')
history=importlib.import_module(package.__name__+'.level_history')

profile={'price':100.0,'chopping_runs':[{'indices':[50,51]}]}
events=[{'index':3,'known_index':3,'kind':'L','price':100.0,'role':'touch','confirms_level':True},
        {'index':4,'known_index':4,'kind':'L','price':100.0,'role':'touch','confirms_level':True},
        {'index':50,'known_index':50,'kind':'L','role':'chop','confirms_level':False},
        {'index':51,'known_index':51,'kind':'L','role':'chop','confirms_level':False}]
contexts={(3,'L'):{'basis':'clean_hold','hold_indices':[3,4],'known_index':4},
          (4,'L'):{'basis':'clean_hold','hold_indices':[3,4],'known_index':4}}
held={'indices':[3,4],'known_index':4}
fragile={'own_mirror_research_route':True,'original_foundation_valid':False,'confirmed_PN_research_route':False}

def review(*,ev=None,ctx=None,p=None,proof=None,count=100,evidence=None,inflection=False,mirror=None):
    return salience.review_origin_salience(evidence or fragile,inflection,
        held if proof is None else proof,contexts if ctx is None else ctx,
        events if ev is None else ev,count,profile=profile if p is None else p,mirror_salience=mirror)

barrier=clock.latest_closed_own_chop(profile,events,100)
check('actual_closed_own_run_creates_barrier',barrier is not None and barrier['physical_end_index']==51)
check('old_held_exemption_refused',review() is not None)
check('old_duplicate_cleanhold_exemption_also_refused',review(proof={}) is not None)
check('barrier_survives_more_than40_bars',review(count=200) is not None)
check('retimed_old_contacts_are_not_fresh',review(proof={'indices':[3,4],'known_index':90}) is not None)
check('valid_new_native_held_support_can_reopen',review(proof={'indices':[3,70],'known_index':70},ctx={}) is None)
check('future_native_held_support_cannot_reopen',review(proof={'indices':[3,70],'known_index':100}) is not None)
new_events=events+[{'index':70,'known_index':70,'kind':'L','price':100.0,'role':'touch','confirms_level':True},
                   {'index':71,'known_index':71,'kind':'L','price':100.0,'role':'touch','confirms_level':True}]
new_contexts={(70,'L'):{'basis':'clean_hold','hold_indices':[70,71],'known_index':71}}
check('actual_new_cleanhold_can_reopen',review(ev=new_events,ctx=new_contexts,proof={}) is None)
future_contexts=copy.deepcopy(new_contexts);future_contexts[70,'L']['known_index']=100
check('future_cleanhold_cannot_reopen',review(ev=new_events,ctx=future_contexts,proof={}) is not None)
check('missing_current_ordinary_contact_cannot_reopen_cleanhold',review(ctx=new_contexts,proof={}) is not None)

for name,edit in [
 ('foreign_owner',lambda e:e.update(origin_price=200.0)),
 ('orphan_annotated_owner',lambda e:e.update(context_source='foreign_context')),
 ('entry_context_only',lambda e:e.update(entry_context_only=True)),
 ('ownLP1_role',lambda e:e.update(role='false_breakout',entry_context_only=True)),
 ('ownLP2_role',lambda e:e.update(role='false_breakout_two_bar',entry_context_only=True)),
 ('future_role_clock',lambda e:e.update(known_index=100)),
 ('known_before_actual_event',lambda e:e.update(known_index=49)),
 ('conflicting_annotated_owners',lambda e:e.update(origin_price=100.0,protected_origin_price=200.0)),
]:
    altered=copy.deepcopy(events)
    for e in altered[2:]:edit(e)
    check(name+'_does_not_manufacture_own_barrier',clock.latest_closed_own_chop(profile,altered,100) is None)
    check(name+'_does_not_delete_legacy_held_support',review(ev=altered) is None)
annotated=copy.deepcopy(events)
for e in annotated[2:]:e.update(origin_price=100.0,context_source='native_own')
check('explicit_same_owner_still_proven',clock.latest_closed_own_chop(profile,annotated,100) is not None)
check('nonconsecutive_run_refused',clock.latest_closed_own_chop({'price':100.0,'chopping_runs':[{'indices':[50,52]}]},events,100) is None)
check('single_bar_not_run',clock.latest_closed_own_chop({'price':100.0,'chopping_runs':[{'indices':[50]}]},events,100) is None)
check('future_last_role_has_no_early_effect',clock.latest_closed_own_chop(profile,events,51) is None)
check('all_roles_closed_enable_barrier',clock.latest_closed_own_chop(profile,events,52) is not None)
for key in ['original_foundation_valid','confirmed_PN_research_route']:
    evidence={**fragile,key:True};check(key+'_not_changed',review(evidence=evidence) is None)
check('non_mirror_route_not_changed',review(evidence={**fragile,'own_mirror_research_route':False}) is None)
check('confirmed_inflection_not_changed',review(inflection=True) is None)
check('independent_mirror_salience_route_not_changed',review(mirror={'known_index':80}) is None)
check('future_mirror_salience_not_bypass',review(mirror={'known_index':100}) is not None)

# Real native saved profiles, all fields placed in the same global namespace.
snapshot=load(BASE/'result/snapshot.json');raw=load(BASE/'result/preselection.json')
real=[]
for price in [63770.0,71805.2,97963.2,85211.1,65770.0,62216.4]:
    a=next(x for x in snapshot['selection_audit'] if x['price']==price)
    level=next(x for x in raw if x['price']==price)
    offset=a['bsu_index']-level['bsu_index']
    p=history.rebase_bar_indices(level['structure'],offset)
    ctx={(c['index'],c['kind']):c for c in a['stopping_contacts']}
    witness=salience.reinforced_own_mirror(a['origin_evidence'],ctx,p['events'],a['reaction_episodes'],701)
    before=copy.deepcopy((a,p,ctx))
    decision=salience.review_origin_salience(a['origin_evidence'],a['confirmed_inflection'],
        a.get('independent_held_limit_basis'),ctx,p['events'],701,mirror_salience=witness,profile=p)
    if price==63770.0:
        check('real63770_stale_held_refused',decision is not None and decision['reason']=='historical_held_exemption_precedes_own_chop')
        check('real63770_Aug_chop_global_clock',decision['own_chop_barrier']['indices']==[659,660] and decision['known_index']==660)
    else:check('accepted_group_'+str(price)+'_salience_preserved',decision is None)
    check('real_input_immutable_'+str(price),(a,p,ctx)==before)
    real.append(dict(price=price,decision=decision,barrier=clock.latest_closed_own_chop(p,p['events'],701)))

source_paths=[CAND/'engine/held_salience_clock.py',CAND/'engine/origin_salience.py',
              CAND/'engine/level_selection.py',CAND/'engine/level_history.py',
              BASE/'result/snapshot.json',BASE/'result/preselection.json',Path(__file__)]
report=dict(schema='independent_held_salience_clock_controls_v1',all_checks_passed=all(checks.values()),checks=checks,
    real_cases=real,scope='Pure clock/salience helper and saved native data only; no selector/PN replay.',
    native_held_producer_contract='held_proof_is_current receives already independently validated native support; it validates temporal freshness, not arbitrary supplied price/contact provenance.',
    source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths})
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failures=[k for k,v in checks.items() if not v]),ensure_ascii=False))
if not report['all_checks_passed']:raise SystemExit(1)
