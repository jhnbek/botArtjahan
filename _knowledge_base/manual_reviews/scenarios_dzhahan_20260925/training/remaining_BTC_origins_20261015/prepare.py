"""Freeze inputs for remaining BTC own origins and foreign-origin scope review."""
from pathlib import Path
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'inflection_context_resume_20261015'
Q=T/'level_chop_context_20261014'


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    cp=OUT/'source_checkpoint';cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,cp/p.name)
    paths=[BASE/'source_preferences_v11.json',BASE/'own_origin/snapshot.json',BASE/'own_origin/preselection.json',
           T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json',
           T/'level_origin_learning_20261014/label_eligibility.json']
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    runtime=[*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in runtime})
    shutil.copytree(BASE/'candidate_own',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__'))
    print('Inputs frozen; isolated candidate copied.')


if __name__=='__main__':main()
