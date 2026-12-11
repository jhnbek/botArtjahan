"""Checkpoint the verified research metadata extension, preserving runtime."""
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, AUTH, read, save, sha, rel


def main():
    reports = [OUT/'public_report.json', OUT/'independent_review/review.json',
               OUT/'role_evaluation/report.json', AUTH/'J53_review/ledger_report.json']
    for path in reports:
        report = read(path)
        assert report['all_checks_passed'], path
        for source, digest in report.get('source_hashes', {}).items():
            assert sha(ROOT/source) == digest, source
    protected = {}
    for name in ('runtime_before.json', 'active_inputs_before.json'):
        protected[name] = read(OUT/name)
        assert all(sha(ROOT/p) == h for p, h in protected[name].items()), name
    evaluation = read(OUT/'result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    save(OUT/'legacy_author_evaluation.json', evaluation['legacy_evaluation'])
    failed_phase = read(T/'reaction_phase_reset_20261026/result/author_evaluation.json')
    assert not failed_phase['passes_all_author_constraints']

    message = (
        'Проверенный исследовательский код и результат: full_contact_context_20261026/candidate и result. '
        'Полный прогон 701 закрытого D1: 687 кандидатов, прежние баллы и 20 рабочих уровней; v34 и роли '
        '71805/97963 проходят. Добавлены только причинные связи обычных касаний с чужими ПН-основаниями '
        'полной истории: 646 связей, 24 поздние роли отвергнуты. Они не являются автоматическим запретом '
        'или новым весом. Ответ по 62810 закрыт: накопление 62240–65770 с 3 июля по 18 августа 2026, '
        'большой рост сам по себе не доказывает силу внутренней линии. Сохраняется подтверждённое '
        'удаление более слабого соседа ближе 1 авторского дневного ATR; 59081 исключён, 58042 сохранён; '
        'отменённые 3,5% не возвращать. Оба contact_62810_resume опыта и reaction_phase_reset_20261026 '
        'отклонены: общий обрыв реакции при распиле нарушает шесть авторских проверок. '
        'Далее — принадлежность движения после накопления, независимое основание J53/88560,1 и '
        'допуск представителя до вытеснения соседа 67307,3; использовать сохранённый контекст и базу, '
        'не вводить запрет всех чужих ЛП/распилов. Затем остальные уровни и монеты. '
        'Открытых вопросов нет. Торговая модель/runtime прежние, доходность не пересчитана, обучение не завершено.')
    marker = 'BTC, 26 октября 2026: full_contact_context_20261026 — полный контекст касаний проверен.'
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
        path = ROOT/name
        text = path.read_text(encoding='utf-8-sig')
        assert marker not in text, 'Checkpoint already applied'
        if name == 'AGENTS.md':
            title, body = text.split('\n', 1)
            text = title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:
            text = marker+'\n'+message+'\n\n'+text
        path.write_text(text, encoding='utf-8')

    progress = dict(id=OUT.name, status='verified_research_metadata_active_selection_unchanged',
        updated_utc=datetime.now(timezone.utc).isoformat(), report=OUT.name+'/README.md',
        preferences=AUTH.name+'/source_preferences_v34.json',
        candidate=OUT.name+'/candidate', result=OUT.name+'/result',
        raw_count=687, working_count=20, historical_context_associations=646,
        pending_questions=0, production_promoted=False, model_retrained=False,
        profit_evaluated=False, overall_goal_complete=False)
    rejected = [
        dict(candidate='contact_62810_resume_20261026/candidate',
             report='contact_62810_resume_20261026/public_report.json'),
        dict(candidate='contact_62810_resume_20261026/candidate_priority',
             report='contact_62810_resume_20261026/collateral_review/report.json'),
        dict(candidate='reaction_phase_reset_20261026/candidate',
             report='reaction_phase_reset_20261026/independent_review/review.json')]
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        state = read(T/name)
        state.update(updated_utc=progress['updated_utc'], current_next_action=message,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=OUT.name+'/result/snapshot.json',
            current_level_working_selection=OUT.name+'/result/working_selection.json',
            current_level_preference_source=progress['preferences'],
            current_level_combined_author_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_author_evaluation=OUT.name+'/legacy_author_evaluation.json',
            current_level_source_typed_role_evaluation=OUT.name+'/role_evaluation/report.json',
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_role_evaluator_arguments={
                '--snapshot':OUT.name+'/result/snapshot.json',
                '--preselection':OUT.name+'/result/preselection.json',
                '--working-evaluation':OUT.name+'/result/author_evaluation.json',
                '--output-dir':OUT.name+'/role_evaluation'},
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=AUTH.name+'/questions.json',
            current_level_pending_author_question=None,
            current_level_full_contact_context=OUT.name+'/context_inventory.json',
            current_level_full_contact_review=OUT.name+'/independent_review/review.json',
            current_level_research_candidate_complies_with_latest_BTC_spacing=True,
            current_level_unaccepted_candidate=rejected[-1]['candidate'],
            current_level_unaccepted_working_selection='reaction_phase_reset_20261026/result/working_selection.json',
            current_level_unaccepted_evaluation='reaction_phase_reset_20261026/result/author_evaluation.json',
            current_level_unaccepted_candidate_review=rejected[-1]['report'],
            current_level_rejected_experiments=rejected,
            current_level_selection_hypothesis_status='diagnostic_context_active_scores_and_working_selection_unchanged',
            latest_full_contact_context_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[progress]+state.get('current_next_actions', [])
        for task in state.get('tasks', []):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution'):
                task.update(current_next_action=message, latest_report=progress['report'],
                            latest_research_progress=progress)
        save(T/name, state)

    ignore = ROOT/'.gitignore'
    text = ignore.read_text(encoding='utf-8')
    for folder in (OUT, T/'reaction_phase_reset_20261026'):
        rule = '!/'+rel(folder)+'/**/*.py'
        if rule not in text:
            text = text.rstrip()+'\n'+rule+'\n'
    ignore.write_text(text, encoding='utf-8')
    save(OUT/'completion_report.json', dict(
        all_checks_passed=True, progress=progress,
        verified_reports={rel(p):sha(p) for p in reports},
        protected_source_file_count=len(protected['active_inputs_before.json']),
        runtime_unchanged_files=len(protected['runtime_before.json']),
        research_diagnostics_activated=True, production_promoted=False,
        rejected_experiments=rejected, overall_goal_complete=False,
        current_state_hashes={rel(p):sha(p) for p in (
            ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json')}))
    save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Verified research context checkpoint saved; all 20 working levels and runtime unchanged.')


if __name__ == '__main__':
    main()
