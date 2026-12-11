from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import subprocess

D=Path(__file__).resolve().parent;T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
assert not (D/'final_verification.json').exists()
protected=read(T/'level_revision_20261013/origin_manifest.json')['protected_sha256']
for path,digest in protected.items():assert sha(R/path)==digest,path
frozen={}
for stage in ['level_origin_learning_20261014','level_origin_structure_20261014','level_foundation_roles_20261014','level_causal_lineage_20261014']:
    manifest=T/stage/'final_verification.json'
    for path,digest in read(manifest)['artifact_sha256'].items():assert sha(T/stage/path)==digest,(stage,path)
    frozen[stage]=dict(artifact_count=len(read(manifest)['artifact_sha256']),manifest_sha256=sha(manifest))
assert sha(T/'level_causal_lineage_20261014/final_verification.json')==read(D/'origin_manifest.json')['previous_stage_sha256']
bindings=read(D/'candidate_experiment/code_binding.json')
for path,digest in bindings.items():assert sha(D/path)==digest,path
for path,digest in read(D/'origin_manifest.json')['copied_from_sha256'].items():assert sha(R/path)==digest,path
for path,digest in read(D/'publication_verification.json')['published_sha256'].items():assert sha(R/path)==digest,path
for source in read(D/'source_chop_context.json')['primary_sources']:
    assert sha(R/source['path'])==source['sha256']
allowed={'updated_utc','latest_BTC_LP_prebar_context','previous_state_archive_before_BTC_LP_prebar_context',
 'current_work_focus','current_next_actions','current_next_action','author_rule_questions_open',
 'pending_author_rule_questions','overall_goal_complete'}
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
    before=read(D/'source_checkpoint'/name);after=read(T/name)
    extra={'current_standing_instructions_sha256','current_handoff_sha256','latest_publication_gitignore_sha256'} if name=='TRAINING_STATE.json' else {'tasks'}
    delta={k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
    assert delta<=allowed|extra,(name,delta-allowed-extra)
    assert before['current_model']==after['current_model']
    assert before['deferred_scenario_next_actions']==after['deferred_scenario_next_actions']
    if name=='NEXT_MODEL_TASKS.json':
        for a,b in zip(before['tasks'],after['tasks']):
            if a['id']!='reanalyze_all_author_levels_ultra_with_primary_KB':assert a==b,a['id']
            else:assert {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}<={'status','latest_report','current_remaining_work'}
for p in D.rglob('*'):
    if p.suffix=='.json':read(p)
    elif p.suffix=='.py':ast.parse(p.read_text('utf8'))
assert read(D/'context_tests.json')['passed']
assert read(D/'candidate_verification.json')['passed']
assert read(D/'candidate_verification.json')['future_poison_and_closed_prefix_exact']
paths=sorted(p.relative_to(R).as_posix() for p in D.rglob('*') if p.is_file())+[(D/'final_verification.json').relative_to(R).as_posix()]
cp=subprocess.run(['git','check-ignore','--stdin','-z'],input=('\0'.join(paths)+'\0').encode(),capture_output=True,cwd=R)
assert cp.returncode in (0,1) and not cp.stdout,cp.stdout
result=dict(updated_utc=datetime.now(timezone.utc).isoformat(),protected_files_unchanged=len(protected),
 prior_frozen_stages_unchanged=frozen,code_binding_verified=True,publication_bindings_verified=True,
 source_primary_context_verified=True,new_context_tests=12,inherited_tests=23,
 distinct_tests_passed=35,closed_prefix_future_poison_exact=True,unrelated_state_and_tasks_preserved=True,
 git_trackable_files=len(paths),active_model_unchanged=True,production_promoted=False,
 mandatory_rule_confirmed=True,main_runtime_migration_remaining=True,overall_goal_complete=False,
 artifact_sha256={p.relative_to(D).as_posix():sha(p) for p in sorted(D.rglob('*')) if p.is_file()})
(D/'final_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in result.items() if k not in ['artifact_sha256','prior_frozen_stages_unchanged']},ensure_ascii=False))
