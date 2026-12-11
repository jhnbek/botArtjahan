"""Queue the author's explicit review of rejected robot levels."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(v): return (json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode('utf8')

def main():
    state = json.loads((T/'TRAINING_STATE.json').read_text(encoding='utf8'))
    tasks = json.loads((T/'NEXT_MODEL_TASKS.json').read_text(encoding='utf8'))
    assert sha(T/'NEXT_MODEL_TASKS.json') == state['artifacts_sha256']['NEXT_MODEL_TASKS.json']
    archive = OUT/'source_checkpoint'
    archive.mkdir()
    for p in (T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'TRAINING_HANDOFF.md'):
        (archive/p.name).write_bytes(p.read_bytes())
    source = dict(author_quote_exact='также нужно будет на ультра настройках сверить по какой именно причине я удалил уровни робота',
        authority='direct_author_request', recorded_utc=datetime.now(timezone.utc).isoformat(), status='queued_not_executed')
    (OUT/'author_instruction.json').write_bytes(encode(source))
    task = next(x for x in tasks['tasks'] if x['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
    scope = dict(id='review_author_reasons_for_removing_robot_levels', status='pending', requested_reasoning_effort='ultra',
        source=f'{OUT.name}/author_instruction.json', source_sha256=sha(OUT/'author_instruction.json'),
        task='Отдельно сверить точную авторскую причину удаления каждого уровня, предложенного роботом, по всей доступной истории.',
        requirements=[
            'Для каждого удалённого уровня робота восстановить инструмент, таймфрейм, цену, исходное основание алгоритма, момент удаления и точные слова автора со ссылками на комментарий, изображение или исторический файл/коммит.',
            'Сверить авторскую причину с относящимся к ней первичным контекстом базы знаний; отличать слова автора от предположений ассистента.',
            'Различать окончательное отклонение, перенос уровня, скрытие, смену типа и последующее восстановление; учитывать последнее решение автора.',
            'Сопоставить причину удаления с действующим алгоритмом: понимает ли он эту причину и не создаёт ли снова ошибочный уровень. Не превращать отдельное удаление в общий запрет без основания.',
            'Если причина не сохранена или неоднозначна, явно отметить это и подготовить конкретный вопрос; не придумывать объяснение.'
        ],
        expected_result='Реестр удалённых уровней робота: основание робота → точная причина автора → подтверждающий контекст базы → текущий статус уровня → расхождение и проверка алгоритма.')
    task.setdefault('subtasks', []).append(scope)
    task['requirements'].append('Обязательно выполнить отдельный повторный ultra-разбор причин удаления уровней робота; подробности в subtasks.')
    task['acceptance'].append('Для каждого найденного удаления уровня робота указана подтверждённая авторская причина либо явно отмечено отсутствие достаточных данных; учтены последующие восстановления и переносы.')
    tasks['latest_author_levels_ultra_task'] = task
    for doc in (tasks,state):
        doc['updated_utc'] = source['recorded_utc']
        doc['latest_author_levels_ultra_task'] = task
        doc['latest_robot_level_removal_review_task'] = scope
    (T/'NEXT_MODEL_TASKS.json').write_bytes(encode(tasks))
    intro = ('Уточнение задачи ultra-разбора уровней от 9 октября 2026 (ещё не выполнено):\n'
        'отдельно восстановить точную причину, по которой автор удалил КАЖДЫЙ уровень\n'
        'робота. Проверять исходное основание робота, пояснения автора, историю\n'
        'удаления/переноса/восстановления и первичный контекст базы знаний.\n'
        'Не подменять авторскую причину догадкой или общим запретом.\n'
        f'Источник: training/{OUT.name}/author_instruction.json.\n\n')
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(archive/'TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    for p in OUT.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            state['artifacts_sha256'][p.relative_to(T).as_posix()] = sha(p)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T/'NEXT_MODEL_TASKS.json')
    state['latest_author_levels_ultra_handoff_sha256'] = sha(ROOT/'TRAINING_HANDOFF.md')
    (T/'TRAINING_STATE.json').write_bytes(encode(state))
    saved = json.loads((T/'NEXT_MODEL_TASKS.json').read_text(encoding='utf8'))
    assert saved['latest_robot_level_removal_review_task'] == scope
    assert state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] == sha(T/'NEXT_MODEL_TASKS.json')
    print('Queued explicit robot-level removal review; checkpoints and author source preserved.')

if __name__ == '__main__': main()
