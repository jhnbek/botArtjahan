"""Save verified research progress without overwriting accepted model weights."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent; T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX=OUT.name
RUNTIME='knowledge_bot.scenario_author_daily_atr.predict_with_author_daily_atr'


def read(path):return json.loads(path.read_text(encoding='utf8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def encode(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')
def digest_bytes(value):return hashlib.sha256(value).hexdigest()


def main():
    baseline=read(OUT/'source_checkpoint/TRAINING_STATE.json'); resolutions={}
    for name,digest in baseline['artifacts_sha256'].items():
        path=OUT/'source_checkpoint'/name if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(path)==digest,name
    for name,digest in baseline['latest_continuation_code_sha256'].items():
        if sha(ROOT/name)!=digest:
            archive=OUT/'source_checkpoint'/Path(name).name
            assert sha(archive)==digest,name
            resolutions[name]=archive.relative_to(ROOT).as_posix()
    tests=read(OUT/'integration_tests_verification.json')
    verification=read(OUT/'verification.json'); fitting=read(OUT/'fitting_verification.json')
    boundaries=read(OUT/'boundary_report.json'); minutes=read(OUT/'minute_replay.json')
    assert tests['exit_code']==0 and not tests['source_changed_during_tests']
    assert verification['all_checks_passed'] and fitting['all_checks_passed']
    assert verification['cases']==404 and verification['states']==2433
    assert sha(ROOT/tests['log_path'])==tests['log_sha256']
    for name,digest in verification['outputs_sha256'].items():assert sha(OUT/name)==digest,name
    for report in (tests,verification,fitting):
        for group in ('source_sha256','code_sha256'):
            for name,digest in report.get(group,{}).items():assert sha(ROOT/name)==digest,(group,name)
    assert sha(T/'unified_setup_candidate/model.json')=='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd'
    assert all(not r['execution_signal'] or r['action']=='long'
               for v in minutes['results'] if v['scenario_id']==307
               for point in v['decisions'] for r in point['decisions'].values())
    compact_minutes=[dict(scenario_id=r['scenario_id'],observations=r['observations'],
        signals={m:[dict(utc=v['utc'],price=v['price'],action=v['decision']['action']) for v in values]
                 for m,values in r['signals'].items()}) for r in minutes['results']]
    prior_minutes={r['scenario_id']:r for r in read(T/'daily_author_atr_20261008/minute_replay.json')['results']}
    for case in compact_minutes:
        if case['scenario_id'] in prior_minutes:
            before=[dict(utc=v['utc'],price=v['price'],action=v['action']) for v in prior_minutes[case['scenario_id']]['signals']]
            assert before==case['signals']['accepted'],case['scenario_id']
    # Explicit promotion decision is made after reviewing all three executors.
    decision=read(OUT/'model_selection_decision.json')
    for name,digest in decision['source_sha256'].items():assert sha(OUT/name)==digest,name
    assert decision['selected_model']=='unified_setup_candidate/model.json'
    assert decision['new_models_promoted'] is False
    now=datetime.now(timezone.utc).isoformat()
    next_focus=('Исправить обнаруженные при переобучении ошибки выбора направления и момента входа; '
        'проверить остальные автоматически найденные D1-подходы по полному авторскому контексту до добавления голосов; '
        'продолжить распознавание реакции и ближнего ретеста в №185/307 и отдельно обновить автономное определение уровней. '
        'Не возобновлять прилипание и уже закрытые вопросы №215/262.')
    summary=dict(status='author215_zone_262_origin_ATR_and_symmetric_D1_guard_verified_research',
        updated_utc=now,report=f'{PREFIX}/README.md',runtime_entry_function=RUNTIME,
        current_model='unified_setup_candidate/model.json',current_model_sha256=sha(T/'unified_setup_candidate/model.json'),
        candidate_model=f'{PREFIX}/model.json',candidate_model_sha256=sha(OUT/'model.json'),
        control_model=f'{PREFIX}/model_legacy_refit.json',candidate_promoted=False,
        model_selection=f'{PREFIX}/model_selection_decision.json',
        refit260_diagnostic=f'{PREFIX}/refit260_diagnostic.json',
        model_features=f'{PREFIX}/model_features_verification.json',model_fitting=f'{PREFIX}/fitting_verification.json',
        tests=tests['tests'],tests_report=f'{PREFIX}/integration_tests_verification.json',
        cases=404,states=2433,minute_observations=minutes['observations'],minute_signals=compact_minutes,
        previously_verified_four_LONG_signals_preserved=True,
        boundary_scores=boundaries['scores'],
        label_changes=[dict(scenario_id=215,cutoff_UTC='2025-04-22T09:00:00Z',old='long',new='wait')],
        compression215_reviewed_bar_dates=['2025-04-20','2025-04-21'],
        daily262_ATR_frozen_before_origin_date='2026-05-26',daily262_ATR=14.06,
        daily262_origin_to_level_ATR=(662.8-633.5731554090391)/14.06,
        automatic_approach_vote_scope='only_computationally_corroborated_validated_author_review; other45 candidates diagnostic',
        general_D1_direction_guard='D1 long forbids H1 short; D1 short forbids H1 long; unresolved ties retain reviewed H1 resolution',
        author307_direction='long',guard_runs_after_all_entry_families=True,
        current_author_questions_open=False,lifetime_hours=30,profitability_recomputed=False,
        general_quality_improvement_established=False,overall_goal_complete=False,next_focus=next_focus)
    write(OUT/'summary.json',summary)
    selected=next(v for v in compact_minutes if v['scenario_id']==215)['signals']['accepted']
    entry215='; '.join(f"{r['utc']} по {r['price']}" for r in selected) or 'не найден в проверенном M1-окне'
    report=f'''# Уточнения №215/262, направление D1 и проверка переобучения с ATR автора

№215: автор подтвердил поджатие 20–21 апреля 2025 и ожидание 0,2–0,3% после полного H1.
Метка 09:00 по 147,57 теперь WAIT. Зона 146,925311–147,071943; дальнее закрепление
после распила в 12:00 не обходит ожидание. Первый наблюдаемый сигнал сохранённой модели
в проверенном минутном окне: {entry215}. Это котировка open/close M1, не утверждение
о биржевом исполнении или о первом тике касания зоны. Минутки сверены с исходнымH1.

№262: ATR 14,06 фиксируется по истории, закрытой 25 мая, перед первым красным D1
26 мая 2026. Путь 662,80→633,5731554090391 составляет 2,07872294 ATR. Три красных бара
26–28 мая — подтверждённый пример, а не новый универсальный минимум количества баров.
Расчёт автоматизирован и подтверждает прежний один голос. Неограниченное добавление
этого голоса давало 45 новых случаев и конфликтовало с контекстом №307; эти наблюдения
сохранены диагностикой, без добавления неподтверждённых голосов в действующий реестр.

Последние прямые указания автора: направление дневки ограничивает H1 зеркально.
При установленном D1 LONG запрещён SHORT; при D1 SHORT запрещён LONG. Это общее правило
применяется после всех входных веток. При равенстве голосов направление не выдумывается.
В №307 автор отдельно подтвердил дневной LONG: любой SHORT в исходном 30-часовом сценарии
блокируется. LONG требует собственного условия входа. Первичный контекст:
`knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md`,
строки 413–469. Последнее уточнение шире прежнего точечного запрета одного H1 в №307.
Исторический `automatic_approach_scope307_review.json` относится к моменту до этого ответа;
приоритет имеет `author_307_D1_long_context.json`.

Новая схема из 185 числовых признаков использует присланный ATR и порог прокола 0,03%.
Новая и контрольная модели получили одинаковую исправленную разметку и прежнее разделение выборок.
Полное переобучение с испорченными тестовыми и неразмеченными данными не меняет веса, нормировку
или выбор модели. Исторические модели и входные картинки не перезаписаны.
Решение о применении новой модели и конкретные регрессии — `model_selection_decision.json`.
В №260 обе новые версии дополнительно выбирают SHORT в 14:00 UTC 20 апреля 2025,
хотя сохраняют разрешённый ранний LONG в 06:01. Подробный разбор причин —
`refit260_diagnostic.json`. Это не основание менять авторскую метку на SHORT
или откатывать присланную формулу ATR. Требуется согласовать разметку направления,
готовности H1 и первого принятого события входа.
Текущая сохранённая модель остаётся прежней; её исторические признаки не подменяются
новой шкалой. Новая формула действует в правилах и в отдельной новой версии признаков.

Прошло {tests['tests']} теста; проверено 404 сценария / 2433 контрольных точки,
{verification['continuous_H1_observations']} наблюдений H1 и {minutes['observations']} наблюдений M1.
Полный исполнитель сравнивается со скоростным прогоном (`public_parity.json`).
Метрики относятся к размеченным разборам с явной авторской помощью. Это не слепое
доказательство качества торговли, не winrate и не пересчёт доходности.

Срок 30 часов, снятие ПН в №264 и прежние подтверждённые правила сохранены.
Общая задача не завершена. Следующая работа: {next_focus}
'''
    (OUT/'README.md').write_text(report,encoding='utf8')
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        assert sha(T/name)==sha(OUT/'source_checkpoint'/name),'Concurrent checkpoint change: '+name
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        assert sha(ROOT/name)==sha(OUT/'source_checkpoint'/name),'Concurrent documentation change: '+name
    state=deepcopy(baseline); tasks=read(T/'NEXT_MODEL_TASKS.json')
    review_inputs={**state['current_context_review_inputs'],
        'direction_prerequisite_review':f'{PREFIX}/direction_review_inputs.json',
        'confirmation_zone_review':f'{PREFIX}/reviewed_confirmation_zone_inputs.json',
        'daily_direction_review':f'{PREFIX}/reviewed_daily_direction_inputs.json'}
    for doc in (state,tasks):
        doc.update(updated_utc=now,overall_goal_complete=False,latest_author215_262_D1_guard=deepcopy(summary),
            current_context_review_inputs=deepcopy(review_inputs))
        doc['candidate_progress'].update(runtime_entry_function=RUNTIME,latest_author215_262_D1_guard=deepcopy(summary))
        doc['current_work_focus'].update(runtime_entry_function=RUNTIME,pending_author_question=None,next_focus=next_focus,
            latest_author215_262_D1_guard=deepcopy(summary))
        doc['latest_revision_focused_tests']=dict(report=summary['tests_report'],test_count=tests['tests'],exit_code=0,full_suite_rerun=False)
        doc['latest_training_label_view']=dict(path=f'{PREFIX}/training_states.jsonl',verification=f'{PREFIX}/label_corrections.json',
            states=2433,scenarios=404,changed_states_from_previous=1,changed_ids=[215],
            previous_view=baseline['latest_training_label_view']['path'],features_and_splits_unchanged=True,
            accepted_weights_fitted_on_this_view=False,candidate_and_control_fitted_on_same_effective_labels=True,
            candidate_feature_schema_versioned=True,intrabar_event_not_merged_into_H1_features=True)
        doc['author_rule_questions_open']=False
        doc['pending_author_rule_questions']=[]
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task.update(status='215_zone_262_origin_ATR_and_symmetric_D1_constraint_verified_context_automation_pending',
                latest_author215_262_D1_guard=deepcopy(summary),next_focus=next_focus,pending_author_question=None)
        elif task['id']=='retrain_and_evaluate':
            task.update(status='versioned_author_ATR_same_label_refits_evaluated_not_promoted',
                latest_ATR_refit=f'{PREFIX}/model_selection_decision.json',
                next_focus='Resolve documented current full-executor regressions before another fit or promotion; retain confirmed labels and supplied ATR.',
                next_ATR_step='Versioned features and same-label refits completed; inspect full-executor regressions before promotion.')
    state['previous_state_archive_before_author215_262_D1_guard']=f'{PREFIX}/source_checkpoint/TRAINING_STATE.json'
    pending_documents={T/'NEXT_MODEL_TASKS.json':encode(tasks)}
    intro=f'''# Точка продолжения: №215/262, направление D1 и переобучение с ATR автора, 8 октября 2026

Последние ответы реализованы: №215 ждать 0,2–0,3% после полного H1; поджатие 20–21 апреля.
№262: ATR 14,06 по 25 мая перед началом 26 мая; путь 2,0787 ATR. Эти вопросы закрыты.
Дневной LONG запрещает SHORT на H1, дневной SHORT запрещает LONG на H1. В №307 дневной LONG
подтверждён автором: запрет распространяется на все варианты входа H1 исходного сценария.
Равенство дневных голосов не означает автоматически выбранное направление.
Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{PREFIX}/README.md`.
Входные авторские уточнения брать из current_context_review_inputs. Исполнитель `{RUNTIME}`.
Отдельная модель с ATR автора и контроль на тех же метках проверены; новая модель не подключена.
Текущая модель 519fe364… сохранена. Причины: `{PREFIX}/model_selection_decision.json`.
Прошло {tests['tests']} теста; 404 сценария / 2433 точки; {minutes['observations']} минутных наблюдений.
Исходные 30 часов и снятие ПН в №264 сохранены. Прилипание не возобновлять.
Общая цель не завершена; доходность не пересчитана. Следующее: {next_focus}

---

Ниже исторические этапы; их старые вопросы и ограничения заменяются ответами выше.

'''
    pending_documents[ROOT/'TRAINING_HANDOFF.md']=(intro+(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8')).encode('utf8')
    standing='''\n\nПоследние уточнения8октября2026 сохранены в training/compression215_resume_20261008/.
№215: подтверждено поджатие двухD1 20–21апреля2025; после полногоH1 ждать0,2–0,3%,
09:00 по147,57 — WAIT. Это не разрешение заменить всё поджатие на окно2бара.
№262: ATR фиксируется по последнему закрытомуD1 перед первым баром движения,
для26–28мая — по25мая,14,06. Новый расчёт даёт2,0787ATR без округления порога.
Автоматические кандидаты подхода в других случаях не являются подтверждёнными
голосами без проверки полного контекста; версия реестра хранит их диагностикой.
Общее направление: выбранныйD1LONG запрещаетH1SHORT, выбранныйD1SHORT запрещаетH1LONG.
Речь о выбранном направлении, а не о любом одном голосе; равенство остаётся отдельной ситуацией.
В307 автор прямо подтвердилD1LONG, запретSHORT действует для всехH1-путей исходного
сценария. Latest author307 source supersedes the earlier exact-H1-only restriction.
Часовой противоположный триггер не переименовывать во вход по дневке; ждать подходящий.
'''
    pending_documents[ROOT/'AGENTS.md']=((OUT/'source_checkpoint/AGENTS.md').read_text(encoding='utf8')+standing).encode('utf8')
    write(OUT/'publication_checks.json',dict(baseline_artifacts_verified=len(baseline['artifacts_sha256']),
        baseline_code_paths_verified=len(baseline['latest_continuation_code_sha256']),historical_code_resolution=resolutions,
        final_test_sources_verified=len(tests['code_sha256']),current_model_unchanged=True,unanswered_user_questions=0))
    artifacts=dict(baseline['artifacts_sha256']);code=dict(baseline['latest_continuation_code_sha256'])
    for path in OUT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            artifacts[path.relative_to(T).as_posix()]=sha(path)
            if path.suffix=='.py':code[path.relative_to(ROOT).as_posix()]=sha(path)
    code.update(tests['code_sha256'])
    for name in code:
        path=ROOT/name
        code[name]=digest_bytes(pending_documents[path]) if path in pending_documents else sha(path)
    artifacts['NEXT_MODEL_TASKS.json']=digest_bytes(pending_documents[T/'NEXT_MODEL_TASKS.json'])
    state.update(artifacts_sha256=artifacts,latest_continuation_code_sha256=code,
        current_standing_instructions_sha256=digest_bytes(pending_documents[ROOT/'AGENTS.md']))
    pending_documents[T/'TRAINING_STATE.json']=encode(state)
    # Validate every staged reference before replacing the four live documents.
    def effective_sha(path):return digest_bytes(pending_documents[path]) if path in pending_documents else sha(path)
    assert all(effective_sha(T/n)==d for n,d in artifacts.items())
    assert all(effective_sha(ROOT/n)==d for n,d in code.items())
    originals={path:path.read_bytes() for path in pending_documents}
    temporary={path:path.with_name(path.name+'.compression215.pending') for path in pending_documents}
    for path,value in pending_documents.items():
        assert path.resolve().is_relative_to(ROOT)
        assert not temporary[path].exists(),temporary[path]
        temporary[path].write_bytes(value)
        assert temporary[path].read_bytes()==value
    replaced=[]
    try:
        for path in pending_documents:
            assert path.read_bytes()==originals[path],'Concurrent publication change: '+str(path)
            os.replace(temporary[path],path);replaced.append(path)
        assert all(sha(T/n)==d for n,d in artifacts.items())
        assert all(sha(ROOT/n)==d for n,d in code.items())
    except BaseException:
        for path in reversed(replaced):
            temporary[path].write_bytes(originals[path]);os.replace(temporary[path],path)
        raise
    finally:
        for path in temporary.values():
            if path.exists():path.unlink()
    print(json.dumps(dict(published=True,artifacts=len(artifacts),code_files=len(code),tests=tests['tests']),ensure_ascii=False))


if __name__=='__main__':main()
