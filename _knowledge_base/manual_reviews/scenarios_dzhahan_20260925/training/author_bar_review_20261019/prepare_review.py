"""Prepare a real-OHLC comparison; preserve every author decision as recorded."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
PREVIOUS = T / 'unlabelled_origin_review_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
                   T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        target = checkpoint / source.name
        if not target.exists():
            shutil.copyfile(source, target)
    sys.path.insert(0, str(PREVIOUS))
    import render_bars as plot
    from PIL import Image, ImageDraw

    journal = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    entries = journal.read_text(encoding='utf-8-sig').splitlines()
    author = json.loads(entries[144])
    assert author['amendment_source'] == 'explicit_user_correction'
    assert author['price'] == 85211.738329556
    lines = [(83774.3, 'Робот: High 06.04.2025'),
             (author['price'], 'Ваша линия по журналу')]
    specifications = [
        ('2025-03-15', '2025-05-05', lines,
         [('2025-04-06', 'H', '6 апреля')], 'Контекст апрельского движения'),
        ('2025-03-29', '2025-04-12', lines,
         [('2025-04-06', 'H', 'Робот: 83 774,3')], 'Выбранный роботом бар крупнее'),
        ('2025-11-15', '2025-12-22', lines,
         [('2025-11-24', 'L', '24 ноября'), ('2025-12-01', 'L', '1 декабря')],
         'Поздние касания обеих линий'),
        ('2025-12-10', '2025-12-22', lines,
         [('2025-12-16', 'L', '16 декабря'), ('2025-12-17', 'L', '17 декабря')],
         'Ваше пояснение: чёткий лимит 16–17 декабря'),
    ]
    figure = Image.new('RGB', (2400, 1540), 'white')
    draw = ImageDraw.Draw(figure)
    boxes = [(25,100,1188,755), (1212,100,2375,755),
             (25,780,1188,1435), (1212,780,2375,1435)]
    metadata = [plot.panel(draw, box, *args) for box, args in zip(boxes, specifications)]
    draw.text((35, 25), 'BTC D1: бар робота 6 апреля 2025 и ваша линия 85 211,74',
              font=plot.font(32), fill='#172c44')
    draw.text((35, 1460), 'UTC. Бары: вертикаль High–Low; слева Open, справа Close. '
              'Синяя — робот, оранжевая — ваша линия.', font=plot.font(22), fill='#526173')
    draw.text((35, 1495), 'Ваше предпочтение между этими двумя линиями ещё не установлено. '
              'Декабрьские подтверждения не приписаны апрельскому решению.',
              font=plot.font(20), fill='#526173')
    target = OUT / 'charts/BTC_April6_vs_author85211.png'
    target.parent.mkdir(exist_ok=True)
    figure.save(target)
    write('charts/BTC_April6_vs_author85211.json', {
        'generated_utc': datetime.now(timezone.utc).isoformat(),
        'raw_source': plot.RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(plot.RAW),
        'plot_source': (PREVIOUS / 'render_bars.py').relative_to(ROOT).as_posix(),
        'plot_source_sha256': sha(PREVIOUS / 'render_bars.py'),
        'journal_source': journal.relative_to(ROOT).as_posix(), 'journal_sha256': sha(journal),
        'author_source_lines': [107, 145], 'author_quote': author['human_explanation'],
        'manual_price_not_exact_bar_extreme': author['price'],
        'robot_origin_price': 83774.3, 'robot_origin_date_UTC': '2025-04-06',
        'panels': metadata, 'synthetic_data': False, 'author_preference_inferred': False,
        'image_sha256': sha(target),
    })
    previous_runtime = json.loads((PREVIOUS / 'runtime_before.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT / path) == digest for path, digest in previous_runtime.items())
    write('runtime_before.json', previous_runtime)
    print({'chart': target.relative_to(ROOT).as_posix(), 'runtime_bindings': len(previous_runtime)})


if __name__ == '__main__':
    main()
