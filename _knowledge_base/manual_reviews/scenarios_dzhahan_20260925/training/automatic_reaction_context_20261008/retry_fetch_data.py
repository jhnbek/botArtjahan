"""Fetch public, read-only M1/funding evidence for isolated retry research.

Writes only retry_data/ and retry_* manifests in this stage. No trading calls.
Default --prepare-only inventories existing small replay windows and writes the
explicit request manifest; --fetch downloads the requested historical evidence.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf-8')
from knowledge_bot.scenario_bybit_history import BybitHistoryClient
from knowledge_bot.research_funding_history import FundingHistoryClient, fetch_mark_hourly, fetch_current_instrument, join_mark_open_prices
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.align_scenario_market import COLLECTION

HOUR=3_600_000;MINUTE=60_000;DAY=86_400_000
DATA=OUT/'retry_data'


def digest(path):return sha256(Path(path).read_bytes()).hexdigest()
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    tmp.replace(path)


def requests_manifest():
    comparison=read(OUT/'context_comparison.json')
    assert comparison['case_count']==13 and comparison['excluded_scenario_ids']==[260]
    cases={c['scenario_id']:c for c in [json.loads(s) for s in (T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]}
    # Existing stage-specific M1 windows; portfolio data is Aug/Sep2026 and has
    # no intersection with these selected case windows (validated below).
    old_paths=sorted(p for p in T.rglob('*.json') if 'minutes' in p.parts
                     and 'cache' not in p.parts and p.stem.isdigit() and 'retry_data' not in p.parts)
    old_documents=[]
    for p in old_paths:
        x=read(p)
        if x.get('interval')=='1m':old_documents.append((p,x))
    jobs=[]
    for row in comparison['records']:
        sid=row['scenario_id'];c=cases[sid]
        start=c['signal_d1_open_time_ms']+DAY;deadline=start+30*HOUR;end=start+78*HOUR
        bars={};sources=[]
        for p,x in old_documents:
            if x.get('symbol')!=c['market_symbol'] or x.get('category')!=c['market_category']:continue
            relevant=[b for b in x['bars'] if start<=b['open_time_ms']<end]
            if not relevant:continue
            sources.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=digest(p),bars_in_window=len(relevant)))
            for b in relevant:
                key=b['open_time_ms']
                if key in bars:assert all(b[k]==bars[key][k] for k in ('open','high','low','close','close_time_ms'))
                bars[key]=b
        absent=[at for at in range(start,end,MINUTE) if at not in bars]
        gaps=[]
        for at in absent:
            if gaps and gaps[-1]['end_ms_exclusive']==at:gaps[-1]['end_ms_exclusive']=at+MINUTE
            else:gaps.append(dict(start_ms=at,end_ms_exclusive=at+MINUTE))
        for gap in gaps:gap.update(start_utc=utc(gap['start_ms']),end_utc=utc(gap['end_ms_exclusive']),minutes=(gap['end_ms_exclusive']-gap['start_ms'])//MINUTE)
        # These dates all precede Aug2026, including the78h outcome tail.
        assert end<=1785542400000
        jobs.append(dict(scenario_id=sid,symbol=c['market_symbol'],category=c['market_category'],interval='1m',
            start_ms=start,end_ms_exclusive=end,start_utc=utc(start),end_utc=utc(end),
            entry_deadline_ms=deadline,entry_deadline_utc=utc(deadline),entry_window_hours=30,outcome_tail_hours=48,
            old_window_available_minutes=len(bars),missing_minutes=len(absent),missing_ranges=gaps,
            existing_sources=sources,required_bars=78*60,
            source_hourly_cache=c['source_hourly_cache'],source_hourly_cache_sha256=c['source_hourly_cache_sha256'],
            expected_M1_H1_aggregation_checks=30,
            requested_data=['M1_trade_bars','actual_funding_rates','H1_mark_open_funding_proxy','current_tick_and_quantity_filters'],
            requested_M1_output=f'retry_data/{sid}_1m.json',outcomes_unclosed_at_end='censored_not_win_or_loss'))
    manifest=dict(schema='retry_research_explicit_history_request_v1',read_only_external=True,live_orders=False,
        case_count=len(jobs),excluded_scenario_ids=[260],requests=jobs,
        total_required_minutes=sum(j['required_bars'] for j in jobs),
        existing_minutes=sum(j['old_window_available_minutes'] for j in jobs),
        missing_minutes=sum(j['missing_minutes'] for j in jobs),
        source_sha256={str((OUT/'context_comparison.json').relative_to(ROOT)):digest(OUT/'context_comparison.json'),
                       str((T/'market_v2/cases.jsonl').relative_to(ROOT)):digest(T/'market_v2/cases.jsonl')},
        assumptions=['Fixed78h observation horizon is a research window, not a mandatory liquidation rule.',
                     'Entry expiry remains original D1close+30h.48h extra data is for outcomes only.',
                     'Current exchange instrument filters are historical assumptions; no historical filter stability claimed.',
                     'Funding rates are actual; mark-hour opens estimate settlement price, not exact account fills.',
                     'H1 ranges will not create intrabar entry signals; M1 opens sample observable entry quotes.'])
    write(OUT/'retry_data_request_manifest.json',manifest)
    return manifest,cases


def validate_minutes(document,job,c):
    assert document['symbol']==job['symbol'] and document['category']==job['category'] and document['interval']=='1m'
    assert document['coverage_complete'] and document['bar_count']==job['required_bars']
    bars=document['bars'];assert [b['open_time_ms'] for b in bars]==list(range(job['start_ms'],job['end_ms_exclusive'],MINUTE))
    assert all(b['close_time_ms']==b['open_time_ms']+MINUTE and b['closed'] for b in bars)
    h=load_case_history(COLLECTION,c,'hourly');lookup={b['open_time_ms']:b for b in h}
    assert digest(COLLECTION/c['source_hourly_cache'])==c['source_hourly_cache_sha256']
    checks=[]
    for hour in range(30):
        chunk=bars[hour*60:(hour+1)*60]; at=job['start_ms']+hour*HOUR
        expected=lookup[at]
        actual=dict(open=chunk[0]['open'],high=max(b['high'] for b in chunk),low=min(b['low'] for b in chunk),close=chunk[-1]['close'])
        equal=all(math.isclose(actual[k],expected[k],rel_tol=1e-12,abs_tol=0) for k in actual)
        checks.append(dict(hour=hour,start_ms=at,equal=equal))
        assert equal,(job['scenario_id'],hour,actual,expected)
    return checks


def fetch_job(job,c):
    sid=job['scenario_id'];symbol=job['symbol'];start=job['start_ms'];end=job['end_ms_exclusive']
    p=DATA/f'{sid}_1m.json'
    if p.exists():minutes=read(p)
    else:
        client=BybitHistoryClient(cache_dir=DATA/'cache',timeout=20,retries=2)
        minutes=client.fetch_range(symbol,'1m',start,end,category=job['category'])
        write(p,minutes)
    checks=validate_minutes(minutes,job,c)
    markp=DATA/f'{sid}_mark_1h.json'
    if not markp.exists():write(markp,fetch_mark_hourly(symbol,start,end))
    fundingp=DATA/f'{sid}_funding.json'
    if not fundingp.exists():
        funding=FundingHistoryClient(cache_dir=None,timeout=20,retries=2).fetch_funding(symbol,start,end,category=job['category'])
        write(fundingp,join_mark_open_prices(funding,markp))
    funding=read(fundingp)
    assert funding['symbol']==symbol and funding['category']==job['category']
    assert funding['pagination_exhausted_for_requested_range'] and funding['requested_end_observed']
    assert funding['range_start_ms']==start and funding['range_end_exclusive_ms']==end
    assert funding['mark_price_source_sha256']==digest(markp)
    return dict(scenario_id=sid,symbol=symbol,bars=len(minutes['bars']),M1_H1_checks=checks,
        funding_events=len(funding['events']),sources_sha256={str(q.relative_to(ROOT)):digest(q) for q in (p,markp,fundingp)},
        complete_78h=True,entry_30h_aggregation_verified=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fetch',action='store_true');parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args();manifest,cases=requests_manifest()
    if not args.fetch:
        print(json.dumps({k:manifest[k] for k in ('case_count','total_required_minutes','existing_minutes','missing_minutes')}));return
    DATA.mkdir(exist_ok=True)
    instruments={}
    for symbol in sorted({j['symbol'] for j in manifest['requests']}):
        path=DATA/f'{symbol}_instrument.json'
        if not path.exists():
            x=fetch_current_instrument(symbol)
            x['retry_study_historical_application_assumption']='Current filters are assumed valid for selected2025/2026 case dates; historical stability is not verified. Original upstream note is retained verbatim.'
            write(path,x)
        x=read(path);assert x['symbol']==symbol and x['category']=='linear';instruments[symbol]=x['instrument']
        print(f'Instrument {symbol} saved',flush=True)
    write(DATA/'instruments.json',dict(instruments=instruments,historical_metadata=False))
    completed=[]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(fetch_job,j,cases[j['scenario_id']]):j['scenario_id'] for j in manifest['requests']}
        for future in as_completed(futures):
            r=future.result();completed.append(r);print(f"Data {r['scenario_id']}:78h M1;30 H1 checks;funding {r['funding_events']}",flush=True)
    completed.sort(key=lambda r:r['scenario_id'])
    sources={str((OUT/'retry_data_request_manifest.json').relative_to(ROOT)):digest(OUT/'retry_data_request_manifest.json'),
             str(Path(__file__).relative_to(ROOT)):digest(__file__)}
    for r in completed:sources.update(r['sources_sha256'])
    for p in DATA.glob('*instrument*.json'):sources[str(p.relative_to(ROOT))]=digest(p)
    for n in ('scenario_bybit_history.py','research_funding_history.py'):sources['knowledge_bot/'+n]=digest(ROOT/'knowledge_bot'/n)
    write(OUT/'retry_data_verification.json',dict(schema='retry_research_data_verification_v1',all_checks_passed=True,
        case_count=13,minute_bars=sum(r['bars'] for r in completed),M1_H1_aggregation_checks=sum(len(r['M1_H1_checks']) for r in completed),
        records=completed,source_sha256=sources,original_30h_expiry_preserved=True,no_entry_or_outcome_simulated_yet=True))
    print('13 cases complete;390 M1→H1 checks passed.',flush=True)


if __name__=='__main__':main()
