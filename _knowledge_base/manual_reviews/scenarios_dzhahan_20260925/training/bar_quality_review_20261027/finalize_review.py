"""Checkpoint source coverage and unanswered questions without inventing labels."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'foundation_quality_20261027'
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rel = lambda p: p.relative_to(ROOT).as_posix()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    assert not (OUT/'checkpoint_report.json').exists(), 'Checkpoint already written; do not overwrite history.'
    reports = [OUT/'source_review/report.json', OUT/'coverage_review/review.json']
    coverage = read(reports[1])
    assert len(coverage['working_rows']) == 20
    assert coverage['summary']['source_covered_existing_roles_groups_or_permission'] == 18
    assert coverage['summary']['all20_author_unary_working_approved'] is False
    for path in reports:
        report = read(path)
        assert report['all_checks_passed'], path
        for source, digest in report['source_hashes'].items():
            assert sha(ROOT/source) == digest, source
    for name in ['charts/chart_source.json', 'charts/114710_source.json']:
        report = read(OUT/name)
        for source, digest in report['source_hashes'].items():
            assert sha(ROOT/source) == digest, source
    guards = read(BASE/'active_inputs_before.json')
    guards.update(read(BASE/'manifest.json'))
    runtime = read(BASE/'runtime_before.json')
    for guard in [guards, runtime]:
        for path, digest in guard.items():
            assert sha(ROOT/path) == digest, path
    save(OUT/'protected_inputs.json', guards)
    save(OUT/'runtime_before.json', runtime)
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        source = ROOT/name if name.endswith('.md') else T/name
        target = OUT/'source_checkpoint'/name
        assert not target.exists(), target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())

    questions = [dict(
        id='BTC_J53_APR02_88560_CHANNEL_QUALITY_DETAIL', price=88560.1,
        status='asked_awaiting_author_answer', asked_date='2026-10-27',
        origin_date='2025-04-02', wick='H', prior_rejection_known=True,
        missing='Named neighbouring bars/channel context explaining the saved rejection.',
        question='BTC, максимум 2 апреля 2025 — 88 560,1. В старой разметке сохранён отказ '
                 '«Внутри канала или рыночного шума», но подробного объяснения нет. Какие соседние '
                 'бары или границы канала здесь показывают, что длинный верхний хвост и последующее '
                 'падение не делают эту линию самостоятельным рабочим уровнем?',
        chart='charts/BTC_88560_Apr2_2025_OHLC.png', source_review='source_review/report.json',
        answer=None, new_label_created=False), dict(
        id='BTC_J46_JUL25_114710_CURRENT_LIMIT_MIRROR_SCOPE', price=114710.0,
        status='asked_awaiting_author_answer', asked_date='2026-10-28',
        origin_date='2025-07-25', wick='L', prior_rejected_type='inflection',
        missing='Does the old type-scoped rejection also reject the current limit/mirror working group?',
        question='BTC, уровень 114 710 — минимум 25 июля 2025. Раньше вы отклонили его при разборе '
                 'изломов тренда как «внутри канала или шума». Сейчас робот выбирает эту линию '
                 'по касаниям 25 июля, 20 августа, 12, 16 и 17 сентября 2025. С учётом этих баров '
                 'линию всё равно исключаем из рабочих уровней или допускаем как лимитную/зеркальную? '
                 'Что здесь решающее?',
        chart='charts/BTC_114710_Jul25_2025_OHLC.png', source_review='coverage_review/J46_scope.json',
        answer=None, new_label_created=False)]
    save(OUT/'questions.json', dict(
        symbol='BTCUSDT', interval='1d', timezone='UTC', pending=questions,
        queued_not_asked=[dict(id='BTC_63770_AUG02_FEB23_GROUP_WORKING_QUALITY', price=63770.0,
                              status='queued_after_current_answers',
                              source_review='coverage_review/review.json#/question_queue/0')],
        prior_questions_62810_59081_closed=True, answer_required_before_dependent_label_changes=True,
        independent_work_can_continue=True))

    now = datetime.now(timezone.utc).isoformat()
    message = (
        'Продолжение bar_quality_review_20261027, проверка сохранена 28 октября. '
        'Сверены все 20 текущих рабочих линий BTC с прежними авторскими источниками: '
        '18 имеют подтверждение роли/группы или разрешение, что не равно 18 обязательным '
        'точным ценовым меткам. 63770/High 2 августа 2026 — отдельной авторской оценки нет. '
        '114710/Low 25 июля 2025: старый отказ J46 сохранён в режиме inflection; он не доказывает '
        'безусловный запрет нынешней лимитной/зеркальной группы. Уточнение автору отправлено, '
        'новая отрицательная или положительная метка не создана. Вопрос о подробной причине '
        'J53/88560,1/2 апреля 2025 тоже ожидает ответа; в восьми исходных копиях и проверенной '
        'истории есть только «Внутри канала или рыночного шума». 63770 стоит следующим в очереди. '
        'Исследовательский код foundation_quality_20261027/candidate, result и source_preferences_v34 '
        'сохранены без изменений. Прохождение v34 не означает полного одобрения всех 20 рабочих '
        'линий автором. После ответов уточнить общий механизм качества собственных оснований '
        'и движения после накопления, затем проверить контакты, выбор соседей и остальные группы. '
        'Не вводить ценовых запретов вместо обучения правила, обязательной второй сильной реакции '
        'или запрета всех внутренних уровней. Подтверждённый порог соседства 1 авторского D1 ATR '
        'сохраняется; 3,5% не возвращать. Торговая модель/runtime прежние, доходность не пересчитывалась, '
        'общее обучение не завершено.')
    marker = 'BTC, 28 октября 2026: сверка 20 рабочих линий и вопросы о причинах выбора.'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        path = ROOT/name
        value = path.read_text(encoding='utf-8-sig')
        assert marker not in value
        if name == 'AGENTS.md':
            title, body = value.split('\n', 1)
            value = title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:
            value = marker+'\n'+message+'\n\n'+value
        path.write_text(value, encoding='utf-8')
    progress = dict(
        id=OUT.name, updated_utc=now, status='source_coverage_verified_author_details_pending',
        report=OUT.name+'/README.md', coverage_report=OUT.name+'/coverage_review/review.json',
        source_report=OUT.name+'/source_review/report.json', questions=OUT.name+'/questions.json',
        current_working_count=20, covered_roles_groups_or_permission=18,
        unlabelled_group_count=1, unresolved_typed_rejection_scope_count=1,
        all_working_levels_author_approved=False, pending_questions=2, queued_questions=1,
        candidate_changed=False, preferences_changed=False, model_retrained=False,
        profitability_recalculated=False, overall_goal_complete=False)
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        state = read(T/name)
        assert state['current_level_research_candidate'] == 'foundation_quality_20261027/candidate'
        assert state['current_level_preference_source'].endswith('source_preferences_v34.json')
        state.update(
            updated_utc=now, current_next_action=message,
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=questions[0]['id'],
            current_level_pending_author_questions=[q['id'] for q in questions],
            current_pending_author_level_review=dict(
                status='awaiting_two_author_explanations', questions=progress['questions'],
                pending_ids=[q['id'] for q in questions], independent_work_can_continue=True),
            current_level_selected_author_coverage=progress['coverage_report'],
            current_level_all_working_author_approved=False,
            latest_bar_quality_source_review=progress,
            current_level_selection_hypothesis_status='verified_termination_fix_incomplete_author_group_review',
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'), overall_goal_complete=False)
        state['current_next_actions'] = [progress]+state.get('current_next_actions', [])
        for task in state.get('tasks', []):
            if task.get('id') in ['reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution']:
                task.update(current_next_action=message, latest_report=progress['report'],
                            latest_research_progress=progress,
                            pending_author_questions=[q['id'] for q in questions])
        save(T/name, state)
    gitignore = ROOT/'.gitignore'
    value = gitignore.read_text(encoding='utf-8')
    rule = '!/'+rel(OUT)+'/**/*.py'
    if rule not in value:
        gitignore.write_text(value.rstrip()+'\n'+rule+'\n', encoding='utf-8')
    for guard in [guards, runtime]:
        for path, digest in guard.items():
            assert sha(ROOT/path) == digest, path
    save(OUT/'checkpoint_report.json', dict(
        all_integrity_checks_passed=True, progress=progress,
        protected_input_file_count=len(guards), runtime_unchanged_file_count=len(runtime),
        v34_unchanged=True, v35_not_created=True, research_candidate_unchanged=True,
        production_promoted=False, unanswered_questions_not_converted_into_labels=True,
        verified_report_hashes={rel(p): sha(p) for p in reports},
        current_state_hashes={rel(p): sha(p) for p in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md',
                                                     T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']}))
    save(OUT/'manifest.json', {rel(p): sha(p) for p in sorted(OUT.rglob('*'))
                             if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts})
    print('Source coverage checkpoint saved: 20 rows, 18 covered roles/groups, 2 pending questions; algorithm unchanged.')


if __name__ == '__main__':
    main()
