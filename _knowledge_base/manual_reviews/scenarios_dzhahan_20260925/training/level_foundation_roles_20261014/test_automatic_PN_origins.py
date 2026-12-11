"""Independent local geometry/causality checks; no selection integration."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import hashlib
import io
import json
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import automatic_PN_origins as m
ROOT, DAY = m.ROOT, m.DAY
SOURCES = set()
REAL = {}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    SOURCES.add(p)
    return json.loads(p.read_text('utf8'))


def stamp(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)


def fixture():
    rows = [dict(open_time_ms=i*DAY, open=100., high=100.5, low=99.5, close=100.) for i in range(10)]
    for i, values in enumerate([(100., 101.3, 99.5, 100.8),
                                (100.8, 101.3, 100.4, 100.8),
                                (100., 100.4, 99.5, 100.)], 10):
        rows.append(dict(open_time_ms=i*DAY, **dict(zip(('open','high','low','close'), values))))
    return rows


def origin(result, index, kind):
    return next((v for v in result['origins'] if v['index'] == index and v['kind'] == kind), None)


class PNOriginsTests(unittest.TestCase):
    def test_both_PN_edges_independent_of_bar_color(self):
        for red in (False, True):
            rows = fixture()
            if red:
                rows[10]['open'], rows[10]['close'] = rows[10]['close'], rows[10]['open']
            result = m.discover_confirmed_PN_origins(rows, as_of_ms=13*DAY)
            self.assertEqual({(r['kind'], r['price']) for r in result['PN_candidates'] if r['index']==10},
                             {('H',101.3), ('L',99.5)})
            self.assertEqual(origin(result, 10, 'H')['known_index'], 11)
            self.assertEqual(origin(result, 10, 'L')['known_index'], 12)

    def test_exact_PN_range_boundary_and_prior_subject_exclusion(self):
        rows = fixture()
        exact = m.discover_confirmed_PN_origins(rows, as_of_ms=11*DAY)
        self.assertEqual(len(exact['PN_candidates']), 2)
        for c in exact['PN_candidates']:
            self.assertEqual(c['PN']['scale']['value'], 1.)
            self.assertTrue(c['PN']['scale']['subject_bar_excluded'])
        rows[10]['high'] = 101.299999
        self.assertEqual(m.discover_confirmed_PN_origins(rows, as_of_ms=11*DAY)['PN_candidates'], [])

    def test_same_bar_and_older_contacts_do_not_confirm(self):
        result = m.discover_confirmed_PN_origins(fixture(), as_of_ms=11*DAY)
        self.assertEqual(result['origins'], [])
        self.assertEqual(len(result['pending_candidates']), 2)

    def test_before_and_after_confirming_close(self):
        rows = fixture()
        before = m.discover_confirmed_PN_origins(rows, as_of_ms=12*DAY-1)
        after = m.discover_confirmed_PN_origins(rows, as_of_ms=12*DAY)
        self.assertIsNone(origin(before, 10, 'H'))
        self.assertEqual(origin(after, 10, 'H')['known_at_ms'], 12*DAY)

    def test_LP_cannot_confirm_and_global_003_boundary(self):
        for fraction, expected in [(.000299, True), (.0003, False), (.0004, False)]:
            rows = fixture()
            rows[11]['high'] = rows[10]['high']*(1+fraction)
            result = m.discover_confirmed_PN_origins(rows, as_of_ms=12*DAY)
            self.assertEqual(origin(result, 10, 'H') is not None, expected)

    def test_mirror_and_price_scale(self):
        rows = fixture()
        normal = m.discover_confirmed_PN_origins(rows, as_of_ms=13*DAY)
        mirrored = [dict(open_time_ms=r['open_time_ms'], open=300-r['open'],
                          close=300-r['close'], high=300-r['low'], low=300-r['high']) for r in rows]
        result = m.discover_confirmed_PN_origins(mirrored, as_of_ms=13*DAY)
        self.assertEqual(origin(normal,10,'H')['known_index'], origin(result,10,'L')['known_index'])
        scaled = [dict(open_time_ms=r['open_time_ms'], **{k:r[k]*10 for k in ('open','high','low','close')}) for r in rows]
        result = m.discover_confirmed_PN_origins(scaled, as_of_ms=13*DAY)
        self.assertEqual(origin(normal,10,'H')['known_index'], origin(result,10,'H')['known_index'])

    def test_future_poison_and_nonmutation(self):
        rows = fixture()
        before = deepcopy(rows)
        expected = m.discover_confirmed_PN_origins(rows[:12], as_of_ms=12*DAY)
        rows[12].update(open=None, high='future', low=float('nan'), close={})
        self.assertEqual(expected, m.discover_confirmed_PN_origins(rows, as_of_ms=12*DAY))
        self.assertEqual(before[:12], rows[:12])

    def test_rejects_observed_gap_invalid_geometry_or_boolean(self):
        for mutation in ('gap', 'geometry', 'bool'):
            rows = fixture()
            if mutation == 'gap':
                rows.pop(3)
            elif mutation == 'geometry':
                rows[10]['high'] = 90.
            else:
                rows[0]['open'] = True
            with self.assertRaises(ValueError):
                m.discover_confirmed_PN_origins(rows, as_of_ms=13*DAY)

    def test_unknown_scale_has_no_fallback(self):
        rows = [dict(open_time_ms=i*DAY, open=100., high=100., low=100., close=100.) for i in range(13)]
        result = m.discover_confirmed_PN_origins(rows, as_of_ms=13*DAY)
        self.assertEqual(result['PN_candidates'], [])
        self.assertEqual(len(result['diagnostics']['unknown_PN_prefix']), 13)

    def test_no_legacy_ATR_or_aggregate_qualified_dependency(self):
        legacy = sys.modules['_PN_origin_frozen_geometry.engine.scn002_strict_kb_backtest']
        real = m.geometry.level_profile
        def changed(*args, **kwargs):
            result = real(*args, **kwargs)
            result.update(qualified_index=-999999, strong=False, strength_score=float('nan'))
            return result
        with (patch.object(legacy, 'atr_at', side_effect=AssertionError('legacy ATR called')),
              patch.object(m.geometry, 'level_profile', side_effect=changed)):
            result = m.discover_confirmed_PN_origins(fixture(), as_of_ms=13*DAY)
        self.assertEqual(origin(result,10,'H')['known_index'],11)

    def test_full_profile_contact_proposal_is_not_trusted(self):
        real = m.geometry.level_profile
        def altered(bars, *args, **kwargs):
            result = real(bars, *args, **kwargs)
            if len(bars) == 12:
                for event in result['events']:
                    if event['index'] == 11 and event['kind'] == 'H':
                        event.update(confirms_level=False, role='false_breakout', entry_context_only=True)
            return result
        with patch.object(m.geometry, 'level_profile', side_effect=altered):
            result = m.discover_confirmed_PN_origins(fixture(), as_of_ms=13*DAY)
        self.assertIsNone(origin(result,10,'H'))
        self.assertTrue(result['diagnostics']['rejected_contact_proposals'])

    def test_provisional_does_not_claim_global_origin_safety(self):
        result = m.discover_confirmed_PN_origins(fixture(), as_of_ms=13*DAY)
        self.assertFalse(result['ready_for_global_exclusion'])
        self.assertFalse(result['production_promoted'])
        for record in result['origins']:
            self.assertFalse(record['eligible_for_global_origin_exclusion'])
            self.assertTrue(record['provisional_for_historical_protection'])
            self.assertFalse(record['earliest_availability_claimed'])

    def test_actual_BTC_confirmation_before_LP_and_full_observed_chart(self):
        path = HERE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        rows = read(path)['bars']
        REAL['prefixes'] = []
        for date in ['2025-08-09', '2025-08-10', '2025-08-11', '2025-08-12']:
            result = m.discover_confirmed_PN_origins(rows, as_of_ms=stamp(date))
            targets = [r for r in result['origins'] if r['price']==117896.7]
            REAL['prefixes'].append(dict(cutoff=date, target=targets,
                candidate_count=len(result['PN_candidates']), locally_confirmed_count=len(result['origins']),
                profile_calls=result['diagnostics']['profile_calls']))
            if date == '2025-08-09':
                self.assertEqual(targets, [])
            else:
                self.assertEqual(len(targets), 1)
                target = targets[0]
                self.assertEqual(target['time'][:10], '2025-07-10')
                self.assertEqual(target['evidence']['confirmation']['time'][:10], '2025-08-09')
                self.assertEqual(target['known_at_ms'], stamp('2025-08-10'))
                self.assertAlmostEqual(target['PN']['scale']['value'], 2079.98)
            if date == '2025-08-12':
                # Conditional geometry demonstration. The scanner assumes an
                # accepted origin; this does NOT settle the unresolved upstream
                # boundary/sweep question or authorize actual exclusions.
                constraints, events = m.historical_protection.historical_false_breakouts(
                    rows, targets, as_of_ms=stamp(date))
                self.assertTrue(any(e['time'][:10]=='2025-08-11' and e['kind']=='L' for e in events))
                self.assertTrue(all(e['origin_known_at_ms']<e['known_at_ms'] for e in events))
                REAL['conditional_scanner'] = dict(
                    assumption='Assume locally verified PN+contact origin is globally admissible; not established here.',
                    inherited_scanner_origin_status_is_assumed_not_a_new_proof=True,
                    automatic_origin_exclusions_not_activated=True,
                    constraints=constraints, events=events)
        start = time.perf_counter()
        result = m.discover_confirmed_PN_origins(rows, as_of_ms=1790143200000)
        REAL['full_closed_chart'] = dict(seconds=time.perf_counter()-start, result=result)
        self.assertEqual(result['closed_count'], 701)
        self.assertTrue(all(o['known_at_ms']<=result['as_of_ms'] for o in result['origins']))


def main():
    paths = [HERE/'automatic_PN_origins_tests.log', HERE/'automatic_PN_origins_diagnostic.json',
             HERE/'automatic_PN_origins_review.json']
    for p in paths:
        if p.exists(): raise FileExistsError(p)
    immutable = {p:sha(p) for p in m.FROZEN.rglob('*.py')}
    dependencies = [ROOT/'knowledge_bot'/name for name in (
        'detector_prototype.py','paranormal_scale.py','scenario_author_atr.py','scenario_author_piercing.py')]
    dependencies.append(HERE.parent/'level_revision_20261013/historical_protection.py')
    immutable.update({p:sha(p) for p in dependencies})
    buffer = io.StringIO()
    result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(PNOriginsTests))
    paths[0].write_text(buffer.getvalue(), 'utf8')
    paths[1].write_text(json.dumps(REAL, indent=2, ensure_ascii=False, allow_nan=False)+'\n', 'utf8')
    source = read(HERE.parent/'level_origin_structure_20261014/source_geometry_review.json')
    primary = [p for p in source['primary_contexts'] if p['id'] in (
        'both_PN_extremes','limit_availability_and_both_PN_ends')]
    for item in primary:
        ref = item['source']; path = ROOT/ref['path']
        self_text = '\n'.join(path.read_text('utf8').splitlines()[ref['line_start']-1:ref['line_end']])
        assert sha(path)==ref['sha256'] and self_text==ref['excerpt']
        SOURCES.add(path)
    SOURCES.add(ROOT/'AGENTS.md')
    SOURCES.add(HERE.parent/'btc_historical_confirmations_20261013/author_instruction.json')
    changed = [p.relative_to(ROOT).as_posix() for p,d in immutable.items() if sha(p)!=d]
    report = dict(schema='research_PN_origin_local_confirmation_review_v1',
        tests=dict(passed=result.wasSuccessful(), count=result.testsRun, failures=len(result.failures),
                   errors=len(result.errors), command=f'.venv/Scripts/python.exe -B -X utf8 {Path(__file__).relative_to(ROOT).as_posix()}'),
        all_checks_passed=result.wasSuccessful() and not changed,
        frozen_dependency_changes=changed, sources=primary,
        interpretation='Both real PN edges may form foundations independently of body direction; one subsequent ordinary non-LP contact is a deliberately conservative research proof for this subset, not a new universal minimum.',
        confirmed_local_capability='Actual July10 high117896.7 PN + August9 non-LP touch verified at August10 close boundary before August11 LP.',
        no_automatic_selection_connection=True, no_automatic_exclusions=True,
        upstream_origin_safety_complete=False, research_provisional=True,
        unresolved=[
            'A PN edge can itself be a sweep of another earlier independently established origin; local own-line geometry cannot settle that bootstrap problem.',
            'Proposals come from the observed profile and are independently prefix verified; no exhaustive earliest streaming search or persistence guarantee is claimed.',
            'Only PN-based local foundations are considered. Historical non-PN stops, independent inflections and legitimate limit foundations remain separate.',
            'Inherited ordinary-contact tolerance is engineering geometry. The author confirmed the concrete context, not a newly fitted threshold.',
            'All701 closed bars were inspected, but this is one BTC chart, not full multigraph validation or a selection-quality improvement.'
        ],
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(SOURCES)},
        code_sha256={**{p.relative_to(ROOT).as_posix():sha(p) for p in immutable},
            (HERE/'automatic_PN_origins.py').relative_to(ROOT).as_posix():sha(HERE/'automatic_PN_origins.py'),
            Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__))},
        artifacts_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths[:2]})
    paths[2].write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')
    print(buffer.getvalue())
    print(json.dumps(dict(report_sha256=sha(paths[2]), success=result.wasSuccessful(),
        full_count=len(REAL.get('full_closed_chart',{}).get('result',{}).get('origins',[])))))
    return 0 if result.wasSuccessful() and not changed else 1


if __name__ == '__main__':
    raise SystemExit(main())
