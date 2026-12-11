"""Verify saved final outputs without rewriting any frozen evidence."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def check_hashes(bindings):
    for path, digest in bindings.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
    return len(bindings)


def main():
    counts = {name:check_hashes(read(OUT / (name+'.json')))
              for name in ('manifest','baseline','runtime_after','root_after')}
    assert read(OUT/'runtime_before.json') == read(OUT/'runtime_after.json')
    for name in ('source_review/report.json','annotation_validation/report.json',
                 'tests_review/report.json','validation_plan/final_report.json',
                 'reinforcement_checks.json','clock_checks.json','chop_end_checks.json','preference_checks.json'):
        report = read(OUT / name)
        assert report['all_checks_passed'], name
        check_hashes(report.get('source_hashes', {}))
    report = read(OUT/'validation_plan/gates_final/summary.json')
    assert report['all_required_checks_passed']
    check_hashes(report['source_hashes'])
    decision = read(OUT/'decision.json')
    assert decision == read(OUT/'completion_report.json')
    assert read(OUT/'questions.json')['pending'] == []
    assert read(OUT/'author_pair_validation.json')['all_checks_passed']
    final_counts = {}
    for case in ('current','2026-01-14','2025-12-17'):
        folder = OUT/'validation_plan'/('final_'+case)
        report = read(folder/'report.json')
        assert report['all_checks_passed']
        check_hashes(report['source_hashes'])
        audit = read(folder/'selection_audit.json')
        rows = {r['price']:r for r in audit}
        assert rows[107432.6]['decision']=='kept'
        assert rows[108455.1]['decision']=='rejected'
        final_counts[case]=sum(r['decision']=='kept' for r in audit)
        assert final_counts[case]==decision['frames'][case]['working_after']
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state = read(T/name)
        assert state['current_level_research_candidate'] == OUT.name+'/candidate'
        assert state['current_level_preference_source'] == OUT.name+'/source_preferences_v47.json'
        assert state['current_level_next_actions'] == OUT.name+'/next_actions.json'
        assert state['current_level_pending_author_questions'] == []
    for key in ('production_promoted','runtime_changed','model_retrained','profit_recalculated',
                'PN_recomputed','discovery_recomputed','overall_goal_complete'):
        assert decision[key] is False, key
    print(json.dumps(dict(status='PASS',file_counts=counts,working_levels=final_counts,
                         resolved_question='BTC_108455_vs_Aug29',runtime_changed=False),ensure_ascii=False))


if __name__=='__main__':
    main()
