"""Preserve the rejected structural experiments and their exact continuation."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PREFIX = OUT.name+'/'


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')


def main():
    assert not (OUT/'publication_verification.json').exists()
    for n in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        assert sha(T/n)==sha(OUT/'source_checkpoint'/n), 'concurrent_state_change'
    for n in ['AGENTS.md','TRAINING_HANDOFF.md']:
        assert sha(ROOT/n)==sha(OUT/'source_checkpoint'/n), 'concurrent_document_change'
    protected=read(T/'level_revision_20261013/origin_manifest.json')['protected_sha256']
    for n,h in protected.items(): assert sha(ROOT/n)==h,n
    for variant in ['experiment','admission_only_experiment','admission_score_experiment']:
        for n,h in read(OUT/variant/'code_binding.json').items(): assert sha(OUT/n)==h,n
    checks=read(OUT/'verification.json')
    assert checks['future_poison_and_closed_prefix_exact']
    assert all(x['passed'] for x in checks['behavioral_suites'])
    independent=read(OUT/'historical_arrival_review.json')
    assert independent['checks_passed'], 'independent_review_incomplete_or_failed'
    now=datetime.now(timezone.utc).isoformat()
    previous=read(T/'NEXT_MODEL_TASKS.json')['current_next_actions']
    remaining=[
        dict(id='BTC_type_specific_foundation_and_working_selection',status='three_structural_candidates_rejected',
             task='Разделить самостоятельное основание каждого типа, исторические подтверждения и рабочий выбор соседей. Общий максимум направленного тела не прошёл: admission-only возвращает J230, полный приоритет возвращает J201/J230/J232. Проверять PN/излом/лимит по первичной базе; оба края PN допустимы, нулевое направленное тело не общий запрет.'),
        dict(id='BTC_contextual_preference_supervision',status='source_scope_reconciled_comparative_learning_remaining',
             task='Предпочтение более сильного соседа учитывать вместе с соседом; отделять от отсутствия основания. Сохранить неэксклюзивность March16/September15 в74900 и неопределённость точной БСУ областей65769/111968. Не вводить новые отрицательные метки по одному отличию от старого выбора.'),
        dict(id='BTC_historical_foundation_causal_transfer',status='current_cutoff_and_prefix_checks_passed_not_accepted',
             task='Для нового пути каждый раз вычислять подтверждения по закрытой истории. Не наследовать дату10августа117896.7 от другого PN+repeat алгоритма и не считать дату лучшей поздней реакции первой доступностью. Главные цели107432.6/117896.7 ещё не решены совместно без регрессий.'),
    ]+previous
    exact=read(OUT/'exact_origin_evaluation.json')
    comparisons={name:{k:v for k,v in result.items() if k not in ['retained_matches','rejected_matches']}
                 for name,result in exact['results'].items()}
    summary=dict(status='historical_origin_hypothesis_and_ablations_rejected',updated_utc=now,
        report=PREFIX+'README.md', source_review=PREFIX+'source_geometry_review.json',
        generated_candidate_count=853, source_inventory_records=385,
        source_scope='all available saved BTC sources; not completed semantic review of all charts',
        variants=['admission_only','admission_score','admission_score_priority'],
        exact_source_selection_coverage=comparisons,
        target_results=dict(origin107432_early_gate_removed=True,origin107432_final_selected=False,
                            origin117896_selected_in_full_candidate=True,
                            full_candidate_new_exact_rejections=[108560,76200.9,84288],
                            new_type_only_regression=101045.9),
        positive_exact_facts=9,negative_exact_facts=66,
        retained_origin_labels_are_not_exclusive=True,
        primary_source_semantic_corrections=[
            'Both PN ends may supply an origin; arriving-body test is only an additive research route.',
            'September17 rejection is not September18 rejection; July7 is positive historical support.',
            '65782.7 was an area representative, not an explicitly assigned exact author BSU.',
            '74900 March16 confirmation does not reject September15 evidence at74919.6.',
            '111968 manual area does not by itself forbid the supporting July9 origin111999.'],
        distinct_inherited_contracts=23,inherited_contract_executions=69,
        independent_checks=independent['tests'],future_poison_and_closed_prefix_exact=True,
        prefix_report=PREFIX+'historical_arrival_prefix_checks.json',
        production_promoted=False,research_model_retrained=False,active_model_retrained=False,
        active_runtime_model_tests_journal_unchanged=True,protected_files_verified=len(protected),
        overall_accuracy_improvement_claimed=False,independent_market_validation=False,
        overall_goal_complete=False,pending_author_questions=[],remaining=remaining)
    write(OUT/'summary.json',summary)
    header='''Текущая точка продолжения: исторические опоры BTC, 14 октября 2026.

Этап training/level_origin_structure_20261014/README.md и summary.json.
Разделены ранний отказ weak_price_origin и позднее сравнение соседей.
Проверены 3 структурных варианта на всех853кандидатах. Ни один НЕ принят:
допуск без нового приоритета возвращает отказJ230; полный приоритет —
J201/J230/J232 и отвергнутый тип«излом»J96.117896.7/July10 в полном варианте
появился,107432.6/Aug29 прошёл ранний отказ, но проиграл108560/J201.

Точное покрытие9положительных/66отрицательных source-bound фактов:
qualified7/1, только допуск7/2, допуск+оценка7/2, полный вариант6/4.
Здесь первое число — выбранные подтверждённые опоры, второе — выбранные
отвергнутые. Это не процент точности и не доходность; неизвестное не negative.
Ни модель, ни рабочий код, ни авторский журнал/разметка не изменены.
23контракта прошли на каждом варианте; независимые causal/scope-проверки и
точный replay с испорченным незакрытым будущим баром сохранены в этапе.

Далее разделять основания PN/излома/лимита/истории и рабочий выбор соседей.
Максимум направленного тела и его абсолютный приоритет — не правило автора
и не принятая реализация. Оба краяPN могут быть уровнями; нулевое направленное
тело не запрещает другой край. Не переносить старую дату10Aug117896 на новый
путь с обязательной ordinaryreaction; проверять заново по закрытому префиксу.

Уточнение источников:65782.7 — прежний представитель области65769.83, не
назначенная автором точнаяБСУ.74900March16 не запрещаетSeptember15/74919.6;
неоднозначный S0004 остаётся вне новых точных меток.111968area не запрещает
Jul9/111999 автоматически.ОтказSep17/117239.5 не отрицательнаяметкаSep18/117884.
7July — положительное подтверждение107433, не отвергнутая опора.

Остальные задачи BTC и deferred_scenario_next_actions сохранены.
Новых вопросов автору сейчас нет. Предыдущие этапы ниже — история.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(header+(ROOT/'TRAINING_HANDOFF.md').read_text('utf8'),'utf8')
    note='''

14 октября 2026, следующий этап level_origin_structure_20261014:
три варианта historical-arrival основания не приняты после полного сравнения.
Не использовать относительный максимум тела как универсальное авторское
определение опоры и не давать ему абсолютный приоритет. Основание, подтверждение
и рабочий выбор соседей — отдельные условия. Оба концаPN допустимы по базе;
эта исследовательская добавка не заменяет другие основания.
Границы источников:65782.7 не авторская обязательнаяточнаяБСУ;74900March16
не запрещает отдельноеSeptember15/74919.6.111968area не означает запретJul9/111999.
Отказ117239.5Sep17 не относится автоматическик117884Sep18;Jul7 остаётся
подтверждением107433. Сохранить неизвестные привязки неизвестными.
Исторические даты подтверждения пересчитывать для каждого пути отдельно;
current-cutoff proof не переносить назад по дате лучшего позднего подтверждения.
'''
    (ROOT/'AGENTS.md').write_text((ROOT/'AGENTS.md').read_text('utf8')+note,'utf8')
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        data=read(T/name);old=read(OUT/'source_checkpoint'/name)
        data.update(updated_utc=now,latest_BTC_origin_structure=summary,
                    current_work_focus='author_BTC_type_specific_origin_and_neighbor_selection',
                    current_next_actions=remaining,current_next_action=remaining[0]['task'],
                    previous_state_archive_before_BTC_origin_structure=PREFIX+'source_checkpoint/'+name)
        if name=='TRAINING_STATE.json':
            data.update(overall_goal_complete=False,current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
                        current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),
                        latest_publication_gitignore_sha256=sha(ROOT/'.gitignore'))
        else:
            task=next(x for x in data['tasks'] if x['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
            task.update(status='in_progress_historical_foundation_and_priority_hypotheses_rejected',
                        latest_report=PREFIX+'README.md',current_remaining_work=remaining)
        assert data['deferred_scenario_next_actions']==old['deferred_scenario_next_actions']
        write(T/name,data)
    for n,h in protected.items(): assert sha(ROOT/n)==h,n
    paths=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',
           T/'NEXT_MODEL_TASKS.json',OUT/'README.md',OUT/'summary.json']
    write(OUT/'publication_verification.json',dict(updated_utc=now,protected_files_unchanged=len(protected),
          deferred_scenario_tasks_unchanged=True,production_promoted=False,overall_goal_complete=False,
          published_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths}))
    print('Saved rejected structural experiments, verified continuation and unchanged active model.')


if __name__=='__main__': main()
