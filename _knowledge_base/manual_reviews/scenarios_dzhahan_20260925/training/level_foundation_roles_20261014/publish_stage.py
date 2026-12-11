"""Publish a checked, isolated research continuation without changing runtime."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX = OUT.name+'/'


def read(p): return json.loads(p.read_text('utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, value): p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')


def main():
    assert not (OUT/'publication_verification.json').exists()
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        assert sha(T/name) == sha(OUT/'source_checkpoint'/name), 'concurrent_state_change'
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        assert sha(ROOT/name) == sha(OUT/'source_checkpoint'/name), 'concurrent_document_change'
    protected = read(T/'level_revision_20261013/origin_manifest.json')['protected_sha256']
    for name, digest in protected.items(): assert sha(ROOT/name) == digest, name
    for name, digest in read(OUT/'pn_experiment/code_binding.json').items():
        assert sha(OUT/name) == digest, name
    tests = read(OUT/'verification.json')
    assert tests['future_poison_and_closed_prefix_exact']
    assert all(r['passed'] for r in tests['behavioral_suites'])
    assert read(OUT/'automatic_PN_origins_review.json')['all_checks_passed']
    independent = read(OUT/'independent_review.json')
    assert independent['all_checks_passed']
    assert independent['scope_corrections'][0]['changed_count'] == 12
    assert 'Ran 8 tests' in (OUT/'foundation_roles_tests.log').read_text('utf8')
    assert (OUT/'foundation_roles_tests.log').read_text('utf8').rstrip().endswith('OK')
    old_tasks = read(T/'NEXT_MODEL_TASKS.json')
    previous = old_tasks['current_next_actions']
    remaining = [
        dict(id='BTC_causal_origin_lineage_before_LP_exclusions', status='local_PN_confirmation_verified_global_lineage_pending',
             task='Проверить, не является ли исходный ПН-край ЛП другой ранее возникшей опоры. automatic_PN_origins нашёл 117896.7/10 июля с обычным подтверждением 9 августа, доступным с 10 августа; это отдельное prefix-доказательство, но пока не разрешение на общие исключения. Все 97 опор предварительные. Не подключать их к historical_protection как окончательно проверенные.'),
        dict(id='BTC_type_specific_foundation_and_working_selection', status='typed_ledger_complete_PN_admission_candidate_rejected',
             task='Для всех 853 кандидатов разделены основания, подтверждения и выбор. Простое добавление 60 ПН-оснований теряет 94000 в пользу 94509; не подключать. Дальше проверять выбор соседей с учётом истории и точных причин автора. Формулы исходной силы не изменены, но downstream channel penalty меняет 12 итоговых оценок.'),
        dict(id='BTC_contextual_preference_supervision', status='all_71_fit_targets_scoped_comparative_learning_remaining',
             task='71 selection target сохранён. 62 отказа: 49 слабость/непригодность D1, 12 сравнение с соседом, 1 только сводка. Не переобучать существование основания по этим y=0. scoped_training_view хранит null для неподтверждённых existence targets. Сохранить неэксклюзивность областей 74900/65769/111968; попарное обучение ещё не выполнено.'),
        dict(id='BTC_historical_foundation_causal_transfer', status='PN_path_prefix_verified_non_PN_path_and_selection_pending',
             task='Для обычной опоры 107432.6 отдельно построить причинный путь исторического подтверждения и сохранить БСУ 29 августа. Для 117896.7 новый ПН-путь подтверждён к 10 августа, но итоговое слияние выбирает 117884. Главные две области ещё не решены совместно без регрессий.'),
    ]
    replaced = {r['id'] for r in remaining}
    remaining += [r for r in previous if r['id'] not in replaced]
    exact = read(OUT/'exact_origin_evaluation.json')
    counts = {name:{k:v for k,v in row.items() if not isinstance(v,list)} for name,row in exact['results'].items()}
    view = read(OUT/'scoped_training_view.json')
    now = datetime.now(timezone.utc).isoformat()
    summary = dict(status='typed_evidence_and_scoped_training_saved_PN_admission_rejected', updated_utc=now,
        report=PREFIX+'README.md', source_contract=PREFIX+'foundation_source_contract.json',
        supervision_scope_audit=PREFIX+'supervision_scope_audit.json',
        foundation_ledger=PREFIX+'foundation_ledger.json', training_view=PREFIX+'scoped_training_view.json',
        generated_candidates=853, selected_window_PN_origins=100,
        selection_targets_preserved=view['selection_targets_preserved'], universal_foundation_targets_invented=0,
        original_fit_already_declared_selection_scope=True,
        negative_reason_counts=read(OUT/'supervision_scope_audit.json')['negative_reason_counts'],
        automatic_PN_origins=dict(report=PREFIX+'automatic_PN_origins_review.json', closed_D1=701,
            PN_edges=152, locally_confirmed=97, pending=55, origin117896_confirmed_at='2025-08-10T00:00:00Z',
            manual_prices_or_dates_used=False, fresh_closed_prefix_proof=True,
            earliest_exhaustive_search_claimed=False, global_lineage_complete=False,
            all_origins_provisional=True, global_exclusions_activated=False),
        exact_source_selection_coverage=counts,
        PN_ablation=dict(new_admission_paths=60, lost_required_origin=94000, selected_competitor=94509,
            origin_evidence_values_unchanged=True, score_formulas_unchanged=True,
            downstream_strength_scores_changed=12, change_reason='existing_local_channel_penalty_after_new_admission',
            accepted=False),
        verification=dict(foundation_tests=8, autonomous_PN_tests=13, inherited_contracts=23,
            full_future_poison_replay_exact=True, independent_review=PREFIX+'independent_review.json'),
        protected_files_verified=len(protected), active_runtime_model_tests_journal_unchanged=True,
        research_model_retrained=False, active_model_retrained=False, production_promoted=False,
        overall_accuracy_improvement_claimed=False, independent_market_validation=False,
        complete_history_semantic_review=False, overall_goal_complete=False,
        pending_author_questions=[], remaining=remaining)
    write(OUT/'summary.json', summary)
    header = '''Текущая точка продолжения: основания и выбор уровней BTC, 14 октября 2026.

Этап training/level_foundation_roles_20261014/README.md и summary.json.
По первичной базе разделены тип основания, подтверждение, история и рабочий
выбор соседей. Подготовлен реестр всех 853 кандидатов и отдельное представление
71 прежней обучающей метки. Отказ от рабочего уровня не объявляется отсутствием
его основания. Прежний тренер уже обучал retained/rejected selection; новых
existence labels, новых весов модели и переопределения авторских решений нет.

Автономный ПН-поиск без ручных цен обнаружил 117896.7 / 10 июля 2025 и обычное
подтверждение 9 августа. Свежий расчёт на закрытом префиксе подтверждает наличие
этой информации 10 августа 00:00 UTC, до ЛП 11 августа. На 701 закрытом D1:
152 края ПН, 97 с локальным подтверждением, 55 без него в исследованном наборе.
Все 97 предварительные: исходный ПН-бар сам может быть ЛП другой ранней опоры.
Общая причинная связь опор ещё не проверена; global exclusions не включены.
Обычный контакт здесь означает контакт без ЛП, не обязательно непаранормальный.

Изолированный допуск ПН-оснований проверен и отклонён: потерян 94000 в пользу
94509. Точное покрытие 9 положительных / 66 отрицательных фактов: qualified
выбирал 7 / 1, новый вариант 6 / 1. Это не процент точности и не доходность.
Исходные реакции/формулы силы сохранены, но прежний channel penalty при новом
допуске меняет 12 итоговых оценок. Рабочий алгоритм и активная модель прежние.

Далее: причинная связь опор до исключения хвостов ЛП, затем сравнение соседей
по сохранённым причинам автора. Для 107432.6 нужен отдельный путь обычной
исторической опоры с БСУ 29 августа. Сохраняются остальные задачи BTC,
26 ранних удалений с неизвестной привязкой и deferred_scenario_next_actions.
Повторных пояснений последних корректировок BTC сейчас не требуется.
Предыдущие этапы ниже — история, не текущие команды на переобучение.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(header+(ROOT/'TRAINING_HANDOFF.md').read_text('utf8'), 'utf8')
    note = '''

14 октября 2026, level_foundation_roles_20261014:
Тип основания, историческое подтверждение и рабочий выбор хранить раздельно.
Все 71 selection target сохранены; их нельзя автоматически превращать в
универсальные метки существования/отсутствия основания. Предпочтение соседа
обучать вместе с контекстом соседа. Старый fit уже заявлял selection scope.
Оба края ПН допускают основание по базе; однако ПН-класс не делает хвост ЛП
самостоятельной опорой. PN admission-only провалил отбор (94000 → 94509).
97 локально подтверждённых ПН-опор automatic_PN_origins предварительные:
до общего исключения других БСУ проверить, не был ли исходный ПН-край сам
ЛП более раннего уровня. Не считать условный scanner proof готовой связкой.
117896.7 теперь имеет собственную проверку PN+ordinary contact на префиксе
10 августа; это не перенос даты из другого алгоритма и не решённое слияние.
100 ПН-кандидатов в окне селектора и 152 края в полной истории — разные выборки.
''' 
    (ROOT/'AGENTS.md').write_text((ROOT/'AGENTS.md').read_text('utf8')+note, 'utf8')
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        data = read(T/name); old = read(OUT/'source_checkpoint'/name)
        data.update(updated_utc=now, latest_BTC_foundation_roles=summary,
            current_work_focus='author_BTC_causal_origin_lineage_and_contextual_selection',
            current_next_actions=remaining, current_next_action=remaining[0]['task'],
            previous_state_archive_before_BTC_foundation_roles=PREFIX+'source_checkpoint/'+name)
        if name == 'TRAINING_STATE.json':
            data.update(current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
                current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),
                latest_publication_gitignore_sha256=sha(ROOT/'.gitignore'))
        else:
            task = next(t for t in data['tasks'] if t['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
            task.update(status='in_progress_typed_foundation_and_scoped_supervision_causal_lineage_pending',
                latest_report=PREFIX+'README.md', current_remaining_work=remaining)
        assert data['deferred_scenario_next_actions'] == old['deferred_scenario_next_actions']
        assert not data['overall_goal_complete']
        write(T/name,data)
    for name,digest in protected.items(): assert sha(ROOT/name) == digest, name
    paths = [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',
             T/'NEXT_MODEL_TASKS.json',OUT/'README.md',OUT/'summary.json']
    write(OUT/'publication_verification.json', dict(updated_utc=now, protected_files_unchanged=len(protected),
        deferred_scenario_tasks_unchanged=True, production_promoted=False, overall_goal_complete=False,
        published_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths}))
    print('Saved foundation roles, scoped supervision and rejected PN ablation; active runtime unchanged.')


if __name__ == '__main__': main()
