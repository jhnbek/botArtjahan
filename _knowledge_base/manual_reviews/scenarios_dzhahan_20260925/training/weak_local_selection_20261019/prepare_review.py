"""Save continuation inputs and render the unresolved April 5 comparison."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
BASE = T / 'author_90025_review_20261019'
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
    runtime = read(BASE / 'runtime_before.json')
    assert all(sha(ROOT / path) == digest for path, digest in runtime.items())
    write('runtime_before.json', runtime)
    sys.path.insert(0, str(T / 'unlabelled_origin_review_20261016'))
    import render_bars as plot
    from PIL import Image, ImageDraw
    lines = [(85211.738329556, 'Ваша граница канала'),
             (84244., 'Робот: High 5 апреля'), (83774.3, '6 апреля: уже отвергнут')]
    panels = [
        ('2025-02-25', '2025-04-25', lines,
         [('2025-04-05', 'H', '5 апреля')], 'Общее движение и место апрельской опоры'),
        ('2025-04-01', '2025-04-10', lines,
         [('2025-04-05', 'H', '5 апреля'), ('2025-04-06', 'H', '6 апреля')],
         'Исходный бар и ближайшие соседи'),
        ('2025-04-15', '2025-04-25', lines,
         [('2025-04-18', 'L', '18 апреля'), ('2025-04-19', 'L', '19 апреля')],
         'Поздние подтверждения, которые учитывает робот'),
        ('2025-11-20', '2025-12-31', lines,
         [('2025-11-24', 'L', '24 ноября'), ('2025-12-16', 'L', '16 декабря'),
          ('2025-12-17', 'L', '17 декабря')], 'Ваша зимняя граница 85 211'),
    ]
    image = Image.new('RGB', (2400, 1540), 'white')
    draw = ImageDraw.Draw(image)
    boxes = [(25,100,1188,755), (1212,100,2375,755),
             (25,780,1188,1435), (1212,780,2375,1435)]
    metadata = [plot.panel(draw, box, *spec) for box, spec in zip(boxes, panels)]
    draw.text((35,25), 'BTC: отдельная опора 84 244 от 5 апреля 2025',
              font=plot.font(32), fill='#172c44')
    draw.text((35,1460), 'D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. '
              'Вопрос по 6 апреля уже разрешён.', font=plot.font(22), fill='#526173')
    draw.text((35,1495), '84 244 найден как исходный уровень; сейчас исключён из рабочего набора '
              'из-за соседней линии.', font=plot.font(20), fill='#526173')
    chart = OUT / 'charts/BTC_Apr5_84244_vs_author85211.png'
    chart.parent.mkdir(exist_ok=True)
    image.save(chart)
    write('charts/BTC_Apr5_84244_vs_author85211.json', {
        'raw_source': RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(RAW),
        'panels': metadata, 'synthetic_data': False, 'chart_sha256': sha(chart),
        'future_confirmations_displayed_retrospectively': True,
    })
    previous = read(BASE / 'questions.json')
    if not (OUT / 'questions.json').exists():
        write('questions.json', {
            'updated_utc': datetime.now(timezone.utc).isoformat(),
            'resolved': previous['resolved'], 'pending': previous['pending'],
            'prepared': [{'id':'BTC_84244_April5_origin_quality', 'status':'prepared_not_sent',
                'price':84244., 'origin_date_UTC':'2025-04-05', 'author_label':None,
                'chart':'charts/BTC_Apr5_84244_vs_author85211.png'}],
            'new_questions_sent':0,
        })
    print({'runtime_bindings_unchanged':len(runtime), 'comparison_prepared':True})


if __name__ == '__main__':
    main()
