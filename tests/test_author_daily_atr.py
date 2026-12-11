"""Checks for scale timing and isolation from the frozen model feature path."""
from copy import deepcopy
from datetime import datetime, timezone
import unittest

from knowledge_bot.scenario_prerequisites import (
    analyze_prerequisites,
    prerequisite_features_from_ohlc, FEATURE_SCHEMA_VERSION)
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_daily_prerequisite_ledger import (
    build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE)

DAY = 86_400_000


def history():
    bars = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
        open=100., high=106., low=96., close=101.) for i in range(20)]
    bars[-1].update(open=100., high=131., low=99., close=130.)
    return bars


class AuthorDailyScaleTests(unittest.TestCase):
    def test_large_subject_does_not_increase_its_own_atr(self):
        bars = history()
        observed = analyze_prerequisites_with_author_atr(bars, 110.)
        self.assertEqual(observed['scale_value'], 10.)
        self.assertEqual(observed['scale_evidence']['as_of_close_time_ms'], 19*DAY)
        self.assertTrue(all(row['subject_bar_open_time_ms'] >= row['as_of_close_time_ms']
                            for row in observed['scale_series_evidence']))
        changed = deepcopy(bars)
        changed[-1].update(high=200.,close=199.)
        self.assertEqual(observed['scale_evidence'], analyze_prerequisites_with_author_atr(changed,110.)['scale_evidence'])

    def test_future_payload_not_read(self):
        bars = history()
        expected = analyze_prerequisites_with_author_atr(bars,110.)
        self.assertEqual(expected, analyze_prerequisites_with_author_atr(bars+[{}],110.,decision_index=19))
        ledger = build_daily_prerequisite_ledger(bars,110.,20*DAY,19*DAY,daily_scale_method=AUTHOR_DAILY_SCALE)
        self.assertEqual(ledger,build_daily_prerequisite_ledger(bars+[dict(close_time_ms=21*DAY)],110.,20*DAY,19*DAY,daily_scale_method=AUTHOR_DAILY_SCALE))

    def test_old_feature_api_and_default_ledger_remain_legacy(self):
        bars = history()
        expected = analyze_prerequisites(bars,110.)
        analyze_prerequisites_with_author_atr(bars,110.)
        self.assertEqual(prerequisite_features_from_ohlc(bars,110.), expected['features'])
        self.assertEqual(expected['feature_schema_version'],FEATURE_SCHEMA_VERSION)
        ledger = build_daily_prerequisite_ledger(bars,110.,20*DAY,19*DAY)
        self.assertNotIn('daily_ATR',ledger)
        self.assertEqual(ledger['scale_prior_TR'],expected['scale_prior_tr'])

    def test_new_schema_cannot_masquerade_as_old_features(self):
        observed = analyze_prerequisites_with_author_atr(history(),110.)
        self.assertNotEqual(observed['feature_schema_version'],FEATURE_SCHEMA_VERSION)
        self.assertFalse(observed['compatible_with_frozen_trained_features'])
        self.assertIsNone(observed['scale_prior_tr'])

    def test_ledger_uses_prior_atr_and_keeps_pn_accumulation_unknown(self):
        result = build_daily_prerequisite_ledger(history(),110.,20*DAY,19*DAY,daily_scale_method=AUTHOR_DAILY_SCALE)
        self.assertEqual(result['scale_value'],10.)
        extreme = result['close_at_extreme']
        self.assertEqual(extreme['body_prior_ATR'],3.)
        self.assertTrue(extreme['paranormal'])
        self.assertIsNone(extreme['confirmed'])
        self.assertTrue(result['frozen_model_features_unchanged'])

    def test_mirrored_geometry_and_pn_scale(self):
        bars = history()
        mirror = [dict(b,open=300-b['open'],close=300-b['close'],high=300-b['low'],low=300-b['high']) for b in bars]
        a=build_daily_prerequisite_ledger(bars,110.,20*DAY,19*DAY,daily_scale_method=AUTHOR_DAILY_SCALE)
        b=build_daily_prerequisite_ledger(mirror,190.,20*DAY,19*DAY,daily_scale_method=AUTHOR_DAILY_SCALE)
        self.assertEqual(a['scale_value'],b['scale_value'])
        self.assertEqual(a['close_at_extreme']['body_prior_ATR'],b['close_at_extreme']['body_prior_ATR'])
        self.assertEqual(a['close_at_extreme']['direction'],'long')
        self.assertEqual(b['close_at_extreme']['direction'],'short')

    def test_unknown_version_and_bad_timestamps_rejected(self):
        with self.assertRaises(ValueError):
            build_daily_prerequisite_ledger(history(),110.,20*DAY,19*DAY,daily_scale_method='maybe')
        bad=history();bad[5]['open_time_ms']+=1
        with self.assertRaises(ValueError):
            analyze_prerequisites_with_author_atr(bad,110.)

    def test_false_breakout_evidence_uses_real_times_and_close_availability(self):
        bars=history()
        for b in bars:
            b.update(open=110.,high=116.,low=106.,close=111.)
            b['open_time_ms']+=20000*DAY;b['close_time_ms']+=20000*DAY
        bars[-1]['low']=95.
        result=analyze_prerequisites_with_author_atr(bars,100.)
        event=result['evidence']['long'][0]
        stamp=datetime.fromtimestamp(bars[-1]['open_time_ms']/1000,timezone.utc).isoformat()
        self.assertEqual(event['source_event']['time'],stamp)
        self.assertEqual(event['source_event']['known_time'],stamp)
        self.assertEqual(event['known_at_ms'],bars[-1]['close_time_ms'])


if __name__=='__main__':
    unittest.main()
