"""Publish both bounded level experiments, preserving all earlier checkpoints."""
from datetime import datetime, timezone
from pathlib import Path
import json
from prepare import OUT,T,ROOT,read,write,sha

def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')

def main():
    own=T/'own_stop_selection_20261014'
    result=read(OUT/'result.json');verified=read(OUT/'verification.json')
    ablation=read(own/'result.json');probes=read(own/'author_pair_endpoint_probes.json')
    assert verified['runtime_unchanged'] and all(verified['checks'].values())
    assert result['full_disabled_Q_parity'] and result['full_regeneration']
    assert probes['full_Q_regeneration_exact'] and probes['endpoint_count']==12
    before=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/path)==digest for path,digest in before.items())
    old_manifest=read(own/'artifact_manifest.json')
    assert all(sha(ROOT/item['path'])==item['sha256'] for item in old_manifest['files'])
    for name in ['independent_review.json','outcome_review.json']:
        review=read(OUT/name)
        assert not review.get('blocking_findings',[]),review
    metrics=result['metrics'];old,new=metrics['baseline'],metrics['candidate']
    own_before,own_after=ablation['results']['baseline'],ablation['results']['own_stop_first_bucket']
    stamp=datetime.now(timezone.utc).isoformat()
    scope=dict(status='author_confirmation_implemented_in_bounded_research_candidate',
        report='foreign_contact_scope_20261014/README.md',date=stamp,
        source='foreign_contact_scope_20261014/author_instruction.json',
        author_question_resolved=True,confirmed_bar='BTC High18September2025 117884',
        existing_level=117896.7,small_underreach_is_confirmation=True,
        previous_neighbor_false_breakout_does_not_erase_this_confirmation=True,
        scope='Preknown independent PN line; foreign LP1; unchanged ordinary close-wick geometry. Other foundation types/LP2/chop are not generalized.',
        candidate_rows=result['candidate_count'],checks_passed=verified['passed'],
        baseline_exact_positive=old['retained_exact'],candidate_exact_positive=new['retained_exact'],
        baseline_exact_negative=old['rejected_exact'],candidate_exact_negative=new['rejected_exact'],
        research_candidate='foreign_contact_scope_20261014/candidate',
        next_neighbor_question=dict(status='awaiting_author_explanation',
            robot_price=116998.,robot_origin='2025-08-23',author_price=117896.7,author_origin='2025-07-10',
            context='foreign_contact_scope_20261014/next_neighbor_comparison.json',
            chart='foreign_contact_scope_20261014/BTC_117896_vs_116998.png'),
        production_promoted=False,active_model_changed=False,overall_goal_complete=False)
    stop=dict(status='single_priority_hypothesis_rejected_no_promotion',
        report='own_stop_selection_20261014/CONTINUATION.md',date=stamp,
        frozen_candidate_rows=546,baseline_parity=True,
        exact_author_pairs=6,fully_present_pairs=1,
        baseline_positive=own_before['retained_exact'],candidate_positive=own_after['retained_exact'],
        baseline_negative=own_before['rejected_exact'],candidate_negative=own_after['rejected_exact'],
        accepted_level_lost=94000,author_107432_pair_directly_won_but_final_selection_lost=True,
        exact_endpoint_probes=12,automatic_exact_endpoints=probes['automatic_exact_endpoints'],
        no_negative_labels_from_absence=True,model_fitted=False,production_promoted=False)
    next_action=('Продолжить контекст выбора соседей BTC: простой приоритет собственной остановки отвергнут '
        '(потеря94000). Проверяемое подтверждение18сентября117896.7 восстановлено; дальнейший выбор соседней '
        'опоры всё ещё отдельная задача; задан вопрос о116998/23августа против117896.7/10июля. '
        'Использовать новый foreign_contact_scope-кандидат и6точных авторских '
        'пар, не смешивать отсутствующие точные опоры с проигрышами пары. Сохранять вопросную политику автора '
        'для невыясненных отказов; вопросы19мая/29августа и подтверждения18сентября уже закрыты.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path)
        data.update(updated_utc=stamp,overall_goal_complete=False,
            current_work_focus='BTC_foundation_confirmation_and_neighbor_selection',
            current_next_action=next_action,
            current_level_research_candidate=scope['research_candidate'],
            foreign_contact_scope_20261014=scope,own_stop_selection_20261014=stop)
        if path.name=='NEXT_MODEL_TASKS.json':
            actions=data['current_next_actions']
            actions.insert(1,dict(id='BTC_foreign_LP_ordinary_confirmation_scope',**scope,
                task='Сохранить подтверждение18сентября у117896.7 и исходный запрет новойБСУ на хвостеЛП. Проверить дальнейший выбор соседей/обобщение в полном кандидате до активации. Не отменять LP-prebar или добавлять цену в runtime.'))
            for task in actions:
                if task['id']=='BTC_own_origin_stop_feature':
                    task.update(selection_experiment=stop,
                        task='Сам признак собственной реакции сохранён. Его абсолютный приоритет проверен и отвергнут:94000 теряется,107432.6 проигрывает другим соседям. Нужен контекст роли остановки, без подбора весов под известный результат.')
                elif task['id']=='BTC_historical_foundation_causal_transfer':
                    task.update(status='author_foreign_confirmation_resolved_bounded_candidate_verified',
                        task='19мая/29августа уже объяснены. Подтверждение117896.7 баром18сентября прямо разрешено автором; ограниченный consumer исправлен. Выбор представителей и обобщение на другие основания остаются.',
                        resolution_report=scope['report'])
                elif task['id']=='BTC_source_bound_pair_preferences':
                    task.update(status='six_pairs_exact_endpoints_audited_not_fitted',
                        endpoint_report='own_stop_selection_20261014/author_pair_endpoint_probes.json',
                        task='Все12 точных концов6пар перепроверены. В546-корпусе полностью присутствует только1пара; остальные отсутствующие точки не считать победами/поражениями и не добавлять в runtime вручную. Попарное обучение ещё не выполнено.')
        dump(path,data)
    report=(
        '# Подтверждение существующей линии при ложном пробое соседней\n\n'
        'Автор подтвердил: High18сентября2025 =117884 повторно усиливает его уровень117896,7; '
        'недоход12,7 (0,01077%) допустим. Точные слова и контекст базы — author_instruction.json. '
        'Нижняя117374,5 не получила новой положительной/отрицательной авторской метки.\n\n'
        'В отдельном проверяемом алгоритме разделены запрет новойБСУ и последующее подтверждение '
        'своей линии. Для уже независимо подтверждённойПН-опоры чужойЛП1 больше не поглощает '
        'обычный контакт с собственной линией. Сохранены прежние допуски, собственная геометрия, '
        'явные авторские исключения и запрет новой опоры на хвостеЛП. Цены/даты из разборов '
        'в детектор не передаются. Это ограниченная инженерная реализация ответа, не новое '
        'авторское правило для любых оснований, ЛП2 или распила.\n\n'
        f'Полный расчёт: {result["baseline_candidate_count"]} → {result["candidate_count"]} кандидатов; '
        f'выбрано {old["selected_count"]} → {new["selected_count"]}. Точных принятых автором опор '
        f'{old["retained_exact"]}/9 → {new["retained_exact"]}/9; точных ранее отклонённых '
        f'{old["rejected_exact"]}/66 → {new["rejected_exact"]}/66. Неизвестные не считаются ошибками. '
        'Это известный BTC-набор, не независимая оценка доходности.\n\n'
        f'Подтверждение117896,7 восстановлено; итоговое решение: '
        f'{result["confirmed_author_case"]["after"]["decision"]}, '
        f'{result["confirmed_author_case"]["after"]["reasons"]}. '
        'Наличие подтверждения само по себе не гарантирует победу над соседом.\n\n'
        f'{verified["passed"]} проверок, точное воспроизведениеQ при отключённой поправке, '
        'независимое ревью кода и результатов. Префиксы не дают подтверждение раньше19сентября00UTC; '
        'реакция считается лишь по доступным закрытым барам. На закрытии18сентября нижняя линия '
        'имеетЛП1; после дополнительного пересечения19сентября полная классификацияQ даёт распил. '
        'Обе временные классификации сохранены; подтверждение верхней линии рассматривается отдельно.\n\n'
        'Рабочий алгоритм и активная модель не заменены. Продолжение: выбор соседних опор, '
        'контекст остановки движения и отсутствие точных концов некоторых обучающих пар.\n\n'
        'Подготовлено следующее сравнение: [117896,7/10июля и116998/23августа](BTC_117896_vs_116998.png). '
        'Автору задан вопрос о причине предпочтения. Прежний журналJ0242 отвергает115738,1, '
        'а116998 там лишь вычисленный контекст; отрицательная авторская метка на116998 не перенесена. '
        'Подробности иSHA — next_neighbor_comparison.json.\n')
    path=OUT/'README.md';assert not path.exists();path.write_text(report,'utf8')
    continuation=(
        '# Завершение проверки собственной остановки\n\n'
        'Простой приоритет найденной собственной реакции не принят: выбранные принятые уровни5→4, '
        'отклонённые2→1. Теряется94000, а107432,6 после победы над107134,3 проигрывает '
        '107724,9/17июня и108263,4/9июля. ИсходныйREADME и его manifest сохранены.\n\n'
        f'ПолныйQ пересчитан точно. Из12точных концов6авторских пар {probes["automatic_exact_endpoints"]} '
        'присутствуют автоматически; остальные проверены отдельными диагностическими запросами. '
        'Эти запросы не являются допуском новых кандидатов или отрицательной разметкой. '
        'Полностью представлена лишь одна пара, поэтому нельзя объявить проверенными победы '
        'на всех шести парах. Подробности:author_pair_endpoint_probes.json.\n\n'
        'Вопрос о117896,7 теперь закрыт ответом автора:18сентября подтверждает уровень. '
        'Исторический question_context оставлен неизменным; ответ, реализация и полный результат '
        'сохранены в ../foreign_contact_scope_20261014/README.md. Рабочая модель не менялась.\n')
    path=own/'CONTINUATION.md';assert not path.exists();path.write_text(continuation,'utf8')
    agents=ROOT/'AGENTS.md'
    agents.write_text(agents.read_text('utf8')+
        '\n\n14октября2026, foreign_contact_scope_20261014: автор прямо подтвердил, что\n'
        'High18сентября2025/117884 повторно подтверждает и усиливает его117896.7.\n'
        'Недоход12.7 допустим; чужая нижняя117374.5 сама не получила новой метки выбора.\n'
        'Не повторять вопрос о допустимости этого подтверждения. Обычный контакт\n'
        'существующей линии отличать от ЛП относительно другой линии и от создания\n'
        'новойБСУ на хвостеЛП. Источник, база и ограниченный проверяемый consumer:\n'
        'training/foreign_contact_scope_20261014/. Нового общего числового допуска нет.\n'
        'PN+LP1-поправка исследовательская; не расширять автоматически наLP2/распил\n'
        'и другие основания. Собственный LP-prebar/ATR/запретLP-origin сохранены.\n'
        'Простой приоритет own-stop изown_stop_selection_20261014 отвергнут: потеря94000.\n'
        'Признак остаётся диагностическим; это не отменяет авторское объяснение29августа.\n','utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(
        'Последнее продолжение уровней BTC: training/foreign_contact_scope_20261014/README.md.\n'
        'Автор подтвердил18сентября/117884 как усиление117896.7; небольшой недоход допустим.\n'
        'Вопрос закрыт. В ограниченном исследовательском алгоритме восстановлен обычный\n'
        'контакт своей ранее подтверждённойПН-линии без отмены запрета новойБСУ на хвостеЛП.\n'
        f'Полная проверка: {result["candidate_count"]}кандидатов, принятых точных '
        f'{old["retained_exact"]}→{new["retained_exact"]}, отклонённых '
        f'{old["rejected_exact"]}→{new["rejected_exact"]}; рабочая модель не заменялась.\n'
        'Отдельный own-stop-first опыт не принят: теряет94000 и не возвращает107432.6.\n'
        'См.own_stop_selection_20261014/CONTINUATION.md;6пар подготовлены, но целиком\n'
        'вQ присутствует лишь1. Отсутствующие точные концы не считать проигрышами/победами.\n'
        'Далее — контекст выбора соседей и остальныеBTC; общая цель ещё не завершена.\n\n'
        +handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore'
    ignore.write_text(ignore.read_text('utf8')+
        '\n# Verified BTC selection and own-line confirmation research.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/own_stop_selection_20261014/**/*.py\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/foreign_contact_scope_20261014/**/*.py\n'
        '/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/foreign_contact_scope_20261014/calculation_cache.pickle\n','utf8')
    write('publication_verification.json',dict(
        runtime_and_model_unchanged=all(sha(ROOT/path)==digest for path,digest in before.items()),
        author_answer_saved=True,prior_question_resolved=True,old_own_stop_manifest_verified=True,
        old_checkpoints_preserved=True,overall_goal_complete=False,production_promoted=False,
        docs={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    for directory,name in [(own,'final_artifact_manifest.json'),(OUT,'artifact_manifest.json')]:
        path=directory/name;assert not path.exists()
        dump(path,{p.relative_to(directory).as_posix():sha(p) for p in sorted(directory.rglob('*'))
                   if p.is_file() and '__pycache__' not in p.parts and p.name!='calculation_cache.pickle'})
    print('Published two experiments, resolved author answer, remaining BTC tasks and unchanged model.')

if __name__=='__main__':main()
