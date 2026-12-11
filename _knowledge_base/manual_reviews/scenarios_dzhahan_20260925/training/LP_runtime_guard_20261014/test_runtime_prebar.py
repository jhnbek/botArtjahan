"""Independent LP prebar contracts for the isolated candidate, not root imports."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import hashlib
import importlib
import importlib.util
import io
import json
import sys
import unittest

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE / 'candidate_runtime'
NAME = '_independent_LP_runtime_candidate'
spec = importlib.util.spec_from_file_location(
    NAME, CANDIDATE / '__init__.py', submodule_search_locations=[str(CANDIDATE)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
context = importlib.import_module(NAME + '.false_breakout_context')
structure = importlib.import_module(NAME + '.level_structure')
geometry = importlib.import_module(NAME + '.scenario_author_daily_geometry')
hourly = importlib.import_module(NAME + '.scenario_hourly_false_breakout')
detector = importlib.import_module(NAME + '.detector_prototype')
HOUR = 3_600_000
LEVEL = 100.
CLEAN = (100.5, 101., 100.2, 100.6)
LP1 = (100.5, 100.8, 99.8, 100.6)
FIRST = (100.5, 100.7, 99.7, 99.8)
RETURN = (99.8, 100.8, 99.7, 100.5)


def bars(rows, mirror=False):
    result = []
    for i, row in enumerate(rows):
        o, h, low, c = row
        if mirror:
            o, h, low, c = 200-o, 200-low, 200-h, 200-c
        result.append(SimpleNamespace(open_time=i*HOUR, open=o, high=h, low=low, close=c))
    return result


def rows(observed):
    return [dict(open_time_ms=b.open_time, close_time_ms=b.open_time+HOUR,
                 open=b.open, high=b.high, low=b.low, close=b.close) for b in observed]


def events(observed):
    params = SimpleNamespace(**vars(structure.StructureParams()),
        wick_piercing_classifier=context.level_piercing_confirmed)
    return structure.level_events(observed, LEVEL, params, [1.]*len(observed))


def lp_events(observed):
    return [e for e in events(observed) if e['role'].startswith('false_breakout')]


def advisor(observed, direction):
    candles = [dict(time=datetime.fromtimestamp(b.open_time/1000, timezone.utc).isoformat(),
                    open=b.open, high=b.high, low=b.low, close=b.close) for b in observed]
    output = detector.detect_false_breakout_reversal(dict(
        direction=direction, timeframe='1h', level_price=LEVEL, atr=1.,
        candles=candles, sharp_approach=True, no_consolidation_at_level=True,
        strong_return=True, level_valid=True), 'TESTUSDT')
    return output, candles


def legacy_module(name):
    sys.path.insert(0, str(CANDIDATE))
    result = importlib.import_module(name)
    assert Path(result.__file__).resolve().is_relative_to(CANDIDATE.resolve())
    return result


class RuntimePrebarTests(unittest.TestCase):
    def test_imports_are_candidate_files(self):
        for module in [context, structure, geometry, hourly, detector]:
            self.assertTrue(Path(module.__file__).resolve().is_relative_to(CANDIDATE.resolve()))

    def test_clean_prebar_allows_LP1_both_directions(self):
        for mirror, side in [(False, 'L'), (True, 'H')]:
            with self.subTest(side=side):
                found = lp_events(bars([CLEAN, LP1], mirror))
                self.assertEqual([(e['role'], e['kind'], e['known_index']) for e in found],
                                 [('false_breakout', side, 1)])

    def test_clean_prebar_allows_LP2_only_at_return_close(self):
        for mirror, side in [(False, 'L'), (True, 'H')]:
            with self.subTest(side=side):
                observed = bars([CLEAN, FIRST, RETURN], mirror)
                self.assertEqual(lp_events(observed[:2]), [])
                found = lp_events(observed)
                self.assertEqual([(e['role'], e['kind'], e['indices'], e['known_index']) for e in found],
                                 [('false_breakout_two_bar', side, [1, 2], 2)])

    def test_missing_prebar_cannot_authorize_either_pattern(self):
        for mirror in [False, True]:
            for pattern in [[LP1], [FIRST, RETURN]]:
                with self.subTest(mirror=mirror, bars=len(pattern)):
                    self.assertEqual(lp_events(bars(pattern, mirror)), [])

    def test_crossing_prebar_blocks_LP1_and_LP2(self):
        for mirror, side in [(False, 'L'), (True, 'H')]:
            for pattern in [[LP1], [FIRST, RETURN]]:
                with self.subTest(side=side, bars=len(pattern)):
                    observed = bars([CLEAN, LP1, *pattern], mirror)
                    found = [e for e in events(observed) if e['index'] >= 2 and e['kind'] == side]
                    self.assertFalse(any(e['role'].startswith('false_breakout') for e in found))
                    self.assertEqual(found[0]['role'], 'chop')
                    self.assertFalse(found[0]['confirms_level'])

    def test_exact_touch_and_luft_prebar_are_not_crossings(self):
        for mirror in [False, True]:
            for low, allowed in [(100., True), (99.974, True), (99.97, False), (99.969, False)]:
                with self.subTest(mirror=mirror, low=low):
                    observed = bars([CLEAN, (100.5, 100.8, low, 100.6), LP1], mirror)
                    self.assertEqual(context.spans_level(observed[-2], LEVEL), not allowed)
                    self.assertEqual(context.separated_prebar(observed, 2, LEVEL), allowed)
                    self.assertEqual(any(e['index'] == 2 for e in lp_events(observed)), allowed)

    def test_adjacent_touch_and_luft_remain_contacts(self):
        for mirror, side in [(False, 'L'), (True, 'H')]:
            for low in [100., 99.974]:
                with self.subTest(side=side, low=low):
                    observed = bars([CLEAN, (100.5, 100.8, low, 100.6),
                                     (100.5, 100.8, low, 100.6)], mirror)
                    found = [e for e in events(observed) if e['index'] in [1, 2] and e['kind'] == side]
                    self.assertEqual(len(found), 2)
                    self.assertTrue(all(e['confirms_level'] and e['role'] != 'chop' for e in found))

    def test_one_noncrossing_bar_resets_after_chop(self):
        for mirror in [False, True]:
            observed = bars([CLEAN, LP1, LP1, CLEAN, LP1], mirror)
            found = [e for e in lp_events(observed) if e['index'] == 4]
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]['role'], 'false_breakout')

    def test_prior_origin_crossing_prebar_is_chop_not_LP(self):
        origin_api = legacy_module('level_origin_context')
        for mirror, side in [(False, 'L'), (True, 'H')]:
            observed = bars([CLEAN, CLEAN, LP1, FIRST, RETURN], mirror)
            origin = dict(index=0, known_index=0, kind=side, price=LEVEL,
                          atr=1., time=structure.time_of(observed[0]))
            _, found = origin_api.prior_origin_false_breakouts(
                observed, [origin], structure.StructureParams(), [1.]*len(observed))
            event = [e for e in found if e['index'] == 3]
            self.assertEqual(len(event), 1)
            self.assertEqual(event[0]['role'], 'chop')
            self.assertFalse(event[0]['confirms_level'])

    def test_level_discovery_LP2_requires_prebar_and_closed_return(self):
        discovery = legacy_module('level_discovery')
        for mirror in [False, True]:
            observed = bars([CLEAN, FIRST, RETURN], mirror)
            valid = discovery._two_bar_rejection(observed, 1, LEVEL, mirror, 3)
            self.assertEqual(valid['return_index'], 2)
            self.assertEqual(discovery._two_bar_rejection(observed, 1, LEVEL, mirror, 2), {})
            self.assertEqual(discovery._two_bar_rejection(bars([FIRST, RETURN], mirror),
                0, LEVEL, mirror, 2), {})
            self.assertEqual(discovery._two_bar_rejection(bars([LP1, FIRST, RETURN], mirror),
                1, LEVEL, mirror, 3), {})

    def test_level_discovery_legacy_LP_count_uses_prebar(self):
        discovery = legacy_module('level_discovery')
        for mirror, side in [(False, 'support'), (True, 'resistance')]:
            params = discovery.DiscoveryParams()
            self.assertEqual(discovery.false_breakout_events(
                bars([CLEAN, LP1, LP1], mirror), LEVEL, 1., side, params)[:2], (1, [1]))
            self.assertEqual(discovery.false_breakout_events(
                bars([LP1], mirror), LEVEL, 1., side, params)[:2], (0, []))

    def test_actual_BTC_June28_to_July1_is_chop_not_LP2(self):
        source = HERE.parent / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        raw = json.loads(source.read_text('utf8'))['bars']
        ix = {r['open_time'][:10]:i for i,r in enumerate(raw)}
        target = ix['2026-06-30']
        observed = [SimpleNamespace(open_time=r['open_time_ms'],
                    **{k:r[k] for k in ['open','high','low','close']}) for r in raw[:target+2]]
        price = 59081.4
        self.assertEqual(observed[ix['2026-06-25']].low, 58042.6)
        self.assertGreater(observed[target].low, 58042.6)
        for date in ['2026-06-28', '2026-06-29']:
            self.assertTrue(context.spans_level(observed[ix[date]], price))
        self.assertFalse(context.qualifying_two_bar_return(observed, target, price, False))
        scale_api = importlib.import_module(NAME + '.paranormal_scale')
        scales = [scale_api.prior_author_atr_for_bar(observed, i) for i in range(len(observed))]
        params = SimpleNamespace(**vars(structure.StructureParams()),
            wick_piercing_classifier=context.level_piercing_confirmed)
        found = structure.level_events(observed, price, params, scales)
        event = [e for e in found if e['index'] == target and e['kind'] == 'L']
        self.assertEqual(len(event), 1)
        self.assertEqual(event[0]['role'], 'chop')
        self.assertEqual(event[0]['known_index'], target)
        self.assertFalse(event[0]['confirms_level'])
        for cutoff in [target, target+1]:
            causal_rows = [dict(open_time_ms=b.open_time,
                close_time_ms=b.open_time+86_400_000,
                **{k:getattr(b,k) for k in ['open','high','low','close']}) for b in observed]
            result = geometry.analyze_prerequisites_with_author_atr(
                causal_rows, price, decision_index=cutoff)
            self.assertFalse(any(e['code']=='false_breakout_two_bar'
                for entries in result['evidence'].values() for e in entries))

    def test_reaction_does_not_bridge_chop_as_a_clean_LP2(self):
        for mirror, side in [(False, 'L'), (True, 'H')]:
            outgoing = (100.5,102.5,100.4,102.)
            clean = bars([CLEAN, FIRST, RETURN, outgoing], mirror)
            chopped = bars([LP1, FIRST, RETURN, outgoing], mirror)
            params = SimpleNamespace(**vars(structure.StructureParams()),
                wick_piercing_classifier=context.level_piercing_confirmed)
            valid = structure.reaction_after(clean, 0, LEVEL, side, 1., params, [1.]*4)
            invalid = structure.reaction_after(chopped, 0, LEVEL, side, 1., params, [1.]*4)
            self.assertEqual(valid[1], 3)
            self.assertIsNone(invalid[1])
            self.assertLess(invalid[0], params.strong_reaction_atr)

    def test_author_geometry_ignores_poison_after_decision_index(self):
        for mirror in [False, True]:
            observed = rows(bars([CLEAN]*20 + [FIRST, RETURN], mirror))
            expected = geometry.analyze_prerequisites_with_author_atr(
                observed, LEVEL, decision_index=20, interval_ms=HOUR)
            poisoned = deepcopy(observed)
            poisoned[-1].update(open=None, high=float('inf'), low=-1, close=float('nan'))
            actual = geometry.analyze_prerequisites_with_author_atr(
                poisoned, LEVEL, decision_index=20, interval_ms=HOUR)
            self.assertEqual(actual, expected)
            self.assertFalse(any(actual['evidence'].values()))

    def test_hourly_public_LP2_cannot_borrow_future_return(self):
        for mirror, direction in [(False, 'long'), (True, 'short')]:
            observed = rows(bars([CLEAN]*20 + [FIRST, RETURN], mirror))
            kwargs = dict(daily_scale_method='author_prior_closed_D1_ATR5')
            pending = hourly.assess_closed_hourly_false_breakout(
                observed, LEVEL, 21*HOUR, direction, 20*HOUR, **kwargs)
            self.assertFalse(pending['execution_signal'])
            ready = hourly.assess_closed_hourly_false_breakout(
                observed, LEVEL, 22*HOUR, direction, 20*HOUR, **kwargs)
            self.assertTrue(ready['execution_signal'])
            self.assertEqual(ready['events'][0]['known_at_ms'], 22*HOUR)
            poisoned = deepcopy(observed)
            poisoned[-1].update(open=None, high=float('inf'), low=-1, close=float('nan'))
            self.assertEqual(pending, hourly.assess_closed_hourly_false_breakout(
                poisoned, LEVEL, 21*HOUR, direction, 20*HOUR, **kwargs))

    def test_legacy_advisor_clean_prebar_keeps_real_trigger(self):
        for mirror, direction in [(False, 'long'), (True, 'short')]:
            report, _ = advisor(bars([CLEAN]*12 + [LP1], mirror), direction)
            self.assertEqual(report['status'], 'trigger')
            self.assertTrue(report['false_breakout_features']['sweep_detected'])
            self.assertTrue(report['false_breakout_features']['returned_beyond_level'])

    def test_legacy_advisor_missing_or_crossing_prebar_clears_LP_flags(self):
        for mirror, direction in [(False, 'long'), (True, 'short')]:
            for pattern in [[LP1], [CLEAN]*11 + [LP1, LP1]]:
                with self.subTest(direction=direction, count=len(pattern)):
                    report, _ = advisor(bars(pattern, mirror), direction)
                    self.assertEqual(report['status'], 'reject')
                    self.assertIn('LP_requires_preceding_non_crossing_bar', report['hard_rejects'])
                    self.assertFalse(report['false_breakout_features']['sweep_detected'])
                    self.assertFalse(report['false_breakout_features']['returned_beyond_level'])
                    self.assertNotIn('actual_lp_sweep_and_return', report['strength_factors'])
                    self.assertNotIn('strong_return', report['strength_factors'])

    def test_entry_advisor_cannot_resurrect_rejected_LP_from_flags(self):
        # The legacy CLI imports sibling modules by top-level name. Load those
        # only from this candidate directory in this fresh test process.
        sys.path.insert(0, str(CANDIDATE))
        entry = importlib.import_module('entry_context')
        self.assertTrue(Path(entry.__file__).resolve().is_relative_to(CANDIDATE.resolve()))
        report, candles = advisor(bars([CLEAN]*11 + [LP1, LP1]), 'long')
        level = SimpleNamespace(price=LEVEL, kb_status='pass')
        candidate = entry.build_false_breakout_entry_candidate(
            'TESTUSDT', '1h', 'long', True, {'false_breakout_reversal': report},
            level, [level], candles, 1., entry.EntryParams())
        encoded = json.dumps(candidate)
        self.assertIn('lp_entry_without_sweep', encoded)
        self.assertIn('lp_entry_without_return', encoded)
        self.assertNotIn('"status": "setup"', encoded)
        self.assertNotIn('"status": "trigger"', encoded)


if __name__ == '__main__':
    paths = [p for p in CANDIDATE.glob('*.py')]
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    before = {p.name: sha(p) for p in paths}
    output = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RuntimePrebarTests)
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    attempt = 1
    while (HERE / f'runtime_prebar_tests_attempt{attempt}.log').exists():
        attempt += 1
    log = HERE / f'runtime_prebar_tests_attempt{attempt}.log'
    log.write_text(output.getvalue(), 'utf8')
    changed = [p.name for p in paths if sha(p) != before[p.name]]
    report = dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        passed=result.wasSuccessful() and not changed, candidate_changed_during_tests=changed,
        candidate_source_sha256=before, test_source_sha256=sha(Path(__file__)),
        log_path=log.name, production_edited=False)
    (HERE / f'runtime_prebar_tests_attempt{attempt}.json').write_text(
        json.dumps(report, indent=2, allow_nan=False)+'\n', 'utf8')
    print(output.getvalue())
    print(json.dumps({k:v for k,v in report.items() if k != 'candidate_source_sha256'}))
    raise SystemExit(0 if report['passed'] else 1)
