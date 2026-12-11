from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from knowledge_bot.prepare_market_training import DAY
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites

# The same test runs from staging before installation and from tests afterward.
_sibling = Path(__file__).with_name('scenario_rounding_review.py')
if _sibling.exists():
    _spec = importlib.util.spec_from_file_location('knowledge_bot._staged_rounding_review', _sibling)
    _module = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_module)
    SCHEMA, reviewed_rounding_fact = _module.SCHEMA, _module.reviewed_rounding_fact
else:
    from knowledge_bot.scenario_rounding_review import SCHEMA, reviewed_rounding_fact


class RoundingReviewTests(unittest.TestCase):
    def setUp(self):
        self.bars = [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
            open=90.+i*.1, high=95.+i*.1, low=85.+i*.1, close=92.+i*.1)
            for i in range(25)]
        self.known = 25*DAY
        self.review = dict(schema=SCHEMA, confirmed=True,
            explicit_author_supervision=True, supports_direction='long',
            market_symbol='TESTUSDT', market_category='linear', level=100.,
            known_at_ms=self.known, signal_daily_bar=deepcopy(self.bars[-1]),
            binding_bar_count=20, binding_daily_bars=deepcopy(self.bars[-20:]),
            source_ref='author_context.json', source_sha256='a'*64,
            source_quote='Rounding toward the long breakout')

    def call(self, **kwargs):
        args=dict(review=self.review, bars=self.bars, level=100.,
            signal_daily_open=self.known-DAY, cutoff=self.known,
            market_symbol='TESTUSDT', market_category='linear')
        args.update(kwargs)
        return reviewed_rounding_fact(**args)

    def test_none_does_not_detect_shape_or_grant_entry(self):
        self.assertIsNone(self.call(review=None))
        fact=self.call()
        self.assertEqual(fact['prerequisite_id'],'D1.parabolic_rounding')
        self.assertFalse(fact['evidence']['automatic_rounding_detector_implemented'])
        self.assertTrue(fact['evidence']['confirmation_does_not_grant_entry'])
        self.assertNotIn('action',fact)

    def test_rounding_and_compression_distinct_duplicate_rounding_once(self):
        fact=self.call()
        compression=dict(prerequisite_id='D1.compression',direction='long',
            known_at_ms=self.known,confirmed=True)
        result=count_prerequisites([compression,fact,deepcopy(fact)],self.known)
        self.assertEqual(result['counts'],{'long':2,'short':0})
        self.assertEqual(result['duplicate_facts_not_counted'],1)
        self.assertFalse(result['entry_permission_granted'])

    def test_mirror_has_one_short_premise(self):
        for bar in self.bars:
            bar.update(open=200-bar['open'],high=200-bar['low'],
                       low=200-bar['high'],close=200-bar['close'])
        self.review.update(supports_direction='short',
            signal_daily_bar=deepcopy(self.bars[-1]),binding_daily_bars=deepcopy(self.bars[-20:]))
        self.assertEqual(self.call()['direction'],'short')

    def test_future_wrong_known_reused_market_or_level_rejected(self):
        for args in [dict(cutoff=self.known-1),dict(cutoff=True),
            dict(signal_daily_open=self.known),dict(market_symbol='OTHER'),
            dict(market_category='spot'),dict(market_symbol=None),dict(level=100.00000001)]:
            with self.subTest(args=args),self.assertRaises(ValueError):self.call(**args)
        future=dict(open_time_ms=self.known,close_time_ms=self.known+DAY,
                    open=float('nan'),high=-1,low=-2,close=float('nan'))
        with self.assertRaisesRegex(ValueError,'closed_prefix'):
            self.call(bars=self.bars+[future])
        for value in (self.known+DAY,self.known-1,True):
            review=deepcopy(self.review);review['known_at_ms']=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.call(review=review)

    def test_every_bound_bar_and_signal_identity_must_match(self):
        for i in range(20):
            review=deepcopy(self.review);review['binding_daily_bars'][i]['close']+=.01
            with self.subTest(i=i),self.assertRaisesRegex(ValueError,'OHLC_mismatch'):
                self.call(review=review)
        review=deepcopy(self.review);review['signal_daily_bar']['close']+=.01
        with self.assertRaisesRegex(ValueError,'signal_D1_OHLC_mismatch'):self.call(review=review)
        review=deepcopy(self.review);review['binding_daily_bars'][0]['open_time_ms']+=DAY
        with self.assertRaises(ValueError):self.call(review=review)
        with self.assertRaises(ValueError):self.call(bars=self.bars[-19:])

    def test_malformed_source_supervision_and_numbers_fail_closed(self):
        for key,value in [('schema','wrong'),('confirmed',1),('explicit_author_supervision',False),
            ('supports_direction','flat'),('source_ref',' '),('source_quote',''),
            ('source_sha256','x'*64),('source_sha256','a'*63),('source_sha256','a'*64+'\n'),
            ('binding_bar_count',True),('binding_bar_count',19),('level',float('nan')),
            ('level',10**400),('binding_daily_bars',None),('signal_daily_bar',None)]:
            review=deepcopy(self.review);review[key]=value
            with self.subTest(key=key,value=str(value)[:30]),self.assertRaises(ValueError):
                self.call(review=review)
        for value in [float('nan'),float('inf'),True,'92',-1.,10**400]:
            bars=deepcopy(self.bars);bars[-1]['close']=value
            with self.subTest(value=str(value)[:30]),self.assertRaises(ValueError):self.call(bars=bars)

    def test_inputs_immutable_and_older_unbound_history_allowed(self):
        before=deepcopy((self.review,self.bars));fact=self.call()
        fact['evidence']['review']['binding_daily_bars'][0]['close']=999
        self.assertEqual(before,(self.review,self.bars))
        self.assertEqual(self.call(bars=self.bars[-20:]),self.call())

    def test_real_source_binding_and_quote_do_not_assert_PN_or_actions(self):
        root=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
        source=root/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/general_chop_minute_audit_20261008/author_rounding38_context.json'
        data=json.loads(source.read_text('utf-8'));binding=data['proposed_review_binding']
        review={**deepcopy(binding),'schema':SCHEMA,'confirmed':True,
            'explicit_author_supervision':True,'supports_direction':'long',
            'source_ref':source.relative_to(root).as_posix(),
            'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'source_quote':data['original_image']['quote']}
        fact=reviewed_rounding_fact(review,binding['binding_daily_bars'],binding['level'],
            binding['signal_daily_bar']['open_time_ms'],binding['known_at_ms'],
            market_symbol=binding['market_symbol'],market_category=binding['market_category'])
        self.assertEqual(fact['direction'],'long')
        self.assertEqual(fact['prerequisite_id'],'D1.parabolic_rounding')
        self.assertNotIn('paranormal',fact)


if __name__=='__main__':
    unittest.main()
