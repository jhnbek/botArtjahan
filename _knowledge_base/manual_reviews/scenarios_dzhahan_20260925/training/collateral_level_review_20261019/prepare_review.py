"""Checkpoint continuation and draw the five disputed origins from real OHLC."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
PREVIOUS = T / 'confirmed_limit_strength_20261019'
BASE = T / 'author_90025_review_20261019'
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
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        target = checkpoint / source.name
        if not target.exists():
            shutil.copyfile(source, target)
    runtime = read(PREVIOUS / 'runtime_before.json')
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p,h in runtime.items())
    write('runtime_before.json', runtime)
    if not (OUT / 'questions.json').exists():
        questions = read(PREVIOUS / 'questions.json')
        # Make inherited source paths explicit when changing the review directory.
        for row in questions['resolved']:
            if row.get('answer_source_relative_to') == 'current_review_directory':
                row['answer_source'] = (PREVIOUS / row['answer_source']).relative_to(ROOT).as_posix()
                row['answer_source_relative_to'] = 'repository_root'
        questions.update(updated_utc=datetime.now(timezone.utc).isoformat(), new_questions_sent=0)
        write('questions.json', questions)

    sys.path.insert(0, str(T / 'unlabelled_origin_review_20261016'))
    import render_bars as plot
    from PIL import Image, ImageDraw
    cases = [
        ('BTC_68839', 'BTC: минимум 8 февраля 2026 — 68 839',
         [(68839., 'Линия робота'), (69256.7, 'Старая опора алгоритма')], [
             ('2026-01-25','2026-03-05',[('2026-02-08','L','8 февраля'),('2026-02-26','H','26 февраля')],'Исходная опора и зеркальное касание'),
             ('2026-02-05','2026-02-28',[('2026-02-08','L','Минимум 68 839'),('2026-02-26','H','Максимум 68 841,7')],'Те же бары крупнее'),
             ('2026-08-10','2026-08-28',[('2026-08-20','L','20 августа')],'Поздняя реакция, давшая основной балл'),
             ('2024-11-01','2024-11-20',[('2024-11-06','L','6 ноября 2024')],'Историческая опора; не авторская метка')]),
        ('BTC_80092', 'BTC: минимум 20 сентября 2026 — 80 092,3',
         [(80092.3, 'Линия робота'), (80267.8, 'Старая опора алгоритма')], [
             ('2026-08-25','2026-09-22',[('2026-09-20','L','20 сентября')],'Общее движение перед исходным баром'),
             ('2026-09-13','2026-09-22',[('2026-09-20','L','Минимум 80 092,3')],'Исходный бар и закрытые соседи'),
             ('2024-11-04','2024-11-20',[('2024-11-11','L','11 ноября 2024')],'Происхождение старой опоры'),
             ('2026-08-31','2026-09-10',[('2026-09-05','H','5 сентября')],'Подтверждение старой опоры до 20 сентября')]),
        ('BTC_88539', 'BTC: максимум 20 декабря 2025 — 88 539,9',
         [(88539.9, 'Линия робота'), (92620., 'Старая опора алгоритма')], [
             ('2025-11-10','2025-12-31',[('2025-11-19','L','19 ноября'),('2025-12-20','H','20 декабря')],'Движение до появления декабрьской опоры'),
             ('2025-12-10','2025-12-29',[('2025-12-20','H','Максимум 88 539,9')],'Окружение исходного бара'),
             ('2025-11-12','2025-11-28',[('2025-11-19','L','Минимум 19 ноября')],'Ранняя реакция, которую использует робот'),
             ('2025-03-27','2025-04-09',[('2025-04-02','H','2 апреля')],'Ещё один ранний контакт в этой области')]),
        ('BTC_100688', 'BTC: минимум 12 мая 2025 — 100 688',
         [(100688., 'Линия робота'), (102742.4, 'Старая опора алгоритма')], [
             ('2025-05-01','2025-05-26',[('2025-05-12','L','12 мая')],'Подход к исходному бару и последующий рост'),
             ('2025-05-08','2025-05-18',[('2025-05-12','L','Минимум 100 688')],'Исходный бар крупнее'),
             ('2025-06-14','2025-06-30',[('2025-06-21','L','21 июня')],'Позднее возвращение к области'),
             ('2024-12-10','2025-01-07',[('2024-12-19','H','19 декабря 2024')],'Происхождение старой опоры')]),
        ('BTC_104203', 'BTC: максимум 15 мая 2025 — 104 203,9',
         [(104203.9, 'Линия робота'), (102742.4, 'Старая опора 19 декабря'), (105815.8, 'Старая опора 17 января')], [
             ('2025-05-01','2025-05-28',[('2025-05-15','H','15 мая')],'Исходный максимум и последующее движение'),
             ('2025-06-01','2025-06-21',[('2025-06-14','L','14 июня')],'Зеркальное касание с другой стороны'),
             ('2025-10-25','2025-11-19',[('2025-11-07','H','7 ноября'),('2025-11-13','H','13 ноября')],'Поздние контакты и сильное падение'),
             ('2025-01-07','2025-01-25',[('2025-01-17','H','17 января')],'Другая старая опора алгоритма')]),
    ]
    manifests=[]
    for name, title, lines, panels in cases:
        picture = Image.new('RGB', (2400,1540), 'white')
        draw = ImageDraw.Draw(picture)
        boxes = [(25,100,1188,755),(1212,100,2375,755),(25,780,1188,1435),(1212,780,2375,1435)]
        metadata = [plot.panel(draw, box, start, end, lines, marks, caption)
                    for box,(start,end,marks,caption) in zip(boxes,panels)]
        draw.text((35,25), title, font=plot.font(32), fill='#172c44')
        draw.text((35,1460), 'Реальные D1-бары, UTC. Слева — открытие, справа — закрытие. Сравнение ретроспективное.',
                  font=plot.font(22), fill='#526173')
        draw.text((35,1495), 'Пунктир — исторический контекст алгоритма; это не подтверждение выбора линии автором.',
                  font=plot.font(21), fill='#526173')
        target = OUT / 'charts' / (name + '.png')
        target.parent.mkdir(exist_ok=True)
        picture.save(target)
        data = dict(raw_source=RAW.relative_to(ROOT).as_posix(), raw_sha256=sha(RAW),
                    chart_sha256=sha(target), synthetic_data=False, author_labels_added=False,
                    panels=metadata, retrospective_context_only=True)
        write('charts/' + name + '.json', data)
        manifests.append(dict(chart=target.relative_to(ROOT).as_posix(), sha256=sha(target)))
    write('chart_manifest.json', dict(charts=manifests, source_hashes={
        p.relative_to(ROOT).as_posix():sha(p) for p in [RAW, Path(__file__),
        T / 'unlabelled_origin_review_20261016/render_bars.py']}))
    print({'real_bar_comparisons':len(cases), 'runtime_unchanged':len(runtime)})


if __name__ == '__main__':
    main()
