"""Independent bounded checks of typed group consumer and native preparation."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'foundation_roles_resume_20261023'
BINDINGS = {}
CHECKS = []
def bind(path):
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path
def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))
def check(name, value, details=None):
    CHECKS.append(dict(name=name,passed=bool(value),details=details))
def package(name,path):
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
    return lambda suffix:importlib.import_module(name+'.engine.'+suffix)
sys.path[:0]=[str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
get=package('_peer_limit_quality',STAGE/'candidate')
d,g,c,h,q=(get(x) for x in ['level_discovery','level_structure','independent_limit_clock','level_history','limit_group_admission'])
inputs=read(T/'author_71805_mirror_20261023/mirror_experiment/inputs.json')
bars=[d.Bar(**b) for b in inputs['bars']]
params=g.StructureParams(**inputs['structure_params']);atrs=inputs['atrs']
raw=read(BASE/'clock_experiment/result/preselection.json')
snapshot=read(BASE/'clock_experiment/result/snapshot.json')
profile=next(x['structure'] for x in raw if x['price']==59081.4)
details=h.rebase_bar_indices(next(x for x in snapshot['selection_audit'] if x['price']==59081.4),-152)
for name in ['limit_group_admission','level_selection','independent_limit_clock','independent_limit_foundation','level_history']:
    bind(STAGE/f'candidate/engine/{name}.py')
bind(Path(__file__))
original_profile=deepcopy(profile);original_details=deepcopy(details)
witness=q.limit_group_reinforcement(bars,profile,details)
check('actual_native_59081_fixture_accepted',witness is not None,witness)
check('helper_does_not_mutate_native_profile_or_details',profile==original_profile and details==original_details)
check('no_mirror_certificate_required',not profile.get('independent_mirror_formation') and witness is not None)
check('actual_market_reaction_before_completed_group_kept_causal',witness is not None
      and witness['reaction_index']==439 and witness['reaction_end_index']==449
      and witness['formation_known_index']==witness['reaction_known_index']==witness['known_index']==458
      and witness['known_at_ms']==bars[458].open_time+86400000)
check('no_score_bonus_or_neighbor_permission',witness is not None and witness['numeric_strength_bonus']==0
      and witness['channel_penalty_preserved'] and witness['neighbour_selection_preserved']
      and witness['scope']=='hard_channel_interior_rejection_only'
      and witness['historical_trading_availability_claimed'] is False)
global_witness=h.rebase_bar_indices(witness,152)
check('global_witness_fields_rebase_once',global_witness['reaction_index']==591
      and global_witness['reaction_end_index']==601 and global_witness['known_index']==610
      and global_witness['formation_known_index']==610 and global_witness['group_indices']==[591,610]
      and global_witness['known_at_ms']==witness['known_at_ms'])

def copy_pair():return deepcopy(profile),deepcopy(details)
def synced(p,v):
    v['independent_limit_foundation']=deepcopy(p.get('independent_limit_foundation'))
    v['independent_limit_clock_audit']=deepcopy(p.get('independent_limit_clock_audit'))
def refused(name,p=None,v=None,b=None):
    p=deepcopy(profile if p is None else p);v=deepcopy(details if v is None else v)
    try:result=q.limit_group_reinforcement(bars if b is None else b,p,v);check(name,result is None,result)
    except Exception as ex:check(name,False,{'exception':type(ex).__name__,'message':str(ex)})

refused('before_complete_proof_closed',b=bars[:458])
p,v=copy_pair();p.pop('independent_limit_foundation');synced(p,v)
refused('direct_clock_markers_without_proof_cannot_admit',p,v)
p,v=copy_pair();p['independent_limit_clock_audit']['permitted']=False;synced(p,v)
refused('revalidated_audit_refusal_cannot_admit',p,v)
p,v=copy_pair();v['independent_limit_foundation']['price']+=1
refused('details_proof_mismatch',p,v)
p,v=copy_pair();v['independent_limit_clock_audit']['proof_known_index']+=1
refused('details_audit_mismatch',p,v)
for key,val in [('price',59082.4),('bsu_index',438),('kind','H')]:
    p,v=copy_pair();p[key]=val;refused('profile_identity_'+key,p,v)
p,v=copy_pair();p['independent_limit_foundation']['known_at_ms']+=1;synced(p,v)
refused('proof_timestamp_not_actual_close',p,v)
p,v=copy_pair();p['independent_limit_clock_audit']['indices']=[439];synced(p,v)
refused('only_one_prepared_endpoint_is_insufficient',p,v)
p,v=copy_pair();v['origin_evidence'].pop('separated_stopping_group')
refused('no_native_stopping_group',p,v)
for key,val in [('indices',[439,457]),('kind','H'),('known_index',549),('independent_stopping_contexts_verified',False)]:
    p,v=copy_pair();v['origin_evidence']['separated_stopping_group'][key]=val
    refused('group_'+key+'_mismatch',p,v)

for index in [439,458]:
    for role in ['false_breakout','false_breakout_two_bar','chop']:
        p,v=copy_pair();e=next(e for e in p['events'] if e['index']==index and e['kind']=='L')
        e['role']=role;e['entry_context_only']=role!='chop';e['confirms_level']=False
        refused(f'own_{role}_at_{index}',p,v)
    for key,val in [('basis',None),('formation_chop',[{'index':index}]),('continuation_context',{'index':index})]:
        p,v=copy_pair();ctx=next(e for e in v['stopping_contacts'] if e['index']==index and e['kind']=='L')
        ctx[key]=val;refused(f'context_{key}_at_{index}',p,v)
    for key,val in [('profile_price',59082.4),('origin_index',438),('proof_known_index',457),('kind','H'),('current_owner_and_own_role_verified',False)]:
        p,v=copy_pair();e=next(e for e in p['events'] if e['index']==index and e['kind']=='L')
        e['independent_limit_reaction_clock'][key]=val;refused(f'marker_{key}_at_{index}',p,v)

p,v=copy_pair();v['reaction_episodes']=[];refused('no_ordinary_reaction',p,v)
for key,val in [('index',440),('kind','H'),('known_index',449),('reaction_end_index',459),('quality',0),('distance_atr',0)]:
    p,v=copy_pair();v['reaction_episodes'][0]['best'][key]=val
    refused('reaction_'+key+'_invalid',p,v)
p,v=copy_pair();v['reaction_episodes'][0]['end_index']+=1
refused('episode_market_end_inconsistent',p,v)

# Trust boundary: current ownership is revalidated upstream by the native
# selector. Forged/stale markers alone must never survive that preparation.
def prepare_and_refuse(name,configuration,sample=None):
    p=c.prepare_recovered_limit_profile(deepcopy(profile if sample is None else sample),bars,configuration,atrs)
    v=deepcopy(details);synced(p,v)
    check(name,not p.get('independent_limit_clock_audit',{}).get('permitted')
          and q.limit_group_reinforcement(bars,p,v) is None,p.get('independent_limit_clock_audit'))
prepared=c.prepare_recovered_limit_profile(deepcopy(profile),bars,params,atrs)
v=deepcopy(details);synced(prepared,v)
check('native_repreparation_actual_fixture_still_accepted',q.limit_group_reinforcement(bars,prepared,v) is not None)
for index in [439,458]:
    event=next(e for e in profile['events'] if e['index']==index and e['kind']=='L')
    owners=[e for e in params.automatic_origin_events if e['index']==index and e['kind']=='L']
    manual=replace(params,excluded_contacts=(*params.excluded_contacts,(bars[index].open_time,'L',event['price'])))
    prepare_and_refuse(f'upstream_manual_constraint_{index}',manual)
    extra=deepcopy(owners[0]);extra['origin_price']+=0.25;extra['role']='false_breakout';extra['entry_context_only']=True
    prepare_and_refuse(f'upstream_extra_current_owner_{index}',replace(params,automatic_origin_events=(*params.automatic_origin_events,extra)))
    prepare_and_refuse(f'upstream_orphan_missing_owner_{index}',replace(params,automatic_origin_events=tuple(e for e in params.automatic_origin_events if e not in owners)))
p=deepcopy(profile);p.pop('independent_limit_foundation')
prepare_and_refuse('upstream_no_proof_strips_forged_stale_markers',params,p)
p=deepcopy(profile);p['independent_limit_foundation']['confirmation_index']=457
prepare_and_refuse('upstream_stale_proof_confirmation',params,p)

# Typed-consumer symmetry only. The H-shaped object is deliberately not a claim
# that the real L OHLC fixture proves an H formation. Geometry certification is
# tested above with actual bars and is mandatory before this consumer runs.
p,v=copy_pair();p['kind']='H';p['independent_limit_foundation']['kind']='H'
for e in p['events']:
    if e['index'] in [439,458] and e['kind']=='L':
        e['kind']='H';e['independent_limit_reaction_clock']['kind']='H'
v['origin_evidence']['separated_stopping_group']['kind']='H'
for ctx in v['stopping_contacts']:ctx['kind']='H'
for episode in v['reaction_episodes']:episode['best']['kind']='H'
synced(p,v);high_witness=q.limit_group_reinforcement(bars,p,v)
check('generic_H_consumer_shape_no_L_hardcoding',high_witness is not None and high_witness['kind']=='H')
check('all_source_hashes_current',all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in BINDINGS.items()))
result=dict(schema='independent_limit_quality_native_fixture_and_guard_controls_v1',
    checks=CHECKS,all_checks_passed=all(x['passed'] for x in CHECKS),source_hashes=BINDINGS,
    actual_native_witness=witness,global_witness=global_witness,
    H_synthetic_scope='Typed downstream consumer symmetry only, not actual H geometry or formation certificate.',
    trust_boundary='This helper consumes native prepared evidence. Current-owner verification belongs to mandatory preparation earlier in select_working_levels, tested here for missing/extra/manual owners and stale proof. Arbitrarily forged complete proof+audit structures are not cryptographically authenticated.',
    no_full_pipeline_replay=True,no_engine_or_source_label_edits=True)
(OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(CHECKS),failures=[x for x in CHECKS if not x['passed']]),ensure_ascii=False))
