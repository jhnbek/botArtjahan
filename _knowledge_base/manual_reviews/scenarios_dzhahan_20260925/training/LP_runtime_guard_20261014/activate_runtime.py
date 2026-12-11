"""Explicitly install the separately tested LP rule and its versioned model."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import sys

D=Path(__file__).resolve().parent; T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(D),str(R)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def replace_bytes(path,data):
    temp=path.with_name(path.name+'.LP_migration_tmp')
    with temp.open('xb') as f:f.write(data)
    os.replace(temp,path)

assert not (D/'activation.json').exists()
origin=read(D/'origin_manifest.json')
fit=read(D/'fitting_verification.json')
assert fit['all_checks_passed']
for p,digest in origin['original_runtime_sha256'].items():assert sha(R/p)==digest,p
for p,digest in origin['candidate_runtime_sha256'].items():assert sha(D/'candidate_runtime'/p)==digest,p
for p,digest in fit['artifacts_sha256'].items():assert sha(D/p)==digest,p
assert sha(T/'ACTIVE_SCENARIO_MODEL.json')==sha(D/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
from candidate_runtime.unified_setup_pipeline import AUTHOR_ATR_SCHEMA, schema_feature_names, action_probabilities
model=read(D/'model.json')
assert model['feature_schema']==AUTHOR_ATR_SCHEMA
action_probabilities({n:0. for n in schema_feature_names(AUTHOR_ATR_SCHEMA)},model)
manifest=read(T/'ACTIVE_SCENARIO_MODEL.json')
manifest.update(model_path=(D/'model.json').relative_to(R).as_posix(),model_sha256=sha(D/'model.json'),
    feature_schema=AUTHOR_ATR_SCHEMA,
    false_breakout_rule='LP1 and LP2 require the preceding closed bar not to cross the level',
    false_breakout_rule_source=(D/'author_followup.json').relative_to(R).as_posix(),
    false_breakout_rule_source_sha256=sha(D/'author_followup.json'))
for name in origin['changed_runtime_files']:
    replace_bytes(R/'knowledge_bot'/name,(D/'candidate_runtime'/name).read_bytes())
replace_bytes(T/'ACTIVE_SCENARIO_MODEL.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
from knowledge_bot.active_scenario_model import load_active_model
loaded=load_active_model()
assert loaded==model
result=dict(updated_utc=datetime.now(timezone.utc).isoformat(),
    changed_runtime_files=origin['changed_runtime_files'],
    active_model_path=manifest['model_path'],active_model_sha256=manifest['model_sha256'],
    feature_schema=AUTHOR_ATR_SCHEMA,old_models_preserved=True,
    automatic_order_execution_allowed=False,full_suite_remaining=True,
    runtime_sha256={p.relative_to(R).as_posix():sha(p) for p in (R/'knowledge_bot').glob('*.py')},
    active_manifest_sha256=sha(T/'ACTIVE_SCENARIO_MODEL.json'))
(D/'activation.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in result.items() if k!='runtime_sha256'}))
