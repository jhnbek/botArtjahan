"""Verify the author-approved retained chop route without inventing fills."""
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_retained_chop_breakout import predict_with_retained_chop_breakout
from knowledge_bot.scenario_entry_execution import consume_once


OUT = Path(__file__).resolve().parent
T = COLLECTION / 'training'


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2,
        allow_nan=False) + '\n', encoding='utf-8')


def run():
    sources = {}

    def read(path):
        sources[path.relative_to(ROOT).as_posix()] = digest(path)
        return json.loads(path.read_text(encoding='utf-8'))

    previous = read(T / 'main_work_resume_20261007/remaining_entry_check.json')
    read(OUT / 'author_instruction.json')
    model = read(T / 'unified_setup_candidate/model.json')
    cases, _, preparation = load_prepared_cases(COLLECTION)
    cases = {c['scenario_id']: c for c in cases}
    for field in ('source_sha256', 'review_sources_sha256'):
        for name, sha in preparation.get(field, {}).items():
            path = COLLECTION / name
            assert digest(path) == sha, name
            sources[path.relative_to(ROOT).as_posix()] = sha
    reviews = {key: read(T / name) for key, name in {
        'intraday_accumulation_review': 'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review': 'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review': 'no_reaction_264_20261006/review_inputs.json',
    }.items()}
    histories, rows, decisions = {}, [], []
    for old in previous['rows']:
        sid = old['scenario_id']
        case = cases[sid]
        if sid not in histories:
            histories[sid] = {tf: load_case_history(COLLECTION, case, tf)
                for tf in ('daily', 'hourly')}
            for tf in ('daily', 'hourly'):
                path = COLLECTION / case[f'source_{tf}_cache']
                sources[path.relative_to(ROOT).as_posix()] = digest(path)
        hist = histories[sid]
        decision = predict_with_retained_chop_breakout(hist['daily'], hist['hourly'],
            case['level'], old['closed_H1_cutoff_ms'], case['signal_d1_open_time_ms'], model,
            entry_policy=old['entry_policy'], level_bounds=old['level_bounds'],
            price_event={'price': old['price'], 'observed_at_ms': old['observed_at_ms']},
            market_symbol=case['market_symbol'], market_category=case['market_category'],
            **{key: values.get(str(sid)) for key, values in reviews.items()})
        decisions.append(decision)
        row = {k: old[k] for k in ('scenario_id', 'split', 'level', 'level_bounds',
            'closed_H1_cutoff_ms', 'closed_H1_cutoff_utc', 'price', 'observed_at_ms',
            'observed_at_utc', 'quote_kind', 'quote_is_historical_observation',
            'timestamp_is_placeholder_not_actual_hit_time', 'price_inside_witness_H1_range')}
        row.update(previous_action=old['action'], action=decision['action'],
            selected_setup=decision['selected_setup'], reason=decision['reason'],
            execution_condition=decision.get('execution_condition'),
            retained_chop_breakout=decision.get('retained_chop_breakout'),
            setup_cycle=decision['setup_cycle'], setup_expiry=decision['setup_expiry'],
            automatic_order_execution_allowed=decision['automatic_order_execution_allowed'],
            exact_fill_assumed=False, author_label_created_or_changed=False)
        rows.append(row)

    def row(sid, hour, synthetic=False):
        return next(r for r in rows if r['scenario_id'] == sid
            and int(r['closed_H1_cutoff_utc'][11:13]) == hour
            and r['timestamp_is_placeholder_not_actual_hit_time'] == synthetic)

    checks = {
        '13_original_observations_rechecked': len(rows) == 13,
        'case181_03h_opposite_LONG_still_blocked': row(181, 3)['action'] == 'wait',
        'case181_10h_H1_close_is_not_a_filled_ATR_trigger': row(181, 10)['action'] == 'wait',
        'case181_11h_H1_close_is_not_a_filled_ATR_trigger': row(181, 11)['action'] == 'wait',
        'case181_10h_observed_ATR_probe_restored_SHORT': row(181, 10, True)['action'] == 'short',
        'case181_11h_observed_ATR_probe_restored_SHORT': row(181, 11, True)['action'] == 'short',
        'case181_14h_existing_full_H1_SHORT_preserved': row(181, 14)['action'] == 'short',
        'case143_and311_already_fixed_entries_preserved': row(143, 0)['action'] == 'long' and row(311, 6)['action'] == 'short',
        'case307_not_tuned_on_test': row(307, 6)['action'] == 'wait' and row(307, 6, True)['action'] == 'wait' and row(307, 7)['action'] == 'long',
        'case312_wait_before_price_ATR_and_entry_at_observed_ATR_preserved': row(312, 1)['action'] == 'wait' and row(312, 1, True)['action'] == 'short',
        'synthetic_probes_explicitly_not_real_observations': all(not r['quote_is_historical_observation'] for r in rows if r['timestamp_is_placeholder_not_actual_hit_time']),
        'all_expiry_anchors_still_original_D1_close': all(r['setup_expiry']['setup_known_at_ms'] == old['setup_expiry']['setup_known_at_ms'] and r['setup_expiry']['deadline_ms'] == old['setup_expiry']['deadline_ms'] for r, old in zip(rows, previous['rows'])),
        'no_live_orders_allowed': all(r['automatic_order_execution_allowed'] is False for r in rows),
    }
    memory, emitted = None, []
    for r, d in zip(rows, decisions):
        if r['scenario_id'] != 181:
            continue
        consumed, memory = consume_once(d, memory)
        emitted.append(dict(observed_at_ms=r['observed_at_ms'],
            synthetic_quote=r['timestamp_is_placeholder_not_actual_hit_time'],
            action=consumed['action'], duplicate_signal_suppressed=consumed['duplicate_signal_suppressed'],
            setup_cycle=consumed['setup_cycle']))
    checks['one_entry_per_original_SHORT_cycle_across_both_ATR_probes_and_full_H1'] = (
        sum(r['action'] == 'short' for r in emitted) == 1
        and len(memory['emitted_cycles']) == 1
        and emitted[-1]['duplicate_signal_suppressed'])
    code = {Path(__file__).relative_to(ROOT).as_posix(): digest(Path(__file__))}
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if path and Path(path).resolve().is_relative_to(ROOT / 'knowledge_bot'):
            path = Path(path).resolve()
            if path.suffix == '.py':
                code[path.relative_to(ROOT).as_posix()] = digest(path)
    checks['all_sources_unchanged'] = all(digest(ROOT / name) == sha for name, sha in sources.items())
    write('focused_checks.json', dict(created_utc=datetime.now(timezone.utc).isoformat(),
        checks=checks, row_count=len(rows), check_count=len(checks), rows=rows,
        synthetic_sequence_duplicate_check=emitted, source_sha256=sources, code_sha256=code,
        actual_minute_entry_time_verified=False, fill_assumed=False))
    assert all(checks.values()), [k for k, v in checks.items() if not v]
    command = [sys.executable, '-m', 'unittest',
        'tests.test_retained_chop_breakout', 'tests.test_daily_prerequisite_ledger',
        'tests.test_daily_tie_confirmation', 'tests.test_no_reaction_breakout',
        'tests.test_confirmation_zone_policy', 'tests.test_scenario_setup_expiry']
    with (OUT / 'tests.log').open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False)
    log = (OUT / 'tests.log').read_text(encoding='utf-8')
    match = re.search(r'Ran (\d+) tests', log)
    write('tests_verification.json', dict(command=command, exit_code=result.returncode,
        run=int(match[1]) if match else None, result='OK' if not result.returncode else 'FAILED',
        full_suite_rerun=False, log_sha256=digest(OUT / 'tests.log'),
        runner_sha256=digest(Path(__file__)), focused_checks_sha256=digest(OUT / 'focused_checks.json')))
    print(json.dumps(dict(focused_checks_passed=sum(checks.values()), rows=len(rows),
        test_count=int(match[1]) if match else None, test_exit_code=result.returncode)))
    if result.returncode:
        print(log)
        raise SystemExit(result.returncode)


if __name__ == '__main__':
    run()
