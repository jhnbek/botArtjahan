"""Record the two exact author choices and replay ADA as each later confirmation becomes knowable."""
from datetime import date,timedelta
from replay import DAY, HERE, TRAINING, compact, compare, date_of, digest, discover_author_daily_levels, frame, read, save, source_cases


def run():
    questions={r['id']:r for r in read(HERE.parent/'questions.json')}
    ada=questions['ADA_198_origin_02681']
    pepe=questions['PEPE_218_exact_3952_3984']
    assert ada['status']==pepe['status']=='answered'
    cases={c['scenario_id']:c for c in source_cases()}
    def series(sid):
        c=cases[sid]
        path=TRAINING.parent/c['source_daily_cache']
        assert digest(path)==c['source_daily_cache_sha256']
        return read(path)['bars']
    bars=series(198)
    by_day={b['open_time'][:10]:b for b in bars}
    price=ada['price']
    def measure(day):
        b=by_day[day]
        side=min(('high','low'),key=lambda k:abs(b[k]-price))
        return dict(day=day,wick=side,price=b[side],distance_pct=100*abs(b[side]-price)/price,
                    whole_bar_above=b['low']>price,whole_bar_below=b['high']<price,
                    known_at_ms=b['close_time_ms'],at_scenario_open=b['close_time_ms']<=cases[198]['signal_d1_open_time_ms'])
    origin=measure(ada['author_origin'])
    confirmations=[measure(day) for day in ada['later_confirmations']]
    assert origin['price']==price and origin['at_scenario_open'] and not any(r['at_scenario_open'] for r in confirmations)
    assert all(r['whole_bar_above'] or r['whole_bar_below'] for r in confirmations)
    pe=frame('1000PEPEUSDT_2026-05-14')
    prows={r['price']:r for r in pe['rows']}
    m=pepe['author_chosen_price'];other=pepe['robot_alternative']
    assert prows[m]['origin']==pepe['author_origin'] and prows[m]['representative']==other and prows[other]['decision']=='kept'
    raw={b['open_time'][:10]:b for b in series(218) if b['close_time_ms']<=pe['job']['at']}
    assert raw['2025-12-01']['low']==.003953
    out=dict(ADA=dict(scenario=198,working_price=price,author_origin=origin,author_confirmations=confirmations,
                      scenario_day='2026-02-19',later_checks=[]),
             PEPE=dict(scenario=218,working_price=m,author_origin=pepe['author_origin'],robot_representative=other,
                  candidates=[prows[m],prows[other]],preference=compare(prows[m],prows[other],raw),
                  published={k:m in vals for k,vals in pe['variants'].items()},candidate_days=[
                      {k:raw[day][k] for k in ('open_time','open','high','low','close')} for day in ('2025-11-21','2025-11-22','2025-12-01','2025-12-02')],
                  author_gave_selection_reason=pepe['choice_reason_author_supplied']),
             scope='Author targets are dated supervision. Future ADA confirmations never enter the February decision; native predictions are kept separately.')
    # The next UTC opening is the first eligible snapshot after a confirmation bar closes.
    cutoffs=['2026-02-19']+[str(date.fromisoformat(x)+timedelta(days=1)) for x in ada['later_confirmations']]
    for day in cutoffs:
        at=by_day[day]['open_time_ms']
        hist=[b for b in bars if at-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
        f=HERE/'frames'/f'ADAUSDT_{day}.json.gz'
        if f.is_file():
            rows=frame('ADAUSDT_'+day)['rows']
        else:
            snap=discover_author_daily_levels(hist,at)
            assert snap['no_teacher_inputs'] and snap['closed_D1_count']==365 and snap['as_of_ms']==at
            rows=[compact(r,hist) for r in snap['selection_audit']]
        row=next((r for r in rows if r['price']==price),None)
        visible=[r['day'] for r in confirmations if r['known_at_ms']<=at]
        hits={d for d,k,role in row['touches']} if row else set()
        out['ADA']['later_checks'].append(dict(clock=day,available_author_days=visible,
            author_days_counted_as_ordinary=sorted(hits.intersection(visible)),exact_price_row=row,
            working=price in [r['price'] for r in rows if r['decision']=='kept']))
        save(HERE/'author_working_levels.json',out)
        print(day,visible,sorted(hits.intersection(visible)),row['decision'] if row else None,flush=True)


if __name__=='__main__':run()
