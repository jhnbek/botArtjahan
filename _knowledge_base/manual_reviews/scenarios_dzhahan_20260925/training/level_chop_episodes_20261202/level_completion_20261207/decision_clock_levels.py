"""Separate the pre-signal-day snapshot from the last fully known daily bar at the actual decision."""
from collections import Counter
from pathlib import Path
from local_pair import HERE, TRAINING, DAY, digest, read, save, utc
from departure_study import jobs
from levels import get_frame
from replay import discover_author_daily_levels,source_cases

def run(ref,case,known):
    at=(case['decision_time_ms']//DAY)*DAY
    before=case['signal_d1_open_time_ms'];assert before<=at<=case['decision_time_ms']
    p=ref['price'];key=case['market_symbol']+'_'+utc(at)[:10]
    source=TRAINING.parent/case['source_daily_cache'];assert digest(source)==case['source_daily_cache_sha256']
    d=[b for b in read(source)['bars'] if at-365*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
    assert d[-1]['close_time_ms']==at
    if key in known:
        k=known[key];assert k['job']['source_sha256']==digest(source)
        f=get_frame(key,[key] if k['shared'] else [])
        selected=f['variants']['native']
        details=[dict(origin=r['origin'],status=r['decision'],reasons=r['reasons'],representative=r['representative'],stronger=r['stronger']) for r in f['rows'] if r['price']==p]
        method='identical_dated_snapshot'
    else:
        result=discover_author_daily_levels(d,at)
        assert result['no_teacher_inputs'] and result['closed_D1_count']==len(d)
        rows=result['selection_audit'];selected=[r['price'] for r in rows if r['decision']=='kept']
        details=[dict(origin=r['bsu_time'][:10],status=r['decision'],reasons=r['reasons'],representative=r.get('representative_price'),
                      stronger=r.get('stronger_price')) for r in rows if r['price']==p]
        method='new_native_replay'
    return dict(scenario=case['scenario_id'],market=case['market_symbol'],tf=ref['tf'],explicit_price=p,source=ref['source'],
        decision=utc(case['decision_time_ms']),D1_snapshot=utc(at),replay=method,days=len(d),bars_sha256=digest(source),
        pre_signal_day=dict(clock=utc(before),raw=ref['native_raw_exact'],selected=ref['native_exactly_published'],nearest=ref['native_nearest']),
        at_decision=dict(raw=details,selected=p in selected,nearest=min(selected,key=lambda q:abs(q-p)) if selected else None))

def main():
    f=HERE/'authored_prices.json';refs=[r for r in read(f)['references'] if r['scope']=='original_chart_line']
    dataset={c['scenario_id']:c for c in source_cases()};known=jobs();folder=HERE/'decision_clocks';folder.mkdir(exist_ok=True)
    rows=[]
    for r in sorted(refs,key=lambda a:(a['scenario']!=251,a['scenario'])):
        file=folder/(str(r['scenario'])+'.json')
        if file.exists():record=read(file)
        else:
            record=run(r,dataset[r['scenario']],known);save(file,record)
        c=dataset[r['scenario']]
        record.update(archive_entry_resolution=c['entry_resolution'],archive_entry_label_source=c.get('entry_label_source'),
            original_H1_excluded_from_event_mapping=c.get('original_H1_image_excluded_from_event_mapping',False))
        save(file,record)
        assert record['explicit_price']==r['price'] and record['bars_sha256']==dataset[r['scenario']]['source_daily_cache_sha256']
        rows.append(record);print(record['scenario'],record['at_decision'],flush=True)
    save(HERE/'decision_clock_levels.json',dict(refs_sha256=digest(f),rows=rows,
        scope='D1 algorithm receives only market prices through the last closed UTC daily bar at the archived decision. '
              'The precise author price is used only to inspect its output. An H1 line is not implied to be a D1 origin.'))

if __name__=='__main__':main()
