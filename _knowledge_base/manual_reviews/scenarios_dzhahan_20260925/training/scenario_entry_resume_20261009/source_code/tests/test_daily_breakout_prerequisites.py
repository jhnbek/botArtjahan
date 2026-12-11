from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_compression import analyze_author_compression
from knowledge_bot.scenario_daily_body_breakout import assess_daily_body_breakout
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites


def reflect(rows):
    return [{**bar, 'open': 200.-bar['open'], 'high': 200.-bar['low'],
             'low': 200.-bar['high'], 'close': 200.-bar['close']} for bar in rows]


class TerminalCompressionBreakoutTests(unittest.TestCase):
    def rows(self):
        return [dict(open=94., high=97., low=90., close=95.),
                dict(open=95., high=98., low=91., close=96.),
                dict(open=96., high=99., low=92., close=97.),
                dict(open=97., high=103., low=93., close=102.)]

    def test_last_body_crossing_preserves_long_compression_and_short_mirror(self):
        for rows, side in ((self.rows(), 'long'), (reflect(self.rows()), 'short')):
            with self.subTest(side=side):
                result = analyze_author_compression(rows, 100.)['sides'][side]
                self.assertTrue(result['confirmed'])
                self.assertTrue(result['terminal_body_breakout'])
                self.assertFalse(result['all_closes_on_approach_side'])
                self.assertTrue(result['approach_context_confirmed'])
                self.assertEqual(result['sequence_status'], 'confirmed')

    def test_earlier_crossing_is_not_an_incoming_compression(self):
        rows = self.rows()
        rows[1].update(high=102., close=101.)
        for bars, side in ((rows, 'long'), (reflect(rows), 'short')):
            result = analyze_author_compression(bars, 100.)['sides'][side]
            self.assertEqual(result['sequence_status'], 'confirmed')
            self.assertFalse(result['confirmed'])
            self.assertFalse(result['terminal_body_breakout'])

    def test_gap_with_whole_body_beyond_level_does_not_preserve_compression(self):
        rows = self.rows()
        rows[-1].update(open=101., low=100.5)
        for bars, side in ((rows, 'long'), (reflect(rows), 'short')):
            result = analyze_author_compression(bars, 100.)['sides'][side]
            self.assertEqual(result['sequence_status'], 'confirmed')
            self.assertFalse(result['confirmed'])
            self.assertFalse(result['terminal_body_breakout'])

    def test_terminal_breakout_cannot_repair_broken_or_unknown_sequence(self):
        for low, close, status in ((90.5, 95.5, 'not_confirmed'), (91., 97., 'unknown')):
            rows = self.rows()
            rows[2].update(low=low, close=close)
            for bars, side in ((rows, 'long'), (reflect(rows), 'short')):
                with self.subTest(status=status, side=side):
                    result = analyze_author_compression(bars, 100.)['sides'][side]
                    self.assertTrue(result['terminal_body_breakout'])
                    self.assertEqual(result['sequence_status'], status)
                    self.assertFalse(result['confirmed'])

    def test_future_invalid_OHLC_and_training_labels_have_no_effect(self):
        rows = self.rows()
        expected = analyze_author_compression(rows, 100.)
        labeled = [{**bar, 'scenario_id': 9999, 'label': 'short', 'outcome': 'loss'} for bar in rows]
        labeled.append(dict(open=float('nan'), high='future', low=-1., close=float('nan')))
        self.assertEqual(expected, analyze_author_compression(labeled, 100., decision_index=3))


class DailyBodyBreakoutTests(unittest.TestCase):
    def bar(self, opening=99., closing=101.):
        return dict(open=opening, high=max(opening, closing)+1.,
                    low=min(opening, closing)-1., close=closing)

    def test_long_short_and_open_on_level_but_close_requires_beyond(self):
        for opening, closing, side in ((99., 101., 'long'), (100., 101., 'long'),
                                       (101., 99., 'short'), (100., 99., 'short')):
            with self.subTest(opening=opening, closing=closing):
                result = assess_daily_body_breakout(self.bar(opening, closing), 100.)
                self.assertTrue(result['confirmed'])
                self.assertEqual(result['direction'], side)
                self.assertFalse(result['is_entry_permission'])
        for opening in (99., 100., 101.):
            self.assertFalse(assess_daily_body_breakout(self.bar(opening, 100.), 100.)['confirmed'])

    def test_mere_location_gap_and_wick_crossing_do_not_count(self):
        for opening, closing in ((101., 102.), (102., 101.), (98., 99.), (99., 98.)):
            bar = self.bar(opening, closing)
            bar.update(high=103., low=97.)
            self.assertFalse(assess_daily_body_breakout(bar, 100.)['confirmed'])

    def test_returned_LP_is_not_double_counted_as_body_breakout(self):
        for code in ('false_breakout', 'false_breakout_two_bar'):
            for opening, closing in ((99., 101.), (101., 99.)):
                result = assess_daily_body_breakout(self.bar(opening, closing), 100.,
                    false_breakout_events=[{'code': code}])
                self.assertTrue(result['body_crosses_level'])
                self.assertTrue(result['returned_false_breakout'])
                self.assertFalse(result['confirmed'])
        result = assess_daily_body_breakout(self.bar(), 100.,
            false_breakout_events=[{'code': 'directional_body'}])
        self.assertTrue(result['confirmed'])

    def test_metadata_cannot_supply_a_direction_or_fix_invalid_geometry(self):
        bar = self.bar()
        self.assertEqual(assess_daily_body_breakout(bar, 100.),
            assess_daily_body_breakout({**bar, 'label': 'short', 'scenario_id': 1}, 100.))
        for update in ({'open': True}, {'close': float('nan')}, {'high': 100.}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                assess_daily_body_breakout({**bar, **update}, 100.)


class DailyBreakoutLedgerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cls.collection = COLLECTION
        cases, _, _ = load_prepared_cases(COLLECTION)
        ids = {3, 33, 64, 103, 137, 143, 145, 146, 260, 262, 272, 282, 359}
        cls.examples = {case['scenario_id']: (case, load_case_history(COLLECTION, case, 'daily'))
                        for case in cases if case['scenario_id'] in ids}

    def ledger(self, sid, *, daily=None, cutoff=None, review=None):
        case, original = self.examples[sid]
        opening = case['signal_d1_open_time_ms']
        return build_daily_prerequisite_ledger(original if daily is None else daily,
            case['level'], opening+DAY if cutoff is None else cutoff, opening,
            intraday_accumulation_review=review, market_symbol=case['market_symbol'],
            market_category=case['market_category'])

    def test_named_real_terminal_compressions_survive_the_crossing_close(self):
        for sid, side in ((103, 'long'), (137, 'long'), (143, 'long'), (282, 'long'), (359, 'short')):
            with self.subTest(scenario_id=sid):
                ledger = self.ledger(sid)
                compression = ledger['compression']['sides'][side]
                self.assertTrue(compression['confirmed'])
                self.assertTrue(compression['terminal_body_breakout'])
                facts = [(f['prerequisite_id'], f['direction']) for f in ledger['facts'] if f['confirmed']]
                self.assertIn(('D1.compression', side), facts)
                self.assertIn(('D1.close_beyond_level', side), facts)
                self.assertEqual(facts.count(('D1.compression', side)), 1)

    def test_near_close_and_body_beyond_close_are_mutually_exclusive(self):
        near_found = beyond_found = False
        for sid in self.examples:
            facts = {f['prerequisite_id'] for f in self.ledger(sid)['facts'] if f['confirmed']}
            self.assertFalse({'D1.close_near_level', 'D1.close_beyond_level'} <= facts,
                             msg=str(sid))
            near_found |= 'D1.close_near_level' in facts
            beyond_found |= 'D1.close_beyond_level' in facts
        self.assertTrue(near_found)
        self.assertTrue(beyond_found)

    def test_real_false_breakout_returns_do_not_add_body_beyond_votes(self):
        for sid in (33, 146, 262, 272):
            with self.subTest(scenario_id=sid):
                facts = [f['prerequisite_id'] for f in self.ledger(sid)['facts'] if f['confirmed']]
                self.assertEqual(facts.count('D1.false_breakout'), 1)
                self.assertNotIn('D1.close_beyond_level', facts)

    def test_manual_145_close_beyond_vote_is_not_duplicated_by_automatic_rule(self):
        path = self.collection / 'training/direction_accumulation_reviews_20261002/review_inputs.json'
        review = json.loads(path.read_text(encoding='utf-8'))['145']
        ledger = self.ledger(145, review=review)
        votes = [f for f in ledger['facts'] if f['prerequisite_id'] == 'D1.close_beyond_level']
        self.assertEqual(len(votes), 1)
        self.assertTrue(votes[0]['confirmed'])
        self.assertIs(ledger['close_at_extreme']['confirmed'], False)
        majority = count_prerequisites(ledger['facts'], ledger['context_known_at_ms'])
        self.assertEqual(majority['counts'], {'long': 1, 'short': 1})

    def test_future_entry_day_prices_and_labels_cannot_change_daily_facts(self):
        case, history = self.examples[103]
        known = case['signal_d1_open_time_ms'] + DAY
        poisoned = deepcopy(history)
        for bar in poisoned:
            bar.update(label='short', scenario_id=9999)
            if bar['close_time_ms'] > known:
                bar.update(open=float('nan'), high=-100., low=100., close=float('nan'))
        expected = self.ledger(103)
        result = self.ledger(103, daily=poisoned, cutoff=known+HOUR)
        result['cutoff_ms'] = expected['cutoff_ms']
        self.assertEqual(expected, result)


if __name__ == '__main__':
    unittest.main()
