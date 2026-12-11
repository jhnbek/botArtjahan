"""Isolated proposal tests: price reclaim never reclassifies chop as LP."""
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

D = Path(__file__).resolve().parent
R = next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(R))
NAME = 'knowledge_bot._proposed_pre_daily_reclaim'
spec = importlib.util.spec_from_file_location(NAME, D/'proposed_pre_daily_reclaim.py')
proposal = importlib.util.module_from_spec(spec)
sys.modules[NAME] = proposal
spec.loader.exec_module(proposal)
from knowledge_bot.prepare_market_training import HOUR, DAY
from knowledge_bot.scenario_hourly_false_breakout import assess_closed_hourly_false_breakout
from knowledge_bot.scenario_entry_execution import consume_once
from tests.test_pre_daily_reclaim import history, mirrored, base, PERMISSION


def crossing_history():
    h = history()
    h[-3]['low'] = 99.85
    return h


def apply(h, side='long', price=None, at=PERMISSION, b=None, bounds=None):
    cutoff=at//HOUR*HOUR
    return proposal.apply_pre_daily_reclaim(base(cutoff,side) if b is None else b,
        h,100.,cutoff,PERMISSION-DAY,level_bounds=bounds,
        price_event=dict(price=h[-1]['close'] if price is None else price,observed_at_ms=at))


class PriceReclaimProposalTests(unittest.TestCase):
    def test_crossing_prebar_reclaim_does_not_restore_LP_or_add_votes(self):
        for side,h in [('long',crossing_history()),('short',mirrored(crossing_history()))]:
            lp=assess_closed_hourly_false_breakout(h,100.,PERMISSION,side,PERMISSION-2*HOUR,
                daily_scale_method='author_prior_closed_D1_ATR5')
            self.assertEqual(lp['events'],[])
            b=base(PERMISSION,side)
            b['daily_prerequisite_ledger']={'facts':[{'prerequisite_id':'sentinel','direction':side}]}
            b['prerequisite_majority']={'counts':{'long':2,'short':0} if side=='long' else {'long':0,'short':2}}
            untouched=deepcopy(b)
            out=apply(h,side,b=b)
            self.assertEqual(b,untouched)
            self.assertEqual(out['action'],side)
            self.assertEqual(out['daily_prerequisite_ledger'],b['daily_prerequisite_ledger'])
            self.assertEqual(out['prerequisite_majority'],b['prerequisite_majority'])
            event=out['pre_daily_reclaim']['closed_two_bar_reclaim']
            self.assertEqual(event['kind'],'closed_two_bar_price_reclaim')
            for key in ('is_false_breakout_classification','adds_direction_prerequisite','confirms_or_strengthens_level'):
                self.assertFalse(event[key])
            self.assertEqual(event['known_at_ms'],PERMISSION)

    def test_clean_prebar_still_independently_forms_LP2(self):
        for side,h in [('long',history()),('short',mirrored(history()))]:
            lp=assess_closed_hourly_false_breakout(h,100.,PERMISSION,side,PERMISSION-2*HOUR,
                daily_scale_method='author_prior_closed_D1_ATR5')
            self.assertTrue(any(e['kind']=='false_breakout_two_bar' for e in lp['events']))
            self.assertEqual(apply(h,side)['action'],side)

    def test_price_return_alone_is_insufficient(self):
        h=crossing_history()
        for i in (-7,-6,-3):h[i]['low']=99.9
        self.assertEqual(apply(h)['action'],'wait')
        h=crossing_history()
        h[-5].update(open=101,high=101.3,low=100.7,close=101)
        h[-4].update(open=101,high=101.2,low=100.6,close=100.8)
        self.assertEqual(apply(h)['pre_daily_reclaim']['status'],
                         'no_prior_half_ATR_body_before_two_bar_reclaim')

    def test_return_must_cross_entire_band_on_closed_bodies(self):
        for side,h in [('long',crossing_history()),('short',mirrored(crossing_history()))]:
            self.assertEqual(apply(h,side,bounds=(99.9,100.3))['action'],'wait')
            h[-2]['close']=100.
            self.assertEqual(apply(h,side)['action'],'wait')

    def test_future_poison_does_not_complete_or_change_reclaim(self):
        h=crossing_history();expected=apply(h)
        h.append(dict(open_time_ms=PERMISSION,close_time_ms=PERMISSION+HOUR,
                      open=float('nan'),high=-1,low=-2,close=0))
        self.assertEqual(expected,apply(h,price=100.25))
        with self.assertRaises(ValueError):apply(history()[:-1],price=100.25)

    def test_selected_family_prior_ATR_and_existing_signals_keep_priority(self):
        for setup in ('daily_false_breakout','confirmed_H1_zone_entry','extended_first_confirmation_closed_retest','wait'):
            self.assertEqual(apply(crossing_history(),b={**base(),'selected_setup':setup})['action'],'wait')
        self.assertEqual(apply(crossing_history(),b={**base(),'prior_atr_chop':{'block_ATR_entry':True}})['action'],'wait')
        b={**base(),'action':'long','execution_signal':True,'predicts_entry':True}
        self.assertEqual(apply(crossing_history(),b=b)['selected_setup'],'daily_breakout_continuation')

    def test_zone_boundary_clock_and_single_emission_are_preserved(self):
        h=crossing_history()
        for price in [100.2,100.3]:self.assertEqual(apply(h,price=price)['action'],'long')
        for price in [100.199,100.301]:self.assertEqual(apply(h,price=price)['action'],'wait')
        for at in [PERMISSION+1,PERMISSION+30*HOUR]:
            out=apply(h,at=at)
            self.assertEqual(out['action'],'wait')
            self.assertEqual(out['setup_expiry']['deadline_ms'],PERMISSION+30*HOUR)
        first,memory=consume_once(apply(h));second,_=consume_once(apply(h),memory)
        self.assertTrue(first['execution_signal']);self.assertFalse(second['execution_signal'])

    def test_real143_has_reclaim_but_no_LP2_at_D1_permission(self):
        t=D.parent;collection=t.parent
        case=next(json.loads(s) for s in (t/'market_v2/cases.jsonl').read_bytes().splitlines()
                  if json.loads(s)['scenario_id']==143)
        history_path=collection/case['source_hourly_cache']
        self.assertEqual(hashlib.sha256(history_path.read_bytes()).hexdigest(),case['source_hourly_cache_sha256'])
        h=json.loads(history_path.read_text('utf8'))['bars']
        at=case['signal_d1_open_time_ms']+DAY
        state=next(json.loads(s) for s in (t/'d1_tie260_quarantine_20261008/training_states.jsonl').read_bytes().splitlines()
                   if json.loads(s)['scenario_id']==143 and json.loads(s)['cutoff_ms']==at)
        bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds']
        lp=assess_closed_hourly_false_breakout(h,case['level'],at,'long',at-2*HOUR,
            level_bounds=bounds,daily_scale_method='author_prior_closed_D1_ATR5')
        self.assertEqual(lp['events'],[])
        rule=proposal.assess_pre_daily_reclaim(h,case['level'],at,at-DAY,'long',
            level_bounds=bounds,daily_scale_method='author_prior_closed_D1_ATR5')
        self.assertTrue(rule['applies'])
        self.assertEqual(rule['confirmation_price'],74.16)
        self.assertEqual(len(rule['earlier_full_H1_beyond_band']),2)
        b=base(at)
        out=proposal.apply_pre_daily_reclaim(b,h,case['level'],at,at-DAY,
            level_bounds=bounds,price_event=dict(price=74.16,observed_at_ms=at))
        self.assertEqual(out['action'],'long')
        self.assertAlmostEqual(out['pre_daily_reclaim']['distance_fraction']*100,0.2554433908317666)


if __name__=='__main__':
    output=io.StringIO()
    result=unittest.TextTestRunner(stream=output,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(PriceReclaimProposalTests))
    index=1
    while (D/f'proposed_reclaim_tests_attempt{index}.json').exists():index+=1
    log=D/f'proposed_reclaim_tests_attempt{index}.log';log.write_text(output.getvalue(),'utf8')
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    report=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        all_checks_passed=result.wasSuccessful(),production_edited=False,
        proposal_sha256=digest(D/'proposed_pre_daily_reclaim.py'),test_sha256=digest(Path(__file__)),
        log_path=log.name,log_sha256=digest(log))
    (D/f'proposed_reclaim_tests_attempt{index}.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(output.getvalue());print(json.dumps(report))
    raise SystemExit(not result.wasSuccessful())
