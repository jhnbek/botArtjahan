"""Bounded mirror witness checks; this file never runs a full level snapshot."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import own_mirror_foundation as m
g = m._geometry()
Bar = importlib.import_module(g.__package__ + '.scn002_strict_kb_backtest').Bar


def fixture(*, origin=12, last=15, first_high=100.):
    bars = [Bar(j*m.DAY, 98., 99., 97., 98., 0.) for j in range(10)]
    bars.extend([
        Bar(10*m.DAY, 99., first_high, 98., 99., 0.),
        Bar(11*m.DAY, 99., 102., 98.5, 101., 0.),
        Bar(12*m.DAY, 101., 103., 100., 102., 0.),
    ])
    bars += [Bar(j*m.DAY, 102., 104., 101., 103., 0.) for j in range(13, last)]
    params = g.StructureParams()
    atrs = g.atr_series(bars, params.atr_period)
    kind = 'L' if origin == 12 else 'H'
    level = dict(price=100., bsu_index=origin,
                 bsu_time=datetime.fromtimestamp(bars[origin].open_time/1000, timezone.utc).isoformat())
    profile = g.level_profile(bars, 100., origin, kind, params, atrs)
    return bars, level, profile, params, atrs


class OwnMirrorTests(unittest.TestCase):
    def test_own_later_and_own_earlier_endpoints_derive_same_confirmation(self):
        for origin in [10, 12]:
            result = m.find_own_mirror(*fixture(origin=origin))
            self.assertEqual(result['indices'], [10, 12])
            self.assertEqual(result['origin_index'], origin)
            self.assertEqual(result['known_index'], 12)
            self.assertEqual(result['known_at_ms'], 13*m.DAY)
            self.assertEqual(result['ordinary_close_cross']['index'], 11)

    def test_mirror_of_both_directions(self):
        bars, level, profile, params, atrs = fixture()
        reflected = [Bar(b.open_time, 300-b.open, 300-b.low,
                         300-b.high, 300-b.close, 0.) for b in bars]
        level = dict(level, price=200.)
        scale = g.atr_series(reflected, params.atr_period)
        profile = g.level_profile(reflected, 200., 12, 'H', params, scale)
        result = m.find_own_mirror(reflected, level, profile, params, scale)
        self.assertEqual(result['origin_kind'], 'H')
        self.assertEqual(result['known_index'], 12)
        self.assertEqual(result['ordinary_close_cross']['wick_side'], 'L')

    def test_ordinary_mirror_is_not_precision_gate(self):
        result = m.find_own_mirror(*fixture(first_high=99.9))
        self.assertIsNotNone(result)
        self.assertFalse(result['precision_tag'])

    def test_003_percent_piercing_cannot_supply_contact(self):
        for high, accepted in [(100.029, True), (100.03, False), (100.04, False)]:
            result = m.find_own_mirror(*fixture(first_high=high))
            self.assertEqual(result is not None, accepted)

    def test_side_specific_LP_and_chop_exclusions(self):
        for role in ['false_breakout', 'chop']:
            for side, accepted in [('H', True), ('L', False)]:
                args = list(fixture())
                args[2] = deepcopy(args[2])
                args[2]['events'].append(dict(index=12, indices=[12], kind=side,
                    known_index=12, role=role, entry_context_only=role=='false_breakout',
                    confirms_level=False))
                self.assertEqual(m.find_own_mirror(*args) is not None, accepted)

    def test_full_profile_contacts_rechecked_on_closed_prefix(self):
        args = fixture()
        original = g.level_profile
        def missing_on_prefix(bars, *a, **kw):
            result = original(bars, *a, **kw)
            if len(bars) == 13:
                for event in result['events']:
                    if (event['index'], event['kind']) == (10, 'H'):
                        event['confirms_level'] = False
            return result
        with patch.object(g, 'level_profile', side_effect=missing_on_prefix):
            self.assertIsNone(m.find_own_mirror(*args))

    def test_later_proposed_known_time_is_not_blindly_backdated(self):
        args = list(fixture())
        args[2] = deepcopy(args[2])
        for event in args[2]['events']:
            if event.get('confirms_level'):
                event['known_index'] = 14
        result = m.find_own_mirror(*args)
        self.assertEqual([p['closed_count'] for p in result['prefix_checks']], [15, 13])
        self.assertEqual(result['known_index'], 12)

    def test_future_strength_scores_do_not_authorize_witness(self):
        args = list(fixture())
        expected = m.find_own_mirror(*args)
        args[2] = deepcopy(args[2])
        args[2].update(strong=False, qualified_index=-999, strength_score=float('nan'),
                       author_accepted=True, mirror_pair=None)
        self.assertEqual(expected, m.find_own_mirror(*args))

    def test_future_exclusion_provenance_not_applied_before_return(self):
        args = list(fixture())
        source = dict(known_index=14, suppressed_contacts=[dict(index=12,
            timestamp=12*m.DAY, kind='L', price=100.)])
        args[3] = replace(args[3], automatic_origin_events=(source,),
                          automatic_origin_exclusions=((12*m.DAY, 'L', 100.),))
        result = m.find_own_mirror(*args)
        self.assertEqual(result['known_index'], 12)
        args[3] = replace(args[3], automatic_origin_events=())
        with self.assertRaisesRegex(ValueError, 'causal_provenance'):
            m.find_own_mirror(*args)

    def test_wrong_ATR_identity_and_future_known_rejected(self):
        for problem in ['ATR', 'price', 'index', 'time', 'known']:
            args = list(fixture())
            if problem == 'ATR':
                args[4] = [None if x is None else x*1.1 for x in args[4]]
            elif problem == 'price':
                args[1] = dict(args[1], price=100.01)
            elif problem == 'index':
                args[1] = dict(args[1], bsu_index=11)
            elif problem == 'time':
                args[1] = dict(args[1], bsu_time='2025-01-01T00:00:00+00:00')
            else:
                args[2] = deepcopy(args[2])
                for e in args[2]['events']:
                    if e.get('confirms_level'): e['known_index'] = len(args[0])
            with self.assertRaises(ValueError):
                m.find_own_mirror(*args)

    def test_prefix_invariance_no_input_mutation_and_no_execution_claim(self):
        args = fixture()
        before = deepcopy(args)
        result = m.find_own_mirror(*args)
        self.assertEqual(args, before)
        earlier = fixture(last=13)
        self.assertEqual(result, m.find_own_mirror(*earlier))
        self.assertFalse(result['score_change_authorized'])
        self.assertFalse(result['global_origin_exclusion_authorized'])
        self.assertFalse(result['production_promoted'])

    def test_BTC_selected_origin_own_mirror_without_new_body_gate(self):
        path = m.HERE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        raw = json.loads(path.read_text('utf8'))['bars']
        cutoff = int(datetime(2025,8,30,tzinfo=timezone.utc).timestamp()*1000)
        bars = [Bar(x['open_time_ms'], x['open'], x['high'], x['low'], x['close'], 0.)
                for x in raw if x['open_time_ms']+m.DAY <= cutoff]
        params = g.StructureParams()
        atrs = g.atr_series(bars, params.atr_period)
        level = dict(price=107432.6, bsu_index=311, bsu_time='2025-08-29T00:00:00+00:00')
        profile = g.level_profile(bars, level['price'], 311, 'L', params, atrs)
        self.assertNotIn(311, profile['mirror_pair'])
        result = m.find_own_mirror(bars, level, profile, params, atrs)
        self.assertIsNotNone(result)
        self.assertIn(311, result['indices'])
        self.assertEqual(result['known_at_ms'], cutoff)
        self.assertFalse(result['own_reaction_fabricated'])
        # The helper chooses the first supported ordinary witness; May20 is
        # additionally checked separately, not hardcoded into detection.
        proposal = deepcopy(profile)
        proposal['events'] = [e for e in proposal['events']
                              if e['kind']=='L' or e['index']==210 or not e.get('confirms_level')]
        result = m.find_own_mirror(bars, level, proposal, params, atrs)
        self.assertEqual(result['indices'], [210, 311])
        self.assertFalse(result['precision_tag'])
        self.assertEqual(result['ordinary_close_cross']['index'], 211)


def main():
    outputs = [HERE/'own_mirror_tests.log', HERE/'own_mirror_verification.json']
    assert not any(p.exists() for p in outputs)
    paths = [HERE/'own_mirror_foundation.py', Path(__file__), HERE/'source_107432_origin.json']
    paths += list(m.FROZEN.rglob('*.py'))
    paths += [m.ROOT/'knowledge_bot'/name for name in (
        'scenario_author_atr.py','scenario_author_piercing.py','paranormal_scale.py','detector_prototype.py')]
    def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    hashes = {p.relative_to(m.ROOT).as_posix():sha(p) for p in paths}
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(OwnMirrorTests))
    log = stream.getvalue()
    outputs[0].write_text(log, 'utf8')
    changed = [p for p, digest in hashes.items() if sha(m.ROOT/p) != digest]
    report = dict(schema='research_own_mirror_witness_verification_v1',
        tests=result.testsRun, errors=len(result.errors), failures=len(result.failures),
        all_checks_passed=result.wasSuccessful() and not changed,
        source_binding_verified=sha(m.ROOT/m.SOURCE['path'])==m.SOURCE['sha256'],
        source_code_sha256=hashes, source_changes_during_tests=changed,
        no_candidate_or_production_integration=True,
        scope='Additional ordinary-mirror admission proof only. No score/label/BSU change.',
        limits=['Caller supplies closed D1 history; this API has no external as_of parameter.',
                'Earliest exhaustive witness and persistence are not claimed.',
                'Existing engineering contact tolerances are unchanged.',
                'Does not establish global eligibility to suppress a different origin.'])
    report['all_checks_passed'] &= report['source_binding_verified']
    outputs[1].write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print(log)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],
                         report_sha256=sha(outputs[1]))))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
