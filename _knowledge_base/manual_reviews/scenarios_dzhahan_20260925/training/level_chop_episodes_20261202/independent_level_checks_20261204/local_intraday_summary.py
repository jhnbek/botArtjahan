"""Day-level and first-per-visit views of ordinary breakout observations at the paired local levels."""
import argparse
from collections import Counter, defaultdict
from entry_cases import HERE, inputs, read, save
from level_entry_summary import dated_structural_stop, outcome
from local_outcomes import dec
from knowledge_bot.research_portfolio_report import STOP_VARIANTS


def view(records):
    grouped={}
    for role in sorted({r['role'] for r in records}):
        rows=[r for r in records if r['role']==role]
        counters=Counter()
        exits={v:Counter() for v in STOP_VARIANTS}
        counters['observations']=len(rows)
        for r in rows:
            if not r['first_ordinary_signal']:continue
            counters['first_signals']+=1
            counters[r['first_ordinary_signal']['direction']]+=1
            for v in STOP_VARIANTS:
                out=r['exits'][v]
                exits[v]['no_structural_stop']+=not bool(out['barriers'])
                for b in out['barriers']:
                    exits[v][f"{b['multiple_R']}R_{b['result']}"]+=1
        grouped[role]=dict(counts=counters,barriers=exits)
    return grouped


def main(fetch, *, plan_path=None, results_folder=None, output=None, check_september_control=True,
         reviewed_other_family_days=()):
    plan=read(plan_path or HERE/'local_intraday_plan.json')
    folder=results_folder or HERE/'local_intraday'
    spec=read(HERE/'level_tick_sources.json')['instruments']['BTCUSDT']
    rows=[]
    for j in plan['jobs']:
        rec=read(folder/(j['key']+'.json'));assert rec['job']==j
        sig=rec['first_ordinary_signal']
        r={k:j[k] for k in ('key','day','role','level','visit','first_day_left_censored')}
        r.update(first_ordinary_signal=None,exits={},in_cap_checked_prices=rec['in_cap_prices_evaluated'],
                 public_checks=rec['public_comparisons'])
        if sig:
            cash,hourly,minutes,sources=inputs(j);assert rec['sources']==sources
            r['sources']={obj['file']:obj['sha256'] for obj in sources.values()}
            r['first_ordinary_signal']={k:sig[k] for k in ('utc','direction','entry','reason','distance_pct','setup')}
            for variant in STOP_VARIANTS:
                stop,evidence=dated_structural_stop(j,sig,hourly,cash,float(spec['tick']),variant,r['sources'],fetch)
                barriers=[] if stop is None else [outcome(j,sig,dec(stop),rr,cash,hourly,minutes,r['sources'],fetch) for rr in (2,3)]
                r['exits'][variant]=dict(stop_evidence=evidence,barriers=barriers)
        rows.append(r)
    buckets=defaultdict(list)
    for r in rows:buckets[r['role'],r['visit']].append(r)
    visits=[]
    for _,b in sorted(buckets.items()):
        b.sort(key=lambda r:r['day'])
        chosen=next((r for r in b if r['first_ordinary_signal']), b[0])
        visits.append(dict(**chosen,start_day=b[0]['day'],end_day=b[-1]['day'],
                           observed_days=len(b),visit_left_censored=b[0]['first_day_left_censored']))
    control_key=None
    if check_september_control:
        control=next(r for r in rows if r['level']==114710 and r['day']=='2025-09-22')
        mark=read(HERE.parent/'dated_level_validation_20261204/BTC_114710_author_intraday.json')
        sig=control['first_ordinary_signal']
        assert sig['direction']=='short' and sig['entry']==mark['first_eligible_M1_open']
        control_key=control['key']
    save(output or HERE/'local_intraday_results.json',dict(plan_days_per_price=plan['calendar_days_per_level'],
         consecutive_visit_definition='Consecutive UTC days with an extreme in or through reach of the price band. One whole '
              'UTC day entirely outside separates visits. Where the panel starts within the band the first visit is left-censored. '
              'Use the earliest first ordinary signal within each visit for the secondary view; no liquidity or position assumption.',
         calendar_days_touching_band=view(rows),first_across_consecutive_days=view(visits),
         tick_source=spec,episodes=rows,visits=visits,reviewed_control=control_key,
         reviewed_other_family_days=list(reviewed_other_family_days),
         excluding_already_reviewed_D1_family_days=(view([r for r in rows if r['day'] not in reviewed_other_family_days])
                                                     if reviewed_other_family_days else None),
         scope='One first ordinary breakout in the first 24h after each daily permission clock; actual M1 openings only. '
               'Other setup families and later signals on an already hit day are outside this analysis. '
               'The current trading model receives equal conditional local permission for both supplied prices. '
               'Outcomes describe gross structural barriers, without portfolio, fill or fee assumptions.'))
    print('daily',[(k,v['counts']) for k,v in view(rows).items()],'visits',[(k,v['counts']) for k,v in view(visits).items()])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fetch-missing',action='store_true');main(p.parse_args().fetch_missing)
