from copy import deepcopy
import hashlib
import unittest
from unittest.mock import patch

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
from knowledge_bot.scenario_lp_response_trace import trace_lp_response


LEVEL = 100.


def bar(opening, interval, opening_price, high, low, close):
    return dict(open_time_ms=opening, close_time_ms=opening+interval,
                open=opening_price, high=high, low=low, close=close)


def history(piercing_fraction=.0004):
    daily = [bar((100+i)*DAY, DAY, 97., 98., 96., 97.) for i in range(20)]
    daily[-1].update(open=99.4, high=LEVEL*(1+piercing_fraction), low=99.2, close=99.8)
    permission = daily[-1]['close_time_ms']
    hourly = [bar(permission-(10-i)*HOUR, HOUR, 99.5, 100., 99., 99.5)
              for i in range(10)]
    hourly.extend(bar(permission+i*HOUR, HOUR, *prices) for i, prices in enumerate([
        (99.8, 100.04, 99.3, 100.02),
        (100.02, 100.03, 99.1, 99.7),
        (99.7, 100.4, 99.4, 100.2),
        (100.2, 100.4, 99.8, 100.3),
        (100.3, 100.4, 99.9, 100.),
        (100., 100.3, 99.9, 100.2),
    ]))
    return daily, hourly, permission


def mirror(rows):
    return [{**b, 'open': 2*LEVEL-b['open'], 'high': 2*LEVEL-b['low'],
             'low': 2*LEVEL-b['high'], 'close': 2*LEVEL-b['close']} for b in rows]


def trace(daily, hourly, permission, hours=3, **kwargs):
    return trace_lp_response(daily, hourly, LEVEL, permission+hours*HOUR,
                             permission-DAY, **kwargs)


class LPResponseTraceTests(unittest.TestCase):
    def test_closed_reclaims_distinguish_first_return_and_renewal(self):
        d, h, p = history()
        r = trace(d, h, p, 4, level_bounds=[99.95, 100.05])
        self.assertEqual(r['original_LP_direction'], 'short')
        self.assertEqual(r['opposite_breakout_direction'], 'long')
        self.assertEqual(r['first_return_side_loss']['known_at_ms'], p+HOUR)
        self.assertEqual(r['first_strict_close_beyond_line']['known_at_ms'], p+HOUR)
        self.assertEqual(r['first_strict_close_beyond_band']['known_at_ms'], p+3*HOUR)
        self.assertEqual([(e['kind'],e['known_at_ms']) for e in r['closed_reclaims']],
                         [('initial',p+HOUR),('renewed',p+3*HOUR)])
        self.assertEqual(len(r['closed_band_reclaims']), 1)
        self.assertEqual(r['closed_reclaims'][1]['previous_closed_price'],99.7)
        self.assertEqual(r['closed_reclaims'][1]['previous_close_known_at_ms'],p+2*HOUR)

    def test_exact_line_is_loss_but_not_strict_reclaim(self):
        d,h,p=history();h[10].update(close=LEVEL)
        r=trace(d,h,p,1)
        self.assertEqual(r['trace'][0]['close_side'],'at_level')
        self.assertIsNotNone(r['first_return_side_loss'])
        self.assertIsNone(r['first_strict_close_beyond_line'])
        self.assertEqual(r['closed_reclaims'],[])

    def test_touch_is_known_at_close_not_a_fill_or_no_reaction_classification(self):
        d,h,p=history();h[10].update(close=99.9)
        r=trace(d,h,p,1)
        self.assertEqual(r['first_level_touch']['known_at_ms'],p+HOUR)
        self.assertIsNone(r['first_return_side_loss'])
        self.assertIsNone(r['no_reaction_confirmed'])
        self.assertIsNone(r['nearby_retest_confirmed'])
        self.assertFalse(r['authorizes_entry'])
        self.assertFalse(r['adds_direction_votes'])
        self.assertFalse(r['intrabar_event_time_or_fill_inferred'])
        self.assertNotIn('action',r)
        self.assertNotIn('execution_signal',r)

    def test_reaction_excursion_uses_original_D1_close_and_frozen_H1_ATR(self):
        d,h,p=history();r=trace(d,h,p,3)
        self.assertEqual(r['frozen_H1_ATR_at_D1_close']['value'],1.)
        self.assertEqual(r['frozen_H1_ATR_at_D1_close']['as_of_close_time_ms'],p)
        self.assertAlmostEqual(r['trace'][0]['expected_reaction_excursion_from_D1_close']['amount'],.5)
        self.assertAlmostEqual(r['expected_reaction_excursion_from_D1_close']['amount'],.7)
        self.assertAlmostEqual(r['expected_reaction_excursion_from_D1_close']['in_frozen_H1_ATR'],.7)
        self.assertEqual(r['post_D1_min_low'],99.1)
        self.assertEqual(r['post_D1_max_high'],100.4)
        self.assertFalse(r['trace'][0]['signal_D1_reaction_extreme_updated'])
        self.assertTrue(r['trace'][1]['signal_D1_reaction_extreme_updated'])
        self.assertEqual(r['first_signal_D1_extreme_update']['known_at_ms'],p+2*HOUR)
        self.assertEqual(r['signal_D1_reaction_extreme']['price'],99.2)

    def test_long_LP_mirrors_short_LP_without_changing_timestamps(self):
        d,h,p=history();a=trace(d,h,p,4,level_bounds=[99.95,100.05])
        b=trace(mirror(d),mirror(h),p,4,level_bounds=[99.95,100.05])
        self.assertEqual(b['original_LP_direction'],'long')
        self.assertEqual(b['opposite_breakout_direction'],'short')
        self.assertEqual(b['signal_D1_reaction_extreme']['field'],'high')
        for key in ['first_return_side_loss','first_strict_close_beyond_line',
                    'first_strict_close_beyond_band','first_signal_D1_extreme_update']:
            self.assertEqual(a[key]['known_at_ms'],b[key]['known_at_ms'])
        self.assertAlmostEqual(a['post_D1_min_low'],200-b['post_D1_max_high'])
        self.assertAlmostEqual(a['expected_reaction_excursion_from_D1_close']['amount'],
                               b['expected_reaction_excursion_from_D1_close']['amount'])

    def test_D1_and_H1_future_poison_ignored_before_any_OHLC_read(self):
        d,h,p=history();before=trace(d,h,p,3)
        poison_d=d+[{'close_time_ms':p+DAY,'open_time_ms':object(),'high':float('nan')}]
        poison_h=h[:13]+[{'close_time_ms':p+4*HOUR,'open_time_ms':object(),'low':object()}]
        self.assertEqual(before,trace(poison_d,poison_h,p,3))
        later=trace(d,h,p,6)
        self.assertEqual(before['trace'],later['trace'][:3])
        self.assertEqual(before['D1_geometry'],later['D1_geometry'])

    def test_boundary_before_first_H1_has_no_observed_response(self):
        d,h,p=history();r=trace(d,h,p,0)
        self.assertEqual(r['status'],'observed')
        self.assertEqual(r['trace'],[])
        self.assertIsNone(r['post_D1_min_low'])
        self.assertFalse(r['signal_D1_reaction_extreme_updated'])
        self.assertIsNone(r['no_reaction_confirmed'])

    def test_author_luft_is_not_a_D1_LP(self):
        d,h,p=history((59081.4-59065.8)/59081.4)
        r=trace(d,h,p)
        self.assertEqual(r['status'],'not_applicable')
        self.assertIsNone(r['original_LP_direction'])
        self.assertIsNone(r['signal_D1_reaction_extreme_updated'])
        self.assertEqual(r['trace'],[])

    def test_two_bar_LP_extremes_are_separate_from_signal_D1_anchor(self):
        d,h,p=history();d[-2].update(open=99.9,high=100.02,low=99.8,close=100.01)
        d[-1].update(open=100.01,high=100.02,low=99.85,close=99.9)
        r=trace(d,h,p,1)
        self.assertEqual(r['D1_LP_event']['code'],'false_breakout_two_bar')
        self.assertEqual(r['LP_event_extremes']['low'],99.8)
        self.assertEqual(r['LP_event_extremes']['bar_open_times_ms'],[p-2*DAY,p-DAY])
        self.assertEqual(r['signal_D1_reaction_extreme']['price'],99.85)
        self.assertFalse(r['LP_event_extremes']['used_as_reaction_anchor'])

    def test_non_unique_geometry_never_chooses_a_direction(self):
        d,h,p=history();geo=analyze_prerequisites_with_author_atr(d,LEVEL)
        geo['evidence']['long']=deepcopy(geo['evidence']['short'])
        with patch('knowledge_bot.scenario_lp_response_trace.analyze_prerequisites_with_author_atr',return_value=geo):
            r=trace(d,h,p)
        self.assertEqual(r['status'],'not_applicable')
        self.assertEqual(r['unique_D1_LP_event_count'],2)
        self.assertIsNone(r['original_LP_direction'])
        self.assertFalse(r['authorizes_entry'])

    def test_observed_gap_duplicate_order_and_invalid_OHLC_rejected(self):
        d,h,p=history()
        invalid=[]
        invalid.append(h[:11]+h[12:])
        invalid.append(h[:11]+[h[10]]+h[11:])
        invalid.append(h[:10]+[h[11],h[10]]+h[12:])
        for key,value in [('close',float('nan')),('low',101.),('open',True),('high',float('inf'))]:
            bad=deepcopy(h);bad[11][key]=value;invalid.append(bad)
        for bad in invalid:
            with self.subTest(bad=bad[10:13]),self.assertRaises(ValueError):trace(d,bad,p)
        with self.assertRaises(ValueError):trace(d[:-1],h,p)
        with self.assertRaises(ValueError):trace(d[:5]+d[6:],h,p)

    def test_invalid_time_and_level_contracts_rejected(self):
        d,h,p=history()
        for level,cutoff,opening,bounds in [(0,p,p-DAY,None),(True,p,p-DAY,None),
                (100,p+1,p-DAY,None),(100,p-HOUR,p-DAY,None),
                (100,p,p-DAY+1,None),(100,p,p-DAY,[100.1,100.2]),
                (100,p,p-DAY,[99.,float('inf')])]:
            with self.subTest(level=level,cutoff=cutoff),self.assertRaises(ValueError):
                trace_lp_response(d,h,level,cutoff,opening,level_bounds=bounds)

    def test_author_ATR_warmup_failure_has_no_legacy_fallback(self):
        d,h,p=history()
        with self.assertRaises(ValueError):trace(d,h[1:],p)
        h[3].update(open=99.5,close=99.5,high=99.5,low=99.5)
        with self.assertRaises(ValueError):trace(d,h,p)

    def test_expiry_informational_and_never_reset_by_renewal(self):
        d,h,p=history()
        h.extend(bar(p+i*HOUR,HOUR,100.2,100.4,99.9,100.2) for i in range(6,31))
        before=trace(d,h,p,29);at=trace(d,h,p,30);after=trace(d,h,p,31)
        self.assertFalse(before['expiry_information']['expired'])
        for r in [at,after]:
            self.assertEqual(r['expiry_information']['deadline_ms'],p+30*HOUR)
            self.assertTrue(r['expiry_information']['expired'])
            self.assertFalse(r['expiry_information']['clock_reset'])
            self.assertFalse(r['authorizes_entry'])
        self.assertEqual(len(after['trace']),31)
        # Even when the next D1 is already closed at this observation, the
        # measured original LP and its expiry/ATR anchors remain frozen.
        later_daily=d+[bar(p,DAY,100.2,101.,98.,98.5)]
        self.assertEqual(after,trace(later_daily,h,p,31))

    def test_price_unit_change_preserves_ATR_normalized_measurements(self):
        d,h,p=history();original=trace(d,h,p)
        def scaled(rows):
            return [{**b,**{k:b[k]*1000 for k in ('open','high','low','close')}} for b in rows]
        changed=trace_lp_response(scaled(d),scaled(h),LEVEL*1000,p+3*HOUR,p-DAY)
        self.assertEqual(original['original_LP_direction'],changed['original_LP_direction'])
        self.assertAlmostEqual(original['expected_reaction_excursion_from_D1_close']['in_frozen_H1_ATR'],
                               changed['expected_reaction_excursion_from_D1_close']['in_frozen_H1_ATR'])
        self.assertEqual(original['first_return_side_loss']['known_at_ms'],
                         changed['first_return_side_loss']['known_at_ms'])

    def test_inputs_not_mutated_and_outputs_do_not_alias_inputs(self):
        d,h,p=history();old=deepcopy((d,h));r=trace(d,h,p)
        self.assertEqual((d,h),old)
        r['signal_daily_bar']['close']=2
        self.assertEqual((d,h),old)


class RealLPResponseTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        cls.cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION)[0]
                   if c['scenario_id'] in (185,307)}
        cls.hist={}
        for sid,c in cls.cases.items():
            for tf in ('daily','hourly'):
                path=COLLECTION/c[f'source_{tf}_cache']
                assert hashlib.sha256(path.read_bytes()).hexdigest()==c[f'source_{tf}_cache_sha256']
            cls.hist[sid]=[load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')]

    def test_real_initial_and_renewed_closed_reclaims(self):
        for sid,first,renewal in [(185,1,3),(307,4,6)]:
            with self.subTest(scenario_id=sid):
                c=self.cases[sid];d,h=self.hist[sid];p=c['signal_d1_open_time_ms']+DAY
                r=trace_lp_response(d,h,c['level'],p+6*HOUR,c['signal_d1_open_time_ms'])
                self.assertEqual(r['original_LP_direction'],'short')
                self.assertEqual(r['first_strict_close_beyond_line']['known_at_ms'],p+first*HOUR)
                self.assertEqual([e['known_at_ms'] for e in r['closed_reclaims']],
                                 [p+first*HOUR,p+renewal*HOUR])
                self.assertFalse(r['signal_D1_reaction_extreme_updated'])
                self.assertIsNone(r['no_reaction_confirmed'])

    def test_real307_signal_D1_low_is_not_last_H1_low(self):
        c=self.cases[307];d,h=self.hist[307];p=c['signal_d1_open_time_ms']+DAY
        r=trace_lp_response(d,h,c['level'],p+HOUR,c['signal_d1_open_time_ms'])
        self.assertEqual(r['signal_D1_reaction_extreme']['price'],269.12)
        self.assertEqual(r['post_D1_min_low'],288.29)
        last=next(b for b in h if b['close_time_ms']==p)
        self.assertEqual(last['low'],289.69)
        self.assertLess(r['post_D1_min_low'],last['low'])
        self.assertFalse(r['signal_D1_reaction_extreme_updated'])
        self.assertAlmostEqual(r['expected_reaction_excursion_from_D1_close']['amount'],1.93)


if __name__ == '__main__':
    unittest.main()
