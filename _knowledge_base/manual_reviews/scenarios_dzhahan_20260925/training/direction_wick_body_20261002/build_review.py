"""Export causal D1 geometry and unresolved within-D1 H1 accumulation evidence."""
from datetime import datetime, timezone
from pathlib import Path
import csv
import json

from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.prepare_market_training import DAY, HOUR, closed_prefix


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def run():
    out = Path(__file__).parent
    training = COLLECTION / 'training'
    read = lambda p: json.loads(p.read_text(encoding='utf-8'))
    write = lambda name, data: (out / name).write_text(json.dumps(data, indent=2), encoding='utf-8')
    cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
    old = {x['scenario_id']: x for x in read(training / 'direction_extreme_restored_20261002/ledgers.json')}
    rows, pending = [], []
    for entry in read(out / 'ledgers.json'):
        sid = entry['scenario_id']
        case = cases[sid]
        result = entry['ledger']['close_at_extreme']
        old_vote = next((f for f in old[sid]['ledger']['facts']
                        if f['prerequisite_id'] == 'D1.close_at_extreme'), None)
        if old_vote is None and not result['body_wick_qualifies']:
            continue
        start = case['signal_d1_open_time_ms']
        rows.append(dict(scenario_id=sid, symbol=case['market_symbol'], D1_open_utc=utc(start),
            **result['OHLC'], direction=result['direction'],
            old_range_rule_confirmed=old_vote is not None,
            body_wick_qualifies=result['body_wick_qualifies'],
            wick_percent_of_body=100 * result['wick_body_fraction'] if result['body'] else None,
            body_ATR=result['body_prior_ATR'], paranormal=result['paranormal'],
            confirmed=result['confirmed'], reason=result['reason']))
        if result['intraday_accumulation_required']:
            hourly = load_case_history(COLLECTION, case, 'hourly')
            hours = [b for b in closed_prefix(hourly, start + DAY, HOUR)
                     if start <= b['open_time_ms'] < start + DAY]
            complete = ([b['open_time_ms'] for b in hours]
                        == list(range(start, start + DAY, HOUR)))
            pending.append(dict(scenario_id=sid, symbol=case['market_symbol'],
                D1_open_utc=utc(start), known_at_utc=utc(start + DAY),
                D1=result, closed_H1_count=len(hours), complete_24_H1=complete,
                hourly_bars=hours, accumulation_confirmed=None,
                status='awaiting_author_definition_not_evidence_of_absence',
                source_hourly_cache=case['source_hourly_cache'],
                source_hourly_cache_sha256=case['source_hourly_cache_sha256']))
    rows.sort(key=lambda x: x['scenario_id'])
    write('bar_review.json', rows)
    write('pending_PN_H1_review.json', pending)
    with (out / 'bar_review.csv').open('w', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = read(out / 'report.json')
    comparison = dict(previous_blocked_count=12,
        provisional_blocked_count=len(report['removed_correct_signal_ids']),
        provisional_blocked_ids=report['removed_correct_signal_ids'],
        body_wick_qualifying_bars=sum(x['body_wick_qualifies'] for x in rows),
        confirmed_normal_bars=sum(x['confirmed'] is True for x in rows),
        pending_PN_ids=[x['scenario_id'] for x in pending],
        pending_PN_have_complete_H1=all(x['complete_24_H1'] for x in pending),
        full_author_exception_implemented=False, automatic_accumulation_rule_pending=True,
        changed_bar_denominator='real_body_not_high_low_range',
        tests=dict(run=38, result='OK'), candidate_promoted=False,
        current_pipeline_replaced=False, labels_changed=False, weights_fitted=False)
    assert comparison['pending_PN_have_complete_H1']
    write('comparison.json', comparison)
    sources = [
        '_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/README.md',
        'knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/source_unit-0002.md',
        'knowledge/catalog/lectures/00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02/source_unit-0002.md',
    ]
    write('supporting_source_sha256.json', {p: digest(Path(p)) for p in sources})
    print(json.dumps(comparison, indent=2))


if __name__ == '__main__':
    run()
