import unittest

from knowledge_bot.research_monthly_entries import candidate_quote
from knowledge_bot.research_portfolio_report import structural_stop, HOUR


def bar(n,o,h,l,c):
    return dict(open_time_ms=n*HOUR,close_time_ms=(n+1)*HOUR,open=o,high=h,low=l,close=c)


class ResearchStopTests(unittest.TestCase):
    def signal(self,trigger='full_closed_H1'):
        return dict(observed_at_ms=3*HOUR,permission_ms=2*HOUR,entry=104.,level=100.,
                    direction='long',setup='daily_breakout_continuation',
                    condition=dict(trigger=trigger,full_H1_known_at_ms=3*HOUR))

    def test_variants_use_distinct_known_structures(self):
        h=[bar(0,99,101,98,100.5),bar(1,100.5,102,99,101),bar(2,101,104,100.5,103)]
        a,ae=structural_stop(self.signal(),h,[],.1,'last_level_interaction')
        b,be=structural_stop(self.signal(),h,[],.1,'confirmation_or_last_H1')
        self.assertAlmostEqual(a,98.9); self.assertAlmostEqual(b,100.4)
        self.assertEqual(ae['anchor_known_times_ms'],[2*HOUR])
        self.assertEqual(be['anchor_known_times_ms'],[3*HOUR])

    def test_zone_return_and_pre_daily_chop_use_the_recorded_confirming_hour(self):
        hourly = [bar(0, 99, 101, 98, 100), bar(1, 101, 103, 100.5, 102),
                  bar(2, 102, 103, 99.5, 101)]
        for trigger in ('observed_zone_after_closed_full_H1', 'full_closed_H1_ending_pre_D1_chop'):
            with self.subTest(trigger=trigger):
                signal = self.signal(trigger)
                signal['setup'] = ('confirmed_H1_zone_entry' if trigger == 'observed_zone_after_closed_full_H1'
                                   else 'pre_daily_chop_full_bar_confirmation')
                if trigger == 'full_closed_H1_ending_pre_D1_chop':
                    signal['observed_at_ms'] = 2*HOUR
                signal['condition'] = dict(trigger=trigger, confirmation_known_at_ms=2*HOUR)
                stop, evidence = structural_stop(signal, hourly, [], .1, 'confirmation_or_last_H1')
                self.assertAlmostEqual(stop, 100.4)
                self.assertEqual(evidence['anchor_known_times_ms'], [2*HOUR])
                touch_stop, _ = structural_stop(signal, hourly, [], .1, 'last_level_interaction')
                self.assertAlmostEqual(touch_stop, 99.4 if signal['observed_at_ms'] == 3*HOUR else 97.9)

    def test_future_extreme_cannot_move_stop(self):
        h=[bar(1,100,102,99,101),bar(2,101,104,100.5,103)]
        args=(self.signal(),h,[],.1,'last_level_interaction')
        a=structural_stop(*args)
        h.append(bar(3,103,110,20,105))
        self.assertEqual(a,structural_stop(*args))

    def test_confirmation_below_retraced_entry_is_not_imputed(self):
        signal=self.signal(); signal['entry']=100.3
        stop,evidence=structural_stop(signal,[bar(2,101,104,100.5,103)],[],.1,'confirmation_or_last_H1')
        self.assertIsNone(stop)
        self.assertEqual(evidence['rejection'],'structural_stop_not_adverse_to_entry')

    def test_atr_second_variant_uses_latest_closed_bar(self):
        h=[bar(1,100,102,99,101),bar(2,101,104,100.5,103)]
        for trigger in ('observed_one_H1_ATR', 'observed_one_H1_ATR_after_chop',
                        'observed_one_H1_ATR_after_breakout', 'observed_one_H1_ATR_in_retained_D1_chop',
                        'observed_one_H1_ATR_after_reviewed_LP_failure'):
            with self.subTest(trigger=trigger):
                stop, evidence = structural_stop(self.signal(trigger), h, [], .1, 'confirmation_or_last_H1')
                self.assertAlmostEqual(stop, 100.4)
                self.assertEqual(evidence['reason'], 'last_closed_H1_before_observed_ATR')

    def test_short_mirror_tick(self):
        signal=self.signal();signal.update(direction='short',entry=96.)
        stop,_=structural_stop(signal,[bar(2,99,99.5,96,97)],[],.1,'confirmation_or_last_H1')
        self.assertAlmostEqual(stop,99.6)

    def test_prefilter_respects_prior_atr_wait_and_zone(self):
        base=dict(execution_signal=False,predicted_direction='long',selected_setup='daily_breakout_continuation',
                  execution_condition=dict(status='wait_full_H1_after_prior_ATR_and_chop',one_atr_price=101))
        self.assertFalse(candidate_quote(base,{'level':100},103,102))
        base.update(selected_setup='full_bar_confirmation',execution_condition={'entry_zone':{'lower':100.2,'upper':100.3}})
        self.assertTrue(candidate_quote(base,{'level':100},100.25,100.4))
        self.assertFalse(candidate_quote(base,{'level':100},101,100.4))

    def test_short_exact_zone_endpoint_is_kept(self):
        base=dict(execution_signal=False,predicted_direction='short',selected_setup='full_bar_confirmation',
                  execution_condition=dict(entry_zone={'lower':997.,'upper':998.}))
        self.assertTrue(candidate_quote(base,{'level':1000.},997.,999.))
        self.assertFalse(candidate_quote(base,{'level':1000.},996.9,999.))


if __name__=='__main__': unittest.main()
