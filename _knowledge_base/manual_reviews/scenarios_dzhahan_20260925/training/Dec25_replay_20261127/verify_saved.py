"""Read-only verification of the completed historical research checkpoint."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def validate(bindings, base=ROOT):
    for name, digest in bindings.items():
        assert hashlib.sha256((base / name).read_bytes()).hexdigest() == digest, name
    return len(bindings)


def main():
    counts = {name: validate(read(OUT / (name + '.json')))
              for name in ('manifest', 'baseline', 'runtime_after', 'root_after')}
    assert read(OUT / 'runtime_before.json') == read(OUT / 'runtime_after.json')
    decision = read(OUT / 'decision.json')
    assert decision == read(OUT / 'completion_report.json')
    for filename, digest in decision['checked_reports'].items():
        p = OUT / filename
        assert hashlib.sha256(p.read_bytes()).hexdigest() == digest
        report = read(p)
        assert report['all_checks_passed']
        validate(report.get('source_hashes', {}))
        validate(report.get('artifact_hashes', {}), p.parent)
    assert read(OUT / 'questions.json')['pending'] == decision['pending_author_questions']
    followup = read(OUT / 'author_review_followup.json')
    validate(followup['source_hashes'])
    assert followup['pending_author_questions'] == decision['pending_author_questions']
    assert read(OUT / 'selection/summary.json')['J0242']['status'] == 'PASS'
    assert decision['current_working_count'] == 19
    assert decision['baseline_all_market_and_engine_evidence_exact']
    assert decision['complete_fresh_discovery_PN_selection_and_public_tail']
    assert decision['all_author_constraints_passed'] is False
    for flag in ('overall_goal_complete', 'historical_helper_import_resolution_proven',
                 'candidate_code_changed', 'runtime_changed', 'production_promoted',
                 'model_retrained', 'profitability_recalculated', 'new_author_labels'):
        assert decision[flag] is False, flag
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        state = read(T / name)
        assert state['current_level_research_candidate'] == decision['active_candidate']
        assert state['current_level_preference_source'] == decision['source_preferences']
        assert state['current_level_next_actions'] == OUT.name + '/next_actions.json'
        assert state['current_level_Dec25_J0242_pass'] is True
        assert state['current_level_historical_review_constraints_pass'] is False
        assert state['current_level_pending_author_questions'] == decision['pending_author_questions']
        assert state['current_level_Dec25_all_author_constraints_passed'] is False
    print(json.dumps({'status': 'PASS', 'files': counts, 'Dec25': decision['frames'],
                      'current_working': 19, 'runtime_changed': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
