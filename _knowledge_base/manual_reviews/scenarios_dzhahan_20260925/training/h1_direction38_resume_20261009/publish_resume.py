"""Publish verified H1-context correction with the previous stage preserved."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

H=Path(__file__).resolve().parent
T=H.parent
ROOT=next(p for p in H.parents if (p/'knowledge_bot').is_dir())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))

def save(p,value):
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    assert not (H/'publication_verification.json').exists()
    proofs=['boundary_verification.json','full_tests_verification.json','minute_verification.json']
    checked=0
    for name in proofs:
        p=read(H/name);assert p['all_checks_passed'],name
        for field in ('source_sha256','code_sha256'):
            for rel,digest in p.get(field,{}).items():
                assert sha(ROOT/rel)==digest,(name,rel)
                checked+=1
        for field in ('artifacts_sha256','outputs_sha256'):
            for rel,digest in p.get(field,{}).items():
                assert sha(H/rel)==digest,(name,rel)
                checked+=1
    state=read(T/'TRAINING_STATE.json');tasks=read(T/'NEXT_MODEL_TASKS.json')
    assert state==read(H/'source_checkpoint/TRAINING_STATE.json')
    assert tasks==read(H/'source_checkpoint/NEXT_MODEL_TASKS.json')
    assert state['current_context_review_inputs']==tasks['current_context_review_inputs']
    manifest=read(T/'ACTIVE_SCENARIO_MODEL.json')
    assert manifest==read(H/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    assert sha(ROOT/manifest['model_path'])==manifest['model_sha256']
    minute=read(H/'minute_report.json');boundary=read(H/'boundary_report.json')
    tests=read(H/'full_tests_verification.json')
    assert minute['no_SHORT_anywhere_in_30h'] and minute['all_187_old_raw_SHORT_observations_suppressed']
    assert minute['independent_LONG_0709_preserved'] and minute['no_NEW_LONG_from_WAIT']
    assert len(minute['signals'])==1 and minute['first_signal']['action']=='long'
    assert boundary['cases']==404 and boundary['states']==2433 and boundary['other403_cases_unchanged']
    assert set(boundary['changed_scenario_ids'])<={38}
    before_scores=boundary['scores']['previous'];after_scores=boundary['scores']['current']
    assert before_scores['signals_on_wait']==2 and after_scores['signals_on_wait']==1
    assert {k:v for k,v in before_scores.items() if k!='signals_on_wait'}=={
        k:v for k,v in after_scores.items() if k!='signals_on_wait'}
    now=datetime.now(timezone.utc).isoformat()
    remaining=[deepcopy(x) for x in state['current_next_actions'] if x['id']!='case38_later_H1_direction_scope']
    remaining.append(dict(id='automatic_H1_context_transfer',status='remaining_source_reviewed_context',
        task='Generalize qualitative adhesion, LP reaction and nearby-retest-through-LP recognition and genuine context changes; do not infer numeric reaction thresholds or strength weights from this reviewed example.',
        source=f'{H.name}/source_scope.json'))
    latest=dict(status='case38_H1_LONG_context_filters_opposite_entries_verified',updated_utc=now,
        report=f'{H.name}/README.md',author_source=f'{H.name}/author_instruction.json',
        retest_variant_source=f'{H.name}/author_retest_variant.json',primary_KB=f'{H.name}/case38_KB_context.json',
        reviewed_context_scope=f'{H.name}/source_scope.json',review_inputs=f'{H.name}/hourly_direction_review_inputs.json',
        D1_counts_unchanged=dict(long=2,short=2),H1_confirmed_direction='long',
        H1_named_prerequisites=read(H/'author_instruction.json')['interpretation']['H1_prerequisites'],
        retest_via_LP_stronger_than_plain=True,retest_counted_once=True,numeric_weight_invented=False,
        H1_known_at_ms=minute['expected_derived_H1_known_at_ms'],H1_time_derived_from_closed_bars=True,
        raw_SHORT_observations_suppressed=187,SHORT_signal_episodes_removed=1,
        first_LONG={k:minute['first_signal'][k] for k in ('utc','price','action')},
        no_entry_created_from_WAIT=True,minute_opens=1800,minute_public_calls=minute['actual_full_public_calls'],
        minute_report=f'{H.name}/minute_report.json',boundary_report=f'{H.name}/boundary_report.json',
        boundary_scores=boundary['scores'],other403_cases_unchanged=True,
        full_tests=tests['test_count'],full_tests_report=f'{H.name}/full_tests_verification.json',
        model_and_labels_unchanged=True,model_sha256=manifest['model_sha256'],
        automatic_qualitative_detector=False,automatic_context_invalidation_detector=False,
        source_reviewed_context_lifecycle_within_original_30h=True,
        pending_author_questions=[],remaining=remaining,profitability_evaluated=False)
    for doc in (state,tasks):
        doc['updated_utc']=now
        doc['latest_H1_direction_context_revision']=deepcopy(latest)
        doc['current_next_actions']=deepcopy(remaining)
        doc['author_rule_questions_open']=False
        doc['pending_author_rule_questions']=[]
        doc['overall_goal_complete']=False
        doc['current_work_focus']='remaining_scenario_direction_and_entry_tasks'
        doc['current_context_review_inputs']['hourly_direction_review']=latest['review_inputs']
        doc['latest_full_tests']=dict(report=latest['full_tests_report'],test_count=tests['test_count'],exit_code=0,full_suite_rerun=True)
        doc['latest_entry_family_resume']['pending_author_questions']=[]
        doc['latest_entry_family_resume']['later_38_question_resolved_by']=latest['author_source']
        doc['latest_entry_family_resume']['historical_38_signals_superseded_by']=latest['minute_report']
    tasks['current_next_action']='Continue case346 immediate pre-breakout D1-close entry review; then other remaining scenario contexts. Case38 direction question is resolved.'
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task.update(status=latest['status'],latest_report=latest['report'],current_remaining_work=deepcopy(remaining),
                latest_experiment_report=latest['boundary_report'],next_focus=tasks['current_next_action'])
            task['completed_scoped_fixes']=sorted(set(task.get('completed_scoped_fixes',[]))|{38})
        elif task['id']=='verify_exact_execution':
            task['latest_scenario_verification']['case38']='source_reviewed_H1_LONG_context_30h_replayed_no_SHORT_LONG0709_preserved'
            task['latest_scenario_verification']['report']=latest['report']
    state['previous_state_archive_before_H1_direction38']=f'{H.name}/source_checkpoint/TRAINING_STATE.json'
    for rel in ('knowledge_bot/active_scenario_model.py','knowledge_bot/scenario_author_daily_atr.py',
                'knowledge_bot/scenario_hourly_direction_guard.py','tests/test_hourly_direction_guard.py',
                'tests/test_active_scenario_model.py'):
        state.setdefault('latest_continuation_code_sha256',{})[rel]=sha(ROOT/rel)
    readme=f'''В №38 исправлено применение часового направления после равенства дневных предпосылок. Шорт в 10:08 больше не проходит через отдельную ветку «распил + 1 ATR». Лонг в 07:09 UTC 10 июля 2025 по 2810,88 сохраняется.

Автор назвал отсутствие хорошей реакции после часового ЛП и ближний ретест через ЛП. Ранее он подтвердил прилипание после D1. [Точные слова](author_instruction.json), [сверка первичной базы](case38_KB_context.json) и [полная хронология](H1_timeline.json) сохранены. Соответствующий вопрос из прошлого этапа закрыт, повторно спрашивать его не нужно.

| Часовая предпосылка №38 | Направление | Уточнение |
| --- | --- | --- |
| Прилипание к уровню | Лонг | После закрытия D1 |
| Отсутствие хорошей реакции на часовой ЛП | Лонг | После первого ЛП цена возвращается к уровню |
| Ближний ретест через ЛП | Лонг | Усиленный вид ближнего ретеста; учитывается одним пунктом |

Последнее [дополнение автора](author_retest_variant.json) прямо отличает ретест через ЛП от обычного: вариант через ЛП сильнее. Это отражено в семантическом типе и пояснении. Числовой множитель автор не задавал; вес произвольно не повышался. Обычный ретест не добавлен вторым голосом рядом с его усиленной разновидностью.

Дневной счёт остаётся 2:2: LONG — поджатие и закругление, SHORT — ЛП и длинный подход. Часовые факты хранятся отдельно; три подтверждённых LONG-пункта не выдаются за полный автоматический перечень всех предпосылок графика.

Время доступности контекста определяется закрытой историей: первый H1 ЛП 02:00–03:00 имеет максимум 2797,94, последующий H1 06:00–07:00 достигает 2799,98. В 07:00 этот возврат уже известен. Это достаточная консервативная привязка, не утверждение о самом раннем распознавании. Ручные часы и будущие цены в review не передаются; касание исходного хвоста само по себе не объявлено универсальным детектором качества реакции или близости ретеста.

Новый фильтр действует после всех способов входа. При положительном равенстве D1 он запрещает вход против подтверждённого часового направления. Условия входа в разрешённую сторону, включая 1 ATR, полное закрепление и ожидание зоны, сохраняются. Противоположный шортовый триггер не становится лонговым. Выбранный D1 имеет приоритет; исходный срок 30 часов не сбрасывается.

Проверки: {tests['test_count']} тестов, 2433 состояния 404 сценариев; остальные 403 сценария неизменны. Все 1800 минутных наблюдений №38 перепроверены: 1840 полных вызовов с контрольными сравнениями. Подавлены 187 повторяющихся SHORT-наблюдений — это один выдаваемый шортовый сигнал в 10:08, не 187 сделок. Остался единственный выдаваемый LONG в 07:09. Запрет раннего шорта в 03:00 сохранён. Полные дневные факты и модельные вероятности неизменны; проверены закрытые префиксы, подмена будущих OHLC, срок 30 часов и подавление дублей.

На часовых контрольных метках сохраняются 34 совпадения на 393 положительных состояниях и 0 противоположных входов. Число сигналов на 120 исторических WAIT-метках уменьшилось с 2 до 1: шорт №38 в 16:00 теперь заменён ожиданием. Эти числа не являются долей прибыльных сделок; старые метки №38 не переписывались под разрешённый более ранний LONG. Модель W с авторским ATR, метки, исходные изображения и исторические отчёты сохранены. Нового переобучения весов в этом этапе нет: изменено применение явно подтверждённого контекста.

Ограничение: качественные предпосылки здесь подтверждены автором. Их сохранение относится к этому исходному эпизоду в пределах 30 часов; автоматический критерий возникновения нового противоположного контекста не построен. [Область реализации](source_scope.json) отделяет это инженерное ограничение от слов автора. Новый фильтр не означает готовый автономный детектор прилипания и ретестов на всех графиках и не доказывает доходность.

Отчёты: [минуты](minute_report.json), [корпус](boundary_report.json), [тесты](full_tests_verification.json), [независимая проверка](independent_guard_review.json). Далее — №346 и остальные сценарии. Пересмотр уровней остаётся отдельной задачей в очереди; №260 исключён. Общая цель ещё не завершена.
'''
    (H/'README.md').write_text(readme,encoding='utf8')
    intro=f'''Текущая точка: training/{H.name}/, 9 октября 2026.

Автор объяснил SHORT в 10:08 в №38: после H1 ЛП нет хорошей реакции,
возврат к уровню — ближний ретест через ЛП; вместе с прилипанием это LONG.
Вопрос закрыт. Дневные 2:2 остаются; часовые предпосылки учитываются отдельно.
Ближний ретест через ЛП сильнее обычного, но это один вариант предпосылки,
не два голоса. Числовой вес не придуман. Источники: author_instruction.json
и author_retest_variant.json; сверка базы: case38_KB_context.json.

Контекст становится известен по закрытым барам в 07:00: первый ЛП 02:00–03:00,
последующий H1 06:00–07:00 достигает его экстремума. H1-фильтр блокирует противоположные
входы во всех ветках, сохраняя приоритет выбранного D1 и отдельное условие ТВХ.
Сохранение контекста относится к проверенному исходному эпизоду до 30 часов;
это не универсальный детектор отмены H1-направления. Полная область — source_scope.json.

За 1800 минут подавлены 187 повторных SHORT-наблюдений, то есть один выдаваемый SHORT в 10:08.
LONG в 07:09 UTC 10 июля 2025 по 2810,88 сохранён. WAIT не преобразуется в новый LONG.
1840 вызовов публичного API; {tests['test_count']} тестов; 2433 состояния 404 примеров;
остальные 403 случая неизменны. Сигналов на исторических WAIT-метках стало 1 вместо 2.
Модель W, 185 признаков и метки не изменены.
В current_context_review_inputs добавлен optional hourly_direction_review.
Исправления №74/380, правило №195, авторский ATR/PN и срок 30 часов сохранены.

Далее: №346 (источник предыдущего этапа уже проверен), остальные сценарии,
обобщение качественного контекста и затем независимая оценка. Уровни остаются
в очереди; отдельное исследование прилипания и исключённый №260 не возобновлять.
Отчёт: training/{H.name}/README.md. Общая задача ещё не завершена.

---

Ниже исторические точки. Их открытый вопрос38 заменён новым ответом выше.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(H/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    save(H/'completion_summary.json',latest)
    save(T/'NEXT_MODEL_TASKS.json',tasks)
    save(H/'publication_verification.json',dict(all_checks_passed=True,completed_utc=now,proofs=proofs,
        checked_source_or_artifact_hashes=checked,model_and_labels_unchanged=True,
        author_question_resolved=True,variant_counted_once=True,numeric_weight_invented=False,
        source_reviewed_context_not_claimed_autonomous=True))
    for path in H.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
    state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
    state['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore')
    save(T/'TRAINING_STATE.json',state)
    print(json.dumps(dict(published=True,tests=tests['test_count'],author_questions_open=False,
        blocked_SHORT_observations=187,first_LONG=latest['first_LONG'],model_unchanged=True)))

if __name__=='__main__':main()
