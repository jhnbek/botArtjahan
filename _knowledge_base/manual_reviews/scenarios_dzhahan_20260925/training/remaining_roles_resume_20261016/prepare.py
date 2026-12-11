"""Freeze accepted BTC selection before resuming unresolved independent roles."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'author_reaction_priority_20261016'
ROLES = T/'author_97963_roles_20261015'
PREVIOUS = T/'PN_history_resume_20261016'
Q = T/'level_chop_context_20261014'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    path = OUT/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    cp = OUT/'source_checkpoint'
    cp.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore',
              T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p, cp/p.name)
    shutil.copytree(BASE/'candidate', OUT/'candidate', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    inputs = [RAW, BASE/'source_preferences_v13.json', BASE/'result/snapshot.json',
              BASE/'result/preselection.json', BASE/'result/historical_PN_context.json',
              BASE/'independent_review.json', ROLES/'role_supervision.json',
              PREVIOUS/'origin_role_review/own_origin_diagnosis.json',
              ROOT/'_knowledge_base/user_level_feedback.jsonl']
    inputs.extend((BASE/'candidate').rglob('*.py'))
    write('source_bindings.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs})
    runtime = [*(ROOT/'knowledge_bot').glob('*.py'), T/'ACTIVE_SCENARIO_MODEL.json',
               T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in runtime})
    write('scope.json', dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        author_request='продолжай работать', accepted_research_candidate=f'{BASE.name}/candidate',
        objectives=['Nov13 historical mirror confirmation', 'March16 own inflection/channel boundary',
                    'June5 independent limit foundation versus foreign chop'],
        no_new_author_rule_or_threshold=True, source_prices_not_detector_inputs=True,
        preserve_known_comparisons=True, current_candidate_accepted=False,
        existing_author_answers_not_pending=True, runtime_or_model_changed=False))
    print('Checkpoint and isolated continuation candidate created.', flush=True)


if __name__ == '__main__':
    main()
