"""Retain the author's two historical windows and render their actual bars."""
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
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md',
                   T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        target = checkpoint / source.name
        if not target.exists():
            shutil.copyfile(source, target)
    runtime = read(T / 'author_bar_review_20261019/runtime_before.json')
    assert all(sha(ROOT / name) == digest for name, digest in runtime.items())
    write('runtime_before.json', runtime)
    sys.path.insert(0, str(T / 'unlabelled_origin_review_20261016'))
    import render_bars as plot
    from PIL import Image, ImageDraw
    lines = [(83774.3, '6 апреля: слабый локальный'),
             (85211.738329556, 'Ваша граница канала')]
    specs = [
        ('2025-02-25', '2025-03-21', lines, [], 'Указанная вами история слабой реакции'),
        ('2025-02-10', '2025-04-10', lines,
         [('2025-04-06', 'H', '6 апреля 2025')], 'Та же цена в более широком движении'),
        ('2025-11-24', '2025-12-31', lines,
         [('2025-11-24', 'L', '24 ноября')], 'Указанный вами канал до конца 2025 года'),
        ('2025-12-10', '2025-12-31', lines,
         [('2025-12-16', 'L', '16 декабря'), ('2025-12-17', 'L', '17 декабря')],
         'Ранее пояснённые касания вашей границы'),
    ]
    figure = Image.new('RGB', (2400, 1540), 'white')
    draw = ImageDraw.Draw(figure)
    boxes = [(25,100,1188,755), (1212,100,2375,755),
             (25,780,1188,1435), (1212,780,2375,1435)]
    panels = [plot.panel(draw, box, *args) for box, args in zip(boxes, specs)]
    draw.text((35, 25), 'BTC: локальный уровень 83 774,3 и авторская граница 85 211,74',
              font=plot.font(31), fill='#172c44')
    draw.text((35, 1460), 'D1, UTC. Реальные OHLC-бары. Уровень 6 апреля существует, '
              'но автор исключает его из рабочего набора как слабый.',
              font=plot.font(22), fill='#526173')
    draw.text((35, 1495), 'Периоды выбраны по пояснению автора. '
              'Ретроспективная иллюстрация не означает доступность будущих подтверждений.',
              font=plot.font(20), fill='#526173')
    chart = OUT / 'charts/BTC_author_local_vs_boundary.png'
    chart.parent.mkdir(exist_ok=True)
    figure.save(chart)
    write('charts/BTC_author_local_vs_boundary.json', {
        'raw_source': RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(RAW),
        'panels': panels, 'synthetic_data': False, 'chart_sha256': sha(chart),
        'plot_source': (T / 'unlabelled_origin_review_20261016/render_bars.py').relative_to(ROOT).as_posix(),
        'plot_source_sha256': sha(T / 'unlabelled_origin_review_20261016/render_bars.py'),
        'author_windows_approximate': True,
        'candidate_local_window_starts': '2025-03-23',
        'first_author_window_outside_candidate_local_window': True,
        'raw_history_contains_author_window': True,
    })
    old_questions = T / 'author_bar_review_20261019/questions.json'
    winter_chart = T / 'unlabelled_origin_review_20261016/charts/BTC_Dec13_Jan4.png'
    write('questions.json', {
        'recorded_utc': datetime.now(timezone.utc).isoformat(),
        'resolved': [{
            'id': 'BTC_83774_April6_vs_author85211_origin_quality',
            'status': 'answered', 'answer_source': 'author_reply.json',
            'foundation_exists': True, 'working_selection': False,
            'reason': 'weak_local_level_without_strong_historical_reaction',
            'previous_question_source': old_questions.relative_to(ROOT).as_posix(),
        }],
        'pending': [{
            'id': 'BTC_winter_90599_90589_working_level_and_origin',
            'status': 'asked_awaiting_author_reply',
            'question': 'В одном из прежних разборов BTC робот выбрал минимум 4 января 2026 — '
                        '90 599,9; раньше выбирал максимум 13 декабря 2025 — 90 589,8. '
                        'Линии почти совпадают. Вы бы вообще выделяли здесь рабочий уровень? '
                        'Если да — какой бар взяли бы за основу и почему; если нет — '
                        'что делает эти бары слабыми?',
            'chart': winter_chart.relative_to(ROOT).as_posix(),
            'chart_sha256': sha(winter_chart), 'answer': None,
        }, {
            'id': 'BTC_86099_April13_origin_quality',
            'status': 'asked_awaiting_author_reply',
            'source': 'unlabelled_origin_review_20261016/pending_author_question.json',
            'resent': False, 'answer': None,
        }],
        'unknown_does_not_mean_rejection': True,
        'older_question_files_are_historical_snapshots': True,
    })
    print({'chart_created': True, 'Apr6_answer_recorded': True, 'pending_questions': 2})


if __name__ == '__main__':
    main()
