"""Write a Russian40-row comparison without calling sums a portfolio return."""
import csv
from hashlib import sha256
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())


def digest(p):return sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    result=json.loads((OUT/'retry_results.json').read_text(encoding='utf-8'))
    verification=json.loads((OUT/'retry_study_verification.json').read_text(encoding='utf-8'))
    for n,v in verification['artifacts_sha256'].items():assert digest(OUT/n)==v
    policies={
        'A_first_wave':'A: только первая волна',
        'B_second_wave_only':'B: пропустить первую, взять вторую',
        'C_third_wave_only':'C: пропустить две, взять третью',
        'D_after_stop_max_2':'D: после стопа повторить, максимум2входа',
        'E_after_stop_max_3':'E: после стопа повторить, максимум3входа',
    }
    rearms={
        'below_previous_frozen_ATR_trigger':'Мягкий: возврат внутрь прошлого1ATR и новое пересечение',
        'return_incoming_side_of_level':'Строгий: возврат за сам уровень и новое пересечение1ATR',
    }
    flat=[];enriched=[]
    for old in result['aggregate']:
        r=dict(old);closed=r['closed_count'];executed=closed+r['censored_open_count']
        r.update(executed_entries=executed,coverage_fraction=r['episodes_with_trade']/r['episodes'],
            stop_fraction_closed=r['stops']/closed if closed else None,
            stop_fraction_all_entries_censored_in_denominator=r['stops']/executed if executed else None,
            net_win_percent_closed=100*r['net_win_rate_closed_only'] if r['net_win_rate_closed_only'] is not None else None)
        enriched.append(r)
        flat.append({
            'Перевзведение (исследовательское)':rearms[r['rearm']],
            'Вариант стопа':1 if r['stop_variant']=='last_level_interaction' else 2,
            'Опора стопа':'Последняя закрытая H1, касавшаяся уровня' if r['stop_variant']=='last_level_interaction' else 'Последняя закрытая H1 перед ATR-входом',
            'Цель, R':r['target_R'],'Политика':policies[r['policy']],
            'Эпизодов всего':r['episodes'],'Эпизодов со сделкой':r['episodes_with_trade'],
            'Охват эпизодов, %':round(100*r['coverage_fraction'],4),
            'Эпизодов без нужной волны':r['episodes_without_requested_wave'],
            'Исполнено исследовательских входов':executed,'Закрытых сделок':closed,
            'Осталось открытыми (исход неизвестен)':r['censored_open_count'],
            'Стопов':r['stops'],'Доля стопов среди закрытых, %':round(100*r['stop_fraction_closed'],4) if closed else '',
            'Прибыльных после издержек':r['net_wins'],
            'Доля прибыльных среди закрытых, %':round(r['net_win_percent_closed'],4) if closed else '',
            'Тейков':r['target_hits'],'Отклонено попыток':r['rejected_attempts'],
            'Сумма результата закрытых независимых эпизодов, $':round(r['closed_net_pnl'],2),
            'Сумма результата с оценкой открытых, $ (не доходность общего счёта)':round(r['marked_pnl'],2),
            'Комиссии, $':round(r['total_fees'],2),'Funding, $':round(r['estimated_funding_cashflow'],2),
            'Худшая просадка отдельного эпизода, $':round(r['worst_individual_episode_drawdown_money'],2),
            'Худшая просадка отдельного эпизода, %':round(100*r['worst_individual_episode_drawdown_fraction'],4),
            'Пропущено прибыльных первых волн':r['skipped_first_net_winners'],
            'Минут с неизвестным порядком стопа и тейка':r['ambiguous_stop_target_minutes'],
            'Ограничение':'13 выбранных учебных эпизодов; M1-open; входы<30ч; исходы до78ч; незакрытые не выигрыши и не убытки.'})
    assert len(flat)==40
    with (OUT/'retry_comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(flat[0]),delimiter=';');writer.writeheader();writer.writerows(flat)
    baseline={(r['rearm'],r['stop_variant'],r['target_R']):r for r in enriched if r['policy']=='A_first_wave'}
    paired=[]
    for r in enriched:
        if r['policy']=='A_first_wave':continue
        b=baseline[(r['rearm'],r['stop_variant'],r['target_R'])]
        paired.append(dict(rearm=r['rearm'],stop_variant=r['stop_variant'],target_R=r['target_R'],policy=r['policy'],
            interpretation_group='skip_first_N' if r['policy'].startswith(('B_','C_')) else 'retry_after_known_stop',
            executed_entries_delta=r['executed_entries']-b['executed_entries'],
            episodes_with_trade_delta=r['episodes_with_trade']-b['episodes_with_trade'],
            closed_count_delta=r['closed_count']-b['closed_count'],censored_count_delta=r['censored_open_count']-b['censored_open_count'],
            stops_delta=r['stops']-b['stops'],stop_fraction_closed_delta=r['stop_fraction_closed']-b['stop_fraction_closed'] if r['closed_count'] and b['closed_count'] else None,
            closed_net_pnl_delta=r['closed_net_pnl']-b['closed_net_pnl'],marked_pnl_delta=r['marked_pnl']-b['marked_pnl'],
            total_fees_delta=r['total_fees']-b['total_fees'],
            worst_episode_drawdown_delta=r['worst_individual_episode_drawdown_money']-b['worst_individual_episode_drawdown_money']))
    ambiguous=[dict(scenario_id=r['scenario_id'],policy=r['policy'],rearm=r['rearm'],stop=r['stop_variant'],target_R=r['target_R'],
        minute_start_ms=t['exit_interval_start_ms'],exit_known_at_ms=t['exit_time_ms'])
        for r in result['records'] for t in r['trades'] if t.get('ambiguous_stop_and_target')]
    summary=dict(schema='retry_comparison_RU_summary_v1',rows=enriched,paired_against_first_wave=paired,
        main_findings_ru=[
            'Устойчивого улучшения от обязательного пропуска первой или первых двух попыток на этих13примерах нет.',
            'Мягкое перевзведение: вторая/третья волна снижает охват с13 до9/8эпизодов. Сумма результатов ниже первой волны во всех четырёх сочетаниях стопа и цели.',
            'Строгая вторая волна: только5эпизодов из13. На2R закрылись5прибыльных без стопа; на3R4прибыльных и1стоп. В8эпизодах второй волны не было. Это условная выборка5сделок, а не доказанная100%вероятность успеха.',
            'Строгая третья волна появилась только в1эпизоде и закончилась стопом;12эпизодов остались без входа.',
            'Перезаход после стопа — отдельный эксперимент с дополнительным риском100долларов на каждый реальный вход. Здесь максимум2 и3дали одинаковые результаты: третьего допустимого входа после стопа не добавилось.',
            'Перезаходы улучшили сумму результата в этой выборке, но не снизили число стопов: на2R оно осталось4, на3R выросло с5до6. Гипотеза сохранения структуры после стопа отдельно не подтверждена.',
            'Никакой вариант повторных попыток автоматически не включён; требуется больше независимых контекстов и проверка, когда структурный стоп завершает старую ситуацию.'
        ],
        numerical_scope='Each episode starts with its own$10000. Summed episodePnL is not a shared-account return and win rates are conditional on closed sampled trades.',
        censored_definition='Still open at78h; excluded from closed win/stop-rate denominators; included only in markedPnL, future exit fees excluded.',
        ambiguity_field_verified='research_portfolio.trades[].ambiguous_stop_and_target',
        ambiguous_stop_target_records=ambiguous,
        ambiguity_records_count=len(ambiguous),
        test_selection='13 source-selected cases, two of them in historical test split, with author-reviewed methodology; not blind validation.',
        excluded_scenario_ids=[260],production_retry_policy_activated=False,
        source_sha256={str((OUT/n).relative_to(ROOT)):digest(OUT/n) for n in ('retry_results.json','retry_study_verification.json','retry_research_protocol.json','retry_study_tests_verification.json')},
        script_sha256=digest(Path(__file__)),csv_sha256=digest(OUT/'retry_comparison.csv'))
    write(OUT/'retry_summary.json',summary)
    print(json.dumps(dict(rows=40,paired_comparisons=len(paired),ambiguity_records=len(ambiguous),
        summary_sha256=digest(OUT/'retry_summary.json'),csv_sha256=digest(OUT/'retry_comparison.csv'))))


if __name__=='__main__':main()
