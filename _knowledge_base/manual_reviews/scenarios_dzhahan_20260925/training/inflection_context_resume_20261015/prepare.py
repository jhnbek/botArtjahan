"""Freeze inputs for the current-leg inflection research candidate."""
from pathlib import Path
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'local_chop_neighbor_20261015'
Q = T / 'level_chop_context_20261014'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for path in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', ROOT / '.gitignore',
                 T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        shutil.copy2(path, checkpoint / path.name)
    paths = [BASE / 'snapshot.json', BASE / 'preselection.json', T / 'AUTHOR_BAR_SEMANTICS.json',
             T / 'close_based_inflection_20261015/source_preferences_v10.json',
             T / 'origin_followthrough_20261015/current_context_inputs.json',
             T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json']
    write('source_bindings.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    runtime = [*(ROOT / 'knowledge_bot').glob('*.py'), T / 'ACTIVE_SCENARIO_MODEL.json',
               T / 'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in runtime})
    shutil.copytree(BASE / 'candidate', OUT / 'candidate', ignore=shutil.ignore_patterns('__pycache__'))
    write('research_contract.json', {
        'author_rule': 'All low updates use current Close < previous Close on consecutive closed bars.',
        'author_target': 'Aug29 2025 is the inflection origin; Aug30 does not update lows; Sep1 is LP.',
        'proposed_subset': 'Additional context path from the most recent already confirmed opposite inflection, '
            'with a new closing extreme of that leg, its prior anchor held, and next close not extending the leg.',
        'threshold_status': 'Existing20/60/2.5/0.55 are engineering values; no new numeric threshold is introduced.',
        'global_changes_not_authorized_by_one_example': ['No universal priority of own stop over PN/mirror.',
            'No removal of existing valid routes.', 'No use of manual levels or labels by the detector.'],
        'LP_measurement_ablation_required': True,
        'production_promoted': False,
    })
    print('Frozen research inputs; isolated candidate ready.')


if __name__ == '__main__':
    main()
