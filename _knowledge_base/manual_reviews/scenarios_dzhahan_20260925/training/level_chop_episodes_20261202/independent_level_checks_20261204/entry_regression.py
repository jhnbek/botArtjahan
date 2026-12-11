"""Re-run identical archived clocks and identical minute prices after the retained H1 return fix."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from pathlib import Path
import runpy
from entry_cases import HERE, OLD, TRAINING, digest, read, save, utc
from entry_scan import run_job, SCAN_PATH
from levels import source_cases
from knowledge_bot.active_scenario_model import predict_active_scenario


def first(row):
    signal = row['first_signal']
    if signal:
        return {k:signal[k] for k in ('direction','utc','entry','distance_pct','reason','setup','observed_at_ms')}
    return None


def minutes():
    destination=HERE/'entries_after'
    destination.mkdir(exist_ok=True)
    scan=runpy.run_path(str(SCAN_PATH))
    model=scan['load_active_model']()
    summary=[]
    pre=read(HERE/'pre_change_sources.json')
    for j in sorted(read(HERE/'entry_plan.json')['jobs'],key=lambda j:(j['key']!='case_64',j['key'])):
        name=j['key']+'.json'
        assert digest(HERE/'entries'/name)==pre['minute_runs'][name]
        old=read(HERE/'entries'/name)
        new=run_job(j,scan,model)
        assert new['sources']==old['sources']
        save(destination/name,new)
        summary.append(dict(case=j['key'],market=j['market'],role=j.get('role','archive'),
            start=utc(j['start']),expiry=utc(j['end']),level=j['level'],original_side=j['side'],
            before=first(old),after=first(new),first_same_side_after=(new['first_same_side'] or {}).get('utc'),
            observed_in_cap_before_first_same_or_end=new['in_cap_prices_on_original_side'],
            observations=new['checked_minute_opens'], public_crosschecks=new['public_checks']))
        print(j['key'],(first(old) or {}).get('utc'),(first(new) or {}).get('utc'),flush=True)
    save(HERE/'minute_comparison.json',dict(rows=summary,
        changed=[r['case'] for r in summary if r['before']!=r['after']],
        code_sha256={p:digest(Path(p)) for p in read(HERE/'pre_change_sources.json')['code']},
        minutes_are_opens=True, range_touch_is_not_a_fill=True))


@lru_cache(maxsize=6)
def bars(path):
    return read(TRAINING.parent/path)['bars']


def archived():
    original = {r['scenario']:r for r in read(OLD/'runtime_audit.json')['rows']}
    counts=Counter()
    changed=[]
    for c in sorted(source_cases(),key=lambda r:(r['market_symbol'],r['decision_time_ms'])):
        at=c['decision_time_ms']
        pred=predict_active_scenario(bars(c['source_daily_cache']),bars(c['source_hourly_cache']),c['level'],at,
            c['signal_d1_open_time_ms'],market_symbol=c['market_symbol'],market_category=c['market_category'])
        old=original[c['scenario_id']]
        assert at==old['info_cutoff'] and old['level']==c['level']
        summary={k:pred[k] for k in old['after']}
        if summary!=old['after']:
            changed.append(dict(id=c['scenario_id'],old=old['after'],new=summary))
        counts['scenarios']+=1
        counts['old_signals']+=old['after']['execution_signal']
        counts['new_signals']+=pred['execution_signal']
    assert counts['scenarios']==len(original)==404
    save(HERE/'archive_regression.json',dict(counts=counts,changed=changed,
        prior_sha256=digest(OLD/'runtime_audit.json'),code_sha256={p:digest(Path(p)) for p in read(HERE/'pre_change_sources.json')['code']}))
    print(counts,changed,flush=True)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('study',choices=('minutes','archive'))
    if parser.parse_args().study=='minutes':minutes()
    else:archived()
