"""Freeze the accepted research state before reviewing five unlabelled changes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'mirror_availability_20261016'
PREFERENCES=T/'author_reaction_priority_20261016'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,x):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    paths=[RAW,BASE/'next_level_review_queue.json',BASE/'result/snapshot.json',
        BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',
        BASE/'independent_review.json',BASE/'publication_verification.json',
        PREFERENCES/'source_preferences_v13.json',PREFERENCES/'changed_origins_review.json',
        ROOT/'_knowledge_base/user_level_feedback.jsonl',*list((BASE/'candidate').rglob('*.py'))]
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    runtime=[*list((ROOT/'knowledge_bot').glob('*.py')),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in runtime})
    write('scope.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        user_request='продолжай',current_research_candidate=f'{BASE.name}/candidate',
        objectives=['Review April5/April6 competing origins','Review April13 mirror origin',
                    'Review December13/January4 representative choice'],
        author_labels_inherited='unknown',pending_author_questions=[],candidate_changed=False,
        model_changed=False,overall_goal_complete=False))
    print('Source and runtime checkpoint saved.')

if __name__=='__main__':main()
