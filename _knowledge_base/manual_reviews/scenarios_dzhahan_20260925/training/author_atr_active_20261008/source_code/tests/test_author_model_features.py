from contextlib import ExitStack
from copy import deepcopy
import math
import unittest
from unittest.mock import patch

from knowledge_bot import scenario_author_model_features as features
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr


def bars(n, interval, end, *, center=100., step=0., width=2., body=.4):
    result = []
    for i in range(n):
        middle = center + i*step
        result.append(dict(open_time_ms=end-(n-i)*interval,
                           close_time_ms=end-(n-1-i)*interval,
                           open=middle-body/2, high=middle+width/2,
                           low=middle-width/2, close=middle+body/2))
    return result


def fixture():
    signal = 131*DAY
    cutoff = signal+DAY+5*HOUR
    return (bars(32, DAY, signal+DAY), bars(48, HOUR, cutoff), cutoff, signal)


def scale(rows, multiplier):
    return [{**b, **{k: b[k]*multiplier for k in ('open','high','low','close')}} for b in rows]


def mirror(rows, level):
    return [{**b, 'open':2*level-b['open'], 'close':2*level-b['close'],
             'high':2*level-b['low'], 'low':2*level-b['high']} for b in rows]


class AuthorModelFeaturesTests(unittest.TestCase):
    def assertFeaturesAlmostEqual(self, left, right):
        self.assertEqual(tuple(left), tuple(right))
        for name in left:
            self.assertAlmostEqual(left[name], right[name], places=9, msg=name)

    def test_names_are_versioned_and_exactly_rename_old_TR_descriptors(self):
        from knowledge_bot.train_market_context_direction import FEATURE_NAMES as old_context
        from knowledge_bot.whole_approach_pipeline import FEATURE_NAMES as old_entry
        rename = lambda name: name[:-3]+'_atr' if name.endswith('_tr') else name
        self.assertEqual(features.CONTEXT_FEATURE_NAMES, tuple(map(rename,old_context)))
        self.assertEqual(features.ENTRY_FEATURE_NAMES, tuple(map(rename,old_entry)))
        self.assertEqual(len(features.CONTEXT_FEATURE_NAMES),48)
        self.assertEqual(len(features.ENTRY_FEATURE_NAMES),59)
        self.assertFalse(any(n.endswith('_tr') for n in features.CONTEXT_FEATURE_NAMES+features.ENTRY_FEATURE_NAMES))

    def test_literal_context_scalars_use_prior_ATR_and_ignore_subject_range(self):
        daily, hourly, cutoff, signal = fixture()
        daily[-1].update(open=109.,high=113.,low=108.,close=112.)
        f,timing = features.context_features(daily,hourly,110.,cutoff,signal)
        self.assertEqual(tuple(f),features.CONTEXT_FEATURE_NAMES)
        self.assertAlmostEqual(f['d1_long_close_from_level_atr'],1.)
        self.assertAlmostEqual(f['d1_long_impulse_body_atr'],1.5)
        self.assertAlmostEqual(f['d1_long_rejection_wick_atr'],.5)
        self.assertAlmostEqual(f['d1_long_trend_8_atr'],5.9)
        self.assertAlmostEqual(f['d1_long_close_hold_fraction_3'],1/3)
        self.assertEqual(f['d1_long_approach_fraction_4'],.75)
        self.assertEqual(f['d1_long_approach_progress_4_atr'],0.)
        self.assertAlmostEqual(f['d1_range_contraction_3_atr'],-.5)
        self.assertEqual(timing,dict(daily_close_time_ms=signal+DAY,hourly_close_time_ms=cutoff))
        daily[-1]['high']=500.
        altered,_=features.context_features(daily,hourly,110.,cutoff,signal)
        self.assertEqual(altered['d1_long_close_from_level_atr'],f['d1_long_close_from_level_atr'])
        self.assertEqual(altered['d1_long_impulse_body_atr'],f['d1_long_impulse_body_atr'])

    def test_literal_entry_uses_ranges_not_true_range_gap_and_prior_subject_scale(self):
        _,_,cutoff,signal=fixture()
        hourly=bars(40,HOUR,cutoff,step=3.)
        f,audit=features.entry_features(hourly,216.,cutoff,signal+DAY,'long')
        self.assertEqual(tuple(f),features.ENTRY_FEATURE_NAMES)
        expected=dict(bar_0_open_from_level_atr=.4,bar_0_high_from_level_atr=1.,
            bar_0_low_from_level_atr=0.,bar_0_close_from_level_atr=.6,
            signal_body_atr=.2,signal_range_atr=1.,signal_upper_wick_atr=.4,
            signal_lower_wick_atr=.4,prior_close_change_3_atr=4.5,
            # Preserve the existing descriptor's endpoints[-2] and[-9]:7 gaps.
            prior_close_change_8_atr=10.5,prior_mean_body_5_atr=.2,
            prior_mean_range_5_atr=1.,prior_range_contraction=1.,prior_wick_touch_fraction=0.)
        for name,value in expected.items():self.assertAlmostEqual(f[name],value,msg=name)
        self.assertEqual(audit['base_scale']['value'],2.)
        self.assertEqual(audit['base_scale']['as_of_close_time_ms'],cutoff-HOUR)
        self.assertEqual(audit['base_scale_frozen_before_subject_open_ms'],cutoff-HOUR)
        self.assertLess(max(audit['base_scale']['source_history_open_times_ms']),cutoff-HOUR)
        hourly[-1]['high']+=100
        altered,other=features.entry_features(hourly,216.,cutoff,signal+DAY,'long')
        self.assertEqual(other['base_scale'],audit['base_scale'])
        self.assertEqual(altered['bar_0_close_from_level_atr'],f['bar_0_close_from_level_atr'])

    def test_entry_wick_touch_retains_point08_author_ATR_observation(self):
        _,_,cutoff,signal=fixture()
        hourly=bars(40,HOUR,cutoff,center=100.)
        # All eight previous highs101 are within0.16 of101.1; ATR is exactly2.
        f,_=features.entry_features(hourly,101.1,cutoff,signal+DAY,'long')
        self.assertEqual(f['prior_wick_touch_fraction'],1.)
        f,_=features.entry_features(hourly,101.3,cutoff,signal+DAY,'long')
        self.assertEqual(f['prior_wick_touch_fraction'],0.)

    def test_price_unit_scaling_keeps_all_numerical_descriptors(self):
        daily,hourly,cutoff,signal=fixture()
        daily=bars(32,DAY,signal+DAY,center=100,step=.35)
        hourly=bars(48,HOUR,cutoff,center=100,step=.2)
        baseline,_=features.context_features(daily,hourly,110.,cutoff,signal)
        entry,_=features.entry_features(hourly,110.,cutoff,signal+DAY,'long')
        for multiplier in (1e-6,1e6):
            value,_=features.context_features(scale(daily,multiplier),scale(hourly,multiplier),110.*multiplier,cutoff,signal)
            other,_=features.entry_features(scale(hourly,multiplier),110.*multiplier,cutoff,signal+DAY,'long')
            self.assertFeaturesAlmostEqual(baseline,value)
            self.assertFeaturesAlmostEqual(entry,other)

    def test_context_mirror_swaps_sides_and_entry_canonicalization_matches(self):
        daily,hourly,cutoff,signal=fixture()
        daily=bars(32,DAY,signal+DAY,center=100,step=.35)
        hourly=bars(48,HOUR,cutoff,center=100,step=.2)
        original,_=features.context_features(daily,hourly,110.,cutoff,signal)
        inverse,_=features.context_features(mirror(daily,110.),mirror(hourly,110.),110.,cutoff,signal)
        for name,value in original.items():
            other=name.replace('_long_','_short_') if '_long_' in name else name.replace('_short_','_long_')
            self.assertAlmostEqual(value,inverse[other],places=10,msg=name)
        long,_=features.entry_features(hourly,110.,cutoff,signal+DAY,'long')
        short,_=features.entry_features(mirror(hourly,110.),110.,cutoff,signal+DAY,'short')
        self.assertFeaturesAlmostEqual(long,short)

    def test_lp_exact_price_boundary_on_both_timeframes_and_sides(self):
        daily,hourly,cutoff,signal=fixture()
        for tf in ('d1','h1'):
            for side in ('long','short'):
                for depth,expected in ((.00029,0.),(.0003,1.),(.00031,1.)):
                    d=bars(32,DAY,signal+DAY,center=104.)
                    h=bars(48,HOUR,cutoff,center=104.)
                    target=d if tf=='d1' else h
                    target[-1].update(open=101.,high=102.,low=100.*(1-depth),close=101.2)
                    if side=='short':
                        if tf=='d1':d=mirror(d,100.)
                        else:h=mirror(h,100.)
                    f,_=features.context_features(d,h,100.,cutoff,signal)
                    self.assertEqual(f[f'{tf}_{side}_false_breakout_one_bar'],expected)

    def test_adjacent_sweeps_chop_and_two_bar_body_return_are_retained(self):
        daily,hourly,cutoff,signal=fixture()
        daily=bars(32,DAY,signal+DAY,center=104.)
        for b in daily[-2:]:b.update(open=101.,high=102.,low=99.96,close=101.2)
        f,_=features.context_features(daily,hourly,100.,cutoff,signal)
        self.assertEqual(f['d1_current_chop'],1.)
        self.assertEqual(f['d1_long_false_breakout_one_bar'],0.)
        daily[-2].update(open=101.,high=102.,low=99.98,close=99.99)
        daily[-1].update(open=99.99,high=101.2,low=99.985,close=101.)
        f,_=features.context_features(daily,hourly,100.,cutoff,signal)
        self.assertEqual(f['d1_long_false_breakout_two_bar'],1.)

    def test_future_ohlc_poison_is_excluded_and_inputs_are_not_modified(self):
        daily,hourly,cutoff,signal=fixture()
        original=deepcopy((daily,hourly))
        ctx=features.context_features(daily,hourly,110.,cutoff,signal)
        ent=features.entry_features(hourly,110.,cutoff,signal+DAY,'long')
        poison_d=daily+[dict(close_time_ms=signal+2*DAY,open=float('nan'))]
        poison_h=hourly+[dict(close_time_ms=cutoff+HOUR,open=-1)]
        self.assertEqual(features.context_features(poison_d,poison_h,110.,cutoff,signal),ctx)
        self.assertEqual(features.entry_features(poison_h,110.,cutoff,signal+DAY,'long'),ent)
        self.assertEqual((daily,hourly),original)

    def test_D1_model_context_advances_at_next_day_even_with_original_signal(self):
        daily,hourly,cutoff,signal=fixture()
        before,t0=features.context_features(daily,hourly,110.,cutoff,signal)
        daily.append(dict(open_time_ms=signal+DAY,close_time_ms=signal+2*DAY,
                          open=100.2,high=113.,low=99.,close=112.))
        hourly=bars(72,HOUR,cutoff+DAY)
        after,t1=features.context_features(daily,hourly,110.,cutoff+DAY,signal)
        self.assertEqual(t1['daily_close_time_ms'],t0['daily_close_time_ms']+DAY)
        self.assertNotEqual(after['d1_long_close_from_level_atr'],before['d1_long_close_from_level_atr'])

    def test_legacy_TR_extractors_are_not_called(self):
        daily,hourly,cutoff,signal=fixture()
        targets=('knowledge_bot.scenario_prerequisites.analyze_prerequisites',
                 'knowledge_bot.scenario_prerequisites._prior_scales',
                 'knowledge_bot.scenario_prerequisites.prerequisite_features_from_ohlc',
                 'knowledge_bot.scenario_image_features.features_from_ohlc',
                 'knowledge_bot.scenario_model.features_for_entry',
                 'knowledge_bot.whole_approach_pipeline.entry_features',
                 'knowledge_bot.train_market_context_direction.context_features')
        with ExitStack() as stack:
            for target in targets:stack.enter_context(patch(target,side_effect=AssertionError('legacy numerical extractor called')))
            features.context_features(daily,hourly,110.,cutoff,signal)
            features.entry_features(hourly,110.,cutoff,signal+DAY,'short')

    def test_short_ATR_is_calculated_on_original_positive_market_prices(self):
        _,hourly,cutoff,signal=fixture()
        with patch.object(features,'closed_author_atr',wraps=closed_author_atr) as calculate:
            _,audit=features.entry_features(hourly,110.,cutoff,signal+DAY,'short')
        self.assertEqual(calculate.call_count,1)
        used=calculate.call_args.args[0]
        self.assertTrue(all(b[k]>0 for b in used for k in ('open','high','low','close')))
        self.assertTrue(audit['canonicalization_after_positive_market_ATR'])

    def test_invalid_boundaries_prices_and_warmup_refuse_without_fallback(self):
        daily,hourly,cutoff,signal=fixture()
        for bad in (True,0,-1,float('nan'),float('inf'),'110'):
            with self.assertRaises(ValueError):features.context_features(daily,hourly,bad,cutoff,signal)
            with self.assertRaises(ValueError):features.entry_features(hourly,bad,cutoff,signal+DAY,'long')
        for at,sig in ((cutoff+1,signal),(cutoff,signal+HOUR),(signal,signal)):
            with self.assertRaises(ValueError):features.context_features(daily,hourly,110.,at,sig)
        for at,closed in ((cutoff+1,signal+DAY),(cutoff,cutoff+HOUR)):
            with self.assertRaises(ValueError):features.entry_features(hourly,110.,at,closed,'long')
        with self.assertRaises(ValueError):features.entry_features(hourly[-15:],110.,cutoff,signal+DAY,'long')
        broken=deepcopy(hourly);broken[-1]['high']=float('nan')
        with self.assertRaises(ValueError):features.entry_features(broken,110.,cutoff,signal+DAY,'long')
        zero=deepcopy(daily)
        zero[-3].update(open=100.,high=100.,low=100.,close=100.)
        with self.assertRaisesRegex(ValueError,'zero_range'):
            features.context_features(zero,hourly,110.,cutoff,signal)

    def test_no_scenario_identity_label_or_review_is_an_input(self):
        daily,hourly,cutoff,signal=fixture()
        for name in ('scenario_id','label','direction_prerequisite_review','author_direction'):
            with self.assertRaises(TypeError):
                features.context_features(daily,hourly,110.,cutoff,signal,**{name:1})
            with self.assertRaises(TypeError):
                features.entry_features(hourly,110.,cutoff,signal+DAY,'long',**{name:1})


if __name__ == '__main__':
    unittest.main()
