"""Persist diagnosis and continuation; keep the validated candidate active."""
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, read, write, sha


def save(path, data):
    import json
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    audit = read(OUT/'parent_admission_audit.json')
    shadow = read(OUT/'shadow_removal/result.json')
    independent = read(OUT/'shadow_removal/independent_review.json')
    assert independent['verdict'] == 'rejected_for_promotion'
    assert independent['reason_code'] == 'incomplete_graph_and_explicit_author_selection_regression'
    assert not independent['failed_checks']
    checks = {}

    def check(name, value):
        checks[name] = bool(value)
        assert value, name

    check('runtime_and_active_model_unchanged', all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    check('frozen_inputs_unchanged', all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    reference = BASE/'candidate_own'
    check('copied_candidate_unchanged', all(sha(p)==sha(reference/p.relative_to(OUT/'candidate'))
          for p in (OUT/'candidate').rglob('*.py')))
    check('all_38_parents_audited', len(audit['parents'])==38 and sum(audit['counts'].values())==38)
    check('unresolved_guard_not_bypassed', audit['counts']['unknown_resolver_late_conflict']==7 and all(
        r['verdict']=='unknown_resolver_late_conflict' for r in audit['parents'] if r['resolver_blocked']))
    for record in audit['parents']:
        prefix = OUT/record['prefix_result']
        result = read(prefix)
        check('closed_prefix_'+str(record['admission_global_index']),
              sha(prefix)==record['prefix_sha256'] and
              result['as_of_ms']==record['admission_known_at_ms'] and
              result['closed_count']==record['full_prefix_count'] and
              result['as_of_ms']<=audit['as_of_ms'])
    check('full_comparison_completed', shadow['candidate_count_before']==546 and shadow['candidate_count_after']==641)
    check('diagnostic_not_promoted', not shadow['production_promoted'] and not shadow['model_retrained'])
    rows = {r['price']:r for r in read(OUT/'shadow_removal/snapshot.json')['selection_audit']}
    check('explicit_pair_regression_retained_in_report', rows[74900.]['decision']=='kept' and
          rows[76200.9]['decision']=='kept' and rows[76200.9]['bsu_time'].startswith('2025-04-08'))
    check('seven_control_origins_preserved', all(shadow['protected_origin_and_type_preserved'].values()))
    check('four_rejected_neighbors_preserved', all(shadow['rejected_neighbors_stay_rejected'].values()))
    check('January_inflection_not_claimed_fixed', rows[97963.2]['confirmed_inflection'] is False)
    pre = read(OUT/'shadow_removal/preselection.json')
    march = next(r for r in pre if r['price']==74900.)
    check('March_later_confirmation_not_backdated',
          march['inflection_check']['reinforcing_bsu']['time'].startswith('2026-09-15'))
    now = datetime.now(timezone.utc).isoformat()
    write('verification.json', dict(checks=checks, all_passed=True, check_count=len(checks),
        meaning='Artifact, causal-prefix and regression verification; not acceptance of the shadow algorithm.',
        checked_utc=now))
    question = {
        'id':'BTC_NOV13_2025_MIRROR_VERSUS_LATER_PIERCE_BOUNDARY',
        'status':'asked_pending_answer',
        'question':'BTC, уровень 97 963,2: в сохранённом разборе бар 13 ноября 2025 указан как зеркальное подтверждение для уровня 14 января 2026. Но его минимум 97 931 ниже линии на 0,03287% — чуть больше установленной границы 0,03%. Этот ноябрьский бар считаем зеркальным подтверждением или по уточнённому правилу ложным пробоем, который не засчитываем как подтверждение?',
        'chart':'BTC_Jan14_Nov13_OHLC_bars.png',
        'source_review':'Jan14_mirror_context_review.json',
        'threshold_changed':False,'January_author_positive_revoked':False,
        'blocks_independent_parent_history_work':False,
    }
    write('pending_author_questions.json',{'questions':[question], 'answer_received':False})
    next_action=(
        'Продолжить BTC с remaining_BTC_origins_20261015/README.md: исправить сохранение исторической роли '
        'и причинного времени допуска ПН-опор при сдвиге 18-месячного окна. Проверить зависимые узлы, '
        'поздний допустимый допуск и явные unknown/late-conflict. Пробное удаление 11 родителей не принимать: '
        'оно возвращает 97963.2 и March16/74900, но также отвергнутый 76200.9. Весь набор и все точные пары '
        'перепроверять вместе. Отдельно проверить чужой chop-запрет 59081.4 и собственные изломы Jan14/March16. '
        'Уточнение Nov13/0.03287% отправлено; ожидание ответа не блокирует независимую работу. '
        'Текущий проверенный кандидат остаётся inflection_context_resume_20261015/candidate_own, '
        'source_preferences_v11; активная модель не заменена. Затем продолжить остальные уровни и обучение.'
    )
    headline='Продолжение 15 октября: диагностика оставшихся BTC-опор и обрезки истории.'
    header=(headline+'\n'
        'Отчёт: training/remaining_BTC_origins_20261015/README.md. Все 38 ПН-родителей проверены '
        'по истории на дату их допуска: 20 воспроизводятся, 5 подавлены старым LP-контекстом, '
        '6 ещё не подтверждены, 7 остаются unknown из-за ограничения решателя.\n'
        'Диагностический прогон: 546 → 641 кандидатов, 24 → 27 линий. Возврат 97963.2 и '
        'March16/74900 сопровождается возвратом авторски отвергнутого 76200.9; эксперимент не принят. '
        'Собственный January inflection не исправлен; у 74900 отделять March origin от позднего Sep reinforcement.\n'
        +next_action+'\n\n')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(headline):handoff.write_text(header+prior, encoding='utf-8')
    instructions=ROOT/'AGENTS.md'
    marker='Диагностика продолжения BTC, 15 октября 2026: remaining_BTC_origins_20261015.'
    note=(marker+'\n'
        'Проверенный кандидат и source_preferences_v11 остаются в inflection_context_resume_20261015. '
        'Новый этап выявил смену исторической роли ПН-опор при обрезке истории; читать его README перед продолжением. '
        'shadow_removal — только диагностическое удаление родителей без пересчёта зависимых узлов/позднего допуска; '
        'его нельзя активировать, он возвращает отвергнутый 76200.9. Полный PN-граф с late-conflict нельзя '
        'считать допустимым через proposed_retained_origins. Полные префиксы проверять на дату допуска, '
        'сохраняя unknown отдельно от авторского отказа. Вопрос Nov13/97 963.2 против порога0.03% ожидает ответа; '
        'не менять порог или январскую положительную метку без решения. March16 БСУ и Sep15 reinforcing '
        'inflection — разные события. 59081.4 имеет отдельный конфликт чужого chop-запрета с авторским '
        'положительным лимитным уровнем. Дальнейшая независимая работа разрешена.\n\n')
    prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title, rest=prior.split('\n',1)
        instructions.write_text(title+'\n\n'+note+rest.lstrip('\n'), encoding='utf-8')
    progress=dict(id='BTC_remaining_origins_historical_parent_diagnosis',
        status='diagnosis_complete_algorithm_repair_pending',updated_utc=now,
        report=f'{OUT.name}/README.md',parent_audit=f'{OUT.name}/parent_admission_audit.json',
        parent_admission_counts=audit['counts'],shadow_rejected_for_promotion=True,
        candidate_unchanged=True,active_model_unchanged=True,overall_goal_complete=False)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path)
        state['updated_utc']=now
        state['current_next_action']=next_action
        state['latest_BTC_remaining_origins_diagnosis']=progress
        state['current_level_origin_diagnostics']=f'{OUT.name}/verification.json'
        state['current_pending_author_level_review']={'status':'asked_pending_answer',
            'questions_file':f'{OUT.name}/pending_author_questions.json','questions':[question],
            'independent_work_can_continue':True}
        state['previous_state_archive_before_remaining_BTC_origins']=f'{OUT.name}/source_checkpoint/{name}'
        state['current_standing_instructions_sha256']=sha(instructions)
        state['current_handoff_sha256']=sha(handoff)
        state['current_next_actions']=[progress]+[a for a in state.get('current_next_actions',[]) if a.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task['latest_research_progress']=progress;task['current_next_action']=next_action
        save(path,state)
    write('publication_verification.json',dict(
        published_utc=now,checks_passed=True,current_candidate_preserved=True,
        runtime_and_active_model_unchanged=True,shadow_not_promoted=True,
        current_pending_question_saved=True,overall_goal_complete=False))
    artifacts={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*')
               if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        artifacts[p.relative_to(ROOT).as_posix()]=sha(p)
    write('artifact_manifest.json',artifacts)
    print({'verified_checks':len(checks),'artifact_bindings':len(artifacts),'active_model_changed':False},flush=True)


if __name__=='__main__':main()
