"""Replay current reviewed decisions through durable research-only signal memory."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.scenario_automatic_confirmation_zone import predict_with_automatic_confirmation_zone
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.scenario_signal_journal import SignalJournal, make_signal_stream
from knowledge_bot.prepare_market_training import DAY, HOUR


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def compact(decision):
    """Persist execution facts, not model vectors or author OHLC payloads."""
    keys = ('schema', 'action', 'predicts_entry', 'execution_signal', 'observed_at_ms',
            'decision_time_ms', 'setup_cycle', 'setup_expiry', 'selected_setup', 'reason',
            'predicted_direction', 'chosen_direction', 'research_only',
            'automatic_order_execution_allowed', 'exact_fill_assumed')
    return {key: decision[key] for key in keys if key in decision}


def main():
    sources = {}

    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return path

    def read(path):
        return json.loads(record(path).read_text(encoding='utf-8'))

    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    for name, digest in checkpoint['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == digest, name
    for name, digest in checkpoint['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == digest, name
    assert checkpoint['candidate_progress']['runtime_entry_function'] == (
        'knowledge_bot.scenario_automatic_confirmation_zone.predict_with_automatic_confirmation_zone')
    configuration = checkpoint['current_context_review_inputs']
    assert configuration['no_reaction_review'] == 'remove_pn264_20261008/review_inputs.json'
    reviews = {key: read(T / path) for key, path in configuration.items()}
    model = read(T / 'unified_setup_candidate/model.json')
    assert sha(T / 'unified_setup_candidate/model.json') == '519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    all_cases, _, provenance = load_prepared_cases(COLLECTION)
    cases = {case['scenario_id']: case for case in all_cases}
    for group in ('source_sha256', 'review_sources_sha256'):
        for path, digest in provenance[group].items():
            assert sha(record(COLLECTION / path)) == digest, path
    states = [json.loads(line) for line in record(T / checkpoint['latest_training_label_view']['path']).read_bytes().splitlines()]
    specs = {
        185: ('direction_entry_260_307_20261007/minutes/185.json', 2, 4, '2026-03-16T03:22:00+00:00', 0.09922),
        260: ('direction_entry_260_307_20261007/minutes/260.json', 5, 7, '2025-04-20T06:01:00+00:00', 13.035),
        264: ('no_reaction_264_20261006/minutes/264.json', 2, 3, '2026-04-22T02:11:00+00:00', 634.1),
        307: ('direction_entry_260_307_20261007/minutes/307.json', 3, 7, '2025-04-20T06:01:00+00:00', 305.42)}
    # Each run writes new databases. No deletion/replacement of existing research history.
    session = Path(tempfile.mkdtemp(prefix='replay_', dir=OUT)).resolve()
    assert session.is_relative_to(OUT.resolve())
    results = []
    for sid, (minute_path, first_hour, end_hour, expected_utc, expected_price) in specs.items():
        c = cases[sid]
        history = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
        for tf in history:
            assert sha(record(COLLECTION / c[f'source_{tf}_cache'])) == c[f'source_{tf}_cache_sha256']
        source = verify_minutes(record(T / minute_path), c, history['hourly'])
        record(source['cache_path'])
        permission = c['signal_d1_open_time_ms'] + DAY
        start, end = permission + first_hour * HOUR, permission + end_hour * HOUR
        bars = [b for b in source['bars'] if start <= b['open_time_ms'] and b['close_time_ms'] <= end]
        assert len(bars) == (end_hour - first_hour) * 60, sid
        events = sorted([(b['open_time_ms'], 1, 'open', b['open']) for b in bars] +
                        [(b['close_time_ms'], 0, 'close', b['close']) for b in bars])
        bounds = next(s['snapshot']['sides']['long']['confirmation']['level_bounds'] for s in states if s['scenario_id'] == sid)
        kwargs = {key: value.get(str(sid)) for key, value in reviews.items()}
        kwargs.update(market_symbol=c['market_symbol'], market_category=c['market_category'])
        stream = make_signal_stream(venue='bybit', market_symbol=c['market_symbol'],
            market_category=c['market_category'], level=c['level'],
            strategy_id='reviewed_research_auto195_PN264v2')
        path = session / f'{sid}.sqlite3'
        journal = SignalJournal.create(path)
        memory = None
        previous_price = next(b['close'] for b in history['hourly'] if b['close_time_ms'] == start)
        decisions, signals, repeated_checks, stored_inputs = [], [], [], []
        for index, (at, _, kind, price) in enumerate(events):
            cutoff = at // HOUR * HOUR
            event = dict(price=price, previous_price=previous_price, observed_at_ms=at)
            raw = predict_with_automatic_confirmation_zone(history['daily'], history['hourly'],
                c['level'], cutoff, c['signal_d1_open_time_ms'], model,
                level_bounds=bounds, price_event=event, **kwargs)
            decision = compact(raw)
            event_id = f'M1:{sha(T / minute_path)}:{at}:{kind}:{index}'
            reference, memory = consume_once(decision, memory)
            observed = journal.process(stream, event_id, decision)
            assert {k: v for k, v in observed.items() if k != 'signal_journal'} == reference, (sid, at, 'memory parity')
            assert journal.read_memory(stream) == memory
            stored_inputs.append((event_id, decision))
            row = dict(utc=utc(at), price=price, action=observed['action'],
                signal=observed['execution_signal'], duplicate=observed['duplicate_signal_suppressed'],
                setup_cycle=observed['setup_cycle'], expiry=observed.get('setup_expiry'))
            decisions.append(row)
            if observed['execution_signal']:
                signals.append(row)
                # Simulate restart after commit and replay the received event.
                journal = SignalJournal(path)
                before = journal.read_memory(stream)
                repeated = journal.process(stream, event_id, decision)
                assert repeated['action'] == 'wait' and not repeated['execution_signal']
                assert repeated['signal_journal']['event_replayed']
                assert journal.read_memory(stream) == before
                receipt = journal.read_event(stream, event_id)
                assert receipt['audit_only'] and not receipt['new_signal_emitted']
                repeated_checks.append(dict(utc=utc(at), signal_not_reemitted=True,
                    durable_memory_preserved=True, audit_receipt_available=True))
            elif index % 47 == 0:
                journal = SignalJournal(path)
            previous_price = price
        assert len(signals) == 1 and signals[0]['utc'] == expected_utc and signals[0]['price'] == expected_price, sid
        assert all(row['action'] != 'short' for row in decisions), sid
        # Refeeding the whole saved prefix after a restart must emit nothing.
        journal = SignalJournal(path)
        before = journal.read_memory(stream)
        for event_id, decision in stored_inputs:
            replayed = journal.process(stream, event_id, decision)
            assert not replayed['execution_signal'] and replayed['action'] == 'wait'
        assert journal.read_memory(stream) == before
        results.append(dict(scenario_id=sid, stream=stream, database=path.relative_to(ROOT).as_posix(),
            observations=len(events), start_utc=utc(start), end_utc=utc(end), signals=signals,
            decisions=decisions, restart_checks=repeated_checks, final_memory=before,
            whole_prefix_replay_emissions=0, public_executor_and_pure_memory_equal=True,
            review_context_manual=any(kwargs.get(key) for key in reviews),
            exact_exchange_fill_claimed=False))
        print(f'Case {sid}: {len(events)} observations; restart and full-prefix replay passed', flush=True)
    write('signal_resume_replay.json', results)
    write('verification.json', dict(all_checks_passed=True, source_sha256=sources,
        script_sha256=sha(Path(__file__)), journal_sha256=sha(ROOT / 'knowledge_bot/scenario_signal_journal.py'),
        observations=sum(r['observations'] for r in results), cases=len(results),
        fresh_public_predictions=sum(r['observations'] for r in results),
        prefix_replay_observations=sum(r['observations'] for r in results),
        restored_signal_duplicates_suppressed=len(results), all_first_signals_preserved=True,
        state_namespace_verified_by_tests=True, original30h_clock_unchanged=True,
        current_review_manifest_used=configuration, model_unchanged=True,
        existing_runtime_modules_changed=False, context_detector_generalized=False,
        live_orders_sent=False, profitability_recomputed=False,
        limitations=['Selected saved M1 windows, not full strategy or portfolio validation.',
                    'Recorded research signal is not a broker acknowledgement or fill.',
                    'Commit-before-return can leave a recorded signal undelivered to a caller after a crash.']))


if __name__ == '__main__':
    main()
