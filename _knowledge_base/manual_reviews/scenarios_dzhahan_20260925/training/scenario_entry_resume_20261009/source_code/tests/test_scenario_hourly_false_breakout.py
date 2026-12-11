from copy import deepcopy
import unittest

from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_hourly_false_breakout import assess_closed_hourly_false_breakout,apply_hourly_false_breakout
from knowledge_bot.scenario_entry_execution import consume_once,SCHEMA


START=20*DAY


def history():
    return [dict(open_time_ms=START-(20-i)*HOUR,close_time_ms=START-(19-i)*HOUR,
                 open=102.,high=103.,low=101.,close=102.) for i in range(20)]


def add(bars,o,h,l,c):
    at=bars[-1]['close_time_ms']
    bars.append(dict(open_time_ms=at,close_time_ms=at+HOUR,open=o,high=h,low=l,close=c))


def mirror(bars):
    return [{**b,'open':200-b['open'],'high':200-b['low'],'low':200-b['high'],'close':200-b['close']} for b in bars]


class HourlyFalseBreakoutTests(unittest.TestCase):
    def test_one_and_two_bar_return_are_symmetric_and_known_only_on_close(self):
        for two in (False,True):
            h=history()
            if two:
                add(h,102,103,98,99);add(h,99,103,98,101)
            else:add(h,102,103,98,101)
            for side,bars in (('long',h),('short',mirror(h))):
                end=h[-1]['close_time_ms']
                self.assertFalse(assess_closed_hourly_false_breakout(bars,100,end-HOUR,side,START)['applies'])
                r=assess_closed_hourly_false_breakout(bars,100,end,side,START)
                self.assertTrue(r['applies']);self.assertEqual(r['events'][0]['known_at_ms'],end)
                self.assertEqual(len(r['events'][0]['bars']),2 if two else 1)

    def test_partial_band_return_luft_and_wick_chop_do_not_count(self):
        h=history();add(h,102,103,99.995,101)
        self.assertFalse(assess_closed_hourly_false_breakout(h,100,START+HOUR,'long',START)['applies'])
        h=history();add(h,102,103,99,100.005)
        self.assertFalse(assess_closed_hourly_false_breakout(h,100,START+HOUR,'long',START,level_bounds=[99.99,100.01])['applies'])
        h=history();add(h,102,103,99,101);add(h,101,103,98,102)
        self.assertFalse(assess_closed_hourly_false_breakout(h,100,START+2*HOUR,'long',START)['applies'])

    def test_two_bar_setup_cannot_start_before_D1_permission(self):
        h=history();h[-1].update(open=102,high=103,low=98,close=99);add(h,99,103,98,101)
        self.assertFalse(assess_closed_hourly_false_breakout(h,100,START+HOUR,'long',START)['applies'])

    def test_future_bar_mutation_is_ignored_and_invalid_closed_price_rejected(self):
        h=history();add(h,102,103,98,101)
        expected=assess_closed_hourly_false_breakout(h,100,START+HOUR,'long',START)
        future=deepcopy(h);add(future,float('nan'),-10,-20,0)
        self.assertEqual(assess_closed_hourly_false_breakout(future,100,START+HOUR,'long',START),expected)
        h[-1]['close']=float('nan')
        with self.assertRaises(ValueError):assess_closed_hourly_false_breakout(h,100,START+HOUR,'long',START)

    def test_wrapper_preserves_D1_LP_and_requires_current_close_quote_on_return_side(self):
        h=history();add(h,102,103,98,101);cutoff=START+HOUR
        base=dict(selected_setup='daily_breakout_continuation',predicted_direction='long',action='wait',
                  execution_signal=False,predicts_entry=False,setup_cycle='cycle',observed_at_ms=cutoff,
                  schema=SCHEMA,automatic_order_execution_allowed=False)
        for at,price,expected in ((cutoff,101,True),(cutoff+1,101,False),(cutoff,99,False)):
            r=apply_hourly_false_breakout(base,h,100,cutoff,START-DAY,price_event=dict(price=price,observed_at_ms=at))
            self.assertEqual(r['execution_signal'],expected)
        lp={**base,'selected_setup':'daily_false_breakout'}
        self.assertFalse(apply_hourly_false_breakout(lp,h,100,cutoff,START-DAY)['execution_signal'])
        r=apply_hourly_false_breakout(base,h,100,cutoff,START-DAY)
        first,memory=consume_once(r,None);second,_=consume_once(r,memory)
        self.assertTrue(first['execution_signal']);self.assertFalse(second['execution_signal'])

    def test_two_bar_observation_does_not_reactivate_execution(self):
        h=history();add(h,102,103,98,99);add(h,99,103,98,101);cutoff=START+2*HOUR
        self.assertTrue(assess_closed_hourly_false_breakout(h,100,cutoff,'long',START)['applies'])
        for setup in ('wait','daily_breakout_continuation'):
            base=dict(selected_setup=setup,predicted_direction='long',execution_signal=False)
            r=apply_hourly_false_breakout(base,h,100,cutoff,START-DAY)
            self.assertFalse(r['execution_signal'])

    def test_direct_wrapper_rejects_invalid_or_out_of_hour_quotes(self):
        h=history();add(h,102,103,98,101);cutoff=START+HOUR
        base=dict(selected_setup='daily_breakout_continuation',predicted_direction='long',execution_signal=False)
        for at,price in ((cutoff,float('nan')),(cutoff-1,101),(cutoff+HOUR,101),(cutoff,True)):
            with self.assertRaises(ValueError):
                apply_hourly_false_breakout(base,h,100,cutoff,START-DAY,price_event=dict(observed_at_ms=at,price=price))


if __name__=='__main__':unittest.main()
