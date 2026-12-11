"""Repeat selected missing chart levels at the next UTC close and with longer available history."""
import sys
from replay import HERE, DAY, TRAINING, compact, date_of, digest, discover_author_daily_levels, frame, read, save, source_cases
from chart_evaluation import evaluate_line
from apply_chart_answers import indexed_rows
from knowledge_bot.scenario_market_match import price_at_y


def check(sid):
    case=next(c for c in source_cases() if c['scenario_id']==sid)
    alignment=indexed_rows(TRAINING/'market_hourly_alignment.jsonl')[sid]
    assert alignment['accepted'] and alignment['symbol']==case['market_symbol']
    assert case['level_y'] in alignment['fingerprint']['levels_y']
    band=sorted(price_at_y(alignment,case['level_y']+d) for d in (-1,1))
    src=TRAINING.parent/case['source_daily_cache']
    assert digest(src)==case['source_daily_cache_sha256']
    bars=read(src)['bars']
    start=case['signal_d1_open_time_ms']
    key=f"{case['market_symbol']}_{date_of(start)}"
    orig=frame(key)
    rows=[]
    specifications=[('pre_365',start,365),('at_close_fixed_start',start+DAY,366),('pre_all',start,None)]
    for method,at,window in specifications:
        selected=[b for b in bars if b['open_time_ms']+DAY<=at]
        if window: selected=selected[-window:]
        if method=='pre_365':
            data=orig['rows']
            assert orig['closed_days']==len(selected) and orig['history_start']==selected[0]['open_time'][:10]
        else:
            assert method!='at_close_fixed_start' or selected[0]['open_time'][:10]==orig['history_start']
            snap=discover_author_daily_levels(selected,at)
            assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(selected)
            data=[compact(r,selected) for r in snap['selection_audit']]
        native={r['price']:r for r in data}
        picked=[v['price'] for v in data if v['decision']=='kept']
        result=evaluate_line(picked,*band,case['level'])
        exact=[v for v in data if band[0]<=v['price']<=band[1]]
        rows.append(dict(method=method,known_at=date_of(at),history_start=selected[0]['open_time'][:10],
                         closed_days=len(selected),native_working=result,in_band=exact,
                         nearest_line=native.get(result['nearest']),working=picked))
    folder=HERE/'case_clocks'
    folder.mkdir(exist_ok=True)
    save(folder/f"scenario_{sid}.json",dict(scenario=sid,market=case['market_symbol'],display_estimate=case['level'],
         band=band,history_sha256=case['source_daily_cache_sha256'],results=rows))
    print(sid,[(r['method'],r['native_working']['matches']) for r in rows],flush=True)


if __name__=='__main__':
    for arg in sys.argv[1:]:
        check(int(arg))
