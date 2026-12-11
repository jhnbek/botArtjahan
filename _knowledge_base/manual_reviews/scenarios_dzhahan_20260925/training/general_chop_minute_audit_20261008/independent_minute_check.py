"""Check saved paired quote replay independently of the replay implementation.

Rebuild signal consumption and headline counts from every saved quote.
This verifies report consistency/causality, not fills or trading profitability.
"""
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
IDS = (37, 38, 201, 250, 376, 387)
HOUR = 3_600_000
sources = {}


def record(path, expected=None):
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    assert expected is None or value == expected, str(path)
    sources[path.relative_to(ROOT).as_posix()] = value
    return path


def main():
    records = []
    for sid in IDS:
        report = json.loads(record(OUT / f'minute_case_{sid}.json').read_text(encoding='utf8'))
        assert report['all_checks_passed'] and report['minute_observations'] == 1800
        assert not report['profitability_evaluated'] and report['signals_are_not_fills']
        for group in ('source_sha256', 'code_sha256'):
            for name, expected in report[group].items():
                record(ROOT / name, expected)
        with gzip.open(record(OUT / report['quote_file'], report['quote_sha256']), 'rt', encoding='utf8') as stream:
            quotes = [json.loads(line) for line in stream]
        assert len(quotes) == 1800
        seen = {v: set() for v in ('before', 'current')}
        emitted = {v: [] for v in seen}
        counts = Counter()
        for index, row in enumerate(quotes):
            at = report['permission_ms'] + index * 60_000
            assert row['at_ms'] == at < report['original_deadline_ms']
            assert row['cutoff_ms'] == at // HOUR * HOUR
            assert datetime.fromisoformat(row['utc']).timestamp() * 1000 == at
            for variant in seen:
                raw, consumed = row[variant]['raw'], row[variant]['consumed']
                assert raw['observed_at_ms'] == at
                assert raw['decision_time_ms'] <= row['cutoff_ms']
                if raw['execution_signal']:
                    assert raw['action'] in ('long', 'short')
                    counts[('before' if variant == 'before' else 'current') + '_raw_signals'] += 1
                    expiry = raw['setup_expiry']
                    assert expiry['deadline_ms'] == report['original_deadline_ms']
                    assert not expiry['expired'] and expiry['active']
                    duplicate = raw['setup_cycle'] in seen[variant]
                    assert consumed['execution_signal'] is (not duplicate)
                    assert consumed['duplicate_signal_suppressed'] is duplicate
                    if duplicate:
                        counts[variant + '_suppressed_duplicates'] += 1
                        assert consumed['action'] == 'wait'
                    else:
                        seen[variant].add(raw['setup_cycle'])
                        assert consumed['action'] == raw['action']
                        emitted[variant].append((at, row['observed_M1_open'], raw['action']))
                else:
                    assert not consumed['execution_signal']
                assert not consumed['fill_confirmed']
            for mode in ('raw', 'consumed'):
                changed = ((row['before'][mode]['action'], row['before'][mode]['execution_signal']) !=
                           (row['current'][mode]['action'], row['current'][mode]['execution_signal']))
                assert row[mode + '_action_changed'] is changed
                counts[mode + '_action_changes'] += changed
            if row['before']['raw']['execution_signal']:
                assert row['current']['raw']['execution_signal']
                assert row['current']['raw']['action'] == row['before']['raw']['action']
        for key, count in report['counts'].items():
            assert counts[key] == count, (sid, key, counts[key], count)
        for variant, events in emitted.items():
            saved = [(r['at_ms'], r['price'], r['action']) for r in report['signals'][variant]]
            assert events == saved
            assert seen[variant] == set(report['final_consume_once_memory'][variant]['emitted_cycles'])
            expiry = report['expiry_checks'][variant]
            assert not expiry['execution_signal'] and expiry['setup_expiry']['expired']
        assert len(report['M1_H1_checks']) == 30
        assert all(row['OHLC_equal'] for row in report['M1_H1_checks'])
        records.append(dict(scenario_id=sid, quotes=len(quotes), counts=dict(counts),
                            signals_reconstructed=emitted, all_checks_passed=True))
    record(Path(__file__))
    result = dict(all_checks_passed=True, completed_utc=datetime.now(timezone.utc).isoformat(),
                  cases=len(records), paired_quotes=sum(r['quotes'] for r in records), records=records,
                  checks=['all source/code SHA', 'chronology and closed-hour cutoff',
                          'independent consume-once reconstruction', 'all headline counts',
                          'preservation of previous raw entries', 'original 30h expiry',
                          'no fill claims', 'M1-H1 aggregation assertions'],
                  limitations=['Signals at observed M1 opens, not every tick or actual fills.',
                               'Code review and saved output audit do not prove directional correctness.',
                               'Partial D1 ledger may omit author prerequisites; source review remains separate.'],
                  source_sha256=sources)
    with (OUT / 'independent_minute_check.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(all_checks_passed=True, cases=len(records), paired_quotes=10_800)))


if __name__ == '__main__':
    main()
