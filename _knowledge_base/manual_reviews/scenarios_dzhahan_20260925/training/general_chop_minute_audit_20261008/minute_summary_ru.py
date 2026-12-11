"""Readable first-signal comparison; independently check saved quote accounting."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    verification = read(OUT/'minute_verification.json')
    assert verification['all_checks_passed']
    for name, expected in verification['artifacts_sha256'].items():
        assert sha(OUT/name) == expected
    summary = read(OUT/'minute_summary.json')
    rows, checks = [], []
    for record in summary['records']:
        sid = record['scenario_id']
        case = read(OUT/f'minute_case_{sid}.json')
        with gzip.open(OUT/case['quote_file'], 'rt', encoding='utf-8') as f:
            observations = [json.loads(line) for line in f]
        assert len(observations) == 1800
        assert [r['at_ms'] for r in observations] == list(range(case['permission_ms'], case['original_deadline_ms'], 60_000))
        for variant in ('before', 'current'):
            seen, emitted = set(), []
            for q in observations:
                raw, consumed = q[variant]['raw'], q[variant]['consumed']
                repeated = raw['execution_signal'] and raw['setup_cycle'] in seen
                assert consumed['duplicate_signal_suppressed'] == repeated
                assert consumed['fill_confirmed'] is False
                expected = bool(raw['execution_signal'] and not repeated)
                assert consumed['execution_signal'] == expected
                assert consumed['action'] == (raw['action'] if expected else 'wait')
                if expected:
                    seen.add(raw['setup_cycle'])
                    emitted.append((q['at_ms'], q['observed_M1_open'], consumed['action']))
            assert emitted == [(r['at_ms'], r['price'], r['action']) for r in case['signals'][variant]]
            checks.append(dict(scenario_id=sid, variant=variant, observations=1800,
                reconstructed_emission_count=len(emitted), duplicate_accounting_matches=True))
        row = {'Номер': sid, 'Монета': record['symbol'], 'Уровень': record['level']}
        for variant, title in (('before', 'До общего правила'), ('current', 'С общим правилом')):
            first = record['first_chronological'][variant]
            row[f'{title}: первый сигнал UTC'] = first['utc'] if first else ''
            row[f'{title}: направление первого'] = first['action'] if first else ''
            row[f'{title}: цена первого'] = first['price'] if first else ''
            for side in ('long', 'short'):
                s = record['first_per_side'][variant][side]
                row[f'{title}: первый {side.upper()} UTC'] = s['utc'] if s else ''
                row[f'{title}: цена {side.upper()}'] = s['price'] if s else ''
                row[f'{title}: условие {side.upper()}'] = s['selected_setup'] if s else ''
        row.update({'Изменившихся минутных решений до подавления повторов': record['counts']['raw_action_changes'],
            'Изменившихся минут после подавления повторов': record['counts']['consumed_action_changes'],
            'Область сравнения': '30 часов от закрытия исходного D1; обе стороны учитываются отдельно',
            'Ограничение': 'Сигнал не означает исполненную сделку. Только фактические M1 Open. До поправки поджатия/закругления №38.'})
        rows.append(row)
    target = OUT/'minute_comparison.csv'
    with target.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader(); writer.writerows(rows)
    result = dict(all_checks_passed=True, observations_checked=21600,
        checks=checks, csv_rows=len(rows), chronological_and_per_side_first_separate=True,
        outputs_sha256={target.name: sha(target)}, source_sha256={
            'minute_summary.json': sha(OUT/'minute_summary.json'),
            'minute_verification.json': sha(OUT/'minute_verification.json'),
            'minute_summary_ru.py': sha(Path(__file__))})
    with (OUT/'minute_presentation_verification.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2); f.write('\n')
    print(json.dumps(dict(all_checks_passed=True, csv_rows=6, csv_sha256=sha(target))))


if __name__ == '__main__':
    main()
