"""Author ATR / price-depth geometry must reach each active closed-H1 LP route."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_hourly_false_breakout as hourly_module
from knowledge_bot import scenario_pre_daily_reclaim as reclaim_module
from knowledge_bot import scenario_extended_confirmation_retest as retest_module
from knowledge_bot import scenario_daily_tie_confirmation as tie_module
from knowledge_bot import scenario_author_direction_review as author_tie_module
from knowledge_bot import scenario_reviewed_h1_lp_veto as veto_module
from knowledge_bot.prepare_market_training import DAY, HOUR
from tests import test_pre_daily_reclaim as reclaim_fixture
from tests import test_extended_confirmation_retest as retest_fixture
from tests import test_reviewed_h1_lp_veto as veto_fixture
from tests import test_daily_tie_confirmation as tie_fixture

AUTHOR = 'author_prior_closed_D1_ATR5'
START = 20 * DAY


def history(depth=.039):
    h = [dict(open_time_ms=START-(20-i)*HOUR, close_time_ms=START-(19-i)*HOUR,
        open=110., high=115., low=105., close=111.) for i in range(20)]
    h.append(dict(open_time_ms=START, close_time_ms=START+HOUR,
        open=101., high=102., low=100.-depth, close=101.))
    return h


class AuthorHourlyLPTests(unittest.TestCase):
    def test_author_geometry_distinguishes_price_depth_from_old_ATR_band(self):
        for depth, applies in ((.026, False), (.02999, False), (.03, True), (.032, True), (.039, True)):
            h = history(depth)
            result = hourly_module.assess_closed_hourly_false_breakout(h,100.,START+HOUR,'long',START,
                daily_scale_method=AUTHOR)
            self.assertEqual(result['applies'], applies)
            self.assertEqual(result['prior_H1_ATR']['value'],10.)
            self.assertEqual(result['prior_H1_ATR']['as_of_close_time_ms'],START)
            self.assertEqual(result['timeframe'],'1H')
        # Historical 1%-ATR band is 0.1 here and rejects the 0.039 price pierce.
        self.assertFalse(hourly_module.assess_closed_hourly_false_breakout(history(),100.,START+HOUR,'long',START)['applies'])

    def test_legacy_hourly_output_matches_checkpoint(self):
        root=Path(__file__).resolve().parents[1]
        path=root/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/daily_author_atr_20261008/source_checkpoint/scenario_hourly_false_breakout.py'
        spec=importlib.util.spec_from_file_location('knowledge_bot._old_hourly_false_breakout',path)
        previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
        for depth in (.026,.039,.5):
            args=(history(depth),100.,START+HOUR,'long',START)
            self.assertEqual(hourly_module.assess_closed_hourly_false_breakout(*args),previous.assess_closed_hourly_false_breakout(*args))

    def test_author_helper_does_not_read_future_OHLC_or_legacy_geometry(self):
        h=history();expected=hourly_module.assess_closed_hourly_false_breakout(h,100.,START+HOUR,'long',START,daily_scale_method=AUTHOR)
        with patch.object(hourly_module,'analyze_prerequisites',side_effect=AssertionError('legacy called')):
            observed=hourly_module.assess_closed_hourly_false_breakout(h+[dict(close_time_ms=START+2*HOUR)],100.,START+HOUR,'long',START,daily_scale_method=AUTHOR)
        self.assertEqual(expected,observed)

    def test_pre_D1_price_reclaim_uses_author_H1_ATR_without_LP_dependency(self):
        from knowledge_bot.scenario_author_atr import closed_author_atr
        b=reclaim_fixture.base();b['daily_false_breakout']={'daily_scale_method':AUTHOR}
        with patch.object(hourly_module,'assess_closed_hourly_false_breakout',
                          side_effect=AssertionError('price reclaim must not require LP classification')):
            result=reclaim_fixture.apply(b=b)
        self.assertEqual(result['action'],'long')
        reclaim=result['pre_daily_reclaim']
        self.assertFalse(reclaim['is_false_breakout_classification'])
        self.assertTrue(reclaim['earlier_closed_opposite_bodies'])
        for body in reclaim['earlier_closed_opposite_bodies']:
            expected=closed_author_atr(reclaim_fixture.history(),body['open_time_ms'],interval_ms=HOUR)
            self.assertEqual(body['atr_at_bar_open'],expected['value'])

    def test_extended_retest_takes_method_from_base_D1_rule(self):
        h=retest_fixture.history();retest_fixture.add(h,101.2,101.4,99.5,100.6)
        b=retest_fixture.base(START+HOUR);b['daily_false_breakout']={'daily_scale_method':AUTHOR}
        with patch.object(retest_module,'assess_closed_hourly_false_breakout',wraps=hourly_module.assess_closed_hourly_false_breakout) as spy:
            result=retest_module.apply_extended_confirmation_retest(b,h,100.,START+HOUR,START-DAY)
        spy.assert_called_once()
        self.assertEqual(spy.call_args.kwargs['daily_scale_method'],AUTHOR)
        self.assertEqual(result['action'],'long')

    def test_both_daily_tie_routes_take_method_from_ledger(self):
        ledger,counts=tie_fixture.DailyTieConfirmationTests.synthetic_daily_tie(START)
        ledger['daily_scale_method']=AUTHOR
        base=tie_fixture.DailyTieConfirmationTests.synthetic_base(START,START+HOUR,trigger='synthetic_other_entry_trigger')
        with patch.object(tie_module,'assess_closed_hourly_false_breakout',wraps=hourly_module.assess_closed_hourly_false_breakout) as spy:
            result=tie_module.apply_daily_tie_confirmation(base,ledger,counts,history(),100.,START+HOUR,START-DAY)
        spy.assert_called_once();self.assertEqual(spy.call_args.kwargs['daily_scale_method'],AUTHOR)
        self.assertEqual(result['action'],'long')
        ledger['author_daily_direction_review']={'source_ref':'synthetic-review-for-forwarding'}
        with patch.object(author_tie_module,'assess_closed_hourly_false_breakout',wraps=hourly_module.assess_closed_hourly_false_breakout) as spy:
            result=author_tie_module.apply_reviewed_daily_tie(base,ledger,counts,history(),100.,START+HOUR,START-DAY)
        spy.assert_called_once();self.assertEqual(spy.call_args.kwargs['daily_scale_method'],AUTHOR)
        self.assertTrue(result['daily_tie_H1_review']['applied'])

    def test_reviewed_H1_veto_takes_method_from_ledger(self):
        d,h,b,review,event=veto_fixture.fixture()
        b['daily_prerequisite_ledger']['daily_scale_method']=AUTHOR
        with patch.object(veto_module,'assess_closed_hourly_false_breakout',wraps=hourly_module.assess_closed_hourly_false_breakout) as spy:
            result=veto_fixture.apply(d,h,b,review,event)
        spy.assert_called_once();self.assertEqual(spy.call_args.kwargs['daily_scale_method'],AUTHOR)
        self.assertEqual(result['action'],'wait')

    def test_unknown_method_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'unknown_hourly_LP_scale_method'):
            hourly_module.assess_closed_hourly_false_breakout(history(),100.,START+HOUR,'long',START,daily_scale_method='unknown')


if __name__ == '__main__':
    unittest.main()
