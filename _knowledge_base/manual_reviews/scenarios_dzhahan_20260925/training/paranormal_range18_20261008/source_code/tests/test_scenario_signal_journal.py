from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import hashlib
import json
import multiprocessing
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry, SCENARIO_LIFETIME_MS
from knowledge_bot.scenario_signal_journal import (
    SignalJournal, make_signal_stream, JournalConflictError, JournalCorruptionError,
)


def stream(**kw):
    return make_signal_stream(**dict(dict(venue='bybit', market_symbol='BTCUSDT',
        market_category='linear', level=100., strategy_id='frozen_research_v1'), **kw))


def decision(at=1000, action='long', cycle=None, **kw):
    return dict(dict(schema=SCHEMA, automatic_order_execution_allowed=False,
        research_only=True, observed_at_ms=at, decision_time_ms=at,
        setup_cycle=cycle or 'original-D1:level:' + ('long' if action == 'wait' else action),
        action=action, execution_signal=action != 'wait', predicts_entry=action != 'wait',
        reason='observed_trigger' if action != 'wait' else 'no_trigger',
        selected_setup='daily_breakout_continuation', exact_fill_assumed=False), **kw)


def flat(result):
    return {key: value for key, value in result.items() if key != 'signal_journal'}


def process_worker(path, gate, queue, event_id):
    try:
        journal = SignalJournal(path)
        gate.wait(10)
        queue.put(journal.process(stream(), event_id, decision()))
    except Exception as exc:
        queue.put({'error': repr(exc)})


class SignalJournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'research.sqlite3'
        self.journal = SignalJournal.create(self.path)
        self.stream = stream()

    def mutate(self, sql, parameters=()):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(sql, parameters)

    def count(self):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            return connection.execute('SELECT COUNT(*) FROM events').fetchone()[0]

    def test_restart_preserves_consume_once_and_receipt_is_not_a_fill(self):
        raw = decision()
        expected, memory = consume_once(raw)
        first = self.journal.process(self.stream, 'M1-close', raw)
        self.assertEqual(flat(first), expected)
        self.assertTrue(first['signal_journal']['new_signal_recorded'])
        restarted = SignalJournal(self.path)
        self.assertEqual(restarted.read_memory(self.stream), memory)
        retried = restarted.process(self.stream, 'M1-close', raw)
        self.assertEqual(retried['action'], 'wait')
        self.assertTrue(retried['duplicate_signal_suppressed'])
        self.assertTrue(retried['signal_journal']['event_replayed'])
        self.assertFalse(retried['signal_journal']['new_signal_recorded'])
        self.assertFalse(retried['signal_journal']['exchange_exactly_once_guaranteed'])
        receipt = restarted.read_event(self.stream, 'M1-close')
        self.assertTrue(receipt['audit_only'])
        self.assertEqual(receipt['recorded_decision'], expected)
        self.assertFalse(receipt['fill_confirmed'])
        self.assertFalse(receipt['new_signal_emitted'])
        self.assertFalse(receipt['order_or_position_created'])
        self.assertEqual(self.count(), 1)
        self.assertEqual(restarted.read_memory(self.stream), memory)

    def test_same_timestamp_close_and_open_are_distinct_observations(self):
        memory = None
        for event, raw in [('M1-close', decision(price=100.2)),
                           ('M1-open', decision(price=100.21)),
                           ('later', decision(at=2000, action='wait'))]:
            expected, memory = consume_once(raw, memory)
            self.assertEqual(flat(self.journal.process(self.stream, event, raw)), expected)
        self.assertEqual(self.count(), 3)
        self.assertEqual(SignalJournal(self.path).read_memory(self.stream), memory)

    def test_replay_old_wait_never_rolls_back_memory_or_calls_it_suppressed_entry(self):
        old = decision(action='wait')
        first = self.journal.process(self.stream, 'wait', old)
        self.journal.process(self.stream, 'signal', decision(at=2000))
        memory = self.journal.read_memory(self.stream)
        retry = self.journal.process(self.stream, 'wait', old)
        self.assertEqual(flat(retry), flat(first))
        self.assertFalse(retry['duplicate_signal_suppressed'])
        self.assertTrue(retry['signal_journal']['event_replayed'])
        self.assertFalse(retry['signal_journal']['new_signal_recorded'])
        self.assertEqual(self.journal.read_memory(self.stream), memory)
        with self.assertRaisesRegex(ValueError, 'out_of_order'):
            self.journal.process(self.stream, 'new-older-quote', old)
        self.assertEqual(self.count(), 2)

    def test_event_id_content_conflict_is_rejected_without_mutation(self):
        raw = decision(price=100.2)
        self.journal.process(self.stream, 'same-id', raw)
        before = self.journal.read_memory(self.stream)
        with self.assertRaisesRegex(JournalConflictError, 'different_content'):
            self.journal.process(self.stream, 'same-id', {**raw, 'price': 100.3})
        self.assertEqual(self.journal.read_memory(self.stream), before)
        self.assertEqual(self.count(), 1)

    def test_namespace_isolates_market_category_venue_level_strategy(self):
        streams = [self.stream, stream(market_symbol='ETHUSDT'), stream(market_category='spot'),
                   stream(venue='other'), stream(level=100.00000001), stream(strategy_id='v2')]
        for identity in streams:
            self.assertTrue(self.journal.process(identity, 'same-event', decision())['execution_signal'])
        self.assertEqual(self.count(), 6)
        self.assertEqual(stream(level=100), self.stream)
        for identity in streams:
            self.assertEqual(SignalJournal(self.path).read_memory(identity)['emitted_cycles'],
                             [decision()['setup_cycle']])

    def test_long_short_and_next_daily_cycles_stay_distinct(self):
        for index, raw in enumerate([decision(), decision(action='short'),
                                     decision(at=2000, cycle='new-D1:level:long')]):
            self.assertTrue(self.journal.process(self.stream, str(index), raw)['execution_signal'])
        self.assertEqual(len(SignalJournal(self.path).read_memory(self.stream)['emitted_cycles']), 3)
        with self.assertRaisesRegex(JournalConflictError, 'opposite_direction'):
            self.journal.process(self.stream, 'invalid-side',
                decision(at=3000, action='short', cycle=decision()['setup_cycle']))
        self.assertEqual(self.count(), 3)

    def test_expiry_decision_and_original_clock_preserved_without_pruning(self):
        formed = 1000
        deadline = formed + SCENARIO_LIFETIME_MS
        earlier = apply_setup_expiry(decision(at=deadline-1), setup_known_at_ms=formed)
        expired = apply_setup_expiry(decision(at=deadline), setup_known_at_ms=formed)
        self.assertTrue(self.journal.process(self.stream, 'before', earlier)['execution_signal'])
        expired_result = self.journal.process(self.stream, 'expired', expired)
        self.assertFalse(expired_result['execution_signal'])
        self.assertEqual(expired_result['setup_expiry'], expired['setup_expiry'])
        self.assertEqual(expired_result['reason'], 'scenario_expired_after_30h')
        fresh_stream = stream(strategy_id='had-no-entry')
        self.assertFalse(self.journal.process(fresh_stream, 'expired-only', expired)['execution_signal'])
        restarted = SignalJournal(self.path)
        self.assertEqual(restarted.read_memory(self.stream)['emitted_cycles'], [earlier['setup_cycle']])
        self.assertEqual(restarted.read_memory(fresh_stream)['emitted_cycles'], [])
        self.assertFalse(restarted.process(self.stream, 'before', earlier)['execution_signal'])
        self.assertEqual(restarted.read_memory(self.stream)['last_observed_at_ms'], deadline)

    def test_failed_transaction_rolls_back_both_receipt_and_memory(self):
        self.journal.process(self.stream, 'wait', decision(action='wait'))
        memory = self.journal.read_memory(self.stream)
        with patch('knowledge_bot.scenario_signal_journal._persist_memory', side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError, 'disk full'):
                self.journal.process(self.stream, 'signal', decision(at=2000))
        self.assertEqual(self.count(), 1)
        restarted = SignalJournal(self.path)
        self.assertEqual(restarted.read_memory(self.stream), memory)
        self.assertIsNone(restarted.read_event(self.stream, 'signal'))
        self.assertTrue(restarted.process(self.stream, 'signal', decision(at=2000))['execution_signal'])

    def test_discarded_committed_return_is_not_delivered_again(self):
        # Models a crash after commit/before the caller receives the first return.
        self.journal.process(self.stream, 'signal', decision())
        restarted = SignalJournal(self.path)
        self.assertFalse(restarted.process(self.stream, 'signal', decision())['execution_signal'])
        self.assertTrue(restarted.read_event(self.stream, 'signal')['originally_recorded_signal'])

    def test_two_simultaneous_instances_serialize_distinct_events_same_cycle(self):
        instances = [SignalJournal(self.path), SignalJournal(self.path)]
        gate = threading.Barrier(2)
        def run(index):
            gate.wait(10)
            return instances[index].process(self.stream, 'event-' + str(index), decision())
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, range(2)))
        self.assertEqual(sum(result['execution_signal'] for result in results), 1)
        self.assertEqual(sum(result['duplicate_signal_suppressed'] for result in results), 1)
        self.assertEqual(self.count(), 2)
        self.assertEqual(len(SignalJournal(self.path).read_memory(self.stream)['emitted_cycles']), 1)

    def test_two_processes_retry_same_event_returns_only_one_new_signal(self):
        context = multiprocessing.get_context('spawn')
        gate = context.Barrier(2)
        queue = context.Queue()
        workers = [context.Process(target=process_worker, args=(str(self.path), gate, queue, 'same'))
                   for _ in range(2)]
        for worker in workers:
            worker.start()
        try:
            results = [queue.get(timeout=20) for _ in workers]
        finally:
            for worker in workers:
                worker.join(timeout=20)
                if worker.is_alive():
                    worker.terminate()
                    worker.join(timeout=5)
            queue.close()
            queue.join_thread()
        self.assertTrue(all(worker.exitcode == 0 for worker in workers))
        self.assertTrue(all('error' not in result for result in results), results)
        self.assertEqual(sum(result['execution_signal'] for result in results), 1)
        self.assertEqual(sum(result['signal_journal']['event_replayed'] for result in results), 1)
        self.assertEqual(self.count(), 1)
        self.assertEqual(len(SignalJournal(self.path).read_memory(self.stream)['emitted_cycles']), 1)

    def test_missing_deleted_or_existing_file_is_never_silently_recreated(self):
        missing = self.path.parent / 'missing.sqlite3'
        with self.assertRaises(FileNotFoundError):
            SignalJournal(missing)
        self.assertFalse(missing.exists())
        before = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            SignalJournal.create(self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.path.unlink()
        with self.assertRaises(sqlite3.Error):
            self.journal.process(self.stream, 'signal', decision())
        self.assertFalse(self.path.exists())

    def test_non_sqlite_and_empty_files_remain_untouched_on_rejection(self):
        for index, content in enumerate([b'', b'not a sqlite journal']):
            path = self.path.parent / f'bad-{index}.sqlite3'
            path.write_bytes(content)
            with self.assertRaises(JournalCorruptionError):
                SignalJournal(path)
            self.assertEqual(path.read_bytes(), content)
            with self.assertRaises(FileExistsError):
                SignalJournal.create(path)

    def test_wrong_schema_version_application_and_extra_schema_rejected(self):
        for sql in ["UPDATE metadata SET value='2' WHERE key='version'",
                    'PRAGMA application_id=0', 'PRAGMA user_version=2',
                    'CREATE TABLE unexpected (data TEXT)']:
            with self.subTest(sql=sql):
                path = self.path.parent / ('version-' + str(len(list(self.path.parent.iterdir()))) + '.sqlite3')
                SignalJournal.create(path)
                with closing(sqlite3.connect(path)) as connection, connection:
                    connection.execute(sql)
                with self.assertRaises(JournalCorruptionError):
                    SignalJournal(path)

    def test_memory_corruption_detected_on_existing_instance_and_restart(self):
        self.journal.process(self.stream, 'signal', decision())
        self.mutate("UPDATE streams SET memory_json='{}'")
        with self.assertRaises(JournalCorruptionError):
            self.journal.process(self.stream, 'later', decision(at=2000))
        with self.assertRaises(JournalCorruptionError):
            SignalJournal(self.path)
        self.assertEqual(self.count(), 1)

    def test_event_corruption_detected_on_replay_audit_and_restart(self):
        self.journal.process(self.stream, 'signal', decision())
        self.mutate("UPDATE events SET result_json='{}'")
        with self.assertRaises(JournalCorruptionError):
            self.journal.process(self.stream, 'signal', decision())
        with self.assertRaises(JournalCorruptionError):
            self.journal.read_event(self.stream, 'signal')
        with self.assertRaises(JournalCorruptionError):
            SignalJournal(self.path)

    def test_old_event_corruption_blocks_new_cycle_on_already_open_instance(self):
        self.journal.process(self.stream, 'signal', decision())
        self.mutate("UPDATE events SET result_json='{}'")
        with self.assertRaises(JournalCorruptionError):
            self.journal.process(self.stream, 'new-cycle', decision(at=2000, cycle='new:long'))
        self.assertEqual(self.count(), 1)

    def test_live_version_mutation_blocks_already_open_instance(self):
        self.mutate("UPDATE metadata SET value='2' WHERE key='version'")
        with self.assertRaises(JournalCorruptionError):
            self.journal.process(self.stream, 'signal', decision())
        self.assertEqual(self.count(), 0)

    def test_recomputed_hash_cannot_hide_inconsistent_result_or_memory(self):
        self.journal.process(self.stream, 'signal', decision())
        wrong = json.dumps({'last_observed_at_ms': 1000, 'emitted_cycles': []},
                           sort_keys=True, separators=(',', ':'))
        self.mutate('UPDATE streams SET memory_json=?,memory_sha256=?',
                    (wrong, hashlib.sha256(wrong.encode()).hexdigest()))
        with self.assertRaises(JournalCorruptionError):
            self.journal.read_memory(self.stream)
        with self.assertRaises(JournalCorruptionError):
            SignalJournal(self.path)

    def test_recomputed_result_hash_still_checked_against_original_consume_once(self):
        first = self.journal.process(self.stream, 'signal', decision())
        wrong = flat(first)
        wrong['reason'] = 'not_the_recorded_decision'
        encoded = json.dumps(wrong, sort_keys=True, separators=(',', ':'))
        self.mutate('UPDATE events SET result_json=?,result_sha256=?',
                    (encoded, hashlib.sha256(encoded.encode()).hexdigest()))
        with self.assertRaisesRegex(JournalCorruptionError, 'consume_once'):
            SignalJournal(self.path)

    def test_invalid_input_and_identity_rejected_without_new_events(self):
        invalid = [decision(automatic_order_execution_allowed=True), decision(fill_confirmed=True),
                   decision(execution_signal=1), decision(action='wait', execution_signal=True),
                   decision(schema='future'), decision(at=-1), decision(at=True),
                   decision(price=float('nan')), decision(bad={1: 'non-string key'}),
                   decision(signal_journal={}), decision(setup_cycle=' ')]
        for raw in invalid:
            with self.subTest(raw=raw):
                with self.assertRaises((ValueError, TypeError)):
                    self.journal.process(self.stream, 'invalid', raw)
        for bad in [dict(self.stream, schema='unknown'), dict(self.stream, level_hex='100'),
                    dict(self.stream, strategy_id=''), dict(self.stream, extra='x')]:
            with self.assertRaises(ValueError):
                self.journal.process(bad, 'invalid', decision())
        for level in [0, -1, True, float('inf'), float('nan')]:
            with self.assertRaises(ValueError):
                stream(level=level)
        self.assertEqual(self.count(), 0)

    def test_callers_mutations_cannot_change_persisted_input_receipt_or_memory(self):
        raw = decision(evidence={'values': [1, 2]})
        original = deepcopy(raw)
        result = self.journal.process(self.stream, 'signal', raw)
        raw['evidence']['values'].append(3)
        result['evidence']['values'].append(4)
        receipt = self.journal.read_event(self.stream, 'signal')
        receipt['recorded_decision']['evidence']['values'].append(5)
        memory = self.journal.read_memory(self.stream)
        memory['emitted_cycles'].clear()
        self.assertEqual(self.journal.read_event(self.stream, 'signal')['recorded_decision']['evidence'],
                         original['evidence'])
        self.assertFalse(SignalJournal(self.path).process(self.stream, 'signal', original)['execution_signal'])


if __name__ == '__main__':
    unittest.main()
