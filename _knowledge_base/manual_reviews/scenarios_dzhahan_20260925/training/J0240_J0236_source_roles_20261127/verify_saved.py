"""Read-only verification of the completed bounded source review."""
from pathlib import Path
import hashlib
import importlib.util
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'J0242_quality_20261125'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(bindings, root=ROOT):
    for path, digest in bindings.items():
        assert sha(root / path) == digest, path
    return len(bindings)


def main():
    counts = {}
    for name in ('manifest', 'baseline', 'runtime_after', 'root_after'):
        counts[name] = validate(read(OUT / (name + '.json')))
    assert read(OUT / 'runtime_before.json') == read(OUT / 'runtime_after.json')
    for folder in ('source_review', 'J0240_review', 'J0236_review'):
        report = read(OUT / folder / 'report.json')
        assert report['all_checks_passed'], folder
        validate(report['source_hashes'])
    validate(read(OUT / 'neighbor_review/source_hashes.json'))
    validate(read(OUT / 'neighbor_review/manifest.json'), OUT / 'neighbor_review')
    validate(read(OUT / 'Dec25_parameter_provenance/source_hashes.json'))
    validate(read(OUT / 'Dec25_parameter_provenance/manifest.json'), OUT / 'Dec25_parameter_provenance')
    path = OUT / 'J0236_review/evaluate.py'
    spec = importlib.util.spec_from_file_location('source_role_j0236', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    evaluation = module.evaluate(read(OUT / 'J0236_review/bundle.json'))
    assert evaluation['failed'] == 0
    saved = read(OUT / 'J0236_review/report.json')['evaluation']
    assert evaluation == saved
    path = OUT / 'J0240_review/evaluate.py'
    spec = importlib.util.spec_from_file_location('source_role_j0240', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    j0240_cases = []
    for case in module.CASES:
        frame, _ = module.load_inputs(case)
        result = module.assess(frame)
        assert result['passes_bounded_audit'], case
        frozen = read(OUT / 'J0240_review/evaluations' / (case + '.json'))
        assert all(frozen[key] == value for key, value in result.items()), case
        j0240_cases.append(case)
    decision = read(OUT / 'decision.json')
    assert decision == read(OUT / 'completion_report.json')
    for key in ('selected_sets_changed', 'engine_changed', 'runtime_changed',
                'new_training_labels_created', 'model_retrained',
                'profit_recalculated', 'overall_goal_complete'):
        assert decision[key] is False, key
    questions = read(OUT / 'questions.json')['pending']
    assert decision['pending_author_question_ids'] == [q['id'] for q in questions]
    for state_name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        state = read(T / state_name)
        assert state['current_level_research_candidate'] == BASE.name + '/candidate'
        assert state['current_level_next_actions'] == OUT.name + '/next_actions.json'
        assert state['current_level_pending_author_questions'] == questions
        for guard in state['current_level_required_source_role_guards']:
            if guard['id'] in ('J0240_review', 'J0236_review'):
                assert guard['runtime_filter'] is False
                assert guard['audit_only'] is True
                assert guard['applies_to_frozen_snapshots_only'] is True
    print(json.dumps(dict(status='PASS', verified_files=counts,
                         J0236_reproduced_checks=evaluation['passed'],
                         J0240_reproduced_cases=j0240_cases,
                         engine_changed=False,
                         pending_author_questions=len(questions)), ensure_ascii=False))


if __name__ == '__main__':
    main()
