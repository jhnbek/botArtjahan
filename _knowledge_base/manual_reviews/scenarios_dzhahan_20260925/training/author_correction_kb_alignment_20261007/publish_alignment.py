"""Publish the author-centred KB alignment without modifying trading artifacts."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path

import correction_context as ctx

OUT, ROOT = ctx.OUT, ctx.ROOT
TRAINING = OUT.parent
PREFIX = OUT.name


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def publish():
    baseline = ctx.read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    state = ctx.read(TRAINING / 'TRAINING_STATE.json')
    tasks = ctx.read(TRAINING / 'NEXT_MODEL_TASKS.json')
    verification = ctx.read(OUT / 'verification.json')
    independent = ctx.read(OUT / 'direction/independent_context_review.json')
    assert verification['all_checks_passed']
    assert not independent['blocking_findings']
    # Prior reports and source code must remain byte-for-byte unchanged.
    for name, digest in baseline['artifacts_sha256'].items():
        path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else TRAINING / name
        assert ctx.sha(path) == digest, name
    for name, digest in baseline['latest_continuation_code_sha256'].items():
        assert ctx.sha(ROOT / name) == digest, name
    ctx.query(scenario=195)  # Reject stale input or source manifests before publishing.
    now = datetime.now(timezone.utc).isoformat()
    summary = dict(
        status='completed_author_corrections_aligned_with_primary_KB', updated_utc=now,
        report=f'{PREFIX}/README.md', context_index=f'{PREFIX}/context_index.json',
        verification=f'{PREFIX}/verification.json',
        scope_source=f'{PREFIX}/author_scope.json',
        independent_review=f'{PREFIX}/direction/independent_context_review.json',
        workflow='author_correction_and_reason -> primary_KB_context -> scope_and_chronology -> implementation -> checks',
        scenario_index_coverage=409, individually_corrected_scenario_ids=64,
        original_cases_without_recorded_individual_correction=345,
        entry_correction_groups=27, direction_correction_records=25,
        level_registry_records=385, level_journal_events=246,
        level_structured_decisions=108, level_stages=31, available_git_commits_checked=11,
        source_files_verified=verification['current_source_files_verified'],
        entry_application_checks=verification['entry_checks'],
        direction_fresh_checks=verification['direction_fresh_checks'],
        standing_instructions='AGENTS.md', standing_instructions_sha256=ctx.sha(ROOT / 'AGENTS.md'),
        previous_artifacts_preserved=verification['previous_artifacts_preserved'],
        previous_code_files_preserved=verification['previous_code_files_preserved'],
        runtime_modified=False, models_retrained=False, labels_rewritten=False,
        historical_portfolio_recomputed=False, accuracy_gain_claimed=False,
        unambiguous_new_runtime_rule_mismatch_found=False, overall_goal_complete=False,
        accepted_model_sha256=ctx.sha(TRAINING / 'unified_setup_candidate/model.json'),
        prior_broad_audit_role='reference_only_not_current_author_objective',
        limits=[
            '409 indexes original cases; 64 have recorded individual author corrections. General rules apply separately.',
            'Historical minute evidence is distinguished from fresh direction and expiry checks.',
            'Saved source wording, assistant paraphrases and chart alignment are explicitly distinguished.',
            'This stage refines author-rule interpretation and source attribution; it does not prove general model accuracy.'
        ],
    )
    write(OUT / 'summary.json', summary)

    requirement = (
        'Before modifying an author-corrected level or scenario, retrieve the correction and rationale from '
        'author_correction_kb_alignment_20261007/context_index.json, read its primary KB context, '
        'respect later overrides and case/global scope, then verify the implementation. '
        'Do not replace the author request with a general lecture-driven algorithm rewrite.'
    )
    reference_tasks = []
    active_tasks = []
    for task in tasks['tasks']:
        if task['id'] == 'align_author_corrections_with_knowledge':
            continue
        if task['id'] == 'resolve_full_history_knowledge_audit_findings':
            task['previous_priority'] = task.get('previous_priority', task['priority'])
            task['priority'] = None
            task['status'] = 'reference_only_not_current_author_objective'
            task['scope_resolution'] = (
                'The author clarified that KB must refine interpretation of his corrections across history. '
                'This older broad repair list is retained as reference, not an instruction to change '
                'the algorithm or recover former level-match counts.'
            )
            task['latest_scope_source'] = f'{PREFIX}/author_scope.json'
            reference_tasks.append(task)
        else:
            if task['id'] in {'resolve_model_errors', 'connect_autonomous_levels'}:
                if requirement not in task['requirements']:
                    task['requirements'].append(requirement)
                task['author_correction_context_index'] = f'{PREFIX}/context_index.json'
            active_tasks.append(task)
    completed = dict(
        id='align_author_corrections_with_knowledge', priority=0,
        status='completed_sources_interpretation_and_application_checked',
        task='Use primary knowledge to clarify the author corrections and their rationale across levels and scenarios.',
        report=summary['report'], verification=summary['verification'],
        context_index=summary['context_index'], runtime_modified=False,
        standing_requirement=requirement,
    )
    tasks['tasks'] = [completed, *active_tasks, *reference_tasks]
    for document in (state, tasks):
        document['updated_utc'] = now
        document['overall_goal_complete'] = False
        document['latest_author_correction_knowledge_alignment'] = deepcopy(summary)
        document['current_work_focus']['author_correction_context_index'] = summary['context_index']
        document['current_work_focus']['knowledge_use'] = summary['workflow']
        document['current_work_focus']['latest_completed_author_correction_alignment'] = summary['report']
        document['candidate_progress']['author_correction_context_index'] = summary['context_index']
        document['candidate_progress']['author_correction_index_purpose'] = 'developer_review_not_runtime_feature'
    state['previous_state_archive_before_author_correction_alignment'] = f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    write(TRAINING / 'NEXT_MODEL_TASKS.json', tasks)

    handoff = '''# Текущая точка продолжения: сверка авторских корректировок с базой

Уточнение автора от 7 октября 2026 года: база нужна для более точного понимания
его изменений и причин этих изменений. Начинать с авторской корректировки уровня
или сценария, затем читать соответствующий первичный контекст базы и проверять
перенос смысла в разметку и код. Учитывать старые изменения и поздние отмены.

Сверка сохранённых поправок завершена. [Отчёт](STAGE/README.md) содержит уточнения
по уровням, ТВХ и направлению; [индекс](STAGE/context_index.json) охватывает все
409 номеров. Индивидуальные поправки найдены для 64 номеров. По уровням учтены
246 событий журнала, 108 структурированных решений и 31 этап; проверена история
всех 11 доступных коммитов. Эти категории не означают 385 независимых новых правил.

Практические уточнения: отказ от типа «излом» отделён от отказа от цены/БСУ;
поздняя БСУ 29 августа для 107 432,6 имеет приоритет над прежним решением;
слабый внутренний уровень требует контекста сильных границ, а не только положения
внутри канала. В №173/195 сохранено различие ATR и окончания распила, в №307 —
контекст ближнего ретеста. Цитаты других примеров отделены от указаний текущему номеру.

Проверены применение правил и источники. Нового бесспорного искажения подтверждённых
правил, требующего изменения торгового кода, эта сверка не выявила. Новая доходность
не рассчитывалась; модели и торговый код сохранены. Исторические минутные результаты
явно отделены от свежих проверок направления и срока 30 часов.

Для следующего изменения используйте `correction_context.py --scenario НОМЕР` либо
`--search ЦЕНА` в каталоге этого этапа, затем прочитайте указанный первоисточник.
Порядок закреплён в [AGENTS.md](AGENTS.md). Индекс служит разбору и разработке;
он не является рыночным детектором. При изменении источников обновите контекст
и индекс, не обходите проверку SHA. Общая задача обучения остаётся незавершённой:
далее действуют задачи автоматического распознавания направления/контекста и выбора
правила входа из `NEXT_MODEL_TASKS.json`. Повторное отдельное исследование прилипания
не возобновляется. Дополнительного вопроса автору для завершённой сверки нет.

Предыдущий общий аудит сохранён как справочный материал. Его список общей переделки
снят с позиции основной задачи после уточнения пользователя; старые показатели
совпадения уровней не являются целью этой работы.

---

Ниже — прежние точки продолжения в историческом порядке. При расхождении текущая
инструкция выше и последние явные указания автора имеют приоритет.

'''.replace('STAGE', OUT.relative_to(ROOT).as_posix())
    (ROOT / 'TRAINING_HANDOFF.md').write_text(
        handoff + (OUT / 'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf-8'),
        encoding='utf-8',
    )
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(TRAINING).as_posix()] = ctx.sha(path)
            if path.suffix == '.py':
                state['latest_continuation_code_sha256'][path.relative_to(ROOT).as_posix()] = ctx.sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json'] = ctx.sha(TRAINING / 'NEXT_MODEL_TASKS.json')
    write(TRAINING / 'TRAINING_STATE.json', state)
    print(json.dumps(dict(published=True, artifact_count=len(state['artifacts_sha256']),
                         code_count=len(state['latest_continuation_code_sha256']),
                         overall_goal_complete=False)))


if __name__ == '__main__':
    publish()
