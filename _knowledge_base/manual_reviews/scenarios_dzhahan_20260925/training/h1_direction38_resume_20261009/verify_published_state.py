"""Check the published review map using real decisions and the active-model tests."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

H = Path(__file__).resolve().parent
T = H.parent
ROOT = next(p for p in H.parents if (p / 'knowledge_bot').is_dir())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text(encoding='utf8'))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')


def main():
    assert read(H / 'publication_verification.json')['all_checks_passed']
    state = read(T / 'TRAINING_STATE.json')
    tasks = read(T / 'NEXT_MODEL_TASKS.json')
    assert state['current_context_review_inputs'] == tasks['current_context_review_inputs']
    assert not state['author_rule_questions_open'] and not tasks['author_rule_questions_open']
    assert not state['overall_goal_complete'] and not tasks['overall_goal_complete']
    reviews = {key: read(T / path) for key, path in state['current_context_review_inputs'].items()}
    assert set(reviews['hourly_direction_review']) == {'38'}
    spec = importlib.util.spec_from_file_location('published_H1_replay_inputs', H / 'replay_minutes.py')
    util = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(util)
    inputs = util.Inputs()
    from knowledge_bot.active_scenario_model import predict_active_scenario

    previous = read(T / 'entry_family_resume_20261009/published_review_smoke.json')
    probes = []
    for sample in previous['probes']:
        sid = sample['scenario_id']
        case, history = inputs.cases[sid], inputs.history(sid)
        observed = sample['observed_at_ms']
        decision = predict_active_scenario(
            history['daily'], history['hourly'], case['level'],
            observed - observed % util.HOUR, case['signal_d1_open_time_ms'],
            level_bounds=inputs.bounds[sid],
            price_event=dict(price=sample['price'], observed_at_ms=observed),
            market_symbol=case['market_symbol'], market_category=case['market_category'],
            **{key: mapping.get(str(sid)) for key, mapping in reviews.items()})
        expected = 'wait' if sample['pending_author_direction_scope'] else sample['action']
        assert decision['action'] == expected, (sid, observed, decision['action'])
        assert decision['execution_signal'] == (expected != 'wait')
        assert decision['active_model']['model_sha256'] == state['latest_H1_direction_context_revision']['model_sha256']
        guard = decision.get('hourly_direction_guard') or {}
        if sid == 38 and observed >= 1752130800000:
            assert guard['confirmed_hourly_direction'] == 'long'
            facts = guard['hourly_prerequisites']
            assert len(facts) == 3
            retest = next(f for f in facts if f['prerequisite_id'] == 'H1.nearby_retest_after_false_breakout')
            assert retest['evidence']['relative_strength'] == 'stronger_than_plain_nearby_retest'
            assert retest['evidence']['numeric_weight_not_specified'] is True
        probes.append(dict(scenario_id=sid, observed_at_ms=observed, price=sample['price'],
                           action=decision['action'], reason=decision.get('reason'),
                           current_published_reviews_forwarded=True))
    save(H / 'published_review_smoke.json', dict(all_checks_passed=True, public_calls=len(probes), probes=probes))

    result = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'unittest',
                             'tests.test_active_scenario_model', '-q'],
                            cwd=ROOT, capture_output=True, text=True, encoding='utf8')
    log = result.stdout + result.stderr
    (H / 'published_state_tests.log').write_text(log, encoding='utf8')
    count = re.search(r'Ran (\d+) tests? in ', log)
    assert result.returncode == 0 and count and '\nOK' in log, log
    assert sha(ROOT / 'TRAINING_HANDOFF.md') == state['current_handoff_sha256']
    assert sha(ROOT / 'AGENTS.md') == state['current_standing_instructions_sha256']
    assert sha(ROOT / '.gitignore') == state['latest_publication_gitignore_sha256']
    assert sha(T / 'NEXT_MODEL_TASKS.json') == state['artifacts_sha256']['NEXT_MODEL_TASKS.json']
    for rel, digest in read(H / 'full_tests_verification.json')['code_sha256'].items():
        assert sha(ROOT / rel) == digest, rel
    report = dict(all_checks_passed=True, public_calls=len(probes),
                  live_state_tests=int(count.group(1)), live_state_tests_exit_code=result.returncode,
                  log='published_state_tests.log', log_sha256=sha(H / 'published_state_tests.log'),
                  task_map_synchronized_with_active_state=True, runtime_unchanged_since_full_suite=True,
                  author_questions_open=False, overall_goal_complete=False)
    save(H / 'published_state_verification.json', report)
    for name in ('verify_published_state.py', 'published_review_smoke.json',
                 'published_state_tests.log', 'published_state_verification.json'):
        state['artifacts_sha256'][f'{H.name}/{name}'] = sha(H / name)
    save(T / 'TRAINING_STATE.json', state)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
