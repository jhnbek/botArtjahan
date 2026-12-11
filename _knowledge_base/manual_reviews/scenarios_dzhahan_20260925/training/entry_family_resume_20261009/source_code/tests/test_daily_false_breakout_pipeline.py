from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.daily_false_breakout_pipeline import assess_daily_false_breakout,combine_daily_rule


SIGNAL=19*DAY
CLOSE=20*DAY

def data(close=100.2, opening=101.):
    d=[dict(open_time_ms=i*DAY,close_time_ms=(i+1)*DAY,
            open=101.,high=102.,low=100.5,close=101.) for i in range(20)]
    d[-1].update(open=opening,high=max(opening,close)+.5,low=99.,close=close)
    h=[dict(open_time_ms=CLOSE-(16-i)*HOUR,close_time_ms=CLOSE-(15-i)*HOUR,
            open=close,high=close+.15,low=close-.15,close=close) for i in range(16)]
    return d,h

def append(h,opening,high,low,close):
    at=h[-1]['close_time_ms']
    h.append(dict(open_time_ms=at,close_time_ms=at+HOUR,open=opening,high=high,low=low,close=close))

def mirror(bars):
    return [{**b,'open':200-b['open'],'close':200-b['close'],'high':200-b['low'],'low':200-b['high']} for b in bars]

def rule(d,h,**kw):
    return assess_daily_false_breakout(d,h,100.,h[-1]['close_time_ms'],SIGNAL,
        near_close_fraction=.003,pn_timeframe='D1',**kw)


class DailyFalseBreakoutTests(unittest.TestCase):
    def test_exact_point_three_percent_boundary_is_inclusive_on_both_sides(self):
        for close in (100.3,100.30001):
            for short in (False,True):
                d,h=data(close=close)
                if short:d,h=mirror(d),mirror(h)
                out=rule(d,h)
                self.assertEqual(out['status']=='near_D1_full_H1_or_one_ATR',close==100.3)

    def test_original_signal_daily_direction_survives_later_daily_close(self):
        d,h=data(close=101.)
        for _ in range(24):append(h,101.,101.1,100.9,101.)
        d.append(dict(open_time_ms=CLOSE,close_time_ms=CLOSE+DAY,
                      open=101.,high=101.1,low=100.9,close=101.))
        out=rule(d,h)
        self.assertTrue(out['applies'])
        self.assertEqual(out['direction'],'long')
        self.assertEqual(out['daily_signal_bar']['open_time_ms'],SIGNAL)

    def test_far_minimum_never_triggers_even_when_widening_is_available(self):
        d,h=data(close=102.,opening=105.)
        append(h,102.,102.1,101.3,101.4)
        out=rule(d,h,experimental_pn_widen=True,
                 price_event=dict(price=101.3,observed_at_ms=h[-1]['close_time_ms']))
        self.assertTrue(out['widened'])
        self.assertFalse(out['execution_signal'])

    def test_close_already_in_zone_needs_confirmation_or_atr_both_sides(self):
        for side in ('long','short'):
            d,h=data()
            if side=='short':d,h=mirror(d),mirror(h)
            out=rule(d,h)
            self.assertEqual(out['direction'],side)
            self.assertFalse(out['execution_signal'])
            self.assertFalse(out['predicts_entry_window_readiness'])
            self.assertEqual(out['status'],'near_D1_full_H1_or_one_ATR')

    def test_near_close_accepts_real_quote_at_atr_without_future_hour_close(self):
        d,h=data()
        baseline=rule(d,h)
        out=rule(d,h,price_event=dict(price=baseline['one_atr_price'],observed_at_ms=CLOSE+1000))
        self.assertTrue(out['execution_signal'])
        self.assertEqual(out['trigger'],'observed_one_H1_ATR')
        self.assertFalse(out['exact_fill_assumed'])

    def test_distinct_post_daily_full_bar_is_an_alternative_to_atr(self):
        d,h=data()
        append(h,100.2,100.25,99.95,100.1)
        self.assertFalse(rule(d,h)['execution_signal'])
        append(h,100.1,100.2,100.05,100.15)
        out=rule(d,h)
        self.assertTrue(out['execution_signal'])
        self.assertEqual(out['trigger'],'full_closed_H1')
        self.assertLess(out['daily_signal_bar']['close']-100,out['current_h1_atr'])

    def test_distant_close_arms_long_but_waits_for_actual_zone_quote(self):
        for side in ('long','short'):
            d,h=data(close=101.)
            price=100.25
            if side=='short':d,h,price=mirror(d),mirror(h),99.75
            out=rule(d,h)
            self.assertTrue(out['predicts_entry_window_readiness'])
            self.assertFalse(out['execution_signal'])
            observed=rule(d,h,price_event=dict(price=price,observed_at_ms=CLOSE+1000))
            self.assertTrue(observed['execution_signal'])

    def test_daily_direction_overrides_opposite_model_without_claiming_fill(self):
        d,h=data(close=101.)
        base=dict(predicted_direction='short',predicts_entry=True,execution_signal=False)
        out=combine_daily_rule(base,rule(d,h))
        self.assertEqual(out['predicted_direction'],'long')
        self.assertTrue(out['direction_overridden_by_closed_D1'])
        self.assertFalse(out['execution_signal'])

    def test_closed_return_through_level_cancels_only_this_daily_setup(self):
        d,h=data(close=101.)
        append(h,101,101.1,99.5,99.9)
        out=rule(d,h)
        self.assertFalse(out['applies'])
        self.assertEqual(out['status'],'daily_false_breakout_return_side_lost')

    def test_unfinished_future_daily_hourly_data_are_ignored(self):
        d,h=data(close=101.)
        expected=rule(d,h)
        changed_d,changed_h=deepcopy(d),deepcopy(h)
        changed_d.append(dict(open_time_ms=CLOSE,close_time_ms=CLOSE+DAY,
                              open=-1,high=float('inf'),low=-1,close=float('nan')))
        append(changed_h,-1,float('inf'),-1,float('nan'))
        actual=assess_daily_false_breakout(changed_d,changed_h,100.,CLOSE,SIGNAL,
                    near_close_fraction=.003,pn_timeframe='D1')
        self.assertEqual(expected,actual)

    def test_widening_is_off_by_default_and_requires_known_unsuccessful_hour(self):
        d,h=data(close=101.,opening=104.)
        out=rule(d,h,experimental_pn_widen=True)
        self.assertTrue(out['pn_daily'])
        self.assertFalse(out['widened'])
        append(h,101,101.1,100.4,100.45)
        quote=dict(price=100.45,observed_at_ms=h[-1]['close_time_ms'])
        self.assertFalse(rule(d,h,price_event=quote)['execution_signal'])
        wider=rule(d,h,experimental_pn_widen=True,price_event=quote)
        self.assertTrue(wider['widened'])
        self.assertTrue(wider['execution_signal'])

    def test_earlier_possible_base_zone_visit_prevents_widening(self):
        d,h=data(close=101.,opening=104.)
        append(h,101,101.1,100.25,100.45)
        out=rule(d,h,experimental_pn_widen=True)
        self.assertTrue(out['prior_H1_range_may_have_visited_base_zone'])
        self.assertFalse(out['widened'])

    def test_quote_must_be_positive_and_bound_to_current_hour(self):
        d,h=data()
        for event in (dict(price=100.4,observed_at_ms=CLOSE-1),
                      dict(price=100.4,observed_at_ms=CLOSE+HOUR),
                      dict(price=float('nan'),observed_at_ms=CLOSE)):
            with self.assertRaises(ValueError):rule(d,h,price_event=event)

    def test_no_scenario_or_teacher_direction_in_runtime_api(self):
        d,h=data()
        for forbidden in ({'scenario_id':177},{'author_direction':'long'}):
            with self.assertRaises(TypeError):rule(d,h,**forbidden)


if __name__=='__main__':unittest.main()
