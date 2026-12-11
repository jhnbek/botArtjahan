"""Reconcile and publish this research run without altering trading rules."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math
import re

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text('utf8'))
def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def near(a,b): return math.isclose(a,b,abs_tol=1e-6,rel_tol=1e-9)
def main():
    result=read(OUT/'result_3R.json'); report=read(OUT/'report.json'); request=report['request']; s=report['summary']
    for rel,digest in request['runtime_sha256'].items(): assert sha(ROOT/rel)==digest,rel
    for rel,digest in report['source_sha256'].items(): assert sha(ROOT/rel)==digest,rel
    manifest=read(T/'ACTIVE_SCENARIO_MODEL.json')
    assert manifest==request['active_model'] and sha(ROOT/manifest['model_path'])==manifest['model_sha256']
    trades=result['trades']; opened=result['open_positions']; recomputed=[]
    for p in trades:
        sign=1 if p['direction']=='long' else -1
        gross=sign*(p['exit']-p['entry'])*p['quantity']
        net=gross-p['entry_fee']-p['exit_fee']+p['funding_cashflow']
        assert near(net,p['net_pnl'])
        assert near(abs(p['entry']-p['stop'])*p['quantity'],p['initial_price_risk_money'])
        assert p['initial_price_risk_money']<=100+1e-8
        recomputed.append(net)
    assert near(sum(recomputed)+sum(p['marked_net_pnl'] for p in opened),result['marked_pnl'])
    assert near(10000+result['marked_pnl'],result['ending_marked_equity'])
    assert s['profitable_closed_trades']==sum(x>0 for x in recomputed)
    log_bytes=(OUT/'focused_tests.log').read_bytes()
    log=log_bytes.decode('utf16' if log_bytes.startswith(b'\xff\xfe') else 'utf8')
    match=re.search(r'Ran (\d+) tests',log)
    assert match and '\nOK' in log and 'FAILED' not in log
    assert read(OUT/'test_exit.json')['python_exit_code']==0
    assert read(OUT/'portfolio_exit.json')['exit_code']==0
    quote_checks=read(OUT/'quote_verification.json')
    assert quote_checks['all_pass'] is True
    primary=ROOT/'knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md'
    lines=primary.read_text('utf8').splitlines()
    write(OUT/'knowledge_source_check.json',dict(source=primary.relative_to(ROOT).as_posix(),sha256=sha(primary),
        lines=[283,293,301],excerpts=[lines[i-1] for i in [283,293,301]],
        scope='Closed-bar chop/confirmation context and structural stop beyond LP extreme.',
        implementation='Existing last_level_interaction stop variant retained; not a new author rule for every family.',
        latest_LP_author_override='LP_runtime_guard_20261014/author_followup.json',
        current_model_manifest_sha256=sha(T/'ACTIVE_SCENARIO_MODEL.json'),
        official_data_contracts=['https://bybit-exchange.github.io/docs/v5/market/kline',
            'https://bybit-exchange.github.io/docs/v5/market/history-fund-rate']))
    checks=dict(runtime_unchanged=True,active_model_unchanged=True,all_recorded_sources_unchanged=True,
        trade_PnL_independently_recomputed=True,marked_equity_reconciles=True,
        tests=int(match[1]),tests_passed=True,public_api_parity_checks=sum(x['public_parity_checks'] for x in report['signal_scans'].values()),
        exhaustive_sampled_minutes=quote_checks['total_minute_evaluations'],
        additional_public_parity_quotes=quote_checks['total_public_parity_quotes'],
        future_poison_checks=len(quote_checks['checks']),
        closed_trades=len(trades),open_positions=len(opened),runtime_changes_made=False,
        full_author_strategy_complete=False,independent_blind_holdout=False)
    write(OUT/'verification.json',checks)
    rate='нет закрытых сделок' if s['net_win_rate'] is None else f"{100*s['net_win_rate']:.2f}%"
    rows=[]
    for p in s['per_symbol']:
        r='—' if p['win_rate'] is None else f"{100*p['win_rate']:.2f}%"
        rows.append(f"| {p['symbol'].removesuffix('USDT')} | {p['closed_trades']} | {p['wins']} | {r} | {p['marked_pnl']:+.2f} |")
    text=f'''# Сентябрь 2026: текущая модель, пять прежних монет, 3R

Период: 01.09.2026 00:00 — 01.10.2026 00:00 UTC. BTC, ETH, SOL, BNB, XRP,
Bybit linear USDT. Начальный депозит $10 000, ценовой риск до $100 на сделку,
цель 3R, общее плечо при входе не выше 3× текущего капитала. Один общий счёт.
Стоп — прежний вариант last_level_interaction; первая разрешённая попытка,
срок исходного сценария 30 часов. Августовские позиции не переносятся.

**Успешных закрытых сделок: {rate} ({s['profitable_closed_trades']} из {s['closed_trades']}).**
Проигрышных: {s['losing_closed_trades']}. Открытых на конец месяца: {s['open_positions']}.
Баланс: ${s['ending_balance']:.2f}; капитал с оценкой открытых позиций: ${s['ending_marked_equity']:.2f}.
Итог с расходами: ${s['marked_pnl']:+.2f} ({s['return_percent']:+.2f}%).

| Монета | Закрыто | Прибыльных | Успешных | Результат с открытыми, $ |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

Комиссии: ${s['total_fees']:.2f}; funding: ${s['estimated_funding_cashflow']:+.2f}.
Прежние допущения: комиссия 0,055% и неблагоприятное проскальзывание 0,01%
на каждой стороне. Funding из сохранённой истории; цена расчёта funding —
сохранённая приближённая mark-цена. $100 — риск по движению цены, до комиссии
и проскальзывания при стопе. Количество округляется вниз по шагу инструмента.
Текущие сохранённые биржевые ограничения предполагаются применимыми исторически.
Максимальная наблюдаемая просадка: ${s['max_observed_drawdown_money']:.2f}.

Сигналы пересчитаны, прежний список сделок не использован. Уровни заново
построены текущим автоматическим селектором по закрытой истории ДО сигнальной
дневки. Активная модель: {manifest['model_path']}, SHA256 {manifest['model_sha256']}.
Включены авторский ATR в модели и сценариях, ПН по High–Low, LP-prebar guard,
автоматическое ожидание зоны после соответствующего закрепления, дневное
направление и общий путь распил/1 H1 ATR при положительном равенстве предпосылок.

Это результат текущей автоматической версии, а не полной авторской методики:
обучение выбора уровней ещё не закончено; в структурных расстояниях селектора
осталась историческая шкала TR14. Непринятые кандидаты уровней не подключены.
Ручные качественные разборы конкретных сценариев не перенесены на новые даты
без автоматического детектора. Сентябрь уже изучался, поэтому это не слепой тест.
Модель в этом прогоне не обучалась на полученной доходности.

Для входов используются открытие минуты и закрытые D1/H1. Краткое касание
внутри минуты может быть пропущено. Если стоп и цель достигнуты внутри одной
минуты без известного порядка, первым считается стоп. Открытые позиции
оцениваются отдельно и не входят в процент успеха; будущая комиссия их выхода
не вычитается. Итог до налогов. Реальные исполнения не подтверждаются.

Проверки: {checks['tests']} тестов, {checks['public_api_parity_checks']} сверок с активным API,
отдельный пересчёт прибыли каждой сделки и капитала, SHA источников и модели.
Подробности: report.json, result_3R.json, trades.csv, verification.json.
Рабочий алгоритм этим расчётом не изменён. Следующая задача остаётся прежней:
выбор соседних уровней BTC и причины авторских удалений.
'''
    (OUT/'README.md').write_text(text,encoding='utf8')
    state=read(T/'TRAINING_STATE.json')
    state['previous_historical_portfolio_before_current_3R_20261014']=state.get('latest_historical_portfolio_test')
    state['previous_state_archive_before_current_3R_20261014']=f'{OUT.name}/source_checkpoint/TRAINING_STATE.json'
    state['latest_historical_portfolio_test']=dict(status='completed_current_runtime_September_3R_research',
        directory=OUT.name,report=f'{OUT.name}/report.json',verification=f'{OUT.name}/verification.json',
        period_utc=request['period_utc'],symbols=request['symbols'],initial_deposit=10000,fixed_price_risk_money=100,
        target_r=3,gross_leverage_cap=3,results=s,full_author_strategy_validated=False,
        active_model_sha256=manifest['model_sha256'],entry_signals_rescanned=True,levels_rescanned=True,
        independent_blind_holdout=False,live_orders_sent=False)
    state['updated_utc']=datetime.now(timezone.utc).isoformat()
    state['overall_goal_complete']=False
    write(T/'TRAINING_STATE.json',state)
    tasks=read(T/'NEXT_MODEL_TASKS.json')
    tasks['latest_requested_portfolio_check']=dict(status='complete',directory=OUT.name,
        period='September2026',symbols=request['symbols'],target_r=3,
        remaining_level_and_scenario_tasks_unchanged=True)
    write(T/'NEXT_MODEL_TASKS.json',tasks)
    handoff=ROOT/'TRAINING_HANDOFF.md'
    original=(OUT/'source_checkpoint/TRAINING_HANDOFF.md').read_text('utf8')
    handoff.write_text(f'''Разовый пересчёт доходности по просьбе автора, 14 октября 2026.
Сентябрь, BTC/ETH/SOL/BNB/XRP, $10 000, риск $100, 3R, плечо3×.
Успешных {rate}: {s['profitable_closed_trades']}/{s['closed_trades']}; итог с расходами
${s['marked_pnl']:+.2f}, капитал ${s['ending_marked_equity']:.2f}; открытых {s['open_positions']}.
Отчёт: training/{OUT.name}/README.md. Входы и уровни пересчитаны.
Это текущая автоматическая версия с указанными ограничениями, не законченная
авторская стратегия и не слепой тест. Рабочий код/модель неизменны.
После расчёта продолжение прежнее: выбор соседних уровней BTC и причины удалений.

'''+original,encoding='utf8')
    gitignore=ROOT/'.gitignore'
    patterns='\n# Current September 3R research replay and reproducibility evidence.\n'+''.join(
        f'!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/{OUT.name}/**/*.{ext}\n' for ext in ('py','log','csv','txt'))
    if OUT.name not in gitignore.read_text('utf8'):
        (OUT/'source_checkpoint/gitignore.before.txt').write_bytes(gitignore.read_bytes())
        with gitignore.open('a',encoding='utf8') as f:f.write(patterns)
    state['current_handoff_sha256']=sha(handoff)
    state['latest_publication_gitignore_sha256']=sha(gitignore)
    write(T/'TRAINING_STATE.json',state)
    write(OUT/'final_manifest.json',dict(artifacts={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='final_manifest.json'},
        publication={p.relative_to(ROOT).as_posix():sha(p) for p in (handoff,T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',gitignore)},checks=checks))
    print(json.dumps(dict(summary=s,checks=checks),ensure_ascii=False,indent=2))

if __name__=='__main__': main()
