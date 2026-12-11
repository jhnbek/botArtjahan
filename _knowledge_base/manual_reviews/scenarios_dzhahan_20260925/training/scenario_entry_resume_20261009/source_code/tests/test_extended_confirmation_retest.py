from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA,consume_once,predict_observed_entry
from knowledge_bot.scenario_extended_confirmation_retest import (
    assess_extended_confirmation_retest,apply_extended_confirmation_retest,
    predict_with_extended_confirmation_retest)

PERMISSION=20*DAY


def history():
    h=[dict(open_time_ms=PERMISSION-(32-i)*HOUR,close_time_ms=PERMISSION-(31-i)*HOUR,
            open=97.,high=97.4,low=96.6,close=97.) for i in range(32)]
    for b,prices in zip(h[-4:],[(97,98.3,96.9,98),(98,99.3,97.8,99),
                                (99,101,98.9,100.6),(100.6,101.8,100.4,101.2)]):
        b.update(zip(('open','high','low','close'),prices))
    return h


def add(h,o,hi,lo,c):
    start=h[-1]['close_time_ms']
    h.append(dict(open_time_ms=start,close_time_ms=start+HOUR,open=o,high=hi,low=lo,close=c))


def mirrored(h):
    return [{**b,'open':200-b['open'],'high':200-b['low'],'low':200-b['high'],'close':200-b['close']} for b in h]


def base(at,side='long'):
    return dict(schema=SCHEMA,selected_setup='daily_breakout_continuation',predicted_direction=side,
        action=side,predicts_entry=True,execution_signal=True,setup_cycle='stable-cycle',
        observed_at_ms=at,execution_condition={'trigger':'observed_one_H1_ATR'},
        automatic_order_execution_allowed=False)


class ExtendedConfirmationRetestTests(unittest.TestCase):
    def test_distant_old_confirmation_and_ATR_do_not_skip_wait(self):
        h=history()
        for side,bars in [('long',h),('short',mirrored(h))]:
            for price in ([103,100.25] if side=='long' else [97,99.75]):
                r=apply_extended_confirmation_retest(base(PERMISSION,side),bars,100,PERMISSION,PERMISSION-DAY,
                    price_event=dict(price=price,observed_at_ms=PERMISSION+60000))
                self.assertTrue(r['extended_confirmation_retest']['applies'])
                self.assertEqual(r['action'],'wait')

    def test_fresh_LP_closes_before_entry_symmetric_once_only(self):
        h=history();add(h,101.2,101.4,99.5,100.6)
        for side,bars in [('long',h),('short',mirrored(h))]:
            before=apply_extended_confirmation_retest(base(PERMISSION,side),bars,100,PERMISSION,PERMISSION-DAY)
            self.assertFalse(before['execution_signal'])
            at=PERMISSION+HOUR
            r=apply_extended_confirmation_retest(base(at,side),bars,100,at,PERMISSION-DAY)
            self.assertEqual(r['action'],side)
            first,memory=consume_once(r);again,_=consume_once(r,memory)
            self.assertTrue(first['execution_signal']);self.assertFalse(again['execution_signal'])
            late=apply_extended_confirmation_retest(base(at,side),bars,100,at,PERMISSION-DAY,
                price_event=dict(price=bars[-1]['close'],observed_at_ms=at+1))
            self.assertFalse(late['execution_signal'])

    def test_closed_future_colour_and_low_cannot_change_D1_state(self):
        h=history();expected=assess_extended_confirmation_retest(h,100,PERMISSION,PERMISSION-DAY,'long')
        add(h,float('nan'),-1,-20,0)
        self.assertEqual(expected,assess_extended_confirmation_retest(h,100,PERMISSION,PERMISSION-DAY,'long'))

    def test_earlier_chop_confirmation_keeps_existing_family(self):
        h=history();h[-3].update(open=98,high=101,low=97.8,close=100.5)
        r=assess_extended_confirmation_retest(h,100,PERMISSION,PERMISSION-DAY,'long')
        self.assertFalse(r['applies']);self.assertEqual(r['status'],'pre_D1_retest_or_chop_already_completed')

    def test_other_families_and_prior_ATR_obligation_keep_priority(self):
        h=history()
        for setup in ('daily_false_breakout','post_chop_retouch','full_bar_confirmation'):
            b={**base(PERMISSION),'selected_setup':setup}
            r=apply_extended_confirmation_retest(b,h,100,PERMISSION,PERMISSION-DAY)
            self.assertTrue(r['execution_signal']);self.assertEqual(r['selected_setup'],setup)
        b={**base(PERMISSION),'execution_signal':False,'action':'wait','prior_atr_chop':{'block_ATR_entry':True}}
        r=apply_extended_confirmation_retest(b,h,100,PERMISSION,PERMISSION-DAY)
        self.assertFalse(r['execution_signal']);self.assertEqual(r['selected_setup'],b['selected_setup'])

    def test_invalid_closed_data_and_quotes_fail(self):
        h=history();h[-1]['close']=float('nan')
        with self.assertRaises(ValueError):assess_extended_confirmation_retest(h,100,PERMISSION,PERMISSION-DAY,'long')
        for at,p in ((PERMISSION-1,101),(PERMISSION+HOUR,101),(PERMISSION,float('nan'))):
            with self.assertRaises(ValueError):apply_extended_confirmation_retest(base(PERMISSION),history(),100,PERMISSION,PERMISSION-DAY,
                price_event=dict(price=p,observed_at_ms=at))


class RealExtendedConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION,digest
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cls.collection=COLLECTION
        cases,_,_=load_prepared_cases(COLLECTION)
        cls.cases={c['scenario_id']:c for c in cases if c['scenario_id'] in (145,137,129,312,134,41)}
        cls.histories={sid:{tf:load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')} for sid,c in cls.cases.items()}
        t=COLLECTION/'training';model_path=t/'unified_setup_candidate/model.json'
        baseline=json.loads((t/'observed_entry_candidate/report.json').read_text(encoding='utf-8'))
        if digest(model_path)!=baseline['source']['model_sha256']:raise ValueError('changed_frozen_model')
        cls.model=json.loads(model_path.read_text(encoding='utf-8'));cls.bounds={}
        for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines():
            x=json.loads(line)
            if x['scenario_id'] in cls.cases:
                cls.bounds[x['scenario_id']]=x['snapshot']['sides']['long']['confirmation']['level_bounds']

    def test_real_145_waits_until_0100_not_intrabar_zone(self):
        c=self.cases[145];h=self.histories[145];permission=c['signal_d1_open_time_ms']+DAY
        for delta,price,expected in [(0,47.56,'wait'),(60000,48.,'wait'),(600000,46.20,'wait'),(HOUR,46.33,'long')]:
            at=permission+delta;cutoff=at//HOUR*HOUR
            r=predict_with_extended_confirmation_retest(h['daily'],h['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],self.model,
                level_bounds=self.bounds[145],price_event=dict(price=price,observed_at_ms=at))
            self.assertEqual(r['action'],expected)

    def test_137_historical_pullback_is_not_forgotten_after_chop(self):
        c=self.cases[137];h=self.histories[137]['hourly'];permission=c['signal_d1_open_time_ms']+DAY
        r=assess_extended_confirmation_retest(h,c['level'],permission,c['signal_d1_open_time_ms'],'long',level_bounds=self.bounds[137])
        self.assertFalse(r['applies']);self.assertTrue(r['historical_qualifying_pullbacks'])

    def test_129_312_and_completed_chop_41_134_do_not_get_LP_override(self):
        for sid in (129,312,41,134):
            c=self.cases[sid];h=self.histories[sid];permission=c['signal_d1_open_time_ms']+DAY
            r=assess_extended_confirmation_retest(h['hourly'],c['level'],permission+HOUR,c['signal_d1_open_time_ms'],c['direction'],level_bounds=self.bounds[sid])
            self.assertFalse(r['applies'],sid)


if __name__=='__main__':unittest.main()
