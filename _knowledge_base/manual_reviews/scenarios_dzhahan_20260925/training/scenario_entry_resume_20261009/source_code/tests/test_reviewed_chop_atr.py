"""Reviewed family choice must not supply an invented H1 arming time."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_reviewed_chop_atr as module
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_entry_execution import consume_once
from tests.corpus_fixture import load_prepared_cases
from tests.test_reviewed_reverse_lp_atr import fixture, PERMISSION


ROOT = Path(__file__).resolve().parents[1]
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'


def inputs(side='long', hour=2, elapsed=1000):
    cutoff=PERMISSION+hour*HOUR
    d,h,old,base=fixture(side,cutoff,cutoff+elapsed)
    review={k:deepcopy(old[k]) for k in ('direction','market_symbol','market_category',
        'level','level_bounds','signal_daily_bar','daily_known_at_ms','source_ref','source_sha256')}
    review.update(schema=module.REVIEW_SCHEMA,entry_family=module.ENTRY_FAMILY,
                  explicit_author_supervision=True)
    base['daily_prerequisite_ledger']['daily_scale_method']=module.AUTHOR_SCALE
    base['daily_false_breakout']['daily_scale_method']=module.AUTHOR_SCALE
    return d,h,review,base,cutoff


def call(side='long',hour=2,distance=1,elapsed=1000,edit=None,quoted=True,policy=module.AUTO_POLICY):
    d,h,review,base,cutoff=inputs(side,hour,elapsed if quoted else 0)
    atr=closed_author_atr(h,cutoff,interval_ms=HOUR)['value']
    event=dict(price=100+(1 if side=='long' else -1)*atr*distance,
               observed_at_ms=cutoff+elapsed) if quoted else None
    if edit:
        edit(d,h,review,base)
    return module.apply_reviewed_chop_atr(base,d,h,100,cutoff,PERMISSION-DAY,
        chop_atr_review=review,price_event=event,market_symbol='UNITUSDT',
        market_category='linear',entry_policy=policy)


class ReviewedChopATRTests(unittest.TestCase):
    def test_first_actual_chop_arms_both_sides_without_reviewed_H1_clock(self):
        for side in ('long','short'):
            self.assertEqual(call(side,hour=1)['action'],'wait')
            result=call(side,hour=2)
            self.assertEqual(result['action'],side)
            self.assertEqual(result['reviewed_chop_atr']['observed_chop']['known_at_ms'],PERMISSION+2*HOUR)
            self.assertEqual(result['execution_condition']['trigger'],module.ENTRY_FAMILY)
            self.assertFalse(result['reviewed_chop_atr']['prerequisite_votes_changed'])
            self.assertFalse(result['automatic_order_execution_allowed'])

    def test_quote_threshold_only_not_H1_range_or_readiness(self):
        for side in ('long','short'):
            for distance,expected in ((.999,'wait'),(1,side),(1.001,side),(-1,'wait')):
                self.assertEqual(call(side,distance=distance)['action'],expected)
            self.assertEqual(call(side,quoted=False)['action'],'wait')

    def test_full_H1_after_chop_cannot_bypass_ATR_wait_and_does_not_erase_chop(self):
        def full(d,h,r,b):
            h[43].update(open=100.3,high=100.8,low=100.1,close=100.3)
            b.update(action='long',execution_signal=True,predicts_entry=True,selected_setup='post_chop_full_bar_confirmation')
            b['execution_condition']=dict(trigger='full_closed_H1_ending_chop',execution_signal=True)
        result=call(hour=4,distance=.2,edit=full)
        self.assertEqual(result['action'],'wait')
        self.assertEqual(result['reason'],'wait_observed_one_H1_ATR_after_chop')
        self.assertEqual(result['reviewed_chop_atr']['observed_chop']['known_at_ms'],PERMISSION+2*HOUR)
        self.assertEqual(call(hour=4,edit=full)['action'],'long')

    def test_explicit_zone_retouch_and_prior_ATR_obligations_are_preserved(self):
        self.assertEqual(call(policy='after_full_H1_zone')['action'],'wait')
        edits=[
            lambda d,h,r,b:b.update(automatic_confirmation_zone_selection=dict(selected_policy='after_full_H1_zone')),
            lambda d,h,r,b:b.update(confirmation_zone_policy=dict(entry_policy='after_full_H1_zone')),
            lambda d,h,r,b:b.update(reviewed_confirmation_zone=dict(applies=True,blocked=True)),
            lambda d,h,r,b:b.update(execution_condition=dict(one_ATR_entry_permitted=False)),
            lambda d,h,r,b:b.update(execution_condition=dict(full_H1_or_ATR_alone_sufficient=False)),
            lambda d,h,r,b:b.update(prior_atr_chop=dict(direction='long',block_ATR_entry=True)),
        ]
        for edit in edits:
            self.assertEqual(call(edit=edit)['action'],'wait')
        for prior in (dict(applies=True,block_ATR_entry=True),
                      dict(applies=True,block_ATR_entry=False,released_at_ms=PERMISSION+HOUR,release_side='outgoing')):
            with patch.object(module,'assess_prior_atr_chop',return_value=prior):
                self.assertEqual(call()['action'],'wait')

    def test_opposite_D1_LP_and_supporting_votes_required_without_new_vote(self):
        def no_lp(d,h,r,b):
            d[-1]['high']=99.9
            r['signal_daily_bar']=deepcopy(d[-1])
        self.assertEqual(call(edit=no_lp)['action'],'wait')
        def opposite_majority(d,h,r,b):
            b['daily_prerequisite_ledger']['facts'].append(dict(prerequisite_id='extra',
                direction='short',confirmed=True,known_at_ms=PERMISSION))
            b['prerequisite_majority']=count_prerequisites(b['daily_prerequisite_ledger']['facts'],PERMISSION)
        self.assertEqual(call(edit=opposite_majority)['action'],'wait')
        def no_support(d,h,r,b):
            b['daily_prerequisite_ledger']['facts']=[]
            b['prerequisite_majority']=count_prerequisites([],PERMISSION)
        self.assertEqual(call(edit=no_support)['action'],'wait')

    def test_satisfied_higher_priority_zone_or_retest_preserves_own_signal(self):
        for signals in (False, True):
            for family in ('zone', 'retest'):
                def higher(d,h,r,b):
                    b.update(action='long' if signals else 'wait', execution_signal=signals,
                             predicts_entry=signals, selected_setup='explicit_'+family)
                    b['execution_condition']=dict(execution_signal=signals,
                                                   trigger='explicit_'+family if signals else None)
                    if family=='zone':
                        b['confirmation_zone_policy']=dict(entry_policy='after_full_H1_zone')
                    else:
                        b['execution_condition']['full_H1_or_ATR_alone_sufficient']=False
                result=call(distance=.2,edit=higher)
                self.assertEqual(result['action'],'long' if signals else 'wait')
                self.assertEqual(result['execution_signal'],signals)
                self.assertEqual(result['selected_setup'],'explicit_'+family)
                self.assertTrue(result['reviewed_chop_atr']['higher_priority_family_preserved'])
                self.assertFalse(result['reviewed_chop_atr']['execution_signal'])

    def test_review_has_no_timestamp_barcount_or_asserted_reaction_shortcut(self):
        for key,value in (('known_at_ms',PERMISSION+3*HOUR),('hourly_bars',[]),
                          ('no_reaction_confirmed',True),('no_false_breakout_reaction_confirmed',True)):
            with self.assertRaisesRegex(ValueError,'cannot_supply_H1'):
                call(edit=lambda d,h,r,b:r.update({key:value}))
        for key,value in (('schema','old'),('entry_family','unknown'),('source_sha256','bad'),
                          ('source_ref',''),('market_symbol','OTHER'),('level',101),
                          ('daily_known_at_ms',PERMISSION+HOUR),('explicit_author_supervision',False)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                call(edit=lambda d,h,r,b:r.update({key:value}))
        with self.assertRaisesRegex(ValueError,'OHLC_mismatch'):
            call(edit=lambda d,h,r,b:r['signal_daily_bar'].update(high=100.3))

    def test_causal_context_scale_cycle_and_assessment_are_verified(self):
        edits=[
            lambda d,h,r,b:b['daily_prerequisite_ledger'].update(daily_scale_method='legacy_prior_TR14'),
            lambda d,h,r,b:b['daily_prerequisite_ledger'].update(context_known_at_ms=PERMISSION+HOUR),
            lambda d,h,r,b:b['prerequisite_majority'].update(counts=dict(long=7,short=1)),
            lambda d,h,r,b:b.update(setup_cycle='other_episode'),
            lambda d,h,r,b:b.update(observed_at_ms=PERMISSION+3*HOUR),
            lambda d,h,r,b:b['daily_false_breakout'].update(daily_close_time_ms=PERMISSION+DAY),
        ]
        for edit in edits:
            with self.assertRaises(ValueError):
                call(edit=edit)

    def test_future_OHLC_poison_cannot_change_context_ATR_or_entry(self):
        def poison(d,h,r,b):
            for row in h:
                if row['open_time_ms']>=PERMISSION+2*HOUR:
                    row.update(open=None,high=float('nan'),low=-1,close='future')
            d.append(dict(open_time_ms=PERMISSION,close_time_ms=PERMISSION+DAY,
                          open=None,high=float('nan'),low=-1,close='future'))
        self.assertEqual(call(),call(edit=poison))

    def test_no_review_exact_parity_and_inputs_immutable(self):
        d,h,r,b,cutoff=inputs()
        copied=deepcopy((d,h,r,b))
        self.assertEqual(module.apply_reviewed_chop_atr(b,d,h,100,cutoff,PERMISSION-DAY),b)
        module.apply_reviewed_chop_atr(b,d,h,100,cutoff,PERMISSION-DAY,chop_atr_review=r,
            market_symbol='UNITUSDT',market_category='linear',price_event=dict(price=102,observed_at_ms=cutoff+1000))
        self.assertEqual((d,h,r,b),copied)

    def test_original_30h_and_canonical_deduplication(self):
        result=call(hour=29,elapsed=HOUR-1)
        self.assertEqual(result['action'],'long')
        self.assertEqual(result['setup_expiry']['deadline_ms'],PERMISSION+30*HOUR)
        self.assertEqual(call(hour=30)['action'],'wait')
        first,state=consume_once(call(),None)
        second,_=consume_once(call(elapsed=2000),state)
        self.assertEqual(first['action'],'long')
        self.assertEqual(second['action'],'wait')
        self.assertTrue(second['duplicate_signal_suppressed'])


class RealReviewedChopCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=json.loads((T/'d1_tie260_quarantine_20261008/model.json').read_text(encoding='utf-8'))
        cls.reviews=json.loads((T/'reaction_retest_resume_20261008/review_inputs.json').read_text(encoding='utf-8'))
        cls.cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id'] in (185,307)}
        state=json.loads((T/'TRAINING_STATE.json').read_text(encoding='utf-8'))
        cls.maps={k:json.loads((T/v).read_text(encoding='utf-8')) for k,v in state['current_context_review_inputs'].items()}

    def test_market_chop_arms185_at02_and307_at04_not_old_review_clocks(self):
        for sid,hour,old_hour in ((185,2,3),(307,4,6)):
            c=self.cases[sid];r=self.reviews[str(sid)]
            self.assertEqual(hashlib.sha256((ROOT/r['source_ref']).read_bytes()).hexdigest(),r['source_sha256'])
            d,h=[load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly')]
            cutoff=c['signal_d1_open_time_ms']+DAY+hour*HOUR
            atr=closed_author_atr(h,cutoff,interval_ms=HOUR)['value']
            event=dict(price=c['level']+atr,observed_at_ms=cutoff+1000)
            kwargs={k:mapping.get(str(sid)) for k,mapping in self.maps.items()}
            kwargs['reverse_lp_atr_review']=None
            base=predict_with_author_daily_atr(d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],
                self.model,**kwargs,level_bounds=r['level_bounds'],price_event=event,
                market_symbol=c['market_symbol'],market_category=c['market_category'])
            result=module.apply_reviewed_chop_atr(base,d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],
                chop_atr_review=r,level_bounds=r['level_bounds'],price_event=event,
                market_symbol=c['market_symbol'],market_category=c['market_category'])
            self.assertEqual(result['action'],'long')
            self.assertEqual(result['reviewed_chop_atr']['observed_chop']['known_at_ms'],cutoff)
            self.assertLess(cutoff,c['signal_d1_open_time_ms']+DAY+old_hour*HOUR)
            self.assertEqual(result['daily_prerequisite_ledger']['facts'],base['daily_prerequisite_ledger']['facts'])


if __name__=='__main__':
    unittest.main()
