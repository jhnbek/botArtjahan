"""Preserve September comparison and return the main task to cases260/307."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    before = OUT / 'source_checkpoint'
    state, tasks = read(before / 'TRAINING_STATE.json'), read(before / 'NEXT_MODEL_TASKS.json')
    for name, checksum in state['artifacts_sha256'].items():
        path = before / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == checksum, name
    for name, checksum in state['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == checksum, name
    report, scan, tests = (read(OUT / name) for name in (
        'report.json', 'scan_summary.json', 'portfolio_tests_verification.json'))
    assert scan['all_requested_symbols_complete'] is True
    assert report['latest_entries_rescanned'] is True
    assert all(all(checks.values()) for checks in report['checks'].values())
    assert tests['exit_code'] == 0 and tests['result'] == 'OK'
    assert sha(OUT / 'portfolio_tests.log') == tests['log_sha256']
    assert sha(OUT / 'run_portfolio.py') == tests['runner_sha256']
    documents = [report]
    for name in ('independent/scanner_review.json', 'independent/portfolio_review.json'):
        audit = read(OUT / name)
        assert audit['blocking_findings'] == [], name
        documents.append(audit)
    for symbol in report['author_request']['symbols']:
        documents.append(read(OUT / 'signals' / (symbol + '.json')))
    source, code = {}, {}
    for document in documents:
        for field, target in (('source_sha256', source), ('code_sha256', code)):
            for name, checksum in document.get(field, {}).items():
                path = (ROOT / name).resolve()
                key = path.relative_to(ROOT).as_posix()
                assert sha(path) == checksum, key
                assert key not in target or target[key] == checksum, key
                target[key] = checksum
    compact_results = [{k: r[k] for k in ('target_r', 'closed_trades', 'profitable_closed_trades',
        'net_win_rate', 'ending_balance', 'ending_marked_equity', 'marked_pnl',
        'return_percent', 'open_positions')} for r in report['results']]
    latest = dict(status='completed_latest_executable_entries_September_2R_vs_3R_research',
        directory=OUT.name, report=OUT.name + '/report.json', verification=OUT.name + '/verification.json',
        readme=OUT.name + '/README.md', period_utc=report['period_utc'],
        initial_deposit=10000, fixed_risk_money=100, gross_leverage_cap=3,
        take_profit_R=[2, 3], stop_variants=1, stop_variant='last_level_interaction',
        entry_signals_rescanned=True, old25_64_result_reused_as_current=False,
        runtime_entry_function=report['author_request']['runtime_entry_function'],
        latest_30h_rule_retested=True, latest_retained_chop181_rule_included=True,
        manual_scenario_policies_automatically_generalized=False,
        default_entry_policy='at_confirmation', full_author_strategy_validated=False,
        previous_month_positions_carried=False, results=compact_results,
        weights_retrained=False, live_orders_sent=False, overall_training_goal_complete=False)
    write(OUT / 'verification.json', dict(created_utc=datetime.now(timezone.utc).isoformat(),
        previous_artifacts_verified=len(state['artifacts_sha256']),
        previous_code_verified=len(state['latest_continuation_code_sha256']),
        source_sha256=source, code_sha256=code, portfolio_tests=tests,
        all_five_symbols_scanned=True, accounting_checks=report['checks'],
        independent_reviews=['independent/scanner_review.json', 'independent/portfolio_review.json'],
        artifacts_sha256={p.relative_to(OUT).as_posix(): sha(p) for p in OUT.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts and p.name != 'verification.json'}))
    for document in (state, tasks):
        document['updated_utc'] = datetime.now(timezone.utc).isoformat()
        document['previous_historical_portfolio_before_September_2R_comparison'] = deepcopy(document.get('latest_historical_portfolio_test'))
        document['latest_historical_portfolio_test'] = latest
        document['latest_portfolio_focused_tests'] = {**tests, 'log': OUT.name + '/portfolio_tests.log'}
        document['current_work_focus']['last_completed_side_request'] = latest
        document['current_work_focus']['next_focus'] = 'Continue260 direction/family routing and independent fitting-source support before307 reverse ATR. September2R comparison complete; adhesion research remains closed.'
        document['overall_goal_complete'] = False
    for task in tasks['tasks']:
        if task['id'] == 'verify_risk_and_outcomes':
            task['status'] = 'latest_executable_September_2R_3R_comparison_complete_full_strategy_pending'
            task['latest_historical_portfolio_test'] = latest
            task['next_focus'] = 'After direction/family improvements, reassess the full strategy. Do not present old25.64 or manual scenario corrections as current fully generalized results.'
    state['previous_state_archive_before_September_2R_comparison'] = OUT.name + '/source_checkpoint/TRAINING_STATE.json'
    state['latest_continuation_code_sha256'].update(code)
    write(T / 'NEXT_MODEL_TASKS.json', tasks)
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    write(T / 'TRAINING_STATE.json', state)
    assert all(sha(T / name) == checksum for name, checksum in state['artifacts_sha256'].items())
    assert all(sha(ROOT / name) == checksum for name, checksum in state['latest_continuation_code_sha256'].items())
    print(json.dumps(dict(artifacts_verified=len(state['artifacts_sha256']),
        code_verified=len(state['latest_continuation_code_sha256']), results=compact_results)))


if __name__ == '__main__':
    main()
