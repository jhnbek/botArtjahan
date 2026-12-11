"""Save the completed September entry cohort, preserving month-end research."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import math
from fetch_exit_windows import OUT,ROOT,BASE,write

T=OUT.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))

def main():
    report=read(OUT/'report.json'); result=read(OUT/'result_3R_closed_cohort.json'); s=report['summary']
    base=read(BASE/'result_3R.json'); exits={x['signal_id']:x for x in result['trades']}
    proof=[]
    for pos in base['open_positions']:
        data=read(OUT/f"data/{pos['symbol']}_1m.json")
        first=None
        for b in data['bars']:
            stop=b['low']<=pos['stop'] if pos['direction']=='long' else b['high']>=pos['stop']
            target=b['high']>=pos['target'] if pos['direction']=='long' else b['low']<=pos['target']
            if stop or target:first=(b,stop,target);break
        assert first is not None
        actual=exits[pos['signal_id']]; b,stop,target=first
        assert actual['exit_interval_start_ms']==b['open_time_ms']
        assert actual['exit_time_ms']==b['close_time_ms']
        assert actual['exit_reason']==('stop' if stop else 'target')
        oct_funding=read(OUT/f"data/{pos['symbol']}_funding.json")
        sign=1 if pos['direction']=='long' else -1
        additional=sum(-sign*pos['quantity']*e['price']*e['funding_rate'] for e in oct_funding['events']
            if e['timestamp_ms']<actual['exit_time_ms'])
        assert math.isclose(pos['funding_cashflow']+additional,actual['funding_cashflow'],abs_tol=1e-8)
        proof.append(dict(symbol=pos['symbol'],first_barrier_minute_verified=True,
            prior_October_minutes_checked=(b['open_time_ms']-data['bars'][0]['open_time_ms'])//60000,
            both_barriers_same_minute=bool(stop and target),funding_cashflow_independently_recomputed=True))
    assert s['closed_trades']==14 and s['profitable_closed_trades']==2 and s['open_positions']==0
    write(OUT/'verification.json',dict(checks=report['checks'],first_exit_checks=proof,
        total_closed_trades=14,open_positions=0,all_pass=True,base_result_preserved=True))
    rows='\n'.join(f"| {x['symbol'].removesuffix('USDT')} | {x['closed_trades']} | {x['wins']} | {x['net_pnl']:+.2f} |" for x in s['per_symbol'])
    text=f'''# Итог всех сентябрьских сделок после закрытия в октябре

Входы только 1–30 сентября 2026 UTC: BTC, ETH, SOL, BNB, XRP.
Начальный депозит $10 000, фиксированный ценовой риск до $100 до расходов,
цель 3R, общий лимит плеча при входе 3×. Входы, стопы, цели и размеры
позиций исходного расчёта не менялись. Новых октябрьских сделок нет.

**Успешных сделок: {s['net_win_rate']*100:.2f}% — 2 из 14.**
Две цели 3R, двенадцать стопов, открытых позиций больше нет.
**Итоговый депозит: ${s['ending_balance']:.2f}. Убыток: ${s['marked_pnl']:.2f} ({s['return_percent']:.2f}%).**
Учтены комиссии ${s['total_fees']:.2f}, funding ${s['estimated_funding_cashflow']:.2f}
и прежнее допущение неблагоприятного проскальзывания 0,01% на сторону.
Комиссия остаётся 0,055% на сторону. Итог до налогов.

| Монета | Всего закрыто | Прибыльных | Чистый результат, $ |
|---|---:|---:|---:|
{rows}

Две позиции, открытые на конец сентября:
- BNB SHORT от23сентября: стоп в минуте 5 октября 02:15–02:16 UTC,
  итог всей сделки −$105,50.
- BTC LONG от22сентября: стоп в минуте 8 октября 15:20–15:21 UTC,
  итог всей сделки −$102,01.

Предыдущее значение16,67% относилось к12 закрытым на конец сентября сделкам.
Теперь в знаменателе все14 сентябрьских входов. Это результат группы
сентябрьских сделок с последующим закрытием, а не прибыль только за календарный
сентябрь. Октябрьская история проверена до8октября16:00UTC, когда обе сделки
уже закрылись. Внутриминутное точное время исполнения неизвестно.

Первоначальный отчёт сохранён в ../{BASE.name}/README.md.
Все12 прежних закрытых сделок,14 принятых входов и8 отказов воспроизведены
без изменений. Минутная история пяти рынков непрерывна; первое достижение
барьеров и дополнительный funding двух позиций пересчитаны отдельно.
Подробности: report.json, result_3R_closed_cohort.json, trades.csv, verification.json.

Использована текущая автоматическая версия. Обучение выбора уровней ещё
не завершено; структурные расстояния селектора частично используют старую
шкалу TR14. Новая модель, авторский ATR сценариев/ПН и обязательное правило
предшествующего бара для ЛП учтены исходным пересчётом. Непринятые опыты
и ручные качественные разборы не выдаются за готовые общие детекторы.
Это повтор уже изученной истории, не слепой тест и не обещание доходности.
'''
    (OUT/'README.md').write_text(text,encoding='utf8')
    files=[ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',ROOT/'.gitignore']
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=True)
    for p in files:
        target=checkpoint/(p.name if p.name!='.gitignore' else 'gitignore.before.txt')
        assert not target.exists()
        target.write_bytes(p.read_bytes())
    state=read(T/'TRAINING_STATE.json')
    state['previous_historical_portfolio_before_October_exits']=state['latest_historical_portfolio_test']
    state['latest_historical_portfolio_test']=dict(status='completed_September_entry_cohort_all_exited',
        directory=OUT.name,report=f'{OUT.name}/report.json',verification=f'{OUT.name}/verification.json',
        entry_period_utc=report['entry_period_utc'],follow_through_end_utc=report['follow_through_end_utc'],
        symbols=['BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT'],initial_deposit=10000,
        fixed_price_risk_money=100,target_r=3,gross_leverage_cap=3,results=s,
        new_October_entries=False,full_author_strategy_validated=False,live_orders_sent=False)
    state['previous_state_archive_before_October_exits']=f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['updated_utc']=datetime.now(timezone.utc).isoformat()
    tasks=read(T/'NEXT_MODEL_TASKS.json')
    tasks['latest_requested_portfolio_check']=dict(status='complete_all_September_positions_closed',
        directory=OUT.name,entry_period='September2026',last_exit='2026-10-08',target_r=3,
        remaining_level_and_scenario_tasks_unchanged=True)
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    handoff=ROOT/'TRAINING_HANDOFF.md'
    header=f'''Уточнение расчёта по просьбе автора: дождаться закрытия сентябрьских позиций.
Все14 сделок закрыты: 2цели3R и12стопов, успех14,29%, итог$9252,66,
убыток$747,34 (−7,47%) после расходов. Последние выходы: BNB5октября,
BTC8октября. Новых октябрьских входов нет. Первоначальные12закрытых сделок
сохранены точно. Отчёт: training/{OUT.name}/README.md.
Это текущая автоматическая версия с незавершённым выбором уровней, не слепой
тест. После расчёта остаётся прежняя работа по соседним уровням BTC.

'''
    handoff.write_text(header+(checkpoint/'TRAINING_HANDOFF.md').read_text('utf8'),encoding='utf8')
    g=ROOT/'.gitignore'
    with g.open('a',encoding='utf8') as f:
        f.write('\n# September trade cohort followed through October exits.\n')
        for ext in ('py','log','csv','txt'):f.write(f'!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{OUT.name}/**/*.{ext}\n')
    state['current_handoff_sha256']=sha(handoff);state['latest_publication_gitignore_sha256']=sha(g)
    write(T/'TRAINING_STATE.json',state)
    write(OUT/'final_manifest.json',dict(artifacts={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='final_manifest.json'},
        publication={p.relative_to(ROOT).as_posix():sha(p) for p in files},checks=read(OUT/'verification.json')))
    print(json.dumps(s,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
