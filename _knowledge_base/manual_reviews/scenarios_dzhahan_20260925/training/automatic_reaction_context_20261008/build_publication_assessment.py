"""Combine verified rule/attempt evidence without changing labels or policy."""
import hashlib
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())


def read(name): return json.loads((OUT/name).read_text(encoding='utf8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name, value): (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def prose(text):
    """Readable spacing for the Russian report and restart note."""
    text = re.sub(r'(\d)(?=[А-Яа-яЁё])', r'\1 ', text)
    text = re.sub(r'([А-Яа-яЁё])(?=\d)', r'\1 ', text)
    for old, new in {
        'положительныхметках': 'положительных метках',
        'часовыхнаблюдений': 'часовых наблюдений', 'минутныхнаблюдений': 'минутных наблюдений',
        'контрольныхсостояния': 'контрольных состояния', 'неразмеченные точки№': 'неразмеченные точки №',
        'вариантовпроверены': 'вариантов проверены', 'дополнительныхчасовыхсравнений': 'дополнительных часовых сравнений',
        'заранее выбранных учебных LP-эпизодов': 'заранее выбранных учебных эпизодов с ложным пробоем',
        'часовыхагрегатов': 'часовых агрегатов', 'минутныхбаров': 'минутных баров',
        'зауровень': 'за уровень', 'первых30': 'первых 30',
        'дневной LONG307': 'дневной LONG 307', 'дневные голоса': 'дневные голоса',
        'шаговцены': 'шагов цены', 'графикequity_curve': 'график equity_curve',
        'Графикequity_curve': 'График equity_curve', 'D1направление': 'направление D1',
        'D1ЛП': 'ложного пробоя D1', 'по закрытымH1': 'по закрытым H1',
        'закрытымH1': 'закрытым H1', 'закрытымH1,': 'закрытым H1,',
        'доходности одного счёта или сентября': 'доходности одного счёта или результату за сентябрь',
        'значениеATR': 'значение ATR', 'текущегоATR': 'текущего ATR',
        'стопа — непроверенная': 'стопа — непроверенная', 'вариантов.': 'вариантов.',
    }.items():
        text = text.replace(old, new)
    return text


def main():
    tests = read('integration_tests_verification.json')
    replay = read('automatic_chop_verification.json')
    boundary = read('automatic_chop_boundary_report.json')
    retries = read('retry_summary.json')
    retry_check = read('retry_study_verification.json')
    independent = read('independent_attempt_review.json')
    source38 = read('boundary38_source_review.json')
    assert tests['exit_code'] == 0 and tests['tests'] == 491
    assert not tests['source_changed_during_tests']
    assert replay['all_checks_passed'] and retry_check['all_checks_passed'] and independent['all_checks_passed']
    assert replay['previous_boundary_entries_preserved'] and replay['case195_zone_preserved']
    assert replay['case307_SHORT_forbidden'] and replay['original30h_expiry_preserved']
    assert not replay['minute_changed_signal_ids']
    assert not retries['production_retry_policy_activated']
    old = boundary['scores']['previous']; new = boundary['scores']['current']
    before = {key: sum(v.get(key, 0) for v in old.values())
              for key in ('correct', 'opposite', 'signals_on_wait', 'positive_states', 'wait_targets')}
    after = {key: sum(v.get(key, 0) for v in new.values()) for key in before}
    assert before['correct'] == after['correct'] == 33
    assert before['signals_on_wait'] == 0 and after['signals_on_wait'] == 2
    assert not after['opposite']
    next_focus = ('Проверить новые общие ATR-входы на минутной истории и согласовать покрытие разметкой '
        'альтернативного ATR-входа в №38: исходная подпись описывает full-H1, новое общее правило '
        'разрешает более ранний ATR. Исторические метки не исправлять по предсказанию. '
        'Расширить исследование второй попытки на независимые эпизоды и причинно определить '
        'сохранение структуры после стопа; затем продолжить автономные уровни. '
        '№260 и прилипание не возобновлять; общее правило распил+1ATR уже подтверждено.')
    replay_summary = dict(states=2433, diagnostic_cases=404, supervised_cases=403,
        continuous_H1_observations=replay['continuous_H1_observations'],
        continuous_H1_cases=replay['continuous_H1_observations']//31,
        minute_observations=replay['minute_observations'],
        active_public_calls=sum(v for k,v in replay['public_calls'].items()
                                if k != 'additional_frozen_H1_baseline'),
        additional_frozen_H1_baseline_calls=replay['public_calls']['additional_frozen_H1_baseline'],
        boundary_changed_ids=replay['boundary_changed_ids'],
        boundary_action_or_emission_changes=replay['boundary_action_or_emission_changes'],
        boundary_diagnostic_only_changes=replay['boundary_diagnostic_only_changes'],
        continuous_changed_signal_ids=replay['continuous_changed_signal_ids'],
        minute_changed_signal_ids=[], scores_before=before, scores_after=after,
        historical_WAIT_disagreement_ids=[38], disagreement_report=f'{OUT.name}/boundary38_source_review.json',
        disagreement_is_not_proof_of_improved_or_worse_profitability=True,
        labels_unchanged=True, quality_improvement_established=False,
        earlier_H1_sample_not_claimed_first_intrabar_entry=True)
    retry_research = dict(report=f'{OUT.name}/retry_summary.json',
        table=f'{OUT.name}/retry_comparison.csv', verification=f'{OUT.name}/retry_study_verification.json',
        independent_review=f'{OUT.name}/independent_attempt_review.json',
        episodes=13, scenarios=[37,38,185,190,201,202,219,239,307,311,329,376,387],
        selected_LP_subset_not_full_general_rule=True, paired_configurations=40, episode_variant_records=520,
        minute_bars=60840, fixed_price_risk_per_trade_usd=100, independent_episode_equity_usd=10000,
        gross_leverage_cap=3, targets_R=[2,3], stop_variants=['last_level_interaction','confirmation_or_last_H1'],
        new_entry_lifetime_hours=30, outcome_horizon_hours=78,
        outcome_window_is_not_forced_exit=True, findings=retries['main_findings_ru'],
        profit_is_sum_independent_episodes_not_shared_account=True,
        repeat_entry_policy_activated=False, first_entry_policy_retained=True,
        requested_research_completed=True, blind_validation_still_required=True)
    intro = f'''# Точка продолжения: общее правило распила подключено, попытки сравнены

При положительном равенстве предпосылок D1 направление выбирает наблюдаемая цена:
после распила H1 фактическое прохождение 1 H1 ATR разрешает вход. Наличие D1 ЛП
и отдельное подтверждение отсутствия реакции/ближнего ретеста не обязательны.
Правило №195, выбранное направление D1, зона/ретест и исходные30ч сохраняются.
Активная модель с ATR автора прежняя; веса и метки в этом этапе не менялись.
Для этого пути больше не нужны ручные family reviews185/307; текущий
`reverse_lp_atr_review` — `{OUT.name}/review_inputs.json` (пустой словарь).
Отдельный дневной LONG307 остаётся в `daily_direction_review`.

Прошли491тест и полный прогон404сценариев/2433состояний,
1426H1 и1560M1 наблюдений. Старые минутные входы185/215/264/307 сохранены.
Нашлись2расхождения с историческими WAIT-метками №38; они явно сохранены,
разметка не переписана для улучшения метрик. Улучшение качества пока не доказано.

Проверены первая/вторая/третья попытки на13эпизодах, 520сочетаний.
После возврата зауровень вторая попытка появилась в5из13:2R—5прибыльных,
3R—4прибыльных/1стоп; третья —1сделка, стоп. Мягкое повторное пересечение
ATR дало худший суммарный результат при пропуске ранних входов.
Перезаход после стопа повысил результат выборки, но количество стопов не уменьшил.
Правило обязательного пропуска первых попыток и повторные входы не включены.
Результат13независимыхэпизодов не равен доходности одного счёта или сентября.

Отчёт: `_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{OUT.name}/README.md`.
Вопрос об общем правиле закрыт. Общая задача остаётся незавершённой.
Следующее: {next_focus}
'''
    scope = '''Общее правило из последнего ответа подключено к активному исполнителю.
При одинаковом ненулевом количестве подтверждённых дневных предпосылок,
наблюдаемом по закрытым H1 распиле и текущей цене за1H1ATR разрешён вход
в сторону движения. Обязательные D1ЛП/утрата возврата/классификатор реакции
не добавляются. Присланный ATR считается по последнему закрытому часу.
Правило дополняет ожидание; уже разрешённые входы, обязательства зоны/ретеста,
№195, выбранное D1направление, исходные30ч и журнал одного сигнала сохраняются.
Ручные family reviews185/307 в текущем наборе пусты; дневной LONG307 сохранён.

Точные вопрос и ответ — `author_general_chop_rule.json`, полная область —
`general_scope_application.json`. Последний файл заменяет промежуточную узкую
LP-интерпретацию в первом документе. Исторические источники не переписаны.
База: `source_scope.json`, `repeat_attempt_source_scope.json` и первичные
лекции по ссылкам внутри них. Первичка разрешает новый вход при сохранении
структуры, но не устанавливает численного общего счётчика попыток.
'''
    validation = f'''
Прошли {tests['tests']} проверок активного пути и16отдельных тестов исследования.
Полный повтор:404сценария/2433контрольныхсостояния,1426часовыхнаблюдений
(46эпизодов по31точке) и1560минутныхнаблюдений. Проверены будущие данные,
граница30ч, LONG307, зона195 и сохранение ранее разрешённых входов.
Число активных вызовов публичного исполнителя — {replay_summary['active_public_calls']};
186дополнительныхчасовыхсравнений используют архивный исполнитель.
Модель `{replay['model_sha256'][:12]}` с авторским ATR сохранена; переобучения
и правки меток в данном этапе не было.

В контрольных состояниях изменились6действий:4неразмеченные точки№37
и2старыеWAIT-метки№38 (10июля2025,16:00SHORT/17:00LONG UTC).
Совпадения на393положительныхметках остались33; противоположных входов
на этих положительныхметках нет. Сигналов на120WAIT-метках стало2вместо0.
Это не процент успешных сделок и не основание объявлять улучшение качества.
В часовой последовательности SHORT№38 уже был в03:00;16:00подавляется
журналом как повтор того же сигнала. LONG на часовых отсчётах теперь17:00
вместо18:00. Эти часы не объявляются первой минутной ТВХ. Разбор источника
и отдельных фактических котировок — `boundary38_source_review.json`.
Сохранённые окнаM1 не изменились:185—03:22UTC,307—06:01UTC;
215/264также сохранены. №260 остаётся только диагностикой.

Две старые проверки сравнения с архивным исполнителем теперь отдельно
проверяют добавленное диагностическое поле и требуют точного совпадения
всего остального результата. Их исходники и первый неуспешный запуск
сохранены в `source_checkpoint/` и `initial_test_attempt/`.
'''
    design = '''
Для попыток взяты13заранее выбранных учебных LP-эпизодов 2025–2026гг.
Это подмножество нового общего правила, не слепая проверка всей стратегии.
Загружены60840минутныхбаров:13×78часов. Все390часовыхагрегатов первых30ч
совпали с сохранённой историей. Входы разрешены только30ч от исходнойD1;
незакрытые к78ч позиции учитываются открытыми, без выдуманного выхода.

В каждом независимом эпизоде начальный депозит$10000, риск$100на сделку,
ограничение позиции3×депозита. Сумма результатов эпизодов не является
доходностью одного общего счёта. Сравнены цели2R/3R и оба стопа:
1—за последним закрытымH1, взаимодействовавшим с уровнем;
2—за подтверждающим/последним закрытымH1. Буфер1тик.
Издержки: комиссия0,055% и неблагоприятное проскальзывание0,01%на сторону —
сохранённые допущения; funding по биржевой истории с ценовым прокси.
Историческое соответствие текущих правил шага цены/количества предполагается.

Первая попытка — первая допустимая минутная котировка заATR. Для следующей
сравнены два исследовательских условия: возврат за предыдущий фиксированный
ATR-порог либо более строгий возврат за сам уровень; затем новое пересечение
текущегоATR ценой. Одного изменения величиныATR недостаточно.
Это условия исследования, а не новые численные указания автора.
ПолитикиA/B/C берут только первую/вторую/третью волну без оплаты пропущенных
входов. D/E берут первую и допускают новый вход после оплаченного стопа,
максимум2/3сделки. Для D/E сохранение структуры после стопа — непроверенная
гипотеза; база не разрешает автоматически продолжать сломанный сценарий.
'''
    lines = ['\nРезультаты при строгом возврате за уровень. «Плюс/стоп/открыта» — числа сделок;'
             '\nпроцент рассчитан только среди закрытых. Денежная сумма включает издержки'
             '\nзакрытых сделок независимых эпизодов; открытый результат показан отдельно вCSV.\n',
             '| Стоп | Цель | Взять попытку | Плюс / стоп / открыта | Успешных закрытых | Сумма закрытых, $ |',
             '|---|---|---|---|---|---:|']
    names = {'A_first_wave':'1-ю', 'B_second_wave_only':'2-ю', 'C_third_wave_only':'3-ю'}
    for row in retries['rows']:
        if row['rearm'] != 'return_incoming_side_of_level' or row['policy'] not in names: continue
        stop = 1 if row['stop_variant']=='last_level_interaction' else 2
        lines.append(f"| {stop} | {row['target_R']}R | {names[row['policy']]} | {row['net_wins']} / {row['stops']} / {row['censored_open_count']} | {row['net_win_percent_closed']:.1f}% | {row['closed_net_pnl']:.2f} |")
    findings = '\n\n'+'\n\n'.join(retries['main_findings_ru'])
    ending = f'''

Полная таблица40сравнений — [retry_comparison.csv](retry_comparison.csv),
включая охват, обе цели/стопы, оба условия возврата и отдельные перезаходы.
Сырые сделки — `retry_results.json`; независимая проверка —
`independent_attempt_review.json`. Проверены причинность149волн,520результатов,
комиссии, финансирование и просадка по полной минутной истории.
Графикequity_curve сохраняется разреженно и не воспроизводит все экстремумы;
опубликованная максимальная просадка рассчитана по полному пути и перепроверена.

Действующая политика первого допустимого входа сохранена. Обязательный
пропуск первой/двух попыток и автоматические перезаходы не включены.
Проверка на пяти удачных вторых попытках не доказывает будущую надёжность.
Общая задача остаётся незавершённой. Следующее: {next_focus}
'''
    (OUT/'README.md').write_text(prose(scope+validation+design+'\n'.join(lines)+findings+ending), encoding='utf8')
    source_names = ['integration_tests_verification.json','automatic_chop_verification.json',
        'automatic_chop_boundary_report.json','retry_summary.json','retry_comparison.csv',
        'retry_study_verification.json','independent_attempt_review.json',
        'boundary38_source_review.json','general_scope_application.json', 'README.md']
    save('publication_assessment.json', dict(all_checks_passed=True,
        all_checks_mean_structural_source_and_replay_validation_not_zero_label_conflicts=True,
        historical_label_disagreements_acknowledged=True, expected_new_scope_needs_further_minute_audit=True,
        replay_summary=replay_summary, retry_research=retry_research, next_focus=next_focus,
        handoff_intro=prose(intro), source_sha256={(OUT/n).relative_to(ROOT).as_posix():sha(OUT/n) for n in source_names}))
    print(json.dumps(dict(ready=True,tests=tests['tests'],label_conflicts=2,
        no_automatic_retry_policy=True), ensure_ascii=False))


if __name__ == '__main__':
    main()
