"""Staged integration contracts for source-bound observed H1 families."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
STAGED = Path(__file__).resolve().with_name('scenario_reviewed_entry_family.py')
MODULE_FILE = STAGED if STAGED.exists() else ROOT/'knowledge_bot/scenario_reviewed_entry_family.py'
spec = importlib.util.spec_from_file_location('knowledge_bot._reviewed_entry_family_under_test', MODULE_FILE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_setup_expiry import apply_setup_expiry
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history

PERMISSION = 20*DAY
SIGNAL = PERMISSION-DAY


def bar(at, interval, prices):
    return dict(open_time_ms=at, close_time_ms=at+interval,
                **dict(zip(('open', 'high', 'low', 'close'), prices)))


def inputs(side='long', hour=0, elapsed=1000):
    d = [bar(i*DAY, DAY, (99,99.7,98.5,99.3)) for i in range(20)]
    h = [bar(PERMISSION+i*HOUR,HOUR,(99,99.4,98.6,99)) for i in range(-40,31)]
    if side == 'short':
        d, h = [[{**row, 'open':200-row['open'], 'high':200-row['low'],
                  'low':200-row['high'], 'close':200-row['close']} for row in rows] for rows in (d,h)]
    cutoff = PERMISSION+hour*HOUR
    at = cutoff+elapsed
    facts = [dict(prerequisite_id='D1.test_'+str(i), direction=side, confirmed=True,
                  known_at_ms=PERMISSION, timeframe='D1') for i in range(3)]
    b = dict(schema=SCHEMA, action='wait', execution_signal=False, predicts_entry=False,
        predicted_direction=side, selected_setup='wait', reason='learned_wait',
        decision_time_ms=cutoff, observed_at_ms=at,
        setup_cycle=f'{SIGNAL}:{float(100).hex()}:{side}', automatic_order_execution_allowed=False,
        daily_prerequisite_ledger=dict(facts=facts, cutoff_ms=cutoff, context_known_at_ms=PERMISSION,
            signal_daily_open_time_ms=SIGNAL, context_bar_open_times=[row['open_time_ms'] for row in d[-4:]],
            daily_scale_method=module.AUTHOR_SCALE),
        prerequisite_majority=count_prerequisites(facts,PERMISSION), execution_condition=None,
        model_readiness=dict(learned_action='wait', probabilities=dict(wait=.6,long=.2,short=.2)))
    b = apply_setup_expiry(b,setup_known_at_ms=PERMISSION,observed_at_ms=at)
    r = dict(schema=module.REVIEW_SCHEMA, entry_family=module.ATR_FAMILY,
        direction=side, explicit_author_supervision=True, market_symbol='UNITUSDT',
        market_category='linear', level=100, level_bounds=[100,100], signal_daily_bar=deepcopy(d[-1]),
        daily_known_at_ms=PERMISSION, source_ref='synthetic_review.json', source_sha256='a'*64,
        source_quote='Enter after the observed one H1 ATR level breakout.')
    return d,h,r,b,cutoff


def call(side='long', distance=1, hour=0, elapsed=1000, edit=None, quoted=True, policy=module.AUTO_POLICY, price=None):
    d,h,r,b,cutoff = inputs(side,hour,elapsed if quoted else 0)
    atr = module.closed_author_atr(h,cutoff,interval_ms=HOUR)['value']
    event = dict(price=100+(1 if side=='long' else -1)*distance*atr if price is None else price,
                 observed_at_ms=cutoff+elapsed) if quoted else None
    if edit:
        edit(d,h,r,b)
    return module.apply_reviewed_entry_family(b,d,h,100,cutoff,SIGNAL,
        entry_family_review=r,level_bounds=[100,100],price_event=event,
        market_symbol='UNITUSDT',market_category='linear',entry_policy=policy)


class ReviewedEntryFamilyTests(unittest.TestCase):
    def test_mirrored_current_quote_only_and_inclusive_ATR(self):
        for side in ('long','short'):
            for distance, expected in ((.999,'wait'),(1,side),(1.001,side),(-1,'wait')):
                with self.subTest(side=side,distance=distance):
                    result=call(side,distance)
                    self.assertEqual(result['action'],expected)
                    self.assertFalse(result['automatic_order_execution_allowed'])
            self.assertEqual(call(side,quoted=False)['action'],'wait')

    @staticmethod
    def reviewed_lp(side, close, *, lose_side=False):
        def edit(d,h,r,b):
            r['entry_family'] = module.FULL_H1_LP_FAMILY
            facts = b['daily_prerequisite_ledger']['facts']
            facts[0]['prerequisite_id'] = 'D1.false_breakout'
            b['prerequisite_majority'] = count_prerequisites(facts,PERMISSION)
            b.update(action=side,execution_signal=True,setup_ready=True,predicts_entry=True)
            b['execution_condition'] = dict(trigger='zone')
            # Pre-permission H1, then a touch, full confirmation and a subsequent H1.
            later_close = 99.9 if lose_side else 100.5
            prices = [(-1,(101,103,100.5,102)),(0,(101,103,100,102)),
                      (1,(100.15,103,100.1,close)),(2,(101,103,99.8,later_close))]
            for offset,(o,high,low,c) in prices:
                values = (o,high,low,c) if side=='long' else (200-o,200-low,200-high,200-c)
                h[40+offset] = bar(PERMISSION+offset*HOUR,HOUR,values)
        return edit

    def test_reviewed_daily_LP_waits_for_first_fresh_whole_hour_on_both_sides(self):
        for side in ('long','short'):
            edit=self.reviewed_lp(side,100.2)
            near=100.2 if side=='long' else 99.8
            for hour,delay,expected in ((0,1000,'wait'),(1,0,'wait'),(2,0,side),
                                        (2,60_000,'wait'),(3,0,'wait'),(30,0,'wait')):
                with self.subTest(side=side,hour=hour,delay=delay):
                    result = call(side,hour=hour,elapsed=delay,edit=edit,price=near)
                    self.assertEqual(result['action'],expected)
                    self.assertEqual(result['execution_signal'],expected==side)
                    if expected==side:
                        self.assertEqual(result['execution_condition']['trigger'],'full_closed_H1')
                        self.assertEqual(result['execution_condition']['confirmation_known_at_ms'],PERMISSION+2*HOUR)
            with self.assertRaisesRegex(ValueError,'aligned_D1_false_breakout'):
                call(side,edit=lambda d,h,r,b:r.update(entry_family=module.FULL_H1_LP_FAMILY))

    def test_reviewed_distant_confirmation_requires_observed_return_while_side_holds(self):
        for side in ('long','short'):
            edit = self.reviewed_lp(side,100.944)
            for hour,delay,long_price,expected in ((1,60000,100.25,False),(2,0,100.944,False),
                    (2,60000,100.30001,False),(2,60000,100.3,True),(2,60000,100.2,True),
                    (3,0,100.19999,False),(3,60000,100.25,True),(30,0,100.25,False)):
                observed = long_price if side=='long' else round(200-long_price,8)
                with self.subTest(side=side,hour=hour,price=observed):
                    result = call(side,hour=hour,elapsed=delay,edit=edit,price=observed)
                    self.assertEqual(result['execution_signal'],expected)
                    if expected:
                        self.assertEqual(result['execution_condition']['trigger'],'observed_return_after_full_H1')
                        self.assertEqual(result['execution_condition']['confirmation_known_at_ms'],PERMISSION+2*HOUR)
            lost=call(side,hour=3,price=100.25 if side=='long' else 99.75,
                      edit=self.reviewed_lp(side,100.944,lose_side=True))
            self.assertFalse(lost['execution_signal'])
            self.assertEqual(lost['reason'],'reviewed_full_H1_side_lost')
            self.assertFalse(call(side,hour=2,quoted=False,edit=edit)['execution_signal'])

    def test_model_WAIT_and_strict_majority_need_not_be_tie_or_D1_body_cross(self):
        result=call()
        self.assertEqual(result['action'],'long')
        self.assertEqual(result['prerequisite_majority']['counts'],dict(long=3,short=0))
        self.assertEqual(result['model_readiness']['learned_action'],'wait')
        self.assertEqual(result['execution_condition']['trigger'],module.ATR_FAMILY)
        self.assertFalse(result['reviewed_entry_family']['trigger_latched'])

    def test_past_extreme_or_past_success_does_not_latch_current_entry(self):
        def extreme(d,h,r,b):
            h[-32].update(high=105)
        self.assertEqual(call(distance=.5,edit=extreme)['action'],'wait')
        self.assertEqual(call()['action'],'long')
        self.assertEqual(call(distance=.5,elapsed=2000)['action'],'wait')

    def test_no_review_exact_parity_and_no_input_mutation(self):
        d,h,r,b,cutoff=inputs()
        original=deepcopy((d,h,r,b))
        self.assertEqual(module.apply_reviewed_entry_family(b,d,h,100,cutoff,SIGNAL),b)
        module.apply_reviewed_entry_family(b,d,h,100,cutoff,SIGNAL,entry_family_review=r,
            price_event=dict(price=101,observed_at_ms=cutoff+1000),
            market_symbol='UNITUSDT',market_category='linear')
        self.assertEqual((d,h,r,b),original)

    def test_future_OHLC_poison_and_prefix_do_not_change_result(self):
        def poison(d,h,r,b):
            for row in h:
                if row['close_time_ms']>PERMISSION:
                    row.update(open=None,high=float('nan'),low=-1,close='future')
            d.append(bar(PERMISSION,DAY,(None,float('nan'),-1,'future')))
        def prefix(d,h,r,b):
            h[:]=[row for row in h if row['close_time_ms']<=PERMISSION]
        self.assertEqual(call(),call(edit=poison))
        self.assertEqual(call(),call(edit=prefix))

    def test_source_identity_and_no_teacher_H1_binding(self):
        values=(('direction','both'),('entry_family','unknown'),('source_sha256','x'*64),
                ('source_ref',''),('source_quote',''),('level',True),('level_bounds',[99,101]),
                ('market_symbol','OTHER'),('market_category','spot'),('explicit_author_supervision',False),
                ('daily_known_at_ms',PERMISSION+HOUR),('known_at_ms',PERMISSION+HOUR),
                ('hourly_bars',[]),('scenario_id',123))
        for key,value in values:
            with self.subTest(key=key),self.assertRaises(ValueError):
                call(edit=lambda d,h,r,b:r.update({key:value}))
        with self.assertRaisesRegex(ValueError,'D1_OHLC_mismatch'):
            call(edit=lambda d,h,r,b:r['signal_daily_bar'].update(close=99.2))

    def test_invalid_or_gapped_closed_history_never_falls_back(self):
        for edit in (
            lambda d,h,r,b:h.pop(35),
            lambda d,h,r,b:h[39].update(close=float('nan')),
            lambda d,h,r,b:h[39].update(close_time_ms=PERMISSION-1),
            lambda d,h,r,b:h.__setitem__(slice(None),h[35:]),
        ):
            with self.assertRaises(ValueError):call(edit=edit)
        with self.assertRaises(ValueError):
            call(hour=2,edit=lambda d,h,r,b:h.pop(40))

    def test_expiry_cycle_quote_boundaries_and_external_dedup(self):
        self.assertEqual(call(hour=29,elapsed=HOUR-1)['action'],'long')
        self.assertEqual(call(hour=30)['action'],'wait')
        for elapsed in (-1,HOUR):
            with self.assertRaises(ValueError):call(elapsed=elapsed)
        with self.assertRaises(ValueError):
            call(edit=lambda d,h,r,b:b.update(setup_cycle='different_episode'))
        with self.assertRaises(ValueError):
            call(edit=lambda d,h,r,b:b['setup_expiry'].update(deadline_ms=PERMISSION+31*HOUR))
        first,memory=consume_once(call(),None)
        second,_=consume_once(call(elapsed=2000),memory)
        self.assertEqual(first['action'],'long')
        self.assertEqual(second['action'],'wait')
        self.assertTrue(second['duplicate_signal_suppressed'])

    def test_opposite_D1_and_forged_ledger_do_not_promote(self):
        def opposite(d,h,r,b):
            for fact in b['daily_prerequisite_ledger']['facts']:fact['direction']='short'
            b['prerequisite_majority']=count_prerequisites(b['daily_prerequisite_ledger']['facts'],PERMISSION)
        self.assertEqual(call(edit=opposite)['action'],'wait')
        for edit in (
            lambda d,h,r,b:b['prerequisite_majority'].update(counts=dict(long=7,short=0)),
            lambda d,h,r,b:b['daily_prerequisite_ledger'].update(daily_scale_method='legacy_prior_TR14'),
            lambda d,h,r,b:b['daily_prerequisite_ledger'].update(context_known_at_ms=PERMISSION+HOUR),
        ):
            with self.assertRaises(ValueError):call(edit=edit)

    def test_zone_prior_retest_and_risky_H1_waits_preserved(self):
        edits=[
            lambda d,h,r,b:b.update(reviewed_confirmation_zone=dict(applies=True,blocked=True)),
            lambda d,h,r,b:b.update(automatic_confirmation_zone_selection=dict(selected_policy='after_full_H1_zone')),
            lambda d,h,r,b:b.update(execution_condition=dict(policy='wait_for_level_proximity',setup_confirmed=True)),
            lambda d,h,r,b:b.update(execution_condition=dict(one_ATR_entry_permitted=False)),
            lambda d,h,r,b:b.update(execution_condition=dict(full_H1_or_ATR_alone_sufficient=False)),
            lambda d,h,r,b:b.update(extended_confirmation_retest=dict(applies=True)),
            lambda d,h,r,b:b.update(prior_atr_chop=dict(direction='long',applies=True,block_ATR_entry=False)),
            lambda d,h,r,b:b.update(reviewed_H1_LP_direction_veto=dict(applied=True)),
            lambda d,h,r,b:b.update(daily_direction_guard=dict(blocked_existing_signal=True)),
            lambda d,h,r,b:b.update(duplicate_signal_suppressed=True),
        ]
        for edit in edits:self.assertEqual(call(edit=edit)['action'],'wait')
        self.assertEqual(call(policy='after_full_H1_zone')['action'],'wait')
        for prior in (dict(applies=True,block_ATR_entry=True),dict(applies=True,block_ATR_entry=False)):
            with patch.object(module,'assess_prior_atr_chop',return_value=prior):
                self.assertEqual(call()['action'],'wait')

    def test_existing_independent_execution_and_satisfied_zone_preserved(self):
        for side in ('long','short'):
            def existing(d,h,r,b):
                b.update(action=side,execution_signal=True,predicts_entry=True,selected_setup='other_independent')
                b['execution_condition']=dict(trigger='other',policy='wait_for_level_proximity')
            result=call(distance=.2,edit=existing)
            self.assertEqual(result['action'],side)
            self.assertEqual(result['selected_setup'],'other_independent')
            self.assertEqual(result['execution_condition']['trigger'],'other')
            self.assertFalse(result['reviewed_entry_family']['execution_signal'])

    def test_band_edge_is_separate_from_ATR_distance(self):
        d,h,r,b,cutoff=inputs()
        r['level_bounds']=[98,102]
        result=module.apply_reviewed_entry_family(b,d,h,100,cutoff,SIGNAL,
            entry_family_review=r,level_bounds=[98,102],price_event=dict(price=101,observed_at_ms=cutoff+1000),
            market_symbol='UNITUSDT',market_category='linear')
        self.assertEqual(result['action'],'wait')
        self.assertTrue(result['reviewed_entry_family']['threshold_met'])
        self.assertFalse(result['reviewed_entry_family']['level_band_held'])

    def test_quiet_ATR_does_not_turn_author_luft_into_breakout(self):
        for side in ('long','short'):
            d,h,r,b,cutoff=inputs(side)
            center=99 if side=='long' else 101
            for row in h:row.update(open=center,high=center+.01,low=center-.01,close=center)
            atr=module.closed_author_atr(h,cutoff,interval_ms=HOUR)['value']
            for distance,expected in ((atr,'wait'),(.029,'wait'),(.03,side)):
                result=module.apply_reviewed_entry_family(b,d,h,100,cutoff,SIGNAL,
                    entry_family_review=r,price_event=dict(price=100+(1 if side=='long' else -1)*distance,
                        observed_at_ms=cutoff+1000),market_symbol='UNITUSDT',market_category='linear')
                self.assertEqual(result['action'],expected)
                self.assertTrue(result['reviewed_entry_family']['threshold_met'])


class ReviewedClosedBodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
        cls.case=next(json.loads(line) for line in (cls.T/'market_v2/cases.jsonl').read_text(encoding='utf8').splitlines()
                      if json.loads(line)['scenario_id']==74)
        cls.daily,cls.hourly=[load_case_history(cls.T.parent,cls.case,tf) for tf in ('daily','hourly')]
        cls.review=json.loads((cls.T/'entry_family_resume_20261009/case74/review_inputs.json').read_text(encoding='utf8'))['74']

    def apply(self,hour=4,elapsed=0,side='long',quoted=True,edit=None,quote_price=None):
        d,h,r=deepcopy((self.daily,self.hourly,self.review))
        level=r['level'];bounds=r['level_bounds'];permission=r['daily_known_at_ms'];signal=permission-DAY
        if side=='short':
            pivot=2*level
            def reflected(row):
                return {**row,'open':pivot-row['open'],'high':pivot-row['low'],
                        'low':pivot-row['high'],'close':pivot-row['close']}
            d=[reflected(row) for row in d];h=[reflected(row) for row in h]
            bounds=[pivot-bounds[1],pivot-bounds[0]]
            r.update(direction='short',level_bounds=bounds,signal_daily_bar=reflected(r['signal_daily_bar']),
                     source_ref='synthetic_mirrored_review.json',source_quote='Synthetic mirrored closed-body fixture.')
        cutoff=permission+hour*HOUR;at=cutoff+elapsed
        facts=[dict(prerequisite_id='D1.synthetic_known_direction',direction=side,confirmed=True,
                    known_at_ms=permission,timeframe='D1')]
        b=dict(schema=SCHEMA,action='wait',execution_signal=False,predicts_entry=False,
            predicted_direction=side,selected_setup='wait',reason='learned_wait',
            decision_time_ms=cutoff,observed_at_ms=at,
            setup_cycle=f'{signal}:{float(level).hex()}:{side}',automatic_order_execution_allowed=False,
            daily_prerequisite_ledger=dict(facts=facts,cutoff_ms=cutoff,context_known_at_ms=permission,
                signal_daily_open_time_ms=signal,daily_scale_method=module.AUTHOR_SCALE,
                context_bar_open_times=[row['open_time_ms'] for row in d if row['close_time_ms']<=permission][-4:]),
            prerequisite_majority=count_prerequisites(facts,permission),execution_condition=None)
        b=apply_setup_expiry(b,setup_known_at_ms=permission,observed_at_ms=at)
        last=next(row for row in h if row['close_time_ms']==cutoff)
        event=dict(price=last['close'] if quote_price is None else quote_price,observed_at_ms=at) if quoted else None
        if edit:edit(d,h,r,b,permission)
        return module.apply_reviewed_entry_family(b,d,h,level,cutoff,signal,
            entry_family_review=r,level_bounds=bounds,price_event=event,
            market_symbol=r['market_symbol'],market_category=r['market_category'])

    def test_real74_geometry_and_synthetic_mirror_close_only_not_body_touch(self):
        for side in ('long','short'):
            for hour in (0,1,2,3):
                self.assertEqual(self.apply(hour=hour,side=side)['action'],'wait')
            result=self.apply(side=side)
            self.assertEqual(result['action'],side)
            observation=result['reviewed_entry_family']['closed_body_observation']
            self.assertTrue(observation['before_trigger_bar']['repeat_touch_armed'])
            self.assertFalse(observation['before_trigger_bar']['blocked'])
            self.assertTrue(observation['trigger_bar_cannot_qualify_itself'])
            self.assertEqual(self.apply(side=side,quoted=False)['action'],side)

    def test_late_quote_and_next_hour_do_not_redeem_old_closed_body(self):
        for elapsed in (1,60000,HOUR-1):
            result=self.apply(elapsed=elapsed)
            self.assertEqual(result['action'],'wait')
            self.assertEqual(result['reviewed_entry_family']['status'],'closed_body_trigger_not_current_boundary')
        self.assertEqual(self.apply(hour=5)['action'],'wait')

    def test_current_boundary_quote_must_still_hold_outgoing_band(self):
        level=self.review['level'];upper=self.review['level_bounds'][1]
        for side in ('long','short'):
            edge=upper if side=='long' else 2*level-upper
            for price in (level,edge,level-(1 if side=='long' else -1)):
                result=self.apply(side=side,quote_price=price)
                self.assertEqual(result['action'],'wait')
                self.assertEqual(result['reviewed_entry_family']['status'],
                                 'closed_body_current_quote_lost_outgoing_side')

    def test_body_open_equal_to_level_preserves_existing_crossing_semantics(self):
        for side in ('long','short'):
            def equality(d,h,r,b,permission):
                next(row for row in h if row['open_time_ms']==permission+3*HOUR)['open']=r['level']
            result=self.apply(side=side,edit=equality)
            self.assertEqual(result['action'],side)
            self.assertEqual(result['reviewed_entry_family']['closed_body_observation']['signal_bar']['open'],
                             self.review['level'])

    def test_close_must_break_band_and_author_piercing_not_only_wick(self):
        level=self.review['level']
        for price in (level,level*(1+.00029),self.review['level_bounds'][1]):
            def fail(d,h,r,b,permission):
                next(row for row in h if row['open_time_ms']==permission+3*HOUR)['close']=price
            self.assertEqual(self.apply(edit=fail)['action'],'wait')

    def test_breakout_bar_cannot_supply_its_own_eligibility(self):
        real_replay=module.replay_breakout_state
        def before_blocked(*args,**kwargs):
            state=real_replay(*args,**kwargs)
            if args[2]==self.review['daily_known_at_ms']+3*HOUR:
                state={**state,'trigger_armed':False,'blocked':True}
            return state
        with patch.object(module,'replay_breakout_state',side_effect=before_blocked):
            self.assertEqual(self.apply()['action'],'wait')

    def test_missing_bounded_episode_abstains_and_future_OHLC_irrelevant(self):
        actual_assess=module.assess_prior_atr_chop
        def no_episode(*args,**kwargs):
            value=actual_assess(*args,**kwargs)
            if args[2]==self.review['daily_known_at_ms']:
                value={**value,'episode_start_ms':None}
            return value
        with patch.object(module,'assess_prior_atr_chop',side_effect=no_episode):
            self.assertEqual(self.apply()['action'],'wait')
        def future(d,h,r,b,permission):
            for row in h:
                if row['close_time_ms']>permission+4*HOUR:
                    row.update(open=None,high=float('nan'),low=-1,close='future')
            for row in d:
                if row['close_time_ms']>permission:
                    row.update(open=None,high=float('nan'),low=-1,close='future')
        self.assertEqual(self.apply(),self.apply(edit=future))


if __name__ == '__main__':
    unittest.main(verbosity=2)
