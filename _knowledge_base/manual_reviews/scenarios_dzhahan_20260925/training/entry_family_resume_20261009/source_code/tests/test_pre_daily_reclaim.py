from copy import deepcopy
import json
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_pre_daily_reclaim import (
    apply_pre_daily_reclaim, assess_pre_daily_reclaim, predict_with_pre_daily_reclaim)
from knowledge_bot.scenario_confirmation_zone_policy import predict_with_confirmation_zone_policy


PERMISSION = 20*DAY


def history():
    h=[dict(open_time_ms=PERMISSION-(32-i)*HOUR,close_time_ms=PERMISSION-(31-i)*HOUR,
            open=97.,high=97.4,low=96.6,close=97.) for i in range(32)]
    prices=[(97,100.9,96.8,100.6),(100.6,101.1,100.3,100.8),
            (100.8,101.2,100.4,101),(101,101.3,99.5,99.8),
            (99.8,100.9,99.5,100.6),(100.6,101.1,100.3,100.8),
            (100.8,100.9,99.4,99.7),(99.7,100.5,99.6,100.25)]
    for b,p in zip(h[-8:],prices):
        b.update(zip(('open','high','low','close'),p))
    return h


def mirrored(h):
    return [{**b,'open':200-b['open'],'high':200-b['low'],'low':200-b['high'],'close':200-b['close']} for b in h]


def base(at=PERMISSION,side='long'):
    return dict(schema=SCHEMA,selected_setup='daily_breakout_continuation',predicted_direction=side,
        action='wait',predicts_entry=False,execution_signal=False,setup_ready=True,
        execution_supported=True,setup_cycle='stable-cycle',observed_at_ms=at,decision_time_ms=at,
        execution_condition=dict(applies=True,setup_ready=True,trigger=None),
        automatic_order_execution_allowed=False)


def apply(h=None,*,side='long',price=None,at=PERMISSION,b=None,bounds=None,cutoff=None):
    h=history() if h is None else h
    if price is None:
        price=h[-1]['close']
    cutoff=at//HOUR*HOUR if cutoff is None else cutoff
    return apply_pre_daily_reclaim(base(cutoff,side) if b is None else b,h,100,cutoff,PERMISSION-DAY,
        level_bounds=bounds,price_event=dict(price=price,observed_at_ms=at))


class PreDailyReclaimTests(unittest.TestCase):
    def test_symmetric_closed_reclaim_at_D1_and_consume_once(self):
        for side,h in [('long',history()),('short',mirrored(history()))]:
            r=apply(h,side=side)
            self.assertEqual(r['action'],side)
            self.assertEqual(r['setup_cycle'],'stable-cycle')
            self.assertEqual(r['setup_expiry']['lifetime_ms'],30*HOUR)
            first,memory=consume_once(r);again,_=consume_once(r,memory)
            self.assertTrue(first['execution_signal']);self.assertFalse(again['execution_signal'])

    def test_zone_edges_and_held_band_are_observed_not_inferred(self):
        for side,h in [('long',history()),('short',mirrored(history()))]:
            sign=1 if side=='long' else -1
            for fraction in (.002,.003):
                self.assertEqual(apply(h,side=side,price=100*(1+sign*fraction))['action'],side)
            for fraction in (-.002,.00199,.00301,.01):
                self.assertEqual(apply(h,side=side,price=100*(1+sign*fraction))['action'],'wait')
        h=history();h[-1]['close']=100.35
        r=apply(h,price=100.25,bounds=(99.95,100.26))
        self.assertTrue(r['pre_daily_reclaim']['applies'])
        self.assertEqual(r['action'],'wait')
        self.assertFalse(r['pre_daily_reclaim']['observed_price_holds_beyond_band'])

    def test_only_D1_boundary_not_later_quote_or_hour_and_no_clock_extension(self):
        for at in (PERMISSION+1,PERMISSION+HOUR,PERMISSION+30*HOUR):
            r=apply(at=at)
            self.assertEqual(r['action'],'wait')
            self.assertEqual(r['setup_expiry']['deadline_ms'],PERMISSION+30*HOUR)
        self.assertTrue(apply(at=PERMISSION+30*HOUR)['setup_expiry']['expired'])

    def test_no_prior_body_cannot_borrow_first_LP2_body(self):
        h=history();h[-5].update(open=101,high=101.3,low=100.7,close=101)
        h[-4].update(open=101,high=101.2,low=100.6,close=100.8)
        r=apply(h)
        self.assertEqual(r['action'],'wait')
        self.assertEqual(r['pre_daily_reclaim']['status'],'no_prior_half_ATR_body_before_two_bar_reclaim')

    def test_no_whole_bar_and_stale_pre_episode_context_do_not_authorize(self):
        h=history()
        for i in (-7,-6,-3):h[i]['low']=99.9
        self.assertEqual(apply(h)['action'],'wait')
        h=history();h[-3].update(open=99.7,high=99.9,low=99.4,close=99.7)
        r=apply(h)
        self.assertEqual(r['action'],'wait')
        self.assertEqual(r['pre_daily_reclaim']['status'],'no_earlier_whole_H1_in_current_episode')

    def test_priority_families_existing_signals_and_prior_ATR_remain_unchanged(self):
        for setup in ('daily_false_breakout','confirmed_H1_zone_entry','extended_first_confirmation_closed_retest','wait'):
            b={**base(),'selected_setup':setup}
            self.assertEqual(apply(b=b)['action'],'wait')
        for field,value in [('applies',False),('setup_ready',False)]:
            b=base();b['execution_condition'][field]=value
            self.assertEqual(apply(b=b)['action'],'wait')
        self.assertEqual(apply(b={**base(),'prior_atr_chop':{'block_ATR_entry':True}})['action'],'wait')
        b={**base(),'action':'long','execution_signal':True,'predicts_entry':True}
        r=apply(b=b);self.assertEqual(r['selected_setup'],'daily_breakout_continuation')

    def test_future_invalid_OHLC_does_not_change_permission_and_closed_invalid_fails(self):
        h=history();expected=apply(h)
        h.append(dict(open_time_ms=PERMISSION,close_time_ms=PERMISSION+HOUR,
                      open=float('nan'),high=-1,low=-10,close=0))
        self.assertEqual(expected,apply(h,price=100.25))
        broken=history();broken[-1]['low']=101
        with self.assertRaises(ValueError):apply(broken)
        for price in (float('nan'),0,-1):
            with self.assertRaises(ValueError):apply(price=price)


class RealPreDailyReclaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION,digest
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        t=COLLECTION/'training';cases,_,_=load_prepared_cases(COLLECTION)
        cls.cases={c['scenario_id']:c for c in cases if c['scenario_id'] in (143,145,129,195,173,181,283,312)}
        cls.histories={sid:{tf:load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')} for sid,c in cls.cases.items()}
        source=json.loads((t/'scenario_expiry_30h_20261002/report.json').read_text(encoding='utf-8'))
        path=t/'unified_setup_candidate/model.json'
        if digest(path)!=source['source']['model_sha256']:raise ValueError('changed_frozen_model')
        cls.model=json.loads(path.read_text(encoding='utf-8'));cls.bounds={}
        for line in (t/'unified_setup_candidate/feature_states.jsonl').read_text(encoding='utf-8').splitlines():
            r=json.loads(line)
            if r['scenario_id'] in cls.cases:
                cls.bounds[r['scenario_id']]=r['snapshot']['sides']['long']['confirmation']['level_bounds']

    def predict(self,sid,delta=0,price=None,new=True,policy='at_confirmation',truncate=False):
        c=self.cases[sid];hist=deepcopy(self.histories[sid]);at=c['signal_d1_open_time_ms']+DAY+delta
        cutoff=at//HOUR*HOUR
        if price is None:price=next(b['close'] for b in hist['hourly'] if b['close_time_ms']==cutoff)
        if truncate:
            for tf in ('daily','hourly'):hist[tf]=[b for b in hist[tf] if b['close_time_ms']<=cutoff]
        predictor=predict_with_pre_daily_reclaim if new else predict_with_confirmation_zone_policy
        return predictor(hist['daily'],hist['hourly'],c['level'],cutoff,c['signal_d1_open_time_ms'],self.model,
            entry_policy=policy,level_bounds=self.bounds[sid],price_event=dict(price=price,observed_at_ms=at))

    def test_143_adds_immediate_allowed_boundary_using_only_closed_context(self):
        self.assertEqual(self.predict(143,new=False)['action'],'wait')
        r=self.predict(143)
        self.assertEqual(r['action'],'long')
        self.assertEqual(r,self.predict(143,truncate=True))
        self.assertTrue(r['pre_daily_reclaim']['family_selection_is_research_convention'])
        self.assertEqual(self.predict(143,delta=1)['action'],'wait')
        self.assertEqual(self.predict(143,price=75)['action'],'wait')

    def test_short_history_does_not_borrow_unknown_ATR_or_hide_later_known_body(self):
        c=self.cases[143];permission=c['signal_d1_open_time_ms']+DAY
        h=[b for b in self.histories[143]['hourly'] if b['close_time_ms']<=permission][-16:]
        r=assess_pre_daily_reclaim(h,c['level'],permission,c['signal_d1_open_time_ms'],'long',
                                  level_bounds=self.bounds[143])
        self.assertTrue(r['applies'])
        self.assertTrue(r['unavailable_historical_ATR'])
        self.assertEqual(len(r['earlier_closed_opposite_bodies']),1)

    def test_145_129_195_173_181_312_keep_existing_boundary_and_next_H1(self):
        for sid in (145,129,195,173,181,312):
            for delta in (0,HOUR):
                old=self.predict(sid,delta,new=False);new=self.predict(sid,delta)
                self.assertEqual((new['action'],new['selected_setup'],new['setup_cycle']),
                                 (old['action'],old['selected_setup'],old['setup_cycle']),(sid,delta))

    def test_283_explicit_zone_policy_is_preserved(self):
        for delta,price,expected in ((0,26.05,'wait'),(HOUR,25.988,'wait'),(HOUR+3*60000,25.930,'long')):
            r=self.predict(283,delta,price,policy='after_full_H1_zone')
            self.assertEqual(r['action'],expected)


if __name__=='__main__':unittest.main()
