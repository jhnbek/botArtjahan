"""Replay each explicitly dated historical label only against its original price and bar."""
from collections import Counter, defaultdict
from frames import HERE, TRAINING, date_of, load_frames, read, save

BENCHMARK = TRAINING / 'level_revision_20261013/history/benchmark.json'
MODES = {'negative_robot_origin', 'negative_confirmation_link', 'negative_type', 'positive_typed_origin'}


def inspect(case, frame):
    if frame['cutoff_date'] <= max(case['origin'], case['marker_day'] or ''):
        return {'result': 'before_dated_bar_closed'}
    row = frame['index'].get((case['price'], case['origin']))
    if row is None:
        return {'result': 'no_identical_source_in_candidates'}
    kind = case['kind']
    obs = {'native_working': row['decision'] == 'kept', 'decision': row['decision'],
           'reasons': row['reasons'], 'native_types': row['native_types'],
           'native_turn_flag': row['native_turn'], 'own_turn_flag': row['own_turn'],
           'own_leg': row['own_leg'], 'representative': row['representative'], 'stronger': row['stronger']}
    if kind == 'negative_robot_origin':
        result = 'working_despite_archived_rejection' if obs['native_working'] else 'outside_working_set'
    elif kind == 'negative_confirmation_link':
        key = [case['marker_day'], case['marker_side']]
        ordinary = [list(e) for e in row['touches'] if list(e[:2]) == key]
        obs['ordinary_contacts_at_marker'] = ordinary
        obs['own_profile_events_at_marker'] = [list(e) for e in row['events'] if list(e[:2]) == key]
        result = 'rejected_marker_counted_as_contact' if ordinary else 'marker_not_counted_as_contact'
    else:
        expected = set(case['types'])
        present = expected.intersection(row['native_types'])
        obs['observed_requested_tags'] = sorted(present)
        if not expected:
            result = 'no_machine_readable_type_in_source'
        elif 'LEVEL-S0004' in {r['id'] for r in case['records']}:
            # Written assessment identifies the March origin but the benchmark row points to September.
            result = 'different_dated_bar_in_written_label'
        elif kind == 'positive_typed_origin':
            result = 'all_expected_tags_present' if present == expected else 'expected_tags_missing'
        elif len(expected) == 1:
            result = 'rejected_tag_present' if present else 'rejected_tag_absent'
        else:
            # Rejection of a combined review category is not an individual label for each tag.
            result = 'combined_category_overlap' if present else 'combined_category_absent'
    return {**obs, 'result': result}


def run(frames):
    records = read(BENCHMARK)['records']
    groups = {}
    for r in records:
        if r['status'] != 'active' or r['kind'] not in MODES or not r['origin_date']:
            continue
        types = tuple(sorted(r.get('expected_types', r.get('rejected_types', [])) or []))
        day = date_of(r['rejected_bar_open_time_ms']) if r.get('rejected_bar_open_time_ms') else None
        key = (r['kind'], r['price'], r['origin_date'], types, day, r.get('rejected_marker_kind'))
        case = groups.setdefault(key, dict(kind=key[0], price=key[1], origin=key[2], types=types,
                                          marker_day=day, marker_side=key[5], records=[], frames={}))
        case['records'].append({'id': r['id'], 'wording': r['saved_author_wording'],
                                'source': r['source_evidence']})
    btc = [{'tag': f['tag'], 'index': {(r['price'], r['origin']): r for r in f['rows']},
            'cutoff_date': date_of(f['cutoff'])} for f in frames if f['tag'] != 'WLD']
    counts = defaultdict(Counter)
    for case in groups.values():
        obs = {f['tag']: inspect(case, f) for f in btc}
        case['frames'] = obs
        unique_results = {v['result'] for v in obs.values() if 'decision' in v}
        case['observed_results'] = sorted(unique_results)
        counter = counts[case['kind']]
        counter['distinct_cases'] += 1
        counter['original_rows'] += len(case['records'])
        counter['exact_identity_observed'] += bool(unique_results)
        for result in unique_results:
            counter[result] += 1
    report = {'source': BENCHMARK.relative_to(TRAINING).as_posix(),
              'scope': 'Historical benchmark status at recording, not a substitute for subsequent author decisions. '
                       'Repeated frame observations of a single label count once per outcome. '
                       'Combined types are not individually rejected. A candidate tag is separate from working status.',
              'counts': dict(counts), 'cases': list(groups.values())}
    save(HERE / 'author_cases.json', report)
    print(dict(counts))
    return report


if __name__ == '__main__':
    run(load_frames())
