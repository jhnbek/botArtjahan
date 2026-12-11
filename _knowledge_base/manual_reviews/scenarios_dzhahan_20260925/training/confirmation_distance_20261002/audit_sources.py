"""Read-only market audit for the latest author corrections to129 and195."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_confirmation_zone_policy import predict_with_confirmation_zone_policy
from knowledge_bot.train_market_scenario_models import load_prepared_cases

C = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
T = C / 'training'
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def bar(row):
    return {key: row[key] for key in ('open_time_ms', 'close_time_ms', 'open', 'high', 'low', 'close')}


def main():
    # verify_minutes preserves the existing project-relative cache provenance.
    if Path.cwd().resolve() != ROOT:
        raise ValueError('run_audit_from_repository_root')
    cases, _, provenance = load_prepared_cases(C)
    by_id = {case['scenario_id']: case for case in cases}
    author_path = T / 'author_confirmation_distance_129_195_20261002.json'
    author = read(author_path)
    assert {row['scenario_id'] for row in author['corrections']} == {129, 195}
    model_path = T / 'unified_setup_candidate/model.json'
    model = read(model_path)
    states_path = T / 'unified_setup_candidate/feature_states.jsonl'
    states = [json.loads(line) for line in states_path.read_text(encoding='utf-8').splitlines()]
    summaries = []
    for sid in (129, 195):
        case = by_id[sid]
        assert case['split'] == 'train' and case['direction'] == 'long'
        history = {tf: load_case_history(C, case, tf) for tf in ('daily', 'hourly')}
        state = next(row for row in states if row['scenario_id'] == sid)
        level = case['level']
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        zone = [level * 1.002, level * 1.003]
        start = case['signal_d1_open_time_ms'] + DAY
        deadline = start + 30 * HOUR
        post = [b for b in history['hourly'] if start <= b['open_time_ms'] < deadline]
        assert len(post) == 30
        assert [b['open_time_ms'] for b in post] == list(range(start, deadline, HOUR))
        full = next(b for b in post if b['low'] > bounds[1])
        known = full['close_time_ms']
        after = [b for b in post if b['open_time_ms'] >= known]
        hits = [b for b in after if b['low'] <= zone[1] and b['high'] >= zone[0]]
        invalid = next((b for b in after if b['close'] <= level), None)

        def decision(at, price, closed_only=False):
            cutoff = at // HOUR * HOUR
            daily, hourly = history['daily'], history['hourly']
            if closed_only:
                daily = [b for b in daily if b['close_time_ms'] <= cutoff // DAY * DAY]
                hourly = [b for b in hourly if b['close_time_ms'] <= cutoff]
            return predict_with_confirmation_zone_policy(
                daily, hourly, level, cutoff, case['signal_d1_open_time_ms'], model,
                entry_policy='after_full_H1_zone', level_bounds=bounds,
                price_event={'price': price, 'observed_at_ms': at})

        at_confirmation = decision(known, full['close'])
        assert at_confirmation['action'] == 'wait'
        assert at_confirmation['confirmation_zone_policy']['confirmation_known_at_ms'] == known
        hourly_observations = []
        for b in post:
            for kind, at, price in [('open', b['open_time_ms'], b['open']), ('close', b['close_time_ms'], b['close'])]:
                d = decision(at, price)
                hourly_observations.append({'field': kind, 'at_ms': at, 'price': price,
                                            'action': d['action'], 'reason': d['reason']})
        at_expiry = decision(deadline, post[-1]['close'])
        assert at_expiry['action'] == 'wait' and at_expiry['setup_expiry']['expired']

        paths = ([T / 'prior_atr_followup_20261002/minutes/129.json'] if sid == 129 else
                 [T / 'entry_family_candidate/minutes/195.json', OUT / 'minutes/195.json'])
        verified = []
        by_minute = {}
        for path in paths:
            data = verify_minutes(path, case, history['hourly'])
            verified.append({'path': str(path.relative_to(T)).replace('\\', '/'),
                             'sha256': sha(path), 'source_cache_sha256': data['source_cache_sha256'],
                             'cache_path': data['cache_path'], 'cache_file_sha256': sha(Path(data['cache_path'])),
                             'start_ms': data['start_ms'], 'end_ms_exclusive': data['end_ms_exclusive'],
                             'count': len(data['bars']), 'continuous': True, 'aggregates_exactly_to_validated_H1': True})
            for b in data['bars']:
                if b['open_time_ms'] in by_minute:
                    assert by_minute[b['open_time_ms']] == b
                by_minute[b['open_time_ms']] = b
        minute = [by_minute[at] for at in sorted(by_minute)]
        minute_ranges = [b for b in minute if known <= b['open_time_ms'] < deadline
                         and b['low'] <= zone[1] and b['high'] >= zone[0]]
        observations = []
        for b in minute:
            for kind, at, price in [('open', b['open_time_ms'], b['open']), ('close', b['close_time_ms'], b['close'])]:
                if known <= at < deadline and zone[0] <= price <= zone[1]:
                    observations.append({'field': kind, 'observed_at_ms': at, 'utc': utc(at), 'price': price})
        first_observation = observations[0] if observations else None
        first_decision = None
        if first_observation:
            first_decision = decision(first_observation['observed_at_ms'], first_observation['price'])
            assert first_decision == decision(first_observation['observed_at_ms'], first_observation['price'], True)
            assert first_decision['action'] == 'long'
        if sid == 129:
            assert not hits and not observations
            assert not any(row['action'] != 'wait' for row in hourly_observations)
        else:
            assert first_observation['observed_at_ms'] == 1773623640000
            assert first_observation['price'] == 0.2688

        summaries.append({
            'scenario_id': sid, 'split': case['split'], 'symbol': case['market_symbol'],
            'author_disposition': 'skip_trade_keep_corpus_case' if sid == 129 else 'after_full_H1_zone',
            'level': level, 'level_bounds': bounds, 'zone_fraction': [0.002, 0.003], 'zone_prices': zone,
            'scenario_known_at_ms': start, 'scenario_known_utc': utc(start),
            'deadline_ms': deadline, 'deadline_utc': utc(deadline), 'deadline_is_exclusive': True,
            'full_H1_bar': bar(full), 'confirmation_known_at_ms': known, 'confirmation_known_utc': utc(known),
            'confirmation_close_distance_fraction': full['close'] / level - 1,
            'confirmation_close_decision': at_confirmation,
            'post_permission_H1_count': len(post), 'post_confirmation_H1_count': len(after),
            'post_confirmation_H1_min_low': min(b['low'] for b in after),
            'H1_zone_range_witnesses': [bar(b) for b in hits],
            'H1_range_is_retrospective_not_a_fill': True,
            'first_H1_zone_interval_utc': [utc(hits[0]['open_time_ms']), utc(hits[0]['close_time_ms'])] if hits else None,
            'closed_H1_side_invalidation': bar(invalid) if invalid else None,
            'hourly_open_close_observations': hourly_observations,
            'expiry_decision': at_expiry,
            'minute_sources': verified,
            'distinct_verified_minute_count': len(minute),
            'first_minute_range_witness': bar(minute_ranges[0]) if minute_ranges else None,
            'first_minute_range_interval_utc': [utc(minute_ranges[0]['open_time_ms']), utc(minute_ranges[0]['close_time_ms'])] if minute_ranges else None,
            'first_observed_minute_open_close_zone_price': first_observation,
            'first_observed_quote_policy_decision': first_decision,
            'future_truncation_preserves_first_zone_decision': True if first_decision else None,
            'no_later_zone_entry_before_30h_proved': not hits,
            'no_observation_or_fill_invented': True,
            'image_sha256': case['source_images_sha256'],
            'history_sha256': {case['source_hourly_cache']: sha(C / case['source_hourly_cache']),
                               case['source_daily_cache']: sha(C / case['source_daily_cache'])},
        })
    result = {
        'schema': 'closed_confirmation_distance_market_audit_v1', 'created_date': '2026-10-02',
        'author_source': str(author_path.relative_to(T)).replace('\\', '/'),
        'author_source_sha256': sha(author_path),
        'results': summaries,
        'conclusions': {
            '129': 'After full H1 at02:00, no remaining H1 through the30h deadline reaches the zone. Explicit zone policy naturally skips this case, with no late entry. Keep the case and author skip in supervision; no runtime-ID exclusion is needed for this replay.',
            '195': 'Full H1 is known at01:00. The first minute range witness is01:13-01:14; first observed minute O/C in the zone is01:14UTC at0.2688. This observed quote yields LONG under the explicit zone policy and frozen model.',
            '129_and195_original_immediate_entries': 'Both are withdrawn by latest author supervision; old reports and raw labels remain historical sources.',
        },
        'limits': [
            'Minute O/C is a reproducible observation protocol, not the exact first market tick or an order fill.',
            'Range witnesses are not inserted into the chronological execution stream.',
            'Zone prices use the existing supplied central level; image calibration is not a guaranteed exact exchange level.',
            'This audit does not train an automatic policy selector, infer a universal distance rule, remove a corpus case or fit the held-out test set.',
        ],
        'source_sha256': {
            'unified_setup_candidate/model.json': sha(model_path),
            'unified_setup_candidate/feature_states.jsonl': sha(states_path),
            'confirmation_distance_20261002/audit_sources.py': sha(Path(__file__)),
        },
        'code_sha256': {name: sha(ROOT / 'knowledge_bot' / name) for name in (
            'scenario_confirmation_zone_policy.py', 'scenario_setup_expiry.py',
            'scenario_entry_revision.py', 'scenario_prior_atr_chop.py',
            'scenario_entry_execution.py', 'unified_setup_pipeline.py',
            'evaluate_observed_entry_candidate.py', 'scenario_bybit_history.py')},
        'validated_preparation_provenance': provenance,
        'models_runtime_original_labels_and_historical_reports_changed': False,
        'automatic_order_execution_allowed': False,
    }
    output = OUT / 'market_audit.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'market_audit_sha256': sha(output), '129_H1_zone_hits': len(summaries[0]['H1_zone_range_witnesses']),
                      '195_first_observed_zone': summaries[1]['first_observed_minute_open_close_zone_price']}, indent=2))


if __name__ == '__main__':
    main()
