"""Freeze accepted own-limit research before typed historical association."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'own_limit_scope_20261016'
PREFERENCES=T/'author_reaction_priority_20261016'
ROLES=T/'author_97963_roles_20261015'
Q=T/'level_chop_context_20261014'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name,value):
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    cp=OUT/'source_checkpoint';cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,cp/p.name)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files=[RAW,PREFERENCES/'source_preferences_v13.json',ROLES/'role_supervision.json',
        BASE/'result/snapshot.json',BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',
        BASE/'independent_review.json',BASE/'november_research/review.json',BASE/'november_research/historical_relation.py',
        BASE/'november_research/relations.json',BASE/'prefix_mirror_foundation/snapshot.json',
        BASE/'prefix_mirror_foundation/historical_PN_context.json',ROOT/'_knowledge_base/user_level_feedback.jsonl']
    files.extend((BASE/'candidate').rglob('*.py'))
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in files})
    files=[*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in files})
    write('scope.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        user_request='ко мне были какие-то вопросы? Если нет, то продолжай работаь',
        pending_author_questions=[],baseline=f'{BASE.name}/candidate',
        objectives=['Typed historical mirror association with actual closed-cutoff availability',
                    'Explain Jan14 foundation availability across real prefixes'],
        allow_price_date_overrides=False,allow_piercing_threshold_change=False,
        active_model_changed=False,accepted_as_current_research=False))
    print('Isolated candidate ready; source and runtime checkpoints frozen.',flush=True)

if __name__=='__main__':main()
