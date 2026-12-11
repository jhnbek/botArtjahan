"""Compare publishable prices at the decision clock with author-drawn chart lines."""
from collections import Counter, defaultdict
import csv
from os.path import relpath
from pathlib import Path
from replay import HERE, FOLDER, TRAINING, frame, read, save, source_cases
from knowledge_bot.scenario_market_match import price_at_y
from apply_chart_answers import indexed_rows

METHODS = ('native','common','count','rebounds')


def evaluate_line(prices, low, high, center):
    matching = sorted(p for p in prices if low<=p<=high)
    nearest = min(prices, key=lambda p:(abs(p-center),p), default=None)
    return dict(matches=matching, nearest=nearest,
                distance_pct=None if nearest is None else 100*abs(nearest-center)/center)


def analyse(chart, alignment, snapshot, case):
    assert snapshot['job']['at']==case['signal_d1_open_time_ms']
    assert chart['market']==snapshot['job']['symbol']==case['market_symbol']
    assert alignment['fingerprint']['source_sha256']==chart['image_sha256']
    if not alignment['accepted']:
        return []
    assert alignment['symbol']==case['market_symbol'] and alignment['category']==case['market_category']
    by_price = {r['price']:r for r in snapshot['rows']}
    output = []
    intervals = []
    for line in chart['lines']:
        y = line['y']
        center = line['price_estimate']
        assert line['role']=='working' and center==price_at_y(alignment,y)
        lo,hi = sorted(price_at_y(alignment,y+delta) for delta in (-1,1))
        assert lo<=center<=hi
        assert all(hi<other_lo or lo>other_hi for other_lo,other_hi in intervals)
        intervals.append((lo,hi))
        choices = {k:evaluate_line(snapshot['variants'][k],lo,hi,center) for k in METHODS}
        raw = evaluate_line(by_price,lo,hi,center)
        for result in choices.values():
            assert set(result['matches'])<=set(raw['matches'])
        candidates = [dict(price=r['price'],origin=r['origin'],decision=r['decision'],reasons=r['reasons'],
                           representative=r['representative'],stronger=r['stronger'],types=r['native_types'])
                      for p in raw['matches'] for r in [by_price[p]]]
        output.append(dict(scenario=case['scenario_id'],instrument=case['market_symbol'],date=snapshot['job']['key'].split('_')[-1],
            case_split=case['split'],timeframe=chart['timeframe'],pixel_y=y,pixel_band=[lo,hi],center=center,
            matches_reference_entry_level=chart['timeframe']=='1H' and lo<=case['level']<=hi,
            choices=choices,raw=raw,raw_sources=candidates))
    return output


def tally(rows):
    return dict(lines=len(rows),raw_present=sum(bool(r['raw']['matches']) for r in rows),
                within_one_pixel={m:sum(bool(r['choices'][m]['matches']) for r in rows) for m in METHODS},
                gained_vs_native={m:sum(bool(r['choices'][m]['matches']) and not r['choices']['native']['matches']
                    for r in rows) for m in METHODS[1:]},
                lost_vs_native={m:sum(bool(r['choices']['native']['matches']) and not r['choices'][m]['matches']
                    for r in rows) for m in METHODS[1:]})


def evaluate(plan_filename='combined_plan.json', output_dir=HERE):
    study = read(output_dir/plan_filename)
    missing=[j['key'] for j in study['jobs'] if not (FOLDER/(j['key']+'.json.gz')).is_file()]
    if missing:
        raise FileNotFoundError(f"{len(missing)} planned snapshots missing; first missing snapshot: {missing[0]}")
    corpus = {r['scenario_id']:r for r in source_cases()}
    charts = read(HERE.parent/'level_checks_100plus/blue_working_levels.json')
    images = {(c['scenario'],c['timeframe']):c for c in charts['charts']}
    align = {tf:indexed_rows(TRAINING/f'market_{name}_alignment.jsonl')
             for tf,name in [('1D','daily'),('1H','hourly')]}
    snapshots = {}
    lines = []
    unavailable = []
    counts = Counter()
    for a in study['assignments']:
        key = a['key']
        if key not in snapshots:
            snapshots[key] = frame(key)
        snapshot = snapshots[key]
        sid = a['scenario']
        for tf in ('1D','1H'):
            if not align[tf][sid]['accepted']:
                unavailable.append(dict(scenario=sid,tf=tf))
            for r in analyse(images[sid,tf],align[tf][sid],snapshot,corpus[sid]):
                r['phase']=a['phase']
                lines.append(r)
        counts[a['phase']] += 1
    groups = {}
    for tf in ('1D','1H','H1_trading'):
        part = [r for r in lines if r['timeframe']==tf or (tf=='H1_trading' and r['matches_reference_entry_level'])]
        groups[tf]=tally(part)
        groups[tf]['by_split']={s:tally([r for r in part if r['case_split']==s]) for s in ('train','validation','test')}
        groups[tf]['by_phase']={s:tally([r for r in part if r['phase']==s]) for s in sorted(counts)}
    diag = []
    for key,snapshot in sorted(snapshots.items()):
        assigned = [a['scenario'] for a in study['assignments'] if a['key']==key]
        v = snapshot['variants']
        changed = {m:dict(removed=sorted(set(v['native'])-set(v[m])),added=sorted(set(v[m])-set(v['native'])))
                   for m in METHODS[1:] if v['native']!=v[m]}
        diag.append(dict(key=key,examined_scenarios=assigned,closed_days=snapshot['closed_days'],
                         pairs=snapshot['pairs'],raw_count=len(snapshot['rows']),kept_count=len(v['native']),changes=changed))
    save(output_dir/'chart_results.json',dict(planned_frames=len(study['jobs']),observed_frames=len(snapshots),
        evaluated_scenarios=sum(counts.values()),markets=sorted({s['job']['symbol'] for s in snapshots.values()}),
        cases_by_phase=dict(counts),unpriced_charts=unavailable,group_counts=groups,frames=diag))
    save(output_dir/'chart_lines.json',lines)
    with (output_dir/'chart_lines.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out,delimiter=';')
        writer.writerow(['Сценарий','Монета','Утро UTC','График','Цена линии на графике','Низ диапазона 1 пиксель',
            'Верх диапазона 1 пиксель','Ближайшая рабочая цена','Рабочие внутри диапазона','Кандидаты внутри диапазона',
            'По общим касаниям','По числу касаний','По сохранению отскоков','Дата опорного бара ближайшей рабочей цены',
            'Отклонение ближайшей рабочей цены, %','Цены и даты опорных баров внутри диапазона',
            'Решения об отборе для этих цен','Причины отбора или исключения из алгоритма','Ссылка на авторский график',
            'Торговая линия на H1','Часть исходной выборки'])
        sources={k:{r['price']:r for r in s['rows']} for k,s in snapshots.items()}
        for r in lines:
            within=lambda a:', '.join(str(x) for x in a['matches'])
            v=r['choices']
            native=sources[f"{r['instrument']}_{r['date']}"].get(v['native']['nearest'])
            detail=r['raw_sources']
            image=images[r['scenario'],r['timeframe']]
            writer.writerow([r['scenario'],r['instrument'],r['date'],r['timeframe'],r['center'],*r['pixel_band'],
                v['native']['nearest'],within(v['native']),within(r['raw']),*(within(v[m]) for m in METHODS[1:]),
                native['origin'] if native else '',v['native']['distance_pct'],
                ' | '.join(f"{a['price']} ({a['origin']})" for a in detail),
                ' | '.join(f"{a['price']}: {a['decision']}" for a in detail),
                ' | '.join(f"{a['price']}: {', '.join(a['reasons'])}" for a in detail if a['reasons']),
                Path(relpath(TRAINING.parent/image['source'],output_dir)).as_posix(),
                r['matches_reference_entry_level'],r['case_split']])
    print('Frames, scenarios, lines',len(snapshots),sum(counts.values()),len(lines),groups['1D']['within_one_pixel'])


if __name__=='__main__':
    evaluate()
