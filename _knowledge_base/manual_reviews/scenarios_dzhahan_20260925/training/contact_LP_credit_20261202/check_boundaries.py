"""Verify the dated author exception against completed public discovery runs."""
from pathlib import Path
import hashlib
import json

from candidate.reviewed_chart import reviewed_working_chart

OUT=Path(__file__).resolve().parent
T=OUT.parent
RUNS=T/'origin_LP_credit_20261202'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
IDENTITY=dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d')
DAYS=('2025-12-17','2025-12-25','2026-01-14','2026-09-23')


def chart_input(frame):
    return [dict(price=r['price'],bsu_time=r['origin'],decision=r['decision'],reasons=r['reasons'],
                 stronger_price=r['stronger']) for r in frame['audit']]


def check_frame(frame,history):
    rows=chart_input(frame)
    chart=reviewed_working_chart(rows,frame['as_of_ms'],IDENTITY,history)
    assert chart['automatic']==frame['selected']
    assert rows==chart_input(frame)
    if frame['date']!='2026-09-23':
        assert chart['reviewed']==frame['selected'] and not chart['author_exceptions']
        return chart
    assert chart['reviewed']==list(dict.fromkeys(chart['automatic']+[79388.5,81787.]))
    assert set(chart['reviewed'])-set(chart['automatic'])=={81787.}
    assert 59081.4 not in chart['reviewed'] and 58042.6 in chart['reviewed']
    def unchanged(records,clock=frame['as_of_ms'],market=IDENTITY,bars=history):
        view=reviewed_working_chart(records,clock,market,bars)
        assert not view['author_exceptions'] and view['automatic']==view['reviewed']
    unchanged(rows,clock=frame['as_of_ms']+86400000)
    unchanged(rows,market={**IDENTITY,'symbol':'ETHUSDT'})
    unchanged(rows,market={**IDENTITY,'market':'spot'})
    for overrides in ({'bsu_time':'2026-05-06T00:00:00+00:00'},{'reasons':['no_fast_strong_reaction']},
                      {'stronger_price':88560.1}):
        bad=[{**r,**overrides} if r['price']==81787. else r for r in rows]
        unchanged(bad)
    unchanged([r for r in rows if r['price']!=79388.5])
    wrong_bars=[{**b,'high':b['high']+1} if b['open_time'].startswith('2026-05-05') else b for b in history]
    unchanged(rows,bars=wrong_bars)
    both=[{**r,'decision':'kept','reasons':[]} if r['price']==81787. else r for r in rows]
    already=reviewed_working_chart(both,frame['as_of_ms'],IDENTITY,history)
    assert already['automatic']==already['reviewed'] and len(already['author_exceptions'])==1
    return chart


def main():
    source=MARKET.read_bytes()
    history=json.loads(source)['bars']
    cases=[]
    for day in DAYS:
        path=RUNS/f'{day}_all_contacts.json'
        frame=json.loads(path.read_bytes())
        assert frame['market_sha256']==hashlib.sha256(source).hexdigest()
        chart=check_frame(frame,history)
        cases.append(dict(date=day,input=path.relative_to(T).as_posix(),**chart))
    report=dict(cases=cases,confirmed_author_exception=True,rule_generalized=False,
                market=IDENTITY,other_market_other_cutoff_wrong_origin_and_quality_controls='pass',
                trading_model_changed=False)
    (OUT/'boundary_probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print([(r['date'],r['author_exceptions']) for r in cases])


if __name__=='__main__':
    main()
