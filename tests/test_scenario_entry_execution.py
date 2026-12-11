from copy import deepcopy
import unittest
from unittest.mock import patch

from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_entry_execution import assess_daily_breakout_continuation,consume_once,execution_from_inputs,SCHEMA

SIGNAL=19*DAY
CLOSE=20*DAY


def data():
    d=[dict(open_time_ms=i*DAY,close_time_ms=(i+1)*DAY,open=99.,high=99.6,low=98.5,close=99.) for i in range(20)]
    d[-1].update(open=99.,high=100.6,low=98.9,close=100.2)
    h=[dict(open_time_ms=CLOSE-(16-i)*HOUR,close_time_ms=CLOSE-(15-i)*HOUR,
            open=99.,high=99.5,low=98.8,close=99.) for i in range(16)]
    h[-2].update(open=99.,high=100.4,low=98.9,close=100.1)
    h[-1].update(open=100.1,high=100.6,low=99.9,close=100.2)
    return d,h


def append(h,low=99.9,close=100.25):
    at=h[-1]['close_time_ms']
    h.append(dict(open_time_ms=at,close_time_ms=at+HOUR,open=100.2,high=100.4,low=low,close=close))


def mirror(bars):
    return [{**b,'open':200-b['open'],'close':200-b['close'],'high':200-b['low'],'low':200-b['high']} for b in bars]


def assess(d,h,**kw):
    return assess_daily_breakout_continuation(d,h,100.,h[-1]['close_time_ms'],SIGNAL,**kw)


class ContinuationExecutionTests(unittest.TestCase):
    def test_pre_daily_breakout_waits_then_triggers_on_observed_atr_both_sides(self):
        for short in (False,True):
            d,h=data()
            if short:d,h=mirror(d),mirror(h)
            waiting=assess(d,h,price_event=dict(price=h[-1]['close'],observed_at_ms=CLOSE))
            self.assertTrue(waiting['applies'])
            self.assertFalse(waiting['execution_signal'])
            target=waiting['one_atr_price']
            triggered=assess(d,h,price_event=dict(price=target,observed_at_ms=CLOSE+1000))
            self.assertTrue(triggered['execution_signal'])
            self.assertEqual(triggered['direction'],'short' if short else 'long')

    def test_invalid_closed_signal_candle_is_rejected(self):
        d,h=data();d[-1]['close']=float('nan')
        with self.assertRaises(ValueError):assess(d,h)

    def test_unfinished_daily_extreme_cannot_change_selection(self):
        d,h=data();expected=assess(d,h)
        d.append(dict(open_time_ms=CLOSE,close_time_ms=CLOSE+DAY,
                      open=-1.,high=float('inf'),low=-1.,close=float('nan')))
        self.assertEqual(expected,assess(d,h))

    def test_full_post_daily_bar_is_an_alternative_and_emits_at_close_only(self):
        d,h=data();append(h,low=100.1)
        out=assess(d,h)
        self.assertEqual(out['trigger'],'full_closed_H1')
        append(h,low=100.1)
        self.assertFalse(assess(d,h)['execution_signal'])

    def test_last_pre_daily_full_confirmation_is_usable_at_permission(self):
        d,h=data();h[-1]['low']=100.05
        out=assess(d,h)
        self.assertTrue(out['full_H1_already_closed_at_D1_permission'])
        self.assertEqual(out['trigger'],'full_closed_H1')
        self.assertEqual(out['full_H1_known_at_ms'],CLOSE)

    def test_pre_daily_gap_breakout_cannot_confirm_itself(self):
        d,h=data();h[-2]['close']=99.9;h[-1]['low']=100.05
        self.assertFalse(assess(d,h)['execution_signal'])

    def test_full_bar_must_clear_supplied_line_band(self):
        d,h=data();append(h,low=100.01)
        self.assertFalse(assess(d,h,level_bounds=(99.98,100.02))['execution_signal'])

    def test_closed_return_cancels_this_continuation(self):
        d,h=data();append(h,low=99.7,close=99.9)
        self.assertFalse(assess(d,h)['applies'])

    def test_no_future_extreme_used_and_wrong_hour_quote_rejected(self):
        d,h=data();expected=assess(d,h)
        changed=deepcopy(h);append(changed);changed[-1]['high']=float('inf')
        actual=assess_daily_breakout_continuation(d,changed,100.,CLOSE,SIGNAL)
        self.assertEqual(expected,actual)
        with self.assertRaises(ValueError):assess(d,h,price_event=dict(price=101.,observed_at_ms=CLOSE+HOUR))

    def test_signal_daily_remains_pinned_and_false_breakout_is_separate(self):
        d,h=data();d[-1]['open']=100.3
        self.assertFalse(assess(d,h)['applies'])
        with self.assertRaises(TypeError):assess(d,h,scenario_id=173)

    def test_execution_overrides_learned_wait_only_after_actual_condition(self):
        d,h=data()
        base=dict(predicted_direction='short',predicts_entry_window_readiness=False,
                  execution_signal=False,selected_setup='wait',reason='learned_wait',
                  strategy_family_fully_identified=False)
        with patch('knowledge_bot.scenario_entry_execution.predict_from_inputs',return_value=base):
            waiting=execution_from_inputs(d,h,100.,CLOSE,SIGNAL,{}, {}, {})
            self.assertEqual(waiting['action'],'wait')
            self.assertTrue(waiting['execution_supported'])
            out=execution_from_inputs(d,h,100.,CLOSE,SIGNAL,{}, {}, {},
                    price_event=dict(price=102.,observed_at_ms=CLOSE+1000))
            self.assertEqual(out['action'],'long')
            self.assertTrue(out['execution_signal'])

    def test_positive_model_readiness_does_not_invent_an_execution(self):
        d,h=data();d[-1].update(open=99.,high=99.6,low=98.9,close=99.2)
        base=dict(predicted_direction='long',predicts_entry_window_readiness=True,
                  execution_signal=False,selected_setup='learned_rejection_or_continuation_readiness',
                  reason='joint_model_entry_readiness',strategy_family_fully_identified=False)
        with patch('knowledge_bot.scenario_entry_execution.predict_from_inputs',return_value=base):
            out=execution_from_inputs(d,h,100.,CLOSE,SIGNAL,{}, {}, {})
            self.assertTrue(out['setup_ready'])
            self.assertEqual(out['action'],'wait')
            self.assertFalse(out['predicts_entry'])
            self.assertFalse(out['execution_supported'])

    def test_full_bar_ending_chop_enters_but_isolated_confirmation_keeps_proximity(self):
        for ended_chop in (True,False):
            d,h=data();d[-1].update(open=99.,high=99.6,low=98.9,close=99.2)
            base=dict(predicted_direction='short',predicts_entry_window_readiness=True,
                      execution_signal=False,selected_setup='full_bar_confirmation',
                      reason='causal_full_bar_beyond_level',strategy_family_fully_identified=True)
            snapshot=dict(sides=dict(short=dict(
                approach=dict(full_bar_confirmation_time_ms=CLOSE if ended_chop else None),
                confirmation=dict(confirmation_event=dict(observed_close=98.)))))
            with patch('knowledge_bot.scenario_entry_execution.predict_from_inputs',return_value=base):
                out=execution_from_inputs(d,h,100.,CLOSE,SIGNAL,{}, {}, snapshot)
                self.assertEqual(out['execution_signal'],ended_chop)
                self.assertEqual(out['action'],'short' if ended_chop else 'wait')


class ExecutionLifecycleTests(unittest.TestCase):
    def decision(self,signal=True,at=CLOSE,cycle='daily:level:long'):
        return dict(schema=SCHEMA,execution_signal=signal,predicts_entry=signal,
                    action='long' if signal else 'wait',observed_at_ms=at,setup_cycle=cycle,
                    automatic_order_execution_allowed=False)

    def test_wait_does_not_consume_and_repeated_trigger_is_suppressed(self):
        _,memory=consume_once(self.decision(False))
        self.assertEqual(memory['emitted_cycles'],[])
        first,memory=consume_once(self.decision(at=CLOSE+1),memory)
        saved=deepcopy(memory)
        second,memory=consume_once(self.decision(at=CLOSE+HOUR),memory)
        self.assertTrue(first['execution_signal'])
        self.assertFalse(second['execution_signal'])
        self.assertEqual(second['action'],'wait')
        self.assertFalse(first['fill_confirmed'])
        self.assertEqual(saved['emitted_cycles'],memory['emitted_cycles'])

    def test_duplicate_event_is_idempotent_new_cycle_can_emit(self):
        first,memory=consume_once(self.decision())
        duplicate,memory=consume_once(self.decision(),memory)
        self.assertFalse(duplicate['execution_signal'])
        new,memory=consume_once(self.decision(cycle='next_daily:level:long'),memory)
        self.assertTrue(new['execution_signal'])

    def test_time_reversal_is_rejected_without_mutating_memory(self):
        _,memory=consume_once(self.decision(at=CLOSE+1));saved=deepcopy(memory)
        with self.assertRaises(ValueError):consume_once(self.decision(at=CLOSE),memory)
        self.assertEqual(memory,saved)


if __name__=='__main__':unittest.main()
