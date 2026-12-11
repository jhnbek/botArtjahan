"""Derive bounded-suffix snapshots and execute existing read-only review gates.

Frozen stages stay immutable. Snapshot levels retain their old display subset;
complete selected objects and the refreshed native catalogue contain the full set.
"""
from pathlib import Path
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
import ast, hashlib, json, runpy, subprocess, sys
OUT=Path(__file__).resolve().parent; STAGE=OUT.parent;T=STAGE.parent
GATES=OUT/'gates_final'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'J0242_quality_20261125';FROZEN=T/'author_88560_group_20261124'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

validator=BASE/'validate_replays.py';tree=ast.parse(validator.read_text(encoding='utf-8-sig'))
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='refresh_native_catalog')
ns=dict(deepcopy=deepcopy,datetime=datetime,hashlib=hashlib,json=json)
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(validator),'exec'),ns)
refresh=ns['refresh_native_catalog']
case_info=read(OUT/'case_inputs_and_PN_coverage.json')
catalog_reports={}
for case in ('current','2026-01-14','2025-12-17'):
    source=OUT/('final_'+case);report=read(source/'report.json');assert report['all_checks_passed'],case
    assert all(sha(ROOT/p)==h for p,h in report['source_hashes'].items()), 'suffix sources changed'
    folder=GATES/case;folder.mkdir(parents=True,exist_ok=False)
    info=case_info[case];frozen=ROOT/info['frozen_output']
    snap=read(frozen/'snapshot.json');audit=read(source/'selection_audit.json');selected=read(source/'selected_levels.json')
    by={x['price']:x for x in audit}
    snap['levels']=[x for x in snap['levels'] if by[x['price']]['decision']=='kept']
    for item in snap['levels']:item['selection']=by[item['price']]
    snap['selection_audit']=audit
    full=[r for r in read(MARKET)['bars'] if r['open_time_ms']+86400000<=snap['as_of_ms']]
    catalog=refresh(snap,selected,full,info['working_offset'])
    snap['research_replay_provenance']=dict(schema='bounded_frozen_evidence_suffix_snapshot_v1',
        discovery_recomputed=False,historical_PN_prefix_recomputed=False,
        frozen_source_snapshot=rel(frozen/'snapshot.json'),bounded_suffix_report=rel(source/'report.json'),
        display_scope='prior diagnostic snapshot subset; complete selected objects in selected_levels.json and native_working_records',
        complete_selected_objects=rel(folder/'selected_levels.json'),native_physical_and_own_evidence_unchanged=True,
        no_new_trade_or_order_authorization=True)
    save(folder/'snapshot.json',snap);save(folder/'selected_levels.json',selected)
    save(folder/'working_selection.json',read(source/'working_selection.json'))
    save(folder/'catalogue_refresh.json',catalog)
    bindings=dict(report['source_hashes'])
    for p in (Path(__file__),validator,frozen/'snapshot.json',source/'report.json',source/'selection_audit.json',source/'selected_levels.json',folder/'catalogue_refresh.json'):
        bindings[rel(p)]=sha(p)
    verification=dict(schema='bound_selection_suffix_derived_output_verification_v1',all_checks_passed=True,
        checks=report['checks'],scope=report['scope'],source_hashes=bindings,
        upstream_native_evidence_reused_not_full_engine_replay=True,underlying_report=rel(source/'report.json'))
    save(folder/'report.json',verification)
    save(folder/'verification.json',verification)
    save(folder/'manifest.json',{rel(p):sha(p) for p in (ROOT/info['raw'],folder/'snapshot.json',folder/'report.json',folder/'verification.json',folder/'working_selection.json',folder/'selected_levels.json',folder/'catalogue_refresh.json')})
    catalog_reports[case]=catalog

folder=GATES/'current';snapshot=folder/'snapshot.json';raw=ROOT/case_info['current']['raw']
prefs=FROZEN/'source_preferences_v46.json';offset=case_info['current']['working_offset']
node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets))
commands=eval(compile(ast.Expression(node.value),str(validator),'eval'),{'__builtins__':{'str':str}},
    dict(T=T,folder=folder,snapshot=snapshot,raw=raw,prefs=prefs,offset=offset,c=SimpleNamespace(MARKET=MARKET)))
runs=[]
for command in commands:
    run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,command)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    runs.append(dict(command=list(map(str,command)),exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr))
    print(json.dumps(dict(gate=rel(command[0]),exit=run.returncode,stdout=run.stdout[-200:]),ensure_ascii=False),flush=True)
save(folder/'gate_runs.json',runs)
checks={'all_processes_successful':all(x['exit_code']==0 and not x['stderr'] for x in runs)}
for filename,field in [('author_evaluation_v46.json','passes_all_author_constraints'),('causal_credit_acceptance.json','all_checks_passed'),('catalog_coverage.json','all_author_areas_represented_in_catalog'),('group_evaluation.json','passes_current_review_gate'),('author81787_evaluation.json','passes_current_review_gate'),('author91227_group_evaluation.json','pass'),('author90422_group_evaluation.json','pass'),('conditional_locals.json','input_checks_passed')]:
    checks[filename]=read(folder/filename).get(field,False) if (folder/filename).exists() else False
checks['roles_pass']=all(read(folder/'role_evaluation/report.json')['checks'].values()) if (folder/'role_evaluation/report.json').exists() else False

j0218=T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py'
result=runpy.run_path(str(j0218))['evaluate'](OUT/'final_current/selection_audit.json')
save(folder/'J0218.json',result);checks['J0218']=result['status']=='PASS'
historical_j0242={}
for case in ('2026-01-14','2025-12-17'):
    dest=GATES/case;script=T/'author_90597_rejection_20261120/group_review/evaluate.py'
    run=subprocess.run([sys.executable,'-X','utf8','-B',str(script),'--snapshot',str(dest/'snapshot.json'),'--output',str(dest/'J0242.json')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    value=read(dest/'J0242.json') if (dest/'J0242.json').exists() else {}
    historical_j0242[case]=dict(exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr,passes_current_review_gate=value.get('passes_current_review_gate',False))
    checks['J0242_'+case]=run.returncode==0 and value.get('passes_current_review_gate',False)
bindings={rel(p):sha(p) for p in [Path(__file__),validator,j0218,snapshot,raw,prefs,*(x[0] for x in commands)]}
summary=dict(checks=checks,all_required_checks_passed=all(checks.values()),historical_J0242=historical_j0242,
    source_hashes=bindings,scope='existing gates applied to actual bounded suffix outputs; no full PN/discovery replay claim',
    old_frozen_J0240_J0236_passes_not_reused=True)
save(GATES/'summary.json',summary)
print(json.dumps(summary['checks'],ensure_ascii=False),flush=True)
assert summary['all_required_checks_passed']
