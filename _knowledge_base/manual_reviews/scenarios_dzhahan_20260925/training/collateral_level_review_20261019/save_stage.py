"""Save the source-scope finding and pending bar questions without activation."""
import argparse
from datetime import datetime, timezone
import json
from prepare_review import OUT, ROOT, T, BASE, PREVIOUS, read, write, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        artifacts = read(OUT / 'artifact_manifest.json')
        runtime = read(OUT / 'runtime_before.json')
        assert all(sha(ROOT / p) == h for p,h in {**artifacts, **runtime}.items())
        print({'artifacts':len(artifacts), 'runtime':len(runtime), 'verified':True})
        return
    checks = {}

    def check(name, value):
        checks[name] = bool(value)
        assert value, name

    def report(name, flag='all_checks_passed'):
        data = read(OUT / name)
        check(name + ':checks', data[flag])
        check(name + ':sources', bool(data['source_hashes']) and
              all(sha(ROOT / p) == h for p,h in data['source_hashes'].items()))
        return data

    sources = report('source_review.json')
    mechanism = report('mechanism_review.json')
    ablation = report('proposal/no_foreign_chop_ablation.json', 'all_technical_checks_passed')
    independent = report('independent_review.json')
    author_reply = report('author_reply_verification.json')
    check('no_author_labels_added', sources['new_author_labels_created'] is False)
    check('independent_no_promotion', independent['approved_for_research_candidate'] is False
          and independent['production_promotion_allowed'] is False)
    check('reply_optional_not_required', author_reply['interpretation']['working_selection_permitted'] is True
          and author_reply['interpretation']['working_selection_required'] is False)
    check('no_experiment_approved', not sources['candidate_promotion_allowed'] and
          not mechanism['promotion_allowed'] and not ablation['accepted_fix'])
    check('baseline25_trial18_scope23_kept_distinct', len(read(BASE / 'result/working_selection.json')['selection']) == 25
          and len(read(PREVIOUS / 'result/working_selection.json')['selection']) == 18
          and ablation['selected_count'] == 23)
    runtime = read(OUT / 'runtime_before.json')
    check('runtime191_unchanged', len(runtime) == 191 and all(sha(ROOT / p) == h for p,h in runtime.items()))
    for folder, selected_only in [(BASE, True), (PREVIOUS, False)]:
        manifest = read(folder / 'artifact_manifest.json')
        prefix = folder.relative_to(ROOT).as_posix() + '/'
        bindings = {p:h for p,h in manifest.items() if p.startswith(prefix) and
            (not selected_only or p.startswith(prefix + 'candidate/') or p.startswith(prefix + 'result/'))}
        check(folder.name + ':preserved', bool(bindings) and all(sha(ROOT / p) == h for p,h in bindings.items()))
    questions = read(OUT / 'questions.json')
    expected = {'BTC_86099_April13_origin_quality', 'BTC_100688_May12_long_LP_tail_working_quality'}
    check('two_pending_no_answer_inferred', {q['id'] for q in questions['pending']} == expected
          and all(q.get('answer') is None for q in questions['pending']) and questions['new_questions_sent'] == 2)
    check('answered_questions_preserved', {q['id'] for q in questions['resolved']} ==
          {q['id'] for q in read(PREVIOUS / 'questions.json')['resolved']} |
          {'BTC_104203_May15_late_confirmations_working_quality'})
    for q in questions['pending']:
        if q.get('chart'):
            check(q['id'] + ':chart', sha(ROOT / q['chart']) == q['chart_sha256'])
    states = {}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        check(name + ':preflight', sha(T / name) == sha(OUT / 'source_checkpoint' / name))
        state = read(T / name)
        check(name + ':active_candidate', state['current_level_research_candidate'] == BASE.name + '/candidate')
        check(name + ':preferences', state['current_level_preference_source'] == PREVIOUS.name + '/source_preferences_v16.json')
        check(name + ':active_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        states[name] = state
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(name + ':preflight', sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name))
    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с collateral_level_review_20261019/README.md. Проверены пять дополнительных '
        'удалений по исходным ответам и первичной базе. Распил относительно соседней старой линии '
        'не является достаточным основанием снять силу обычного контакта текущей линии. '
        'Предыдущий вариант с 18 линиями остаётся выключенным. Контроль без чужого распила дал 23 линии, '
        'но вернул отвергнутые 83 774,3 от 6 апреля и 95 700,1 от 3 мая; его тоже не включать. '
        'Подготовлен отдельный наблюдатель чужих ролей с нулевым влиянием на силу и отбор; он не подключён к runtime. '
        'Действующий исследовательский кандидат author_90025_review_20261019/candidate и его 25 линий прежние, '
        'метка 6 апреля в нём пока не выполнена. Новая разметка source_preferences_v17.json сохраняет все поля v16 '
        'и отдельно добавляет разрешённый, но не обязательный рабочий уровень 104 203,9 / максимум 15 мая 2025. '
        'Автор считает уровень нормальным и разрешает оставить, отмечая трудность ТВХ из-за расстояния около 3% '
        'до авторского соседа. Это не отказ и не универсальный минимум 3%. В текущих 25 линиях он уже присутствует. '
        'Вопрос по 15 мая закрыт; source_review и независимый отчёт фиксируют состояние ДО этого нового ответа. '
        'Торговая модель LP_runtime_guard_20261014/model.json и 191 проверенный файл runtime прежние. '
        'Ожидается ответ по рабочей силе 100 688 / минимуму 12 мая 2025 с длинным хвостом ЛП и последующим касанием. '
        'Также остаётся прежний вопрос 13 апреля / 86 099, не повторять. '
        'Отказы J197 по 104 167 / 6 ноября и J53 по 88 560,1 / 2 апреля относятся к другим точным опорам. '
        'Их нельзя переносить на майский максимум или декабрьскую 88 539,9. '
        'Для 68 839, 80 092,3 и 88 539,9 точная оценка автора также не найдена; '
        'это не отрицательные метки. Численные исключения длинного хвоста в материалах различаются; '
        'новый универсальный порог не назначен. Допустимость основания и достаточная рабочая сила — разные проверки. '
        'Следующая реализация должна отдельно учитывать качество собственной опоры, удержание и поздние '
        'обычные реакции, сохраняя роли чужих линий как контекст. Не подбирать запрет по конкретным ценам. '
        'Сначала учесть ответы на подготовленные вопросы, затем проверить все известные ограничения, '
        'включая 5–6 апреля, 1 декабря и J237, и изменения остальных рабочих линий. '
        'Переобучение и расчёт доходности не выполнялись; общая задача не завершена.'
    )
    marker = 'Актуальное продолжение BTC, 19 октября 2026: collateral_level_review_20261019.'
    agents = ROOT / 'AGENTS.md'
    title, body = agents.read_text(encoding='utf-8-sig').split('\n',1)
    agents.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' + body.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(marker + '\n' + next_action + '\n\n' + handoff.read_text(encoding='utf-8-sig'), encoding='utf-8')
    progress = dict(id='BTC_collateral_level_source_scope_20261019', updated_utc=now,
        status='May15_optionally_accepted_May12_and_previous_Apr13_pending', report=OUT.name + '/README.md',
        source_review=OUT.name + '/source_review.json', mechanism_review=OUT.name + '/mechanism_review.json',
        independent_review=OUT.name + '/independent_review.json', questions=OUT.name + '/questions.json',
        alternative_ablation=OUT.name + '/proposal/no_foreign_chop_ablation.json',
        author_reply=OUT.name + '/author_reply_104203.json', preference_source=OUT.name + '/source_preferences_v17.json',
        research_candidate_changed=False, preferences_changed=True, model_retrained=False,
        production_promoted=False, overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_preference_source=OUT.name + '/source_preferences_v17.json',
            current_level_author_bar_review=OUT.name + '/README.md',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            current_level_pending_author_question=OUT.name + '/questions.json',
            current_level_unaccepted_candidate_review=OUT.name + '/mechanism_review.json',
            current_level_selection_hypothesis_status='both_full_foreign_mask_and_LP_only_variant_not_promoted',
            latest_BTC_collateral_progress=progress,
            current_pending_author_level_review=dict(status='May12_and_previous_Apr13_pending_May15_answered',
                questions=OUT.name + '/questions.json', pending_ids=sorted(expected),
                resolved_ids=[q['id'] for q in questions['resolved']], independent_work_can_continue=True),
            previous_state_archive_before_collateral=OUT.name + '/source_checkpoint/' + name,
            current_standing_instructions_sha256=sha(agents), current_handoff_sha256=sha(handoff))
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions',[]) if x.get('id') != progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / name).write_text(json.dumps(state,ensure_ascii=False,indent=2,allow_nan=False) + '\n', encoding='utf-8')
    write('verification.json', dict(saved_utc=now, checks=checks, all_checks_passed=all(checks.values()),
        active_candidate_changed=False, model_changed=False, author_optional_labels_added=1,
        mandatory_selection_labels_added=0, overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json' and '__pycache__' not in p.parts]
    paths += [agents, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print({'publication_checks':len(checks), 'artifacts':len(paths), 'new_questions':2,
           'active_candidate_changed':False, 'model_changed':False})


if __name__ == '__main__':
    main()
