"""Independent evidence-only feature checks; no selector or PN discovery."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
PREV = T / 'own_reaction_quality_20261120'
CANDIDATE = OUT / 'candidate_confirmations'
DAY = 86400000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    helper_path = CANDIDATE / 'engine/touch_entry_strength.py'
    spec = importlib.util.spec_from_file_location('_feature_review_helper', helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    run = helper.touch_entry_evidence
    start = 1704067200000
    bars = [SimpleNamespace(open_time=start + i * DAY) for i in range(8)]
    checks = {}

    def ordinary(index=1, kind='H', **updates):
        event = dict(index=index, known_index=index, kind=kind, role='touch', indices=[index],
                     confirms_level=True, entry_context_only=False)
        event.update(updates)
        return event

    def lp(index=1, kind='H', two=False, **updates):
        last = index + int(two)
        event = dict(index=index, known_index=last, kind=kind,
                     role='false_breakout_two_bar' if two else 'false_breakout',
                     indices=[index, last] if two else [index], confirms_level=False, entry_context_only=True)
        event.update(updates)
        return event

    def evidence(events, prefix=None):
        return run(bars if prefix is None else bars[:prefix], dict(events=events))

    def rejected(event):
        try:
            return evidence([event])['confirmation_count'] == 0
        except Exception:
            return False

    value = evidence([ordinary(), lp(3), lp(5, two=True)])
    checks['ordinary_LP1_LP2_are_separate_evidence'] = (
        value['ordinary_contact_count'] == 1 and value['LP_pattern_count'] == 2
        and value['confirmation_count'] == 3)
    checks['LP2_one_pattern_with_two_physical_bars'] = len(value['LP_confirmations'][1]['indices']) == 2
    checks['LP2_not_known_on_first_bar'] = evidence([lp(1, two=True)], prefix=2)['confirmation_count'] == 0
    closed = evidence([lp(1, two=True)], prefix=3)
    checks['LP2_known_only_after_return_close'] = closed['LP_pattern_count'] == 1 and closed['LP_confirmations'][0]['known_at_ms'] == bars[2].open_time + DAY
    checks['duplicate_exact_events_do_not_inflate_counts'] = evidence([ordinary(), ordinary(), lp(3, two=True), lp(3, two=True)])['confirmation_count'] == 2
    for kind in ('H', 'L'):
        value = evidence([ordinary(kind=kind), lp(3, kind=kind), lp(5, kind=kind, two=True)])
        checks[f'{kind}_mirrored_roles_and_counts'] = value['ordinary_contact_count'] == 1 and value['LP_pattern_count'] == 2 and all(e['kind'] == kind for e in value['ordinary_contacts'] + value['LP_confirmations'])
    checks['own_chop_is_not_an_LP_pattern'] = rejected(dict(index=1, known_index=2, indices=[1, 2], kind='H', role='chopping', entry_context_only=True, confirms_level=False))
    checks['LP_never_added_as_ordinary_contact'] = evidence([lp(), lp(3, two=True)])['ordinary_contact_count'] == 0
    checks['ordinary_requires_native_confirmation'] = rejected(ordinary(confirms_level=False))
    checks['ordinary_entry_only_is_not_an_ordinary_vote'] = rejected(ordinary(entry_context_only=True))
    checks['LP_requires_entry_only_native_role'] = rejected(lp(entry_context_only=False))
    for name, event in {
        'future_known_index': lp(known_index=8), 'negative_index': lp(index=-1),
        'known_before_event': lp(index=3, known_index=2), 'boolean_index': lp(index=True),
        'float_index': lp(index=1.0), 'boolean_known': lp(known_index=True),
        'unknown_kind': lp(kind='X'), 'LP2_known_before_return': lp(two=True, known_index=1),
        'LP2_nonadjacent_return': lp(two=True, known_index=4, indices=[1, 4]),
        'LP2_duplicate_bar': lp(two=True, indices=[1, 1]),
        'LP_wrong_first_bar': lp(indices=[2]), 'LP_extra_bar': lp(indices=[1, 2]),
        'LP_indices_none': lp(indices=None), 'LP_indices_scalar': lp(indices=1),
        'LP_indices_string': lp(indices='1'), 'LP_float_return': lp(two=True, indices=[1, 2.0]),
    }.items():
        checks[name + '_refused_without_exception'] = rejected(event)
    valid_stamp = lp(two=True, time=utc(bars[1].open_time), known_time=utc(bars[2].open_time),
                     known_at_ms=bars[2].open_time + DAY)
    checks['matching_optional_timestamps_accepted'] = evidence([valid_stamp])['LP_pattern_count'] == 1
    alternate_zone = deepcopy(valid_stamp)
    alternate_zone['known_time'] = datetime.fromisoformat(alternate_zone['known_time']).astimezone(
        timezone(timedelta(hours=5))).isoformat()
    checks['equivalent_timezone_offset_accepted'] = evidence([alternate_zone])['LP_pattern_count'] == 1
    for name, update in {
        'future_known_at_ms': dict(known_at_ms=bars[-1].open_time + 10 * DAY),
        'wrong_known_time': dict(known_time=utc(bars[3].open_time)),
        'wrong_event_time': dict(time=utc(bars[0].open_time)),
        'malformed_known_time': dict(known_time='not-a-date'),
        'malformed_event_time': dict(time='not-a-date'),
        'naive_known_time': dict(known_time=utc(bars[2].open_time).replace('+00:00', '')),
        'null_known_time': dict(known_time=None),
        'noninteger_known_at_ms': dict(known_at_ms=float(bars[2].open_time + DAY)),
        'submillisecond_known_time': dict(known_time=utc(bars[2].open_time).replace('+00:00', '.000001+00:00')),
    }.items():
        event = deepcopy(valid_stamp)
        event.update(update)
        checks[name + '_refused_without_clock_rewriting'] = rejected(event)

    profile = dict(events=[ordinary(), lp(3, two=True)])
    profile_before, bars_before = deepcopy(profile), deepcopy([b.open_time for b in bars])
    output = run(bars, profile)
    checks['inputs_not_mutated'] = profile == profile_before and [b.open_time for b in bars] == bars_before
    checks['no_numeric_ranking_or_entry_authority'] = (
        output['ranking_weight'] is None and output['not_connected_to_numeric_ranking'] is True
        and output['ordinary_reaction_credit_added'] is False and output['new_origin_authorized'] is False
        and output['entry_permission'] is False and output['profitable_trade_count'] is None
        and output['historical_entry_availability_proved'] is False)

    current_source = (CANDIDATE / 'engine/independent_strength.py').read_text(encoding='utf-8')
    previous_source = (PREV / 'candidate/engine/independent_strength.py').read_text(encoding='utf-8')
    injection = '        from .touch_entry_strength import touch_entry_evidence\n        touch_evidence = touch_entry_evidence(bars, profile)\n'
    return_field = '            touch_entry_evidence=touch_evidence,\n'
    checks['only_comparator_change_is_evidence_call_and_return_field'] = (
        current_source.count(injection) == current_source.count(return_field) == 1
        and current_source.replace(injection, '').replace(return_field, '') == previous_source)
    feature_source = (OUT / 'candidate_features/engine/touch_entry_strength.py').read_text(encoding='utf-8')
    timestamp_source = helper_path.read_text(encoding='utf-8')
    timestamp_import_and_function = "from datetime import datetime, timezone\n\n\n" + '''def _timestamp_matches(value, expected):
    """Validate an optional producer timestamp without replacing its meaning."""
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.utcoffset() is not None and stamp == datetime.fromtimestamp(expected/1000, timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return False
'''
    timestamp_guard = '''        if ('time' in event and not _timestamp_matches(event['time'], bars[index].open_time)
                or 'known_time' in event and not _timestamp_matches(event['known_time'], bars[known].open_time)
                or 'known_at_ms' in event and (type(event['known_at_ms']) is not int
                    or event['known_at_ms'] != bars[known].open_time+86400000)):
            continue
'''
    checks['confirmations_helper_diff_is_only_optional_timestamp_validation'] = (
        timestamp_source.count(timestamp_import_and_function) == timestamp_source.count(timestamp_guard) == 1
        and timestamp_source.replace(timestamp_import_and_function, '').replace(timestamp_guard, '') == feature_source)
    old_files = {p.relative_to(PREV / 'candidate').as_posix(): sha(p) for p in (PREV / 'candidate').rglob('*.py')}
    new_files = {p.relative_to(CANDIDATE).as_posix(): sha(p) for p in CANDIDATE.rglob('*.py')}
    changed_files = sorted(name for name in set(old_files) | set(new_files) if old_files.get(name) != new_files.get(name))
    checks['candidate_python_diff_is_only_two_feature_files'] = changed_files == ['engine/independent_strength.py', 'engine/touch_entry_strength.py']
    helper_ast = ast.parse(helper_path.read_text(encoding='utf-8'))
    numeric_constants = sorted({node.value for node in ast.walk(helper_ast)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float)})
    checks['no_price_date_or_weight_numeric_constants'] = set(numeric_constants) <= {0, 1, 2, 1000, DAY}
    checks['helper_does_not_import_selector_or_trading'] = not any(isinstance(node, (ast.Import, ast.ImportFrom)) and any('engine' in name.name or 'trading' in name.name for name in node.names) for node in ast.walk(helper_ast))

    snapshot_path = PREV / 'public_result/snapshot.json'
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    snapshot = read(snapshot_path)
    full = [SimpleNamespace(open_time=b['open_time_ms']) for b in read(market_path)['bars'] if b['open_time_ms'] + DAY <= snapshot['as_of_ms']]
    checks['real_fixture_701_closed_bars'] = len(full) == 701
    results = {}
    for price in (114710.0, 114061.7, 116123.0):  # Test subjects only, never a detector input filter.
        row = next(r for r in snapshot['selection_audit'] if r['price'] == price)
        own = row['independent_strength']
        profile = own['profile']
        before = deepcopy(profile)
        observed = run(full, profile)
        ordinary_events = [e for e in profile['events'] if e['role'] in ('touch', 'near_touch') and e.get('confirms_level') is True and not e.get('entry_context_only')]
        lp_events = [e for e in profile['events'] if e['role'] in ('false_breakout', 'false_breakout_two_bar') and e.get('entry_context_only') is True]
        checks[f'{price}_ordinary_count_matches_native_distinct_contacts'] = observed['ordinary_contact_count'] == len({(e['index'], e['kind']) for e in ordinary_events})
        checks[f'{price}_LP_count_matches_native_distinct_patterns'] = observed['LP_pattern_count'] == len({(tuple(e['indices']), e['kind']) for e in lp_events})
        checks[f'{price}_LP2_each_counted_once'] = all(len(e['indices']) == 2 for e in observed['LP_confirmations'] if e['role'] == 'false_breakout_two_bar')
        checks[f'{price}_every_output_clock_exact_and_closed'] = all(e['known_at_ms'] == full[e['known_index']].open_time + DAY <= snapshot['as_of_ms'] for e in observed['ordinary_contacts'] + observed['LP_confirmations'])
        checks[f'{price}_own_profile_immutable'] = profile == before
        prefix_failures = []
        for e in lp_events:
            if e['role'] != 'false_breakout_two_bar':
                continue
            key = (e['index'], e['kind'], tuple(e['indices']))
            early = run(full[:e['known_index']], profile)['LP_confirmations']
            ready = run(full[:e['known_index'] + 1], profile)['LP_confirmations']
            identify = lambda x: (x['index'], x['kind'], tuple(x['indices']))
            if key in set(map(identify, early)) or key not in set(map(identify, ready)):
                prefix_failures.append(key)
        checks[f'{price}_all_real_LP2_prefix_boundaries'] = not prefix_failures
        results[str(price)] = dict(price=price, native_score=own['score'],
            native_decision=row['decision'], evidence=observed,
            all_geometry_roles_preserved=True, no_strength_recalculation=True)

    sources = [Path(__file__), helper_path, CANDIDATE / 'engine/independent_strength.py',
               OUT / 'candidate_features/engine/touch_entry_strength.py',
               PREV / 'candidate/engine/independent_strength.py', snapshot_path, market_path,
               OUT / 'author_answers.json', OUT / 'lp_entry_confirmation.json',
               OUT / 'source_preferences_v41.json', OUT / 'numeric_trial_decision.json']
    bindings = {rel(p): sha(p) for p in sources}
    for name in old_files:
        bindings[rel(PREV / 'candidate' / name)] = old_files[name]
    for name in new_files:
        bindings[rel(CANDIDATE / name)] = new_files[name]
    report = dict(schema='independent_touch_entry_feature_review_v1',
        all_checks_passed=all(checks.values()), checks=checks, source_hashes=bindings,
        changed_candidate_python_files=changed_files, numeric_constants_in_helper=numeric_constants,
        real_profiles=results, selector_or_PN_rerun=False,
        corrected_guard_gap=dict(
            previous_variant='candidate_features',
            observation='A contradictory explicit future known_at_ms was ignored and replaced with the close derived from known_index.',
            correction='Only present time, known_time and known_at_ms are checked against exact event/known bar clocks. Missing legacy fields remain valid.',
            scope='candidate_confirmations only; previous variants were not edited.'),
        numeric_strength_experiment_endorsed=False, new_numeric_weight_authorized=False,
        expected_scope='Data-only recognition of already classified own ordinary contacts and LP patterns; no new eligibility, scoring or entry authority.',
        limitations=[
            'The helper consumes the native own profile; it is not an independent geometric LP/prebar detector.',
            'Input bars must be the closed daily frame, enforced by the existing comparator caller.',
            'LP2 is one recognized entry pattern. The record retains both physical bars; no per-touch numeric equality or profitable trade outcome is inferred.',
            'Historical prices can have contacts before their technical origin. These records do not establish historical entry availability.',
            'Full native output equivalence is checked by the separate root public replay, not recomputed by this bounded review.'
        ])
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(checks),
        failed_checks=[k for k, v in checks.items() if not v], report_sha256=sha(HERE / 'report.json'))))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
