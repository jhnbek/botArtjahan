"""Link actual first model decisions to structural barriers without supplying a chart as a level source."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from entry_cases import HERE, DAY, HOUR, MINUTE, inputs, market_range, read, save, utc
from level_entry_panel import ARMS, FOLDER, load
from local_outcomes import barrier, dec
from knowledge_bot.research_portfolio_report import structural_stop, STOP_VARIANTS


def complete_span(rows, start, end, step):
    span = [b for b in rows if start <= b['open_time_ms'] < end]
    return span if [b['open_time_ms'] for b in span] == list(range(start,end,step)) else None


def history_range(job, hourly, start, end, step, refs, fetch):
    if step==HOUR:
        span=complete_span(hourly,start,end,step)
        if span is not None:
            return span
    interval='1h' if step==HOUR else '1m'
    rows, ref=market_range(job['market'],interval,start,end,fetch)
    refs[ref['file']]=ref['sha256']
    return rows


def dated_structural_stop(job,signal,hourly,daily,tick,variant,sources,fetch):
    stop,evidence=structural_stop(signal,hourly,daily,tick,variant)
    if not (stop is None and evidence.get('reason')=='no_causal_structural_stop_anchor'
            and evidence.get('requested_anchor')=='last_closed_H1_interacting_with_level'):
        return stop,evidence
    # The model input window can be shorter than the time since the last visit.
    # Locate the last older H1 eligible for exactly the same requested anchor.
    earliest=hourly[0]['open_time_ms']
    at=signal['observed_at_ms'];level=signal['level']
    for b in reversed(daily):
        start=b['open_time_ms']
        if start>=earliest or b['close_time_ms']>at or not b['low']<=level<=b['high']:
            continue
        end=min(earliest,b['close_time_ms'])
        older=history_range(job,[],start,end,HOUR,sources,fetch)
        if end==b['close_time_ms']:
            assert (older[0]['open'],max(h['high'] for h in older),min(h['low'] for h in older),older[-1]['close'])==tuple(
                b[k] for k in ('open','high','low','close'))
        if any(h['low']<=level<=h['high'] for h in older):
            price,proof=structural_stop(signal,older+hourly,daily,tick,variant)
            assert proof.get('reason')=='last_closed_H1_interacting_with_level'
            return price,{**proof,'extended_for_same_anchor':True,'model_hourly_history_started_utc':utc(earliest),
                'earlier_day_checked_utc':utc(start)}
    return stop,{**evidence,'prior_D1_source_searched_from_utc':utc(daily[0]['open_time_ms'])}


def outcome(job, signal, stop, rr, daily, hourly, minute, sources, fetch):
    side, entry=signal['direction'],dec(signal['entry'])
    target=entry+rr*(entry-stop)
    assert stop < entry < target if side=='long' else target < entry < stop
    cursor=signal['observed_at_ms']
    provenance=dict(entry=float(entry),stop=float(stop),target=float(target),multiple_R=rr)
    def first(bar, step):
        flag=barrier(bar,stop,target,side)
        if not flag:
            return None
        start=bar['open_time_ms']
        if flag=='intrabar_order_unknown' and step>MINUTE:
            inner=HOUR if step==DAY else MINUTE
            rows=history_range(job,hourly,start,start+step,inner,sources,fetch)
            assert (rows[0]['open'],max(b['high'] for b in rows),min(b['low'] for b in rows),rows[-1]['close']) == tuple(
                bar[k] for k in ('open','high','low','close'))
            for small in rows:
                result=first(small,inner)
                if result:return result
            raise AssertionError('Smaller bars did not reproduce a barrier hit.')
        return dict(result=flag,interval_start_utc=utc(start),interval_end_utc=utc(start+step),
                    resolution_minutes=step//MINUTE)
    def advance(rows,step):
        nonlocal cursor
        for bar in rows:
            assert bar['open_time_ms']==cursor
            cursor+=step
            result=first(bar,step)
            if result:return result
        return None
    assert job['start']<=cursor<job['end'] and job['end']%HOUR==0
    result=advance([b for b in minute if b['open_time_ms']>=cursor],MINUTE)
    if result is None and cursor%DAY:
        boundary=(cursor//DAY+1)*DAY
        remainder=history_range(job,hourly,cursor,boundary,HOUR,sources,fetch)
        result=advance(remainder,HOUR)
    if result is None:
        result=advance([b for b in daily if b['open_time_ms']>=cursor],DAY)
    if result is None:
        result=dict(result='open_at_saved_history_end',checked_until_utc=utc(cursor))
    return {**provenance,**result}


def main(panel, fetch, *, supplied_plan=None, folder=None, arms=ARMS, output=None):
    plan=supplied_plan if supplied_plan is not None else load(panel)
    selected_folder=folder or FOLDER
    specs=read(HERE/'level_tick_sources.json')['instruments']
    counts={arm:Counter() for arm in arms}
    outcomes={arm:{variant:Counter() for variant in STOP_VARIANTS} for arm in arms}
    evaluated=[]
    for job in plan['jobs']:
        r=read(selected_folder/(job['key']+'.json'))
        assert r['job']==job
        signal=r['first_signal']
        line=dict(key=job['key'],clock=job['clock'],market=job['market'],level=job['level'],
                  D1_LP_side=job['side'],methods=job['methods'],scenario_ids=job['scenario_ids'],
                  checked_prices=r['checked_minute_opens'],checks_against_public_api=r['public_checks'],signal=None)
        for arm in job['methods']:
            counts[arm]['D1_LP_events']+=1
            counts[arm]['first_signals']+=signal is not None
        if not signal:
            evaluated.append(line)
            continue
        daily,hourly,minutes,refs=inputs(job)
        assert refs==r['sources']
        line['sources']={v['file']:v['sha256'] for v in refs.values()}
        line['signal']={k:signal[k] for k in ('direction','utc','observed_at_ms','entry','distance_pct','setup')}
        line['signal']['trigger']=(signal.get('condition') or {}).get('trigger')
        line['historical_tick_assumed']=specs[job['market']]
        line['exit_checks']={}
        for arm in job['methods']:
            counts[arm]['direction_agrees_with_D1_LP']+=signal['direction']==job['side']
        for variant in STOP_VARIANTS:
            stop, evidence=dated_structural_stop(job,signal,hourly,daily,float(specs[job['market']]['tick']),variant,line['sources'],fetch)
            checked=[]
            if stop is not None:
                for rr in (2,3):
                    checked.append(outcome(job,signal,dec(stop),rr,daily,hourly,minutes,line['sources'],fetch))
            for arm in job['methods']:
                c=outcomes[arm][variant]
                c['valid_stop']+=stop is not None
                if stop is None:c['no_usable_structural_stop']+=1
                for x in checked:c[f"{x['multiple_R']}R_{x['result']}"]+=1
            line['exit_checks'][variant]=dict(structural_evidence=evidence,barriers=checked)
        evaluated.append(line)
    for arm in arms:
        assert counts[arm]['D1_LP_events']==sum(arm in j['methods'] for j in plan['jobs'])
    conflicts=[r for r in evaluated if len(r['methods'])<len(arms)]
    save(output or HERE/('level_entry_results_'+panel+'.json'),dict(panel=panel,working_level_days=plan['counts'],
        counts=counts,barrier_counts=outcomes,distinct_events=len(evaluated),
        public_vs_cached_decisions=sum(r['checks_against_public_api'] for r in evaluated),
        changed_membership=conflicts,events=evaluated,
        scope='At most one first observed M1 opening price per qualifying D1 LP per frozen working level. '
              'This is the selected archive of scenario dates. Opposite-direction signals, no valid stop, '
              'unclosed trades and shared signals are explicit. Targets and stops are gross price barriers, '
              'without fees, guaranteed fills, net P&L or cross-position capital rules. A day with only one '
              'barrier can be settled from D1. If both barriers occur, resolve through H1 then M1; ties on M1 '
              'remain unknown. Tick sizes are public contract observations used as historical assumptions.'))
    print(panel,{k:dict(v) for k,v in counts.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('panel',choices=('original_203','additional_201'))
    parser.add_argument('--fetch-missing',action='store_true')
    a=parser.parse_args();main(a.panel,a.fetch_missing)
