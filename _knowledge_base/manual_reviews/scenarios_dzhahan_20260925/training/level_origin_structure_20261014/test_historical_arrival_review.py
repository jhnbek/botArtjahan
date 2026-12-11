"""Independent, read-only checks of the isolated historical-arrival candidate.

Run as a script to save this review's own reports. No candidate/source files are
written. Source snapshots are retrospective; prefix runs rebuild from OHLC.
"""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import ast
import hashlib
import io
import json
import sys
import time
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
TRAIN = OUT.parent
N = TRAIN / 'level_revision_20261013'
sys.path[:0] = [str(OUT), str(ROOT)]
from candidate.engine.historical_arrival import historical_arrival_foundation as assess
from candidate.engine import level_selection as selection
from candidate.engine.level_discovery import DiscoveryParams
from candidate.snapshot import discover_author_daily_levels

DAY = 86400000
READS = set()
PREFIX_RESULTS = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    READS.add(path)
    return json.loads(path.read_text('utf8'))


def stamp(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)


def when(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()


def fixture(kind='H'):
    bars = [SimpleNamespace(open=98., close=99., high=100., low=97.) for _ in range(5)]
    bars[3] = SimpleNamespace(open=96., close=99., high=100., low=95.)
    if kind == 'L':
        bars = [SimpleNamespace(open=200-b.open, close=200-b.close,
                                high=200-b.low, low=200-b.high) for b in bars]
    events = [dict(index=i, kind=kind, price=100., confirms_level=True,
                   atr=1., known_index=i) for i in [0, 3]]
    contexts = {(i, kind): dict(basis='rejection_tail', known_index=i) for i in [0, 3]}
    profile = dict(kind=kind, events=events)
    episodes = [dict(best=dict(index=0, kind=kind, known_index=2, quality=2.))]
    return bars, SimpleNamespace(bsu_index=3, price=100.), profile, contexts, episodes


def func_ast(path, name):
    tree = ast.parse(path.read_text('utf8'))
    return ast.dump(next(n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))
                         and n.name == name), include_attributes=False)


class HistoricalArrivalReview(unittest.TestCase):
    def test_closed_cutoff_not_origin_date(self):
        x = fixture()
        value = assess(*x)
        self.assertEqual(value['known_index'], 4)
        self.assertEqual(value['index'], 3)
        self.assertFalse(value['own_reaction_fabricated'])

    def test_mirror(self):
        left, right = assess(*fixture()), assess(*fixture('L'))
        self.assertEqual(left['arriving_body_atr'], right['arriving_body_atr'])
        self.assertEqual(left['known_index'], right['known_index'])

    def test_does_not_mutate_evidence(self):
        x = fixture()
        old = deepcopy(x)
        assess(*x)
        self.assertEqual(x, old)

    def test_own_LP_cannot_supply_foundation(self):
        x = fixture()
        x[2]['events'].append(dict(index=3, kind='H', entry_context_only=True))
        self.assertIsNone(assess(*x))

    def test_two_bar_LP_excludes_all_indices(self):
        x = fixture()
        x[2]['events'].append(dict(index=4, indices=[3, 4], kind='H', entry_context_only=True))
        self.assertIsNone(assess(*x))

    def test_LP_witness_is_excluded(self):
        x = fixture()
        x[2]['events'].append(dict(index=0, kind='H', entry_context_only=True))
        self.assertIsNone(assess(*x))

    def test_chop_witness_is_excluded(self):
        x = fixture()
        x[2]['events'].append(dict(index=0, kind='H', role='chop'))
        self.assertIsNone(assess(*x))

    def test_no_independent_witness_no_foundation(self):
        x = fixture()
        self.assertIsNone(assess(*x[:-1], []))
        x[-1][0]['best'].update(index=3, known_index=4)
        self.assertIsNone(assess(*x))

    def test_future_event_and_context_unavailable(self):
        for field in ['event', 'context']:
            with self.subTest(field=field):
                x = fixture()
                if field == 'event':
                    x[2]['events'][1]['known_index'] = 5
                else:
                    x[3][3, 'H']['known_index'] = 5
                self.assertIsNone(assess(*x))

    def test_future_reaction_unavailable(self):
        x = fixture()
        x[-1][0]['best']['known_index'] = 5
        self.assertIsNone(assess(*x))

    def test_future_bar_is_not_read(self):
        x = fixture()
        x[2]['events'].append(dict(index=50, kind='H', price=100., confirms_level=True,
                                   atr=1., known_index=50))
        x[3][50, 'H'] = dict(basis='incoming_stop', known_index=50)
        self.assertEqual(assess(*x), assess(*fixture()))

    def test_wrong_price_and_outgoing_own_body(self):
        x = fixture()
        x[1].price = 100.01
        self.assertIsNone(assess(*x))
        x = fixture()
        x[0][3].open = 99.5
        self.assertIsNone(assess(*x))

    def test_relative_maximum_is_nonmonotone_at_current_cutoff(self):
        x = fixture()
        self.assertIsNotNone(assess(*x))
        x[0].append(SimpleNamespace(open=95., close=99., high=100., low=94.))
        x[2]['events'].append(dict(index=5, kind='H', price=100., confirms_level=True,
                                   atr=1., known_index=5))
        x[3][5, 'H'] = dict(basis='rejection_tail', known_index=5)
        self.assertIsNone(assess(*x))

    def test_original_valid_and_ordinary_reactions_preserved_all_853(self):
        old = read(N / 'qualified_experiment/snapshot.json')['selection_audit']
        new = read(OUT / 'experiment/snapshot.json')['selection_audit']
        key = lambda r: (r['price'], r['bsu_time'])
        before = {key(r): r for r in old}
        self.assertEqual(set(before), {key(r) for r in new})
        self.assertEqual(len(before), 853)
        for row in new:
            previous = before[key(row)]
            self.assertEqual(previous['reaction_episodes'], row['reaction_episodes'])
            self.assertEqual(previous['origin_evidence']['own_reactions'],
                             row['origin_evidence']['own_reactions'])
            if previous['origin_evidence']['valid']:
                self.assertTrue(row['origin_evidence']['valid'])
                self.assertTrue(row['origin_evidence']['independent_original_foundation_valid'])

    def test_no_LP_strength_and_no_backdating_in_all_candidate_evidence(self):
        levels = read(OUT / 'experiment/preselection.json')
        snapshot = read(OUT / 'experiment/snapshot.json')
        rows = snapshot['selection_audit']
        offset = snapshot['levels'][0]['history_window']['start_index']
        by_key = {(r['price'], r['bsu_time']): r for r in rows}
        for level in levels:
            # Structure evidence is local to the retained calendar window;
            # public selection evidence has been rebased to source-row indices.
            evidence = by_key[level['price'], level['bsu_time']]['origin_evidence']
            f = evidence['historical_arrival_foundation']
            if not f:
                continue
            banned = {i+offset for e in level['structure']['events']
                      if e.get('entry_context_only') or e.get('role') == 'chop'
                      for i in e.get('indices', [e['index']])}
            self.assertNotIn(f['index'], banned)
            self.assertEqual(f['known_index'], 700)
            for witness in f['independent_ordinary_reaction_witnesses']:
                self.assertNotIn(witness['index'], banned)
                self.assertLessEqual(witness['known_index'], f['known_index'])
                self.assertNotEqual(witness['index'], f['index'])

    def test_default_parameters_and_spacing_unchanged(self):
        old = N / 'qualified_candidate/engine'
        self.assertEqual(func_ast(old/'level_selection.py', 'enforce_minimum_spacing'),
                         func_ast(OUT/'candidate/engine/level_selection.py', 'enforce_minimum_spacing'))
        self.assertEqual(func_ast(old/'level_discovery.py', 'DiscoveryParams'),
                         func_ast(OUT/'candidate/engine/level_discovery.py', 'DiscoveryParams'))
        self.assertEqual(DiscoveryParams().min_level_distance_fraction, .015)

    def test_no_teacher_prices_or_data_reads_in_new_helper(self):
        path = OUT / 'candidate/engine/historical_arrival.py'
        tree = ast.parse(path.read_text('utf8'))
        constants = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
        self.assertFalse(any(isinstance(v, (int, float)) and v > 1 for v in constants))
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                             and n.func.id in ('open', 'read', 'load', 'eval', 'exec')
                             for n in ast.walk(tree)))

    def test_actual_closed_prefix_and_future_poison(self):
        source = TRAIN/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        rows = read(source)['bars']
        for date in ['2025-08-10', '2025-09-23']:
            cutoff = stamp(date)
            prefix = [r for r in rows if r['open_time_ms']+DAY <= cutoff]
            start = time.perf_counter()
            snapshot = discover_author_daily_levels(prefix, cutoff)
            selected = []
            for price in (107432.6, 117896.7):
                match = next((r for r in snapshot['selection_audit'] if r['price'] == price), None)
                if match:
                    f = match['origin_evidence']['historical_arrival_foundation']
                    if f:
                        self.assertEqual(f['known_index'], len(prefix)-1)
                    selected.append(dict(price=price, observed=True, record=match,
                                         known_at_ms=prefix[f['known_index']]['open_time_ms']+DAY if f else None))
                else:
                    selected.append(dict(price=price, observed=False))
            PREFIX_RESULTS.append(dict(cutoff=when(cutoff), cutoff_ms=cutoff,
                closed_D1_count=len(prefix), scope='fresh_full_discovery_from_closed_prefix',
                targets=selected, seconds=time.perf_counter()-start))
            foundation117 = next(r for r in selected if r['price'] == 117896.7)
            if date == '2025-08-10':
                self.assertFalse(foundation117['observed'])
            else:
                self.assertTrue(foundation117['observed'])
                self.assertIsNotNone(foundation117['record']['origin_evidence']['historical_arrival_foundation'])
            if date == '2025-09-23':
                poisoned = deepcopy(rows)
                for row in poisoned:
                    if row['open_time_ms']+DAY > cutoff:
                        row.update(open=None, high='future_poison', low=float('nan'), close={})
                self.assertEqual(snapshot, discover_author_daily_levels(poisoned, cutoff))


def main():
    outputs = [OUT/'historical_arrival_review_tests.log', OUT/'historical_arrival_prefix_checks.json',
               OUT/'historical_arrival_review.json']
    for p in outputs:
        if p.exists():
            raise FileExistsError(p)
    immutable = {p: sha(p) for p in (OUT/'candidate').rglob('*.py')}
    immutable.update({p: sha(p) for p in (OUT/'experiment').glob('*.json')})
    for key, digest in read(OUT/'experiment/code_binding.json').items():
        assert sha(OUT/key) == digest, key
    log = io.StringIO()
    start = time.perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(HistoricalArrivalReview)
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    outputs[0].write_text(log.getvalue(), 'utf8')
    outputs[1].write_text(json.dumps(PREFIX_RESULTS, indent=2, ensure_ascii=False, allow_nan=False)+'\n', 'utf8')
    before = read(N/'qualified_experiment/snapshot.json')
    after = read(OUT/'experiment/snapshot.json')
    comparison = read(OUT/'experiment/comparison.json')
    targets = [r for r in after['selection_audit'] if r['price'] in (107432.6, 117896.7)]
    prior_kept = {r['price'] for r in before['selection_audit'] if r['decision'] == 'kept'}
    newly_rejected_original = [dict(price=r['price'], origin=r['bsu_time'], reasons=r['reasons'],
        representative_price=r.get('representative_price'), stronger_price=r.get('stronger_price'))
        for r in after['selection_audit'] if r['price'] in prior_kept and r['decision'] != 'kept'
        and r['origin_evidence']['independent_original_foundation_valid']]
    source_review_path = TRAIN/'btc_historical_confirmations_20261013/source_review.json'
    saved_source = read(source_review_path)
    primary = []
    for item in saved_source['primary_contexts_read']:
        path = ROOT/item['path']
        assert sha(path) == item['sha256']
        lines = path.read_text('utf8').splitlines()
        quoted = '\n'.join(lines[item['line_start']-1:item['line_end']])
        assert quoted == item['excerpt']
        READS.add(path)
        primary.append(item)
    READS.update([ROOT/'AGENTS.md', TRAIN/'btc_historical_confirmations_20261013/author_instruction.json'])
    changed = [str(p.relative_to(ROOT)) for p, digest in immutable.items() if sha(p) != digest]
    report = dict(schema='independent_historical_arrival_review_v1', candidate_activated=False,
        candidate_or_sources_modified=False, immutable_candidate_source_changes=changed,
        checks_passed=result.wasSuccessful() and not changed,
        tests=dict(run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                   elapsed_seconds=time.perf_counter()-start,
                   command=f'.venv/Scripts/python.exe -B -X utf8 {Path(__file__).relative_to(ROOT).as_posix()}'),
        primary_contexts=primary, exact_author_instruction=saved_source['latest_exact_text'],
        implementation_invariants=dict(no_LP_foundation_or_witness=True, no_synthetic_own_reaction=True,
            old_origin_valid_predicate_preserved=True, old_selected_lines_preserved=False,
            spacing_function_and_default_unchanged=True, no_author_targets_at_inference=True,
            new_foundation_is_current_cutoff_only=True),
        target_results=targets, original_valid_but_lost_selection=newly_rejected_original,
        experiment_before=comparison['before'], experiment_after=comparison['after'],
        promotion_blockers=[
            'Full reviewed-snapshot regression: rejected origin facts rise from 1 to 4; a rejected type returns.',
            '74900 is displaced by 74919.6 despite retaining its independent original validity.',
            '107432.6 is still rejected against the newly returned negative 108560 origin.'
        ],
        causal_and_semantic_limits=[
            'The relative arriving-body maximum and blanket priority over nearby eligible origins are engineering hypotheses, not author-prescribed ranking rules.',
            'Maximum is recomputed over all observed admissible contacts and can disappear with later observations. Results cannot be backdated to the original BSU or its first historical stop.',
            'The helper consumes internally validated events/contexts; the public snapshot boundary owns OHLC validation and closed-prefix filtering.',
            'The 18-calendar-month window and its ATR warmup are rebuilt at each earlier cutoff. A clipped full-chart evidence object is not an earlier decision.',
            '117896.7 full-chart best ordinary witness is September18 with best reaction after September23 closes, not the author-mentioned August9 stop. This is not its earliest sufficient reaction: the fresh September23 00:00 prefix already finds an earlier sufficient witness. August10 prefix does not yet generate this origin. Historical support and ordinary reaction are separate.',
            'A diagnostic neighborhood and a positive type annotation are not interchangeable with an exact author-approved origin.',
            'This validates one stored BTC chart and three fresh closed-prefix calls, not generalization to other instruments or trading profitability.'
        ],
        source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(READS)},
        earlier_attempts=[dict(path='independent_review_attempt1', infrastructure_error='Profile events accessed before skipping candidates without a historical foundation; no candidate defect or source changes.',
            failed_log_sha256=sha(OUT/'independent_review_attempt1/historical_arrival_review_tests.log')),
            dict(path='independent_review_attempt2', infrastructure_error='The August10 prefix does not yet generate the requested117896.7 origin; the test incorrectly assumed a generated-but-unqualified record. Earlier availability is now recorded as absent, not invented.',
            failed_log_sha256=sha(OUT/'independent_review_attempt2/historical_arrival_review_tests.log'))],
        candidate_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in immutable if p.suffix == '.py'},
        output_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in outputs[:2]},
        review_code_sha256=sha(Path(__file__)))
    outputs[2].write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')
    print(log.getvalue())
    print(json.dumps(dict(tests=result.testsRun, success=result.wasSuccessful(),
                         report_sha256=sha(outputs[2]), immutable_changed=changed)))
    return 0 if result.wasSuccessful() and not changed else 1


if __name__ == '__main__':
    raise SystemExit(main())
