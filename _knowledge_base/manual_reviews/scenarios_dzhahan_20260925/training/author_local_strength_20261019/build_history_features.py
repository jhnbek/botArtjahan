"""Expose omitted history for all saved candidates; no labels influence computation."""
from datetime import datetime, timezone
from copy import deepcopy
from prepare_history import OUT, T, ROOT, BASE, RAW, read, write, sha
from full_history_strength_context import (
    DAY, closed_history, historical_strength_context, separate_origin_and_later_evidence,
)


def main():
    snapshot_path = BASE / 'result/snapshot.json'
    raw_path = BASE / 'result/preselection.json'
    snapshot = read(snapshot_path)
    raw = read(raw_path)
    bars = closed_history(read(RAW)['bars'], snapshot['as_of_ms'])
    by_time = {b['open_time_ms']: i for i, b in enumerate(bars)}
    records = {r['price']: r for r in snapshot['selection_audit']}
    offsets = {by_time[round(datetime.fromisoformat(v['bsu_time']).timestamp() * 1000)]
               - v['bsu_index'] for v in raw}
    assert len(offsets) == 1
    offset = offsets.pop()
    features = []
    for level in raw:
        origin = level['bsu_index'] + offset
        record = records[level['price']]
        assert record['bsu_index'] == origin
        context = historical_strength_context(bars, level['price'], origin, offset)
        context['origin_kind'] = level['structure'].get('kind')
        context['structural_profile_available'] = bool(level['structure'])
        context['origin_date_UTC'] = bars[origin]['open_time'][:10]
        context['current_closed_snapshot_evidence'] = separate_origin_and_later_evidence(record)
        context['current_evidence_available_as_of_ms'] = snapshot['as_of_ms']
        context['current_evidence_backdated_to_origin'] = False
        features.append(context)

    # Causal checks: pre-origin context must ignore later movement, including the
    # origin bar's future close; unfinished bars never enter the closed history.
    subject = next(v for v in raw if v['price'] == 83774.3)
    origin = subject['bsu_index'] + offset
    expected = historical_strength_context(bars, subject['price'], origin, offset)
    mutated = deepcopy(bars)
    for b in mutated[origin:]:
        for key in ('open', 'high', 'low', 'close'):
            b[key] *= 2
    assert historical_strength_context(mutated, subject['price'], origin, offset) == expected
    at_open = bars[origin]['open_time_ms']
    assert len(closed_history(read(RAW)['bars'], at_open)) == origin
    assert all(v['full_retained_pre_origin']['last_close_ms'] is None
               or v['full_retained_pre_origin']['last_close_ms'] <= v['origin_open_ms']
               for v in features)
    selected = [v for v in features if v['current_closed_snapshot_evidence']['working_decision'] == 'kept']
    # The named dates below verify the author's example only; the generic
    # feature above has no date constants, target price list or author inputs.
    author_window = [(i, b) for i, b in enumerate(bars)
                     if '2025-02-25' <= b['open_time'][:10] <= '2025-03-21']
    hits = [i for i, b in author_window if b['low'] <= subject['price'] <= b['high']]
    assert len(author_window) == 25 and max(i for i, _ in author_window) < offset
    assert len(hits) == 17
    summary = {
        'schema': 'closed_full_history_strength_feature_observation_v1',
        'as_of_ms': snapshot['as_of_ms'], 'raw_candidate_count': len(raw),
        'selected_count': len(selected), 'local_window_offset': offset,
        'local_window_first_open': bars[offset]['open_time'],
        'raw_candidates_with_omitted_range_intersections': sum(
            bool(v['earlier_than_local_candidate_window']['range_intersection_count']) for v in features),
        'selected_with_omitted_range_intersections': sum(
            bool(v['earlier_than_local_candidate_window']['range_intersection_count']) for v in selected),
        'author_example_check': {'price': subject['price'], 'bar_count': len(author_window),
                                 'range_intersection_indices': hits, 'range_intersection_count': len(hits),
                                 'all_example_bars_outside_local_window': True,
                                 'intersections_not_claimed_as_LP_or_strength': True},
        'checks': {'all_raw_candidates_observed': len(features) == 598,
                   'future_price_changes_do_not_alter_pre_origin_context': True,
                   'unfinished_D1_excluded_at_origin_open': True,
                   'all_sampled_prior_OHLC_closed_by_origin_open': True,
                   'origin_extreme_availability_at_open_not_claimed': True,
                   'current_scores_not_backdated_to_origin': True,
                   'author_dates_not_inputs_to_generic_feature': True},
        'changes': {'candidate_window_changed': False, 'working_selection_changed': False,
                    'scoring_changed': False, 'model_changed': False,
                    'automatic_blacklist_added': False},
        'baseline_83774_working_selection_still_fails_new_author_label': True,
        'general_selection_correction_completed': False,
        'sources': {p.relative_to(ROOT).as_posix(): sha(p) for p in [RAW, snapshot_path, raw_path]},
    }
    assert all(summary['checks'].values())
    write('history_features.json', {'summary': summary, 'features': features})
    write('history_features_summary.json', summary)
    print({k: summary[k] for k in ['raw_candidate_count', 'selected_count',
                                  'raw_candidates_with_omitted_range_intersections',
                                  'selected_with_omitted_range_intersections']})


if __name__ == '__main__':
    main()
