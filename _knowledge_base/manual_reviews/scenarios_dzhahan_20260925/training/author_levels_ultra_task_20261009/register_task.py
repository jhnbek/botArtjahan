"""Record the author's new queued review task without changing trading code."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf8')


def main():
    state = json.loads((T / 'TRAINING_STATE.json').read_text(encoding='utf8'))
    tasks = json.loads((T / 'NEXT_MODEL_TASKS.json').read_text(encoding='utf8'))
    identifier = 'reanalyze_all_author_levels_ultra_with_primary_KB'
    assert not any(t['id'] == identifier for t in tasks['tasks'])
    assert sha(T / 'NEXT_MODEL_TASKS.json') == state['artifacts_sha256']['NEXT_MODEL_TASKS.json']
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir()
    for path in (T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json', ROOT / 'TRAINING_HANDOFF.md'):
        (checkpoint / path.name).write_bytes(path.read_bytes())
    source = dict(author_quote_exact='добавь еще задание в список: я до этого разбирал уровни на средних настройках. Нужно будет обработать их заново на ультра настройках и опнять логику моих авторских уровней. ТАкже при сверке брать информацию из базы данных для более точчной логики и результатов',
        authority='direct_author_request', recorded_utc=datetime.now(timezone.utc).isoformat(),
        scope='Queue a new comprehensive author-level review; this registration does not execute the review or change model settings.')
    (OUT / 'author_instruction.json').write_bytes(encode(source))
    task = dict(id=identifier, priority=1, status='pending',
        task='Заново разобрать все ранее рассмотренные авторские уровни на настройках ultra, восстановить логику автора и уточнить её по первичной базе знаний.',
        requested_reasoning_effort='ultra', reasoning_setting_changed_by_registration=False,
        source=f'{OUT.name}/author_instruction.json',
        source_sha256=sha(OUT / 'author_instruction.json'),
        requirements=[
            'Охватить все доступные прежние разборы уровней, исправления во всех коммитах и сохранённые локальные этапы, а не только последний коммит или последние примеры.',
            'Для каждого уровня восстановить исходный выбор автора, перенос или удаление уровня, причину и хронологию уточнений по изображениям, комментариям и истории.',
            'Начинать с авторской корректировки и её причины; сверять относящиеся к ней первичные материалы базы, сохраняя ссылки, контекст и SHA источников.',
            'Отделять подтверждённую авторскую логику от предположений алгоритма. Последние указания автора имеют приоритет; база уточняет их, а не заменяет.',
            'Составить полный реестр: уровень и исходный разбор → объяснение автора → контекст базы → выявленная логика → расхождение с алгоритмом → результат проверки.',
            'Проверять выводы на доступных к моменту решения барах с действующими авторскими ATR, определением ПН и границей люфта; не подгонять правила под координаты известных уровней.',
            'Сохранить прежние результаты для сравнения. Вносить обоснованные уточнения отдельной версией и проверять влияние на уровни, направление и ТВХ.',
            'Если после сверки источников остаётся неоднозначность, показать конкретный уровень и задать автору точный вопрос.'
        ],
        acceptance=[
            'Есть проверяемый перечень всех найденных авторских разборов и статус повторной обработки каждого.',
            'Объяснена логика сохранённых, перенесённых и отвергнутых уровней с опорой на автора и первичную базу.',
            'Отдельно показаны подтверждённые улучшения, оставшиеся расхождения и ограничения; рост точности не заявлен без сравнения.'
        ],
        related_task='connect_autonomous_levels')
    tasks['tasks'].insert(1, task)
    tasks['updated_utc'] = source['recorded_utc']
    tasks['latest_author_levels_ultra_task'] = task
    state['updated_utc'] = source['recorded_utc']
    state['latest_author_levels_ultra_task'] = task
    state['overall_goal_complete'] = False
    (T / 'NEXT_MODEL_TASKS.json').write_bytes(encode(tasks))
    intro = ('Дополнительная задача автора от 9 октября 2026 — добавлена, ещё не выполнена:\n'
        'повторно разобрать ВСЕ прежние авторские уровни на настройках ultra,\n'
        'восстановить логику выбора и корректировок по всей доступной истории\n'
        'и сверить каждый вывод с первичными материалами базы знаний.\n'
        'Исходные разборы сохранить; показать причины расхождений и проверяемые\n'
        'результаты уточнений. Это отдельная задача, не повтор закрытого этапа\n'
        '«прилипание». Настройки модели этой записью не переключались.\n'
        f'Задача: {identifier}; источник: training/{OUT.name}/author_instruction.json.\n\n')
    (ROOT / 'TRAINING_HANDOFF.md').write_text(intro + (checkpoint / 'TRAINING_HANDOFF.md').read_text(encoding='utf8'), encoding='utf8')
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()] = sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = sha(T / 'NEXT_MODEL_TASKS.json')
    state['latest_author_levels_ultra_handoff_sha256'] = sha(ROOT / 'TRAINING_HANDOFF.md')
    (T / 'TRAINING_STATE.json').write_bytes(encode(state))
    assert sum(t['id'] == identifier for t in json.loads((T / 'NEXT_MODEL_TASKS.json').read_text(encoding='utf8'))['tasks']) == 1
    for name, digest in state['artifacts_sha256'].items():
        if name.startswith(OUT.name + '/') or name == 'NEXT_MODEL_TASKS.json':
            assert sha(T / name) == digest, name
    print('Task registered as pending; source and prior checkpoint preserved; model and algorithm unchanged.')


if __name__ == '__main__':
    main()
