"""Render the author's stated witnesses and save a continuation checkpoint."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
BASE = T / 'mirror_availability_20261016'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, data):
    target = OUT / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
                   T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        target = checkpoint / source.name
        if not target.exists():
            shutil.copyfile(source, target)
    runtime = read(T / 'author_local_strength_20261019/runtime_before.json')
    assert all(sha(ROOT / path) == digest for path, digest in runtime.items())
    write('runtime_before.json', runtime)
    sys.path.insert(0, str(T / 'unlabelled_origin_review_20261016'))
    import render_bars as plot
    from PIL import Image, ImageDraw
    lines = [(90025., 'Ваша рабочая линия'), (90599.9, 'Робот: 4 января'),
             (90589.8, 'Прежний робот: 13 декабря')]
    panels = [
        ('2025-11-15', '2026-01-20', lines,
         [('2025-11-27', 'L', '27 ноября'), ('2026-01-12', 'L', '12 января')],
         'Положение уровня в общем движении'),
        ('2025-11-24', '2025-12-02', lines,
         [('2025-11-27', 'L', '27 ноября'), ('2025-11-28', 'L', '28 ноября'),
          ('2025-11-29', 'L', '29 ноября')], 'Три названных ноябрьских бара'),
        ('2026-01-06', '2026-01-16', lines,
         [('2026-01-12', 'L', '12 января')], 'Позднее подтверждение и движение'),
        ('2025-12-10', '2026-01-08', lines,
         [('2025-12-13', 'H', '13 декабря'), ('2026-01-04', 'L', '4 января')],
         'Бары, которые ранее сравнивал робот'),
    ]
    image = Image.new('RGB', (2400, 1540), 'white')
    draw = ImageDraw.Draw(image)
    boxes = [(25,100,1188,755), (1212,100,2375,755),
             (25,780,1188,1435), (1212,780,2375,1435)]
    metadata = [plot.panel(draw, box, *spec) for box, spec in zip(boxes, panels)]
    draw.text((35, 25), 'BTC: авторская линия 90 025 и подтверждающие бары',
              font=plot.font(32), fill='#172c44')
    draw.text((35, 1460), 'D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. '
              'Синяя линия — ваш выбор 90 025.', font=plot.font(22), fill='#526173')
    draw.text((35, 1495), 'Названные бары показаны как свидетельства уровня; '
              'новый единственный БСУ по ответу не назначен.', font=plot.font(20), fill='#526173')
    chart = OUT / 'charts/BTC_90025_confirmations.png'
    chart.parent.mkdir(exist_ok=True)
    image.save(chart)
    requested = ['2025-11-27', '2025-11-28', '2025-11-29', '2026-01-12']
    bars = read(RAW)['bars']
    witnesses = []
    for i, row in enumerate(bars):
        if row['open_time'][:10] in requested:
            witnesses.append({
                'date_UTC': row['open_time'][:10], 'global_index': i,
                'OHLC': {key: row[key] for key in ('open', 'high', 'low', 'close')},
                'low_minus_line': row['low'] - 90025.,
                'low_distance_percent': (row['low'] - 90025.) / 90025. * 100,
                'author_named_witness': True,
                'exact_price_touch_inferred': row['low'] == 90025.,
            })
    assert len(witnesses) == 4
    write('witnesses.json', {
        'manual_working_price': 90025., 'author_named_witnesses': witnesses,
        'raw_source': RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(RAW),
        'earlier_unrepeated_witnesses_not_rejected': ['2025-11-30', '2026-01-11'],
        'new_exact_BSU_assigned': False,
    })
    write('charts/BTC_90025_confirmations.json', {
        'raw_source': RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(RAW),
        'panels': metadata, 'synthetic_data': False, 'chart_sha256': sha(chart),
    })
    previous = read(T / 'author_local_strength_20261019/questions.json')
    write('questions.json', {
        'updated_utc': datetime.now(timezone.utc).isoformat(),
        'resolved': previous['resolved'] + [{
            'id': 'BTC_winter_90599_90589_working_level_and_origin',
            'status': 'answered_working_price_and_witnesses',
            'answer_source': 'author_reply.json', 'manual_working_price': 90025.,
            'witness_dates_UTC': requested, 'new_exact_BSU_assigned': False,
            'robot_neighbor_existence_negated': False,
        }],
        'pending': [q for q in previous['pending']
                    if q['id'] != 'BTC_winter_90599_90589_working_level_and_origin'],
        'deferred': [{'price': 84244., 'origin_date_UTC': '2025-04-05',
                      'status': 'unknown_not_asked'}],
        'new_questions_sent': 0,
    })
    print({'witnesses': len(witnesses), 'winter_question_answered': True, 'new_questions': 0})


if __name__ == '__main__':
    main()
