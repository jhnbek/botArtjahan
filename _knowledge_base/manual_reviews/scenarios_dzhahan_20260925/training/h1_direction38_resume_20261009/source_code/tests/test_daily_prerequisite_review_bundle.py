"""Run from staging; after installation use the current public ledger."""
from copy import deepcopy
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_compression_review import SCHEMA as COMPRESSION
from knowledge_bot.scenario_rounding_review import SCHEMA as ROUNDING
from knowledge_bot.scenario_reviewed_approach import SCHEMA as APPROACH
from knowledge_bot import scenario_daily_prerequisite_ledger as current

_root = next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
_archive = _root/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/scenario_entry_resume_20261009/source_code/knowledge_bot/scenario_daily_prerequisite_ledger.py'
_previous_spec = importlib.util.spec_from_file_location('knowledge_bot._pre_bundle_ledger', _archive)
baseline = importlib.util.module_from_spec(_previous_spec)
_previous_spec.loader.exec_module(baseline)

_sibling = Path(__file__).with_name('scenario_daily_prerequisite_ledger.py')
if _sibling.exists():
    _spec = importlib.util.spec_from_file_location('knowledge_bot._staged_bundle_ledger', _sibling)
    ledger = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(ledger)
else:
    ledger = current


class DailyPrerequisiteReviewBundleTests(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
            open=100., high=102., low=98., close=101.) for i in range(23)]
        for bar, values in zip(self.bars[-3:], [(110.,111.,106.,107.),
                (107.,108.,103.,104.), (104.,105.,99.,102.)]):
            bar.update(zip(('open','high','low','close'),values))
        self.known = 23*DAY
        self.level = 100.
        self.reviews = self.make_reviews()

    def make_reviews(self, mirror=False):
        side = 'short' if mirror else 'long'
        other = 'long' if mirror else 'short'
        common = dict(confirmed=True, explicit_author_supervision=True,
            market_symbol='TESTUSDT', market_category='linear',
            level=self.level, known_at_ms=self.known,
            source_ref='test_author_source.json', source_sha256='a'*64,
            source_quote='Synthetic source-bound test confirmation')
        rounding = dict(common, schema=ROUNDING, supports_direction=side,
            signal_daily_bar=deepcopy(self.bars[-1]), binding_bar_count=20,
            binding_daily_bars=deepcopy(self.bars[-20:]))
        approach = dict(common, schema=APPROACH, supports_direction=side,
            approach_direction=other, signal_daily_bar=deepcopy(self.bars[-1]))
        compression = dict(common, schema=COMPRESSION, supports_direction=other,
            observation_window=2, observed_daily_bars=deepcopy(self.bars[-2:]))
        return [rounding, approach, compression]

    def bundle(self, children=None):
        return dict(schema=ledger.PREREQUISITE_REVIEWS_SCHEMA,
                    reviews=deepcopy(self.reviews[:2] if children is None else children))

    def args(self, review=None, **kwargs):
        result = dict(daily=self.bars, level=self.level, cutoff=self.known,
            signal_daily_open=self.known-DAY, direction_prerequisite_review=review,
            market_symbol='TESTUSDT', market_category='linear',
            daily_scale_method=ledger.AUTHOR_DAILY_SCALE)
        result.update(kwargs)
        return result

    def call(self, review=None, **kwargs):
        return ledger.build_daily_prerequisite_ledger(**self.args(review,**kwargs))

    def test_two_distinct_premises_added_without_replacing_base_or_each_other(self):
        before = self.call()
        result = self.call(self.bundle())
        facts = {f['prerequisite_id']:f for f in result['facts']}
        self.assertEqual(facts['D1.parabolic_rounding']['direction'],'long')
        self.assertEqual(facts['D1.long_uninterrupted_approach']['direction'],'long')
        self.assertEqual(facts['D1.false_breakout']['direction'],'long')
        self.assertEqual(len([f for f in result['facts'] if f['prerequisite_id']=='D1.long_uninterrupted_approach']),1)
        self.assertTrue(result['automatic_daily_uninterrupted_approach']['registry_vote_applied'])
        self.assertTrue(result['author_rounding_review']['added_distinct_vote'])
        a = count_prerequisites(before['facts'],self.known)
        b = count_prerequisites(result['facts'],self.known)
        self.assertEqual(b['counts']['long'],a['counts']['long']+2)
        self.assertEqual(b['counts']['short'],a['counts']['short'])
        self.assertFalse(b['entry_permission_granted'])

    def test_all_three_distinct_schemas_compose_in_any_order(self):
        expected = self.call(self.bundle(self.reviews))
        self.assertTrue(expected['author_compression_review']['added_distinct_vote'])
        for permutation in itertools.permutations(self.reviews):
            self.assertEqual(self.call(self.bundle(list(permutation))),expected)

    def test_none_and_each_single_keep_exact_previous_result(self):
        for review in [None]+self.reviews:
            with self.subTest(schema=review and review['schema']):
                self.assertEqual(self.call(review),baseline.build_daily_prerequisite_ledger(**self.args(review)))

    def test_singleton_bundle_equals_identical_single_review(self):
        for review in self.reviews:
            with self.subTest(schema=review['schema']):
                self.assertEqual(self.call(self.bundle([review])),self.call(review))

    def test_none_cannot_promote_automatic_approach_or_rounding(self):
        result = self.call()
        self.assertFalse(result['automatic_daily_uninterrupted_approach']['registry_vote_applied'])
        self.assertEqual(result['automatic_daily_uninterrupted_approach']['status'],'withheld_pending_full_context_audit')
        self.assertFalse(any(f['prerequisite_id'] in ('D1.long_uninterrupted_approach','D1.parabolic_rounding') for f in result['facts']))

    def test_empty_nonlist_unknown_or_nested_children_fail_closed(self):
        for children in [[],None,(),{},'review',[None],[[]],[{}],
                [dict(schema='unknown')],[dict(schema=[])],
                [dict(schema=ledger.PREREQUISITE_REVIEWS_SCHEMA,reviews=[self.reviews[0]])],
                [dict(self.reviews[0],reviews=[self.reviews[1]])]]:
            with self.subTest(children=str(children)[:100]),self.assertRaises(ValueError):
                self.call(dict(schema=ledger.PREREQUISITE_REVIEWS_SCHEMA,reviews=children))
        with self.assertRaises(ValueError):
            self.call(dict(schema=ledger.PREREQUISITE_REVIEWS_SCHEMA))
        with self.assertRaises(ValueError):
            self.call(dict(self.bundle(),supports_direction='long'))

    def test_duplicate_same_schema_even_opposite_side_or_new_source_is_rejected(self):
        for child in self.reviews:
            for change in ({},{'supports_direction':'short'},{'source_sha256':'b'*64}):
                with self.subTest(schema=child['schema'],change=change),self.assertRaisesRegex(ValueError,'duplicate_prerequisite'):
                    self.call(self.bundle([child,dict(child,**change)]))

    def test_any_child_corruption_rejects_entire_bundle(self):
        for index in range(3):
            for field,value in [('confirmed',False),('explicit_author_supervision',1),
                    ('market_symbol','OTHER'),('market_category','spot'),('level',100.01),
                    ('known_at_ms',self.known+DAY),('source_sha256','bad'),('source_ref','')]:
                bundle=self.bundle(self.reviews);bundle['reviews'][index][field]=value
                with self.subTest(index=index,field=field),self.assertRaises(ValueError):self.call(bundle)
        for index,field in [(0,'binding_daily_bars'),(1,'signal_daily_bar'),(2,'observed_daily_bars')]:
            bundle=self.bundle(self.reviews)
            binding=bundle['reviews'][index][field]
            (binding[-1] if isinstance(binding,list) else binding)['close']+=.01
            with self.subTest(index=index),self.assertRaises(ValueError):self.call(bundle)

    def test_unclosed_cutoff_and_future_review_never_count(self):
        with self.assertRaisesRegex(ValueError,'closed_signal_D1'):
            self.call(self.bundle(),cutoff=self.known-HOUR)
        for index in range(3):
            bundle=self.bundle(self.reviews);bundle['reviews'][index]['known_at_ms']+=DAY
            with self.subTest(index=index),self.assertRaises(ValueError):self.call(bundle)

    def test_future_daily_poison_does_not_change_frozen_context(self):
        future=dict(open_time_ms=self.known,close_time_ms=self.known+DAY,
                    open=float('nan'),high=-1.,low=9999.,close='bad')
        args=dict(daily=self.bars+[future],cutoff=self.known+HOUR)
        current=self.call(self.bundle());poison=self.call(self.bundle(),**args)
        poison['cutoff_ms']=current['cutoff_ms']
        self.assertEqual(current,poison)

    def test_inputs_and_returned_source_evidence_are_detached(self):
        bundle=self.bundle();before=deepcopy((bundle,self.bars))
        result=self.call(bundle)
        result['author_rounding_review']['fact']['evidence']['review']['binding_daily_bars'][0]['close']=999.
        auto=result['automatic_daily_uninterrupted_approach']['fact']
        auto['evidence']['corroborating_author_review']['evidence']['review']['signal_daily_bar']['close']=999.
        self.assertEqual((bundle,self.bars),before)

    def test_missing_observed_LP_not_bypassed_by_bundle_confirmation(self):
        self.bars[-1]['low']=100.5
        self.reviews=self.make_reviews()
        with self.assertRaisesRegex(ValueError,'requires_observed_false_breakout'):
            self.call(self.bundle())

    def test_mirror_has_distinct_short_premises_and_same_LP_guard(self):
        self.bars=[dict(b,open=200-b['open'],high=200-b['low'],
            low=200-b['high'],close=200-b['close']) for b in self.bars]
        self.reviews=self.make_reviews(mirror=True)
        result=self.call(self.bundle())
        for code in ('D1.parabolic_rounding','D1.long_uninterrupted_approach'):
            self.assertEqual([f['direction'] for f in result['facts'] if f['prerequisite_id']==code],['short'])

    def test_legacy_geometry_dispatch_stays_compatible(self):
        for review in [None]+self.reviews:
            kwargs=self.args(review,daily_scale_method=ledger.LEGACY_DAILY_SCALE)
            self.assertEqual(ledger.build_daily_prerequisite_ledger(**kwargs),baseline.build_daily_prerequisite_ledger(**kwargs))
        a=self.call(self.bundle(),daily_scale_method=ledger.LEGACY_DAILY_SCALE)
        self.assertTrue(a['author_uninterrupted_approach_review_applied'])
        self.assertTrue(a['author_rounding_review']['added_distinct_vote'])

    def test_invalid_historical_single_keeps_error_contract(self):
        for value in [False,[],{'schema':'unknown'}]:
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'invalid_uninterrupted_approach_review_schema'):
                self.call(value)

    def test_real_current_single_reviews_215_262_38_preserve_exact_ledger(self):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        root=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
        training=COLLECTION/'training'
        path=training/'general_chop_minute_audit_20261008/direction_review_inputs.json'
        reviews=json.loads(path.read_text(encoding='utf-8'))
        cases,_,_=load_prepared_cases(COLLECTION)
        for sid in (215,262,38):
            case=next(c for c in cases if c['scenario_id']==sid)
            review=reviews[str(sid)]
            source=root/review['source_ref']
            if not source.is_file():
                source=COLLECTION/review['source_ref']
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),review['source_sha256'])
            args=dict(daily=load_case_history(COLLECTION,case,'daily'),level=case['level'],
                cutoff=case['signal_d1_open_time_ms']+DAY,signal_daily_open=case['signal_d1_open_time_ms'],
                market_symbol=case['market_symbol'],market_category=case['market_category'],
                direction_prerequisite_review=review,daily_scale_method=ledger.AUTHOR_DAILY_SCALE)
            with self.subTest(scenario=sid):
                self.assertEqual(ledger.build_daily_prerequisite_ledger(**args),baseline.build_daily_prerequisite_ledger(**args))
                single=ledger.build_daily_prerequisite_ledger(**args)
                args['direction_prerequisite_review']=self.bundle([review])
                self.assertEqual(ledger.build_daily_prerequisite_ledger(**args),single)

    def test_real_38_bundle_preserves_rounding_and_adds_only_confirmed_approach(self):
        from knowledge_bot.align_scenario_market import COLLECTION
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases
        root=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
        training=COLLECTION/'training'
        source=training/'scenario_entry_resume_20261009/approach38/direction_review_inputs.json'
        review=json.loads(source.read_text(encoding='utf-8'))['38']
        old=json.loads((training/'general_chop_minute_audit_20261008/direction_review_inputs.json').read_text(encoding='utf-8'))['38']
        accumulation=json.loads((training/'general_chop_minute_audit_20261008/accumulation_review_inputs.json').read_text(encoding='utf-8'))['38']
        self.assertEqual(review['reviews'][0],old)
        for child in review['reviews']+[accumulation]:
            self.assertEqual(hashlib.sha256((root/child['source_ref']).read_bytes()).hexdigest(),child['source_sha256'])
        cases,_,_=load_prepared_cases(COLLECTION)
        case=next(c for c in cases if c['scenario_id']==38)
        args=dict(daily=load_case_history(COLLECTION,case,'daily'),level=case['level'],
            cutoff=case['signal_d1_open_time_ms']+DAY,signal_daily_open=case['signal_d1_open_time_ms'],
            market_symbol=case['market_symbol'],market_category=case['market_category'],
            intraday_accumulation_review=accumulation,daily_scale_method=ledger.AUTHOR_DAILY_SCALE)
        before=ledger.build_daily_prerequisite_ledger(**args,direction_prerequisite_review=old)
        after=ledger.build_daily_prerequisite_ledger(**args,direction_prerequisite_review=review)
        self.assertEqual(after['author_rounding_review'],before['author_rounding_review'])
        self.assertEqual(after['compression'],before['compression'])
        self.assertEqual(after['close_at_extreme'],before['close_at_extreme'])
        self.assertTrue(after['close_at_extreme']['paranormal'])
        self.assertTrue(after['close_at_extreme']['intraday_accumulation_confirmed'])
        self.assertFalse(any(f['prerequisite_id']=='D1.paranormal_approach' for f in after['facts']))
        self.assertEqual(count_prerequisites(before['facts'],args['cutoff'])['counts'],{'long':2,'short':1})
        self.assertEqual(count_prerequisites(after['facts'],args['cutoff'])['counts'],{'long':2,'short':2})
        extra=[f for f in after['facts'] if f['prerequisite_id']=='D1.long_uninterrupted_approach']
        self.assertEqual(len(extra),1)
        self.assertEqual(extra[0]['direction'],'short')
        self.assertTrue(after['automatic_daily_uninterrupted_approach']['registry_vote_applied'])


if __name__=='__main__':
    unittest.main()
