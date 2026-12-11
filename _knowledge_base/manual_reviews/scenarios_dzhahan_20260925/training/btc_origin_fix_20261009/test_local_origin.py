"""Independent causal tests of the isolated local-origin experiment."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import importlib
import importlib.util
import json
import sys
import unittest

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
PACKAGE = '_btc_origin_independent_review'
if PACKAGE not in sys.modules:
    spec = importlib.util.spec_from_file_location(PACKAGE, OUT/'candidate/__init__.py',
        submodule_search_locations=[str(OUT/'candidate')])
    package = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE] = package
    spec.loader.exec_module(package)
discovery = importlib.import_module(PACKAGE+'.engine.level_discovery')
structure = importlib.import_module(PACKAGE+'.engine.level_structure')
history = importlib.import_module(PACKAGE+'.engine.level_history')
Bar = discovery.Bar
DAY = 86400000
ORIGIN = 60


def synthetic(*, mirror=False, lp_at_threshold=False, outside_close=False):
    bars=[]
    for i in range(40):
        bars.append(Bar((100+i)*DAY,120.,122.,118.,120.,0.))
    # A genuine older wider-range low; no manufactured context flags.
    bars[20] = Bar(bars[20].open_time,120.,122.,80.,120.,0.)
    previous=128.5
    for i in range(40,60):
        close=128.-.5*(i-40)
        bars.append(Bar((100+i)*DAY,previous,previous+2.,close-2.,close,0.))
        previous=close
    bars.append(Bar((100+ORIGIN)*DAY,118.5,119.,100.,103.,0.))
    # Prior author ATR=4.5; ordinary reversal threshold=100+2.5*4.5=111.25.
    following=[(103.,106.,102.,105.),(105.,107.,104.,106.),
               (106.,109.,105.,108.),(108.,112.,107.,111.249),
               (111.249,112.5,110.,111.25)]
    if lp_at_threshold:
        following[2]=(106.,114.,99.,113.)
        following[3]=(113.,114.,109.,110.)
        following[4]=(110.,113.,109.,112.)
    if outside_close:
        following[2]=(106.,107.,99.,99.99)
        following[3]=(99.99,116.,99.,115.)
        following[4]=(115.,116.,113.,114.)
    for j,(o,h,l,c) in enumerate(following,ORIGIN+1):
        bars.append(Bar((100+j)*DAY,o,h,l,c,0.))
    if mirror:
        bars=[Bar(b.open_time,300-b.open,300-b.low,300-b.high,300-b.close,0.) for b in bars]
    return bars


def anchor(bars, kind):
    return discovery.inflection_anchors(bars,discovery.DiscoveryParams()).get((ORIGIN,kind))


class LocalOriginTests(unittest.TestCase):
    def test_real_geometry_is_local_in_both_directions(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored)
                atr=discovery.atr_at(bars,ORIGIN)
                self.assertAlmostEqual(atr,4.5)
                context=discovery.inflection_context(bars,ORIGIN,kind,atr,discovery.DiscoveryParams())
                self.assertFalse(context['eligible'])
                self.assertEqual(context['reason'],'local_move_in_broader_range')
                result=anchor(bars,kind)
                self.assertIsNotNone(result)
                self.assertEqual(result['eligibility_path'],'independent_held_local_reversal')
                self.assertFalse(result['context']['eligible'])

    def test_closed_threshold_is_required_and_metadata_is_causal(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored)
                self.assertIsNone(anchor(bars[:-1],kind))
                result=anchor(bars,kind)
                self.assertEqual(result['confirmation_index'],65)
                self.assertEqual(result['available_after_close_index'],65)
                self.assertEqual(result['confirmation_time'],discovery.bar_time(bars[65]))
                self.assertNotIn('confirmed_historical_boundary',result['context']['reason'])

    def test_overshooting_LP_cannot_be_reversal_confirmation_or_hold_vote(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored,lp_at_threshold=True)
                # Bar63 closes farther than2.5ATR but pierces the old boundary.
                self.assertIsNone(anchor(bars[:64],kind))
                self.assertIsNone(anchor(bars[:65],kind))
                result=anchor(bars,kind)
                self.assertEqual(result['confirmation_index'],65)
                self.assertNotIn(63,[x['index'] for x in result['held_retests']])
                price=100. if kind=='L' else 200.
                events=structure.level_events(bars,price)
                lp=[e for e in events if e['index']==63 and e['kind']==kind]
                self.assertTrue(lp)
                self.assertTrue(all(e['entry_context_only'] and not e['confirms_level'] for e in lp))

    def test_outside_close_kills_local_origin_even_if_next_bar_returns(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored,outside_close=True)
                self.assertIsNone(anchor(bars,kind))
                self.assertIsNone(anchor(bars[:65],kind))

    def test_exact_boundary_close_is_not_an_outside_close(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored)
                b=bars[63]
                if kind=='L':bars[63]=Bar(b.open_time,106.,107.,100.,100.,0.)
                else:bars[63]=Bar(b.open_time,194.,200.,193.,200.,0.)
                self.assertIsNotNone(anchor(bars,kind))

    def test_future_data_is_not_needed_for_the_confirmation_prefix(self):
        for mirrored,kind in [(False,'L'),(True,'H')]:
            with self.subTest(kind=kind):
                bars=synthetic(mirror=mirrored)
                confirmed=anchor(bars,kind)
                extended=deepcopy(bars)
                last=extended[-1]
                for j in range(1,6):
                    extended.append(Bar(last.open_time+j*DAY,last.close,last.close+1,last.close-1,last.close,0.))
                after=anchor(extended,kind)
                for key in ('price','confirmation_index','confirmation_time','atr_at_bsu','eligibility_path','available_after_close_index'):
                    self.assertEqual(confirmed[key],after[key],key)

    def test_BTC1074326_prefix_retains_original_boundary_and_excludes_LPs(self):
        t=OUT.parent
        source=t/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        frozen=json.loads((t/'btc_levels_resume_20261009/candidate/PN_snapshot.json').read_text('utf-8'))
        rows=json.loads(source.read_text('utf-8'))['bars']
        full=[Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.)
              for r in rows if r['open_time_ms']+DAY<=frozen['as_of_ms']]
        bars,window=history.daily_level_history(full,interval='1d',as_of_ms=frozen['as_of_ms'])
        origin=next(i for i,b in enumerate(bars) if b.low==107432.6)
        hit=next(i for i,b in enumerate(bars) if b.close==116748.9)
        p=discovery.DiscoveryParams()
        self.assertAlmostEqual(discovery.atr_at(bars,origin),3595.5)
        self.assertNotIn((origin,'L'),discovery.inflection_anchors(bars[:hit],p))
        result=discovery.inflection_anchors(bars[:hit+1],p)[origin,'L']
        self.assertEqual(result['confirmation_index'],hit)
        self.assertEqual(result['price'],107432.6)
        self.assertEqual(result['eligibility_path'],'independent_held_local_reversal')
        self.assertEqual(result['confirmation_time'],'2025-09-16T00:00:00+00:00')
        self.assertEqual(result['available_after_close_index'],hit)
        self.assertFalse(result['context']['eligible'])
        self.assertFalse(any(e['index'] in (origin+1,origin+3) for e in result['held_retests']))
        for j in (origin+1,origin+3):
            self.assertGreater(bars[j].close,107432.6)
            self.assertLess(bars[j].low,107432.6)
        # The inherited exception is explicit evidence, not an assertion that
        # this particular approach meets the regular efficiency threshold.
        self.assertLess(result['efficiency'],p.inflection_min_efficiency)
        self.assertTrue(result['efficiency_exception'])
        self.assertEqual(result['efficiency_exception_reason'],'historical_mirror')
        self.assertEqual(result['mirror_confirmation']['time'],'2025-05-20T00:00:00+00:00')
        self.assertLess(result['mirror_confirmation']['index'],origin)


if __name__=='__main__':
    unittest.main(verbosity=2)
