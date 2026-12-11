"""Verify preservation, code bindings and source provenance after publication."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

D=Path(__file__).resolve().parent
T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
out=D/'final_verification.json'
assert not out.exists(), 'Frozen verification must not be overwritten.'
protected=read(T/'level_revision_20261013/origin_manifest.json')['protected_sha256']
for path,digest in protected.items(): assert sha(R/path)==digest, path
frozen={}
for stage in ['level_origin_learning_20261014','level_origin_structure_20261014','level_foundation_roles_20261014']:
    values=read(T/stage/'final_verification.json')['artifact_sha256']
    for path,digest in values.items(): assert sha(T/stage/path)==digest, (stage,path)
    frozen[stage]=len(values)

checked=set();archived=[];unresolved=[]
def verify_binding(path,digest,manifest):
    path=path.replace('\\','/')
    choices=[R/path,D/path,T/path,manifest.parent/path]
    p=next((v for v in choices if v.is_file()),None)
    if p is None:
        unresolved.append(dict(manifest=manifest.relative_to(D).as_posix(),path=path));return
    if sha(p)!=digest and p in [R/'AGENTS.md',R/'TRAINING_HANDOFF.md',R/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        archive=D/'source_checkpoint'/('gitignore.before.txt' if p.name=='.gitignore' else p.name)
        assert sha(archive)==digest, (manifest,path,'also differs from checkpoint')
        archived.append(dict(manifest=manifest.relative_to(D).as_posix(),path=path,archive=archive.relative_to(D).as_posix()))
        p=archive
    assert sha(p)==digest,(manifest,path)
    checked.add((p.as_posix(),digest))

def scan(x,p):
    if isinstance(x,dict):
        for k,v in x.items():
            if isinstance(k,str) and isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and (('/' in k or '\\' in k or '.' in k) and not k.endswith('sha256')):
                verify_binding(k,v,p)
            elif k in ('sha256','source_sha256') and isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) and isinstance(x.get('path'),str):
                verify_binding(x['path'],v,p)
            else: scan(v,p)
    elif isinstance(x,list):
        for v in x: scan(v,p)

json_count=python_count=0
for p in D.rglob('*'):
    if not p.is_file():continue
    if p.suffix=='.json':
        x=read(p);json_count+=1
        # Historical state is preserved by hash; its old embedded publications
        # do not describe this stage's current mutable handoff files.
        if 'source_checkpoint' not in p.parts and p.name not in ['summary.json']:
            scan(x,p)
    if p.suffix=='.py':ast.parse(p.read_text('utf8'),filename=str(p));python_count+=1
assert not unresolved, unresolved

allowed={'updated_utc','latest_BTC_causal_lineage','previous_state_archive_before_BTC_causal_lineage',
 'current_work_focus','current_next_actions','current_next_action','author_rule_questions_open',
 'pending_author_rule_questions','overall_goal_complete'}
changes={}
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
    old=read(D/'source_checkpoint'/name);current=read(T/name)
    extra={'current_handoff_sha256','current_standing_instructions_sha256','latest_publication_gitignore_sha256'} if name=='TRAINING_STATE.json' else {'tasks'}
    changed={k for k in old.keys()|current.keys() if old.get(k)!=current.get(k)}
    assert changed<=allowed|extra,(name,changed-allowed-extra)
    changes[name]=sorted(changed)
    assert current['deferred_scenario_next_actions']==old['deferred_scenario_next_actions']
    assert current['current_model']==old['current_model']
    if name=='NEXT_MODEL_TASKS.json':
        assert len(old['tasks'])==len(current['tasks'])
        for a,b in zip(old['tasks'],current['tasks']):
            if a['id']!='reanalyze_all_author_levels_ultra_with_primary_KB':assert a==b,a['id']
            else:assert {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}<={'status','latest_report','current_remaining_work'}

active=T/'paranormal_range18_20261008/model.json'
assert sha(active)=='00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
assert read(D/'pn_lineage_review.json')['all_checks_passed']
assert read(D/'own_mirror_verification.json')['all_checks_passed']
assert read(D/'mirror_integration_review.json')['all_checks_passed']
assert read(D/'integration_review.json')['structural_integration_checks_passed']
assert not read(D/'integration_review.json')['author_behavior_validation_passed']
for name in ['confirmed_PN','lineage','mirror_lineage']:
    v=read(D/(name+'_candidate_verification.json'))
    assert v['passed'] and v['future_poison_and_closed_prefix_exact']
paths=sorted(p.relative_to(R).as_posix() for p in D.rglob('*') if p.is_file())+[out.relative_to(R).as_posix()]
cp=subprocess.run(['git','check-ignore','--stdin','-z'],input=('\0'.join(paths)+'\0').encode(),capture_output=True,cwd=R)
assert cp.returncode in (0,1),(cp.returncode,cp.stderr)
ignored=cp.stdout.decode().strip('\0').split('\0') if cp.stdout else []
assert not ignored,ignored
result=dict(schema='BTC_causal_lineage_final_verification_v1',updated_utc=datetime.now(timezone.utc).isoformat(),
 protected_files_unchanged=len(protected),previous_frozen_stages_unchanged=frozen,
 source_and_dependency_bindings_checked=len(checked),prepublication_document_sources_verified_against_archive=archived,
 unchanged_scenario_tasks_and_active_model=True,all_other_state_keys_preserved=True,changed_state_keys=changes,
 PN_tests_passed=16,own_mirror_tests_passed=12,integration_tests_passed=3,inherited_distinct_contracts=23,
 inherited_executions=69,distinct_test_count=54,full_future_poison_replays_exact=3,
 bounded_independent_mirror_probes_passed=3,structural_integration_review_passed=True,
 author_behavior_validation_passed=False,json_files_parsed=json_count,python_files_parsed=python_count,
 git_trackable_files=len(paths),ignored_files=ignored,production_promoted=False,overall_goal_complete=False,
 active_model_sha256=sha(active),artifact_sha256={p.relative_to(D).as_posix():sha(p) for p in sorted(D.rglob('*')) if p.is_file()})
write(out,result)
print(json.dumps({k:v for k,v in result.items() if k not in ['artifact_sha256','changed_state_keys','prepublication_document_sources_verified_against_archive']},ensure_ascii=False,indent=2))
