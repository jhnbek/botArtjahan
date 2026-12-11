from copy import deepcopy
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import SCHEMA, consume_once
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_reviewed_h1_lp_veto import (
    REVIEW_SCHEMA, apply_reviewed_h1_lp_veto, predict_with_reviewed_h1_lp_veto,
)
from knowledge_bot.scenario_full_h1_zone_tie import predict_with_full_h1_zone_tie


PERMISSION = 20*DAY
CUTOFF = PERMISSION+3*HOUR


def fixture(side='short'):
    def bar(opening,interval,prices):
        return dict(open_time_ms=opening,close_time_ms=opening+interval,
            **dict(zip(('open','high','low','close'),prices)))
    d=[bar(i*DAY,DAY,(98,100.2,97,99.2)) for i in range(20)]
    h=[bar(CUTOFF-(25-i)*HOUR,HOUR,(98,99,97,98.2)) for i in range(25)]
    h[-2].update(open=98.2,high=99.8,low=98,close=99.7)
    h[-1].update(open=99.7,high=100.06,low=98,close=99)
    if side=='long':
        d,h=[[{**b,'open':200-b['open'],'high':200-b['low'],'low':200-b['high'],'close':200-b['close']}
              for b in bars] for bars in (d,h)]
    price=99.75 if side=='short' else 100.25
    event=dict(price=price,observed_at_ms=CUTOFF+30*60000)
    review=dict(schema=REVIEW_SCHEMA,explicit_author_supervision=True,
        decision='reject_this_H1_LP_as_D1_tie_confirmation',scope='exact_reviewed_closed_H1_confirmation_only',
        forbidden_direction=side,market_symbol='TESTUSDT',market_category='linear',level=100,level_bounds=[100,100],
        source_ref='test/source_review.json',source_sha256='a'*64,daily_known_at_ms=PERMISSION,
        known_at_ms=CUTOFF,signal_daily_bar=deepcopy(d[-1]),hourly_bars=deepcopy(h[-3:]))
    facts=[dict(prerequisite_id='D1.'+side,direction=side,confirmed=True,known_at_ms=PERMISSION,timeframe='D1')
           for side in ('long','short')]
    counts=count_prerequisites(facts,PERMISSION)
    condition=dict(direction=side,trigger='observed_level_proximity',daily_close_time_ms=PERMISSION,
        status='daily_LP_near_level_entry',execution_signal=True)
    b=dict(schema=SCHEMA,action=side,predicted_direction=side,chosen_direction=side,predicts_entry=True,
        execution_signal=True,setup_ready=True,selected_setup='daily_false_breakout',reason='daily_LP_near_level_entry',
        automatic_order_execution_allowed=False,decision_time_ms=CUTOFF,observed_at_ms=event['observed_at_ms'],
        setup_cycle=f'{PERMISSION-DAY}:{float(100).hex()}:{side}',execution_condition=condition,
        setup_expiry=dict(setup_known_at_ms=PERMISSION,deadline_ms=PERMISSION+30*HOUR,lifetime_ms=30*HOUR,
            observed_at_ms=event['observed_at_ms'],expired=False),
        daily_tie_H1_confirmation=dict(applied=True,direction=side,kind='closed_H1_false_breakout',known_at_ms=CUTOFF,
            bar=deepcopy(h[-1])),prerequisite_majority_guard=dict(daily_tie_resolved_by_closed_H1=True,blocked_existing_signal=False),
        prerequisite_majority=counts,daily_prerequisite_ledger=dict(facts=facts,cutoff_ms=CUTOFF,
            context_known_at_ms=PERMISSION,signal_daily_open_time_ms=PERMISSION-DAY,
            context_bar_open_times=[b['open_time_ms'] for b in d[-4:]]))
    return d,h,b,review,event


def apply(d,h,b,review,event,cutoff=CUTOFF):
    return apply_reviewed_h1_lp_veto(b,d,h,100,cutoff,PERMISSION-DAY,h1_false_breakout_review=review,
        level_bounds=[100,100],price_event=event,market_symbol='TESTUSDT',market_category='linear')


class ReviewedH1LPVetoTests(unittest.TestCase):
    def test_symmetric_exact_H1_veto_waits_without_opposite_entry_or_new_votes(self):
        for side in ('long','short'):
            d,h,b,review,event=fixture(side)
            before=deepcopy((d,h,b,review,event))
            result=apply(d,h,b,review,event)
            self.assertEqual(result['action'],'wait')
            self.assertIsNone(result['chosen_direction'])
            self.assertFalse(result['execution_signal'])
            self.assertIsNone(result['execution_condition']['trigger'])
            self.assertFalse(result['daily_tie_H1_confirmation']['applied'])
            self.assertTrue(result['prerequisite_majority_guard']['blocked_existing_signal'])
            for key in ('predicted_direction','setup_cycle','daily_prerequisite_ledger','prerequisite_majority'):
                self.assertEqual(result[key],b[key])
            self.assertEqual(result['setup_expiry']['deadline_ms'],b['setup_expiry']['deadline_ms'])
            self.assertEqual((d,h,b,review,event),before)

    def test_absent_review_exactly_preserves_output(self):
        d,h,b,review,event=fixture()
        self.assertEqual(apply(d,h,b,None,event),b)

    def test_reviewed_hourly_premise_explains_veto_without_daily_vote_or_entry(self):
        for side in ('short', 'long'):
            d,h,b,review,event=fixture(side)
            other='long' if side=='short' else 'short'
            review['hourly_prerequisite']=dict(
                prerequisite_id='H1.adhesion_without_D1_LP_reaction',
                direction=other,name='Reviewed adhesion without daily LP reaction')
            result=apply(d,h,b,review,event)
            premise=result['reviewed_H1_LP_direction_veto']['review']['hourly_prerequisite']
            self.assertEqual(premise['direction'],other)
            self.assertEqual(premise['known_at_ms'],CUTOFF)
            self.assertFalse(premise['automatic_detector'])
            self.assertFalse(premise['grants_opposite_entry'])
            self.assertEqual(result['action'],'wait')
            self.assertEqual(result['prerequisite_majority'],b['prerequisite_majority'])
            review['hourly_prerequisite']['direction']=side
            with self.assertRaises(ValueError):apply(d,h,b,review,event)

    def test_future_review_does_not_read_future_H1_or_suppress_entry(self):
        d,h,b,review,event=fixture()
        cutoff=CUTOFF-HOUR
        b.update(decision_time_ms=cutoff,observed_at_ms=cutoff+60000)
        event['observed_at_ms']=cutoff+60000
        h[-1].update(open=float('nan'),high=-10,low=1000,close=float('nan'))
        self.assertEqual(apply(d,h,b,review,event,cutoff),b)

    def test_current_and_future_OHLC_poison_does_not_change_veto(self):
        d,h,b,review,event=fixture()
        expected=apply(d,h,b,review,event)
        h.append(dict(open_time_ms=CUTOFF,close_time_ms=CUTOFF+HOUR,open=float('nan'),high=-10,low=1000,close=float('nan')))
        d.append(dict(open_time_ms=PERMISSION,close_time_ms=PERMISSION+DAY,open=float('nan'),high=-10,low=1000,close=float('nan')))
        self.assertEqual(apply(d,h,b,review,event),expected)

    def test_new_closed_H1_or_other_family_does_not_inherit_ban(self):
        for patch in (dict(selected_setup='full_bar_confirmation'),dict(action='wait',execution_signal=False),
                      dict(action='long',predicted_direction='long',chosen_direction='long'),dict(reason='other_trigger')):
            d,h,b,review,event=fixture()
            b.update(patch)
            self.assertEqual(apply(d,h,b,review,event),b)
        d,h,b,review,event=fixture()
        later=CUTOFF+HOUR
        h.append({**h[-1],'open_time_ms':CUTOFF,'close_time_ms':later})
        b.update(decision_time_ms=later,observed_at_ms=later+60000)
        b['setup_expiry']['observed_at_ms']=later+60000
        b['daily_tie_H1_confirmation']['known_at_ms']=later
        event['observed_at_ms']=later+60000
        self.assertEqual(apply(d,h,b,review,event,later),b)

    def test_different_or_missing_H1_confirmation_not_rejected(self):
        for patch in (dict(kind='closed_full_H1_beyond_level'),dict(applied=False),
                      dict(known_at_ms=CUTOFF-HOUR),dict(direction='long')):
            d,h,b,review,event=fixture()
            b['daily_tie_H1_confirmation'].update(patch)
            self.assertEqual(apply(d,h,b,review,event),b)

    def test_strict_majority_or_zero_tie_unchanged(self):
        for facts in ([],[dict(prerequisite_id='short_only',direction='short',confirmed=True,known_at_ms=PERMISSION)]):
            d,h,b,review,event=fixture()
            b['daily_prerequisite_ledger']['facts']=facts
            b['prerequisite_majority']=count_prerequisites(facts,PERMISSION)
            self.assertEqual(apply(d,h,b,review,event),b)

    def test_review_requires_exact_source_identity_scope_and_complete_bars(self):
        mutations=[lambda r:r.update(market_symbol='OTHER'),lambda r:r.update(market_category='spot'),
            lambda r:r.update(level=100.001),lambda r:r.update(level_bounds=[99.9,100.1]),
            lambda r:r.update(source_sha256='unknown'),lambda r:r.update(source_ref=''),
            lambda r:r.update(explicit_author_supervision=False),lambda r:r.update(scope='all_future_short_entries'),
            lambda r:r.update(daily_known_at_ms=PERMISSION-DAY),lambda r:r.update(hourly_bars=r['hourly_bars'][-1:]),
            lambda r:r['signal_daily_bar'].update(close=99.1),lambda r:r['hourly_bars'][0].update(close=98.3)]
        for mutate in mutations:
            d,h,b,review,event=fixture()
            mutate(review)
            with self.assertRaises(ValueError):
                apply(d,h,b,review,event)

    def test_stale_base_ledger_count_context_and_wrong_confirmed_bar_rejected(self):
        mutations=[lambda b:b.update(decision_time_ms=CUTOFF-HOUR),lambda b:b.update(observed_at_ms=CUTOFF),
            lambda b:b['setup_expiry'].update(deadline_ms=PERMISSION+31*HOUR),
            lambda b:b['daily_prerequisite_ledger'].update(cutoff_ms=CUTOFF-HOUR),
            lambda b:b['prerequisite_majority']['counts'].update(short=2),
            lambda b:b['daily_tie_H1_confirmation']['bar'].update(close=99.1)]
        for mutate in mutations:
            d,h,b,review,event=fixture()
            mutate(b)
            with self.assertRaises(ValueError):
                apply(d,h,b,review,event)

    def test_expiry_original_D1_clock_not_extended(self):
        d,h,b,review,event=fixture()
        deadline=PERMISSION+30*HOUR
        for at in range(CUTOFF,deadline,HOUR):
            h.append({**h[-1],'open_time_ms':at,'close_time_ms':at+HOUR})
        b.update(decision_time_ms=deadline,observed_at_ms=deadline)
        b['setup_expiry']['observed_at_ms']=deadline
        event['observed_at_ms']=deadline
        result=apply(d,h,b,review,event,deadline)
        self.assertEqual(result['action'],'wait')
        self.assertTrue(result['setup_expiry']['expired'])
        self.assertEqual(result['setup_expiry']['deadline_ms'],deadline)

    def test_rejected_signal_does_not_consume_a_trade_cycle(self):
        d,h,b,review,event=fixture()
        decision=apply(d,h,b,review,event)
        rejected,memory=consume_once(decision,None)
        self.assertEqual(rejected['action'],'wait')
        later,memory=consume_once(b,memory)
        self.assertEqual(later['action'],'short')
        self.assertFalse(later['duplicate_signal_suppressed'])


class ReviewedH1LPVetoHistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION,digest
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cls.case=next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id']==307)
        cls.daily,cls.hourly=(load_case_history(COLLECTION,cls.case,tf) for tf in ('daily','hourly'))
        cls.model=json.loads((COLLECTION/'training/unified_setup_candidate/model.json').read_text(encoding='utf8'))
        old=COLLECTION/'training/direction_entry_260_307_20261007'
        cls.reverse=json.loads((old/'review_inputs.json').read_text(encoding='utf8'))['307']
        cls.bounds=cls.reverse['level_bounds']
        permission=cls.case['signal_d1_open_time_ms']+DAY
        source=COLLECTION/'training/early_entry260_and_chart307_20261007/author_307_rejection.json'
        cls.review=dict(schema=REVIEW_SCHEMA,explicit_author_supervision=True,
            decision='reject_this_H1_LP_as_D1_tie_confirmation',scope='exact_reviewed_closed_H1_confirmation_only',
            forbidden_direction='short',market_symbol=cls.case['market_symbol'],market_category=cls.case['market_category'],
            level=cls.case['level'],level_bounds=cls.bounds,source_ref=source.as_posix(),source_sha256=digest(source),
            daily_known_at_ms=permission,known_at_ms=permission+3*HOUR,
            signal_daily_bar=next(b for b in cls.daily if b['open_time_ms']==cls.case['signal_d1_open_time_ms']),
            hourly_bars=[b for b in cls.hourly if permission<=b['open_time_ms']<permission+3*HOUR])

    def test_actual_307_0330_veto_and_0601_LONG_preserved(self):
        c=self.case
        for cutoff,at,price,expected in ((1745118000000,1745119800000,297.87,'wait'),
                                       (1745128800000,1745128860000,305.42,'long')):
            args=(self.daily,self.hourly,c['level'],cutoff,c['signal_d1_open_time_ms'],self.model)
            kwargs=dict(reverse_lp_atr_review=self.reverse,level_bounds=self.bounds,
                price_event=dict(price=price,observed_at_ms=at),market_symbol=c['market_symbol'],market_category=c['market_category'])
            before=predict_with_full_h1_zone_tie(*args,**kwargs)
            result=predict_with_reviewed_h1_lp_veto(*args,h1_false_breakout_review=self.review,**kwargs)
            self.assertEqual(result['action'],expected)
            if expected=='long':
                self.assertEqual(result,before)
            else:
                self.assertEqual(before['action'],'short')
                self.assertEqual(result['reviewed_H1_LP_direction_veto']['review']['known_at_ms'],1745118000000)
                self.assertEqual(result['prerequisite_majority']['counts'],dict(long=1,short=1))


if __name__=='__main__':
    unittest.main()
