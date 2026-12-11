"""Verify and extract the isolated own-stop feature; protect saved outputs."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time

from own_stop_feature import (DAY, HERE, Q, ROOT, closed_bars, geometry,
                              own_stop_feature, prefix_params, timestamp, utc)

T = HERE.parent
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
SNAPSHOT = Q / 'candidate_experiment/snapshot.json'
CAPTURE = Q / 'candidate_experiment/preselection.json'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = HERE / name
    with path.open('x', encoding='utf8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def binding(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def main():
    for name in ('own_stop_corpus.json', 'own_stop_verification.json'):
        if (HERE / name).exists():
            raise FileExistsError('Do not overwrite evidence: ' + name)
    sources = [RAW, SNAPSHOT, CAPTURE, Q / 'chop_context.py',
               *sorted((Q / 'candidate').rglob('*.py')),
               *[ROOT / 'knowledge_bot' / name for name in
                 ('level_discovery.py', 'level_structure.py', 'level_selection.py')]]
    model = T / 'LP_runtime_guard_20261014/model.json'
    if model.exists():
        sources.append(model)
    before = {str(path): sha(path) for path in sources}
    raw, snapshot, captured = read(RAW)['bars'], read(SNAPSHOT), read(CAPTURE)
    cutoff = snapshot['as_of_ms']
    full = [row for row in raw if row['open_time_ms'] + DAY <= cutoff]
    by_time = {row['open_time_ms']: i for i, row in enumerate(full)}
    offsets = {by_time[timestamp(v['bsu_time'])] - v['bsu_index']
               for v in captured}
    assert len(offsets) == 1
    offset = offsets.pop()
    daily = full[offset:]
    assert len(captured) == 546
    audit = {(v['price'], v['bsu_time']): v for v in snapshot['selection_audit']}
    assert set(audit) == {(v['price'], v['bsu_time']) for v in captured}
    checks = {}

    def own_kind(level):
        bar = daily[level['bsu_index']]
        matches = [kind for kind, key in (('H', 'high'), ('L', 'low'))
                   if bar[key] == level['price']]
        assert len(matches) == 1
        kind = matches[0]
        assert level['structure'].get('kind', kind) == kind
        return kind

    def check(name, value):
        if not value:
            raise AssertionError(name)
        checks[name] = True

    def evaluate(level, as_of=cutoff, rows=daily, contexts=None):
        return own_stop_feature(rows, as_of,
            origin_time_ms=timestamp(level['bsu_time']), price=level['price'],
            kind=own_kind(level), context_events=(
                level['automatic_origin_exclusions'] if contexts is None else contexts))

    august = next(v for v in captured if v['price'] == 107432.6)
    may = next(v for v in captured if v['price'] == 107134.3)
    positive, negative = evaluate(august), evaluate(may)
    expected_known = timestamp('2025-09-12T00:00:00+00:00')
    check('Aug29_first_known_Sep12_00_UTC',
          positive['witness']['known_at_ms'] == expected_known)
    check('Aug29_prior_author_ATR_3595_5',
          abs(positive['witness']['origin_prior_author_ATR'] - 3595.5) < 1e-8)
    check('Aug29_LP_positive_gains_1417_2_excluded',
          abs(positive['witness']['LP_positive_gain_excluded'] - 1417.2) < 1e-8)
    check('Aug29_ordinary_displacement_independently_recomputed',
          abs(positive['witness']['ordinary_reaction_atr'] -
              (115440.1 - 107432.6 - 1417.2) / 3595.5) < 1e-10)
    check('May19_no_own_held_departure', negative['witness'] is None)
    prefix_results = []
    start = timestamp(august['bsu_time']) + DAY
    for when in range(start, expected_known + 2 * DAY + 1, DAY):
        result = evaluate(august, when)
        prefix_results.append({'as_of_UTC': utc(when), 'status': result['status'],
                               'witness': result['witness']})
        check('prefix_' + utc(when),
              result['witness'] is None if when < expected_known
              else result['witness'] == positive['witness'])
    check('own_origin_not_closed_before_Aug30',
          evaluate(august, start - 1)['status'] == 'origin_not_closed')

    # Reflect around the same level: High/Low and long/short swap while author
    # ATR and percentage piercing distances remain unchanged. No foreign-origin
    # graph is reflected or relabelled for this direct geometry symmetry check.
    reflected = [{**r, 'open': 2 * august['price'] - r['open'],
                  'high': 2 * august['price'] - r['low'],
                  'low': 2 * august['price'] - r['high'],
                  'close': 2 * august['price'] - r['close']} for r in daily]
    mirrored = own_stop_feature(reflected, expected_known,
        origin_time_ms=timestamp(august['bsu_time']), price=august['price'], kind='H')
    check('mirrored_short_same_first_closed_proof',
          mirrored['witness']['known_at_ms'] == expected_known)
    check('mirrored_short_same_ATR_reaction_and_LP_exclusion', all(
        abs(mirrored['witness'][key] - positive['witness'][key]) < 1e-8
        for key in ('ordinary_reaction_atr', 'LP_positive_gain_excluded',
                    'origin_prior_author_ATR')))

    poisoned_rows = [r for r in daily if r['open_time_ms'] < expected_known]
    poisoned_rows.append({'open_time_ms': expected_known, 'open': float('nan'),
                          'high': -1, 'low': 9e99, 'close': None})
    check('future_invalid_OHLC_not_consumed',
          evaluate(august, expected_known, poisoned_rows) ==
          evaluate(august, expected_known))
    future_event = {'known_time': utc(expected_known + DAY), 'known_index': 10**9,
                    'suppressed_contacts': None}
    check('future_external_context_not_consumed',
          evaluate(august, expected_known,
                   contexts=[*august['automatic_origin_exclusions'], future_event]) ==
          evaluate(august, expected_known))
    error = None
    try:
        own_stop_feature(daily, cutoff, origin_time_ms=timestamp(august['bsu_time']),
                         price=august['price'] + 1, kind='L')
    except ValueError as exc:
        error = str(exc)
    check('unrelated_price_cannot_borrow_origin', error == 'origin_not_exact_own_wick')

    # Past, correctly framed external exclusions remain effective. This event
    # is a test fixture, not an author annotation or emitted training label.
    i = august['structure']['bsu_index']
    synthetic_block = {'index': i, 'indices': [i], 'kind': 'L',
        'time': august['bsu_time'], 'known_index': i, 'known_time': august['bsu_time'],
        'origin_index': i - 1, 'origin_known_index': i - 1,
        'origin_price': august['price'], 'origin_time': utc(daily[i - 1]['open_time_ms']),
        'entry_context_only': True, 'confirms_level': False,
        'role': 'false_breakout', 'context_source': 'test_fixture_only',
        'suppressed_contacts': [{'index': i, 'timestamp': timestamp(august['bsu_time']),
                                 'kind': 'L', 'price': august['price']}]}
    check('known_external_exclusion_blocks_own_contact',
          evaluate(august, contexts=[synthetic_block])['witness'] is None)
    check('late_event_not_retroactive_before_its_known_close',
          evaluate(august, expected_known,
                   contexts=[*august['automatic_origin_exclusions'], future_event])['witness'] ==
          positive['witness'])

    started = time.perf_counter()
    rows = []
    for number, level in enumerate(captured, 1):
        original = audit[level['price'], level['bsu_time']]
        result = evaluate(level)
        rows.append({'price': level['price'], 'bsu_time': level['bsu_time'],
                     'kind': own_kind(level),
                     'Q_decision': original['decision'], 'Q_reasons': original['reasons'],
                     'Q_strength_score_unchanged': original['strength_score'],
                     'Q_own_fast_reaction_present': bool(original['origin_evidence']['own_reactions']),
                     'research_feature': result})
        if number % 100 == 0:
            print(json.dumps({'checked_candidates': number, 'total': len(captured)}), flush=True)
    check('all_546_exact_Q_identities_audited', len(rows) == len(audit) == 546)
    check('all_observed_witnesses_are_own_participant', all(
        r['research_feature']['witness']['origin_is_participant'] for r in rows
        if r['research_feature']['witness']))
    check('no_score_or_admission_changes', all(
        not r['research_feature']['score_changed'] and
        not r['research_feature']['admission_changed'] for r in rows))
    check('all_input_Q_production_and_model_bindings_unchanged',
          all(sha(Path(p)) == digest for p, digest in before.items()))
    status_counts = dict(Counter(r['research_feature']['status'] for r in rows))
    corpus = dict(schema='retrospective_Q546_own_stop_feature_corpus_v1',
        as_of_ms=cutoff, as_of_UTC=utc(cutoff), source_to_profile_index_offset=offset,
        candidate_count=len(rows), status_counts=status_counts,
        engineering_defaults={'reaction_bars': 15, 'strong_reaction_ATR': 1.5},
        author_threshold=False, admission_changed=False, scores_changed=False,
        selected_candidates_changed=False, production_promoted=False,
        independent_market_validation=False, earliest_complete_graph_discovery_claimed=False,
        context_scope='Saved Q candidate identities and per-level external observations; '
                      'known-time filtering and fresh own-contact geometry, not a fresh full graph.',
        missing_feature_is_not_author_rejection=True,
        author_new_pair_used_to_explain_but_not_train_feature=True,
        source_bindings=[binding(p) for p in (RAW, SNAPSHOT, CAPTURE)],
        rows=rows)
    write('own_stop_corpus.json', corpus)
    verification = dict(schema='own_stop_feature_verification_v1', checks=checks,
        checks_passed=len(checks), all_passed=True, corpus_seconds=time.perf_counter()-started,
        corpus_status_counts=status_counts, author_positive_example=positive,
        author_neighbor_comparison=negative, mirrored_geometry=mirrored,
        positive_example_closed_prefixes=prefix_results,
        corpus_binding=binding(HERE / 'own_stop_corpus.json'),
        unchanged_source_bindings=[binding(p) for p in sources],
        implementation_bindings=[binding(HERE / n) for n in
                                 ('own_stop_feature.py', 'verify_own_stop.py')],
        boundaries=['Diagnostic feature only; no score, priority, admission or production change.',
                    '15 bars and 1.5 ATR are frozen engineering defaults, not author requirements.',
                    'No global superiority of a reversal over all other valid foundations is asserted.',
                    'Q candidate universe is retrospective and includes earlier author-reviewed cases.',
                    'Saved external observations are causally filtered, not rediscovered from scratch.',
                    'A missing feature does not reject a level; later validity is separately unresolved.'])
    write('own_stop_verification.json', verification)
    print(json.dumps({'checks_passed': len(checks), 'status_counts': status_counts,
                      'corpus_seconds': verification['corpus_seconds']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
