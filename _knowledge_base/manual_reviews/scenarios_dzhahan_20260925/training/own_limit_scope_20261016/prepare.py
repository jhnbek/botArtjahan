"""Freeze the accepted research candidate before scoped own-limit recovery."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'remaining_roles_resume_20261016'
PREFERENCES=T/'author_reaction_priority_20261016'
ROLES=T/'author_97963_roles_20261015'
Q=T/'level_chop_context_20261014'
RAW=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(name,value):
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    cp=OUT/'source_checkpoint'
    cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,cp/p.name)
    shutil.copytree(BASE/'candidate_march',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    files=[RAW,PREFERENCES/'source_preferences_v13.json',BASE/'result/snapshot.json',
        BASE/'result/preselection.json',BASE/'result/historical_PN_context.json',BASE/'independent_review.json',
        BASE/'june_review/review.json',BASE/'june_review/profiles.json',BASE/'november_review/review.json',
        ROOT/'_knowledge_base/manual_reviews/channel_review_20260922/review.json',
        ROOT/'_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json',
        ROOT/'_knowledge_base/user_level_feedback.jsonl',ROLES/'role_supervision.json']
    files.extend((BASE/'candidate_march').rglob('*.py'))
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in files})
    files=[*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json',T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in files})
    write('scope.json',dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        user_request='продолжай работать',baseline=f'{BASE.name}/candidate_march',
        objectives=['General independent limit foundation versus foreign chop','Historical mirror association investigation'],
        new_author_rule=False,allow_price_date_overrides=False,active_model_changed=False,
        accepted_as_current_research=False,old_author_answers_not_pending=True))
    print('Frozen accepted candidate and runtime; isolated candidate ready.',flush=True)

if __name__=='__main__':main()
