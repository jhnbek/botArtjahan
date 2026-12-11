"""Publish verified scenario work, preserving queued levels and prior evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
A=OUT/'approach38'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,value):
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    # This draft publishes the2:2 candidate only after the explicit count
    # reconciliation. A question about a removed premise is not an answer.
    decision_path=OUT/'author_reconciled_counts38.json'
    assert decision_path.is_file(), 'author_case38_count_reconciliation_pending'
    decision=read(decision_path)
    assert decision['confirmed_counts']=={'long':2,'short':2}
    assert decision['activate_reviewed_approach38'] is True
    state=read(T/'TRAINING_STATE.json');tasks=read(T/'NEXT_MODEL_TASKS.json')
    assert sha(T/'NEXT_MODEL_TASKS.json')==state['artifacts_sha256']['NEXT_MODEL_TASKS.json']
    for name,path in [('TRAINING_STATE.json',T/'TRAINING_STATE.json'),
                      ('NEXT_MODEL_TASKS.json',T/'NEXT_MODEL_TASKS.json'),
                      ('TRAINING_HANDOFF.md',ROOT/'TRAINING_HANDOFF.md')]:
        assert path.read_bytes()==(OUT/'source_checkpoint'/name).read_bytes(),name
    proofs={name:read(path) for name,path in {
        'boundary':A/'boundary_verification.json',
        'minute38':A/'minute_verification.json',
        'full_tests':A/'full_tests_verification.json',
        'final_bundle_tests':A/'final_bundle_tests_verification.json',
        'learned_wait':OUT/'learned_wait_H1_verification.json',
        'case312':OUT/'case312/verification.json',
        'case380':OUT/'case380/verification.json'}.items()}
    assert all(p['all_checks_passed'] for p in proofs.values())
    assert proofs['full_tests']['tests']>=1272
    # Earlier diagnostics bind the before-change runtime archived in this stage.
    resolved=[]
    for label,proof in proofs.items():
        for mapping in ('code_sha256','source_sha256'):
            for relative,expected in proof.get(mapping,{}).items():
                path=ROOT/relative
                if path.is_file() and sha(path)==expected:continue
                possible=[OUT/'source_code'/relative,A/'initial_test_source'/Path(relative).name]
                archived=next((p for p in possible if p.is_file() and sha(p)==expected),None)
                assert archived is not None,(label,relative)
                resolved.append(dict(report=label,source=relative,archive=archived.relative_to(ROOT).as_posix(),sha256=expected))
    boundary=read(A/'boundary_report.json');minute=read(A/'minute_report.json')
    scan=read(OUT/'learned_wait_H1_report.json')
    case312=read(OUT/'case312/completion_summary.json')
    case380=read(OUT/'case380/completion_summary.json')
    clarification=read(A/'rounding_clarification.json')
    model=read(T/'ACTIVE_SCENARIO_MODEL.json')
    assert model==read(OUT/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    assert boundary['other403_cases_unchanged'] and boundary['changed_scenario_ids']==[38]
    assert sha(ROOT/model['model_path'])==model['model_sha256']
    now=datetime.now(timezone.utc).isoformat()
    remaining=[
        dict(id='case74_closed_H1_breakout_execution',scenario_ids=[74],status='source_verified_implementation_pending',
             task='Implement the explicitly reviewed closed breakout H1 entry, preserving whole-H1/195 distinctions and level-band uncertainty.',
             source='case74_source_review.json',current='WAIT04:00; LONG05:00',author='04:00 after closed breakout H1'),
        dict(id='case380_captioned_H1_ATR_entry',scenario_ids=[380],status='confirmed_M1_miss_implementation_pending',
             task='Implement the source-supported one-H1-ATR family without widening the separate tied-D1 chop rule.',
             source='case380/source_review.json',verification='case380/verification.json',
             first_observed_qualifying_M1_open='2025-12-01T00:19:00+00:00',current='WAIT throughout1800 M1 opens'),
        dict(id='other_learned_wait_contexts',status='remaining_M1_and_source_review',
             task='Continue the H1 audit candidates, distinguishing proxy labels and direction-context gaps from missed intrabar triggers.',
             report='learned_wait_candidates.json',do_not_call_all_15_H1_waits_proven_misses=True),
        dict(id='automatic_D1_context_transfer',status='remaining_source_bound_context',scenario_ids=[38,145,215,262,264,273,307],
             task='Validate general accumulation, rounding, approach and reaction recognition. Preserve the author307D1 guard and do not add all unreviewed approach candidates at once.',
             report='scenario_source_scope.json')]
    latest=dict(status='scenario38_distinct_approach_restored_and_remaining_entries_audited',updated_utc=now,
        report=f'{OUT.name}/README.md',author_scope=f'{OUT.name}/author_scope.json',
        final_author38_count_confirmation=f'{OUT.name}/author_reconciled_counts38.json',
        author38_source=f'{OUT.name}/approach38/author_resolution.json',
        primary_KB_verification=f'{OUT.name}/author_38_separate_approach_PN.json',
        rounding_clarification=f'{OUT.name}/approach38/rounding_clarification.json',
        counts38={'long':2,'short':2},PN_accumulation_exception_preserved=True,
        rounding_counted_as_separate_LONG=True,model_weights_changed=False,labels_changed=False,
        model_path=model['model_path'],model_sha256=model['model_sha256'],
        boundary_report=f'{OUT.name}/approach38/boundary_report.json',boundary_scores=boundary['scores'],
        other403_cases_unchanged=True,boundary_states=2433,
        minute38_report=f'{OUT.name}/approach38/minute_report.json',
        minute38_public_calls=proofs['minute38']['public_calls'],
        minute38_signals=[{k:x[k] for k in ('utc','price','action','selected_setup')} for x in minute['signals']],
        full_tests=proofs['full_tests']['tests'],full_tests_report=f'{OUT.name}/approach38/full_tests_verification.json',
        learned_wait_H1_report=f'{OUT.name}/learned_wait_H1_report.json',learned_wait_public_calls=806,
        case312_status='M1_quote_entry_verified_not_a_miss',case312_report=f'{OUT.name}/case312/README.md',
        case380_status='confirmed_source_caption_M1_miss_remaining',case380_report=f'{OUT.name}/case380/README.md',
        pending_author_questions=[],remaining=remaining,
        historical_scores_not_relabelled=True,winrate_or_PnL_improvement_claimed=False,
        level_reanalysis_queued=True,adhesion_reopened=False,scenario260_reopened=False)
    for doc in (state,tasks):
        doc['updated_utc']=now
        doc['latest_scenario_entry_resume']=latest
        doc['current_work_focus']='remaining_scenario_direction_and_entry_tasks'
        doc['current_next_actions']=remaining
        doc['overall_goal_complete']=False
    tasks['author_entry_label_questions_open']=0
    tasks['current_next_action']='Implement the source-verified entry families74 and380; continue scenario context checks with the primary KB.'
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task['status']=latest['status'];task['latest_report']=latest['report'];task['current_remaining_work']=remaining
        elif task['id']=='verify_exact_execution':
            task['latest_scenario_verification']=dict(case312='verified_first_observed_M1_entry',case380='confirmed_missing_family',
                case38='replayed_with_latest_distinct_D1_premises',report=latest['report'])
        elif task['id']=='reanalyze_all_author_levels_ultra_with_primary_KB':
            assert task['status']=='pending'
            task['scheduled_after_current_scenario_work']=True
            for doc in (state,tasks):doc['latest_author_levels_ultra_task']=task
    state['previous_state_archive_before_scenario_entry_resume']=f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['current_context_review_inputs']['direction_prerequisite_review']=f'{OUT.name}/approach38/direction_review_inputs.json'
    state['latest_full_tests']=dict(report=latest['full_tests_report'],test_count=latest['full_tests'],exit_code=0,full_suite_rerun=True)
    for relative in ('knowledge_bot/scenario_daily_prerequisite_ledger.py','tests/test_daily_prerequisite_review_bundle.py'):
        state.setdefault('latest_continuation_code_sha256',{})[relative]=sha(ROOT/relative)
    text=('Возврат к сценариям от9октября2026: уровни остаются в очереди.\n\n'
        'Окончательный ответ по38: «Да:2за лонг,2за шорт». Источник:\n'
        'scenario_entry_resume_20261009/author_reconciled_counts38.json.\n'
        'Он заменяет промежуточный ответ1SHORT и снимает pending_question38.\n'
        'В №38 сохранены отдельные предпосылки: LONG — поджатие и закругление;\n'
        'SHORT — ложный пробой и длинный D1-подход. Итого2:2, направление определяетH1.\n'
        'Накопление внутриPN исключает только ожидаемыйPN-откат. Верхний хвост27,18\n'
        'при теле153,58 равен17,7%: отдельное закрытие на хаях не засчитывается.\n'
        'Указанные автором лои6–9июля сохранены;20баровreview — привязка истории,\n'
        'а не минимальная длина закругления. Новое правило формы не выдумано.\n\n'
        f'Проверено404примера/2433состояния; остальные403случая неизменны. {latest["full_tests"]}теста прошли.\n'
        'Минутный прогон38 выполнен заново на текущейW; старые метки/модель сохранены.\n'
        'Рост качества или доходности по изменению дневных голосов не заявляется.\n'
        '№312: вход найден поM1-open01:11UTC4марта2025; фактическийпорог был\n'
        'пересечён внутри01:09–01:10, точныйтик/fill неизвестен.\n'
        '№380: подтверждён пропуск подписанного1H1ATR-входа; первое наблюдаемое\n'
        'M1-openусловие00:19UTC1декабря2025, алгоритмWAIT все30ч.\n'
        '№74: явная поправка04:00 после закрытого пробойногоH1, сейчасLONG05:00.\n'
        'Далее исправить подтверждённые семейства74/380 и продолжить оставшиеся сценарии.\n'
        'Не расширять их на все похожие графики без проверки; не менять полосы уровней\n'
        'ради исправления одной точки. Прилипание и исключённый260 не возобновлять.\n'
        f'Отчёт: training/{OUT.name}/README.md. Общая задача ещё не завершена.\n\n---\n\n')
    (ROOT/'TRAINING_HANDOFF.md').write_text(text+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    readme=('Восстановлена работа над сценариями. Повторный разбор уровней оставлен в очереди.\n\n'
        'Последний явный ответ автора — [«Да:2за лонг,2за шорт»](author_reconciled_counts38.json). '
        'Он заменяет промежуточное уточнение об одном SHORT и статус неактивированного кандидата. '
        'Эти промежуточные документы сохранены как история обсуждения.\n\n'
        '№38: LONG — поджатие и закругление; SHORT — ЛП и длинный D1-подход. '
        'После нового ответа автора получилось2:2. Подтверждённое накопление внутриPN '
        'исключает ожиданиеPN-отката; оно не отменяет отдельный длинный подход. '
        'Закрытие на хаях не засчитано: верхний хвост17,7%тела при авторском пределе10%.\n\n'
        'Теперь один сценарий может хранить несколько независимо подтверждённых предпосылок. '
        'Каждая сохраняет привязку к источнику, инструменту, уровню и закрытомуD1. '
        'Это не новый автоматический детектор закругления или накопления.\n\n'
        f'Проверки: {latest["full_tests"]}теста;2433состояния404примеров; прочие403случая неизменны. '
        f'№38 проверен на1800реальныхM1-open ({latest["minute38_public_calls"]}вызовов с контролями). '
        'Модель/разметка не изменены. Исторические сравнения сохранены, их результаты не являются winrate.\n\n'
        'Наблюдаемые сигналы №38 после уточнения:\n\n'+
        '\n'.join(f'- {x["action"].upper()} {x["utc"]}, цена{x["price"]}; {x["selected_setup"]}.' for x in latest['minute38_signals'])+
        '\n\nЭто сигналы отдельных направлений, не две подтверждённые сделки портфеля: управление '
        'позициями, стопы и повторные попытки в этом прогоне не моделировались.\n\n'
        'Проверены26случаев learned-WAIT на31закрытииH1 каждый:1сигнал раньше сохранённойметки, '
        '10позже,15без сигнала нужного направления наH1сетке. Это не15доказанных пропусков. '
        'Дополнительнаяминутнаяпроверка подтвердила вход312 и пропуск380.\n\n'
        'Далее:74 — закрытый пробойныйH1;380 — подписанный1H1ATR-вход. '
        'Отдельно остаётся обобщение подтверждённых D1-контекстов.\n\n'
        'Источники и проверки: [уточнение38 и база](author_38_separate_approach_PN.json), '
        '[закругление6–9июля](approach38/rounding_clarification.json), '
        '[корпус](approach38/boundary_report.json), [минуты38](approach38/minute_report.json), '
        '[312](case312/README.md), [380](case380/README.md), '
        '[74](case74_source_review.json), [оставшиеся зависимости](scenario_source_scope.json).\n')
    (OUT/'README.md').write_text(readme,encoding='utf8')
    # Preserve practical source/test scripts in a future normal git add.
    ignore=ROOT/'.gitignore'
    additions=['!/tests/test_daily_prerequisite_review_bundle.py']
    for stage in (OUT.name,'author_levels_ultra_task_20261009','robot_level_removal_task_20261009'):
        for ext in ('py','log','gz','jsonl'):
            additions.append(f'!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{stage}/**/*.{ext}')
    previous=ignore.read_text(encoding='utf8')
    ignore.write_text(previous+'\n# Scenario continuation and queued level-review source scripts.\n'+'\n'.join(x for x in additions if x not in previous)+'\n',encoding='utf8')
    agents=ROOT/'AGENTS.md'
    agents.write_text(agents.read_text(encoding='utf8')+'\n\n9октября2026, уточнение38: длинный многодневный подход остаётся отдельной\n'
        'предпосылкой при накоплении внутри одногоPN. Накопление исключает только\n'
        'ожидаемыйPN-откат; не отменяет PN-класс или предел хвоста10%тела.\n'
        'В38 LONG=поджатие+закругление, SHORT=ЛП+длинныйподход;2:2решаетсяпоH1.\n'
        'Автор уточнил видимые лои6–9июля; исторические20баровreview — привязка\n'
        'источника, не окно детектора. Несколько подтверждённых предпосылок\n'
        'хранятся bundle с отдельными source_ref/SHA и исходными bindings каждогоchild.\n'
        'Источник и проверки: training/scenario_entry_resume_20261009/.\n',encoding='utf8')
    save(T/'NEXT_MODEL_TASKS.json',tasks)
    save(OUT/'verification.json',dict(all_checks_passed=True,completed_utc=now,proofs=list(proofs),
        before_runtime_sources_resolved_to_archive=resolved,model_unchanged=True,levels_queued=True,
        other403_cases_unchanged=True,original_labels_preserved=True))
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
    state['latest_publication_gitignore_sha256']=sha(ignore)
    state['latest_scenario_entry_resume_agents_sha256']=sha(agents)
    save(T/'TRAINING_STATE.json',state)
    assert read(T/'TRAINING_STATE.json')['current_context_review_inputs']['direction_prerequisite_review']==f'{OUT.name}/approach38/direction_review_inputs.json'
    print(json.dumps(dict(published=True,tests=latest['full_tests'],boundary_scores=boundary['scores'],
        signals38=latest['minute38_signals'],remaining_ids=[74,380],overall_goal_complete=False),ensure_ascii=False))

if __name__=='__main__':main()
