"""Descriptive author adhesion examples, with references frozen before each window."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
from statistics import median, mean

from PIL import Image, ImageDraw, ImageFont

from knowledge_bot.scenario_bybit_history import _hash


ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
HOUR = 3_600_000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))


def moment(date, time):
    return int(datetime.fromisoformat(date+'T'+time+':00+00:00').timestamp()*1000)


def ratio(a, b):
    return a/b if b else None


def source_check(data):
    path = Path(data.get('source_cache_path') or data['cache_path'])
    cache = json.loads(path.read_text(encoding='utf-8-sig'))
    embedded = cache.pop('cache_sha256')
    assert _hash(cache) == embedded
    if 'source_cache_file_sha256' in data:
        assert sha(path) == data['source_cache_file_sha256']
    expected = data.get('source_cache_payload_sha256') or data['source_cache_sha256']
    assert embedded == expected
    original = {b['open_time_ms']: b for b in cache['bars']}
    for b in data['bars']:
        assert {k:v for k,v in b.items() if k != 'closed'} == original[b['open_time_ms']]
    assert data['coverage_complete'] and not data['missing_ranges']
    return dict(path=str(path), file_sha256=sha(path), payload_sha256=embedded)


def describe(bars, example):
    start = moment(example['date'], example['start_local'])
    end = moment(example['date'], example['end_local'])
    # Slice timestamps before touching OHLC; all later prices are irrelevant.
    past = [b for b in bars if b['close_time_ms'] <= start][-24:]
    selected = [b for b in bars if start <= b['open_time_ms'] < end and b['close_time_ms'] <= end]
    assert len(past) == 24 and len(selected) == example['bar_count']
    window = past + selected
    assert all(b['close_time_ms'] == b['open_time_ms']+HOUR for b in window)
    assert all(a['close_time_ms'] == b['open_time_ms'] for a,b in zip(window,window[1:]))
    assert all(b['low'] <= min(b['open'],b['close']) <= max(b['open'],b['close']) <= b['high'] for b in window)
    ranges = [b['high']-b['low'] for b in selected]
    bodies = [abs(b['close']-b['open']) for b in selected]
    level = example['level']
    reference = {str(n):dict(median_range=median(b['high']-b['low'] for b in past[-n:]),
        median_body=median(abs(b['close']-b['open']) for b in past[-n:])) for n in (8,24)}
    r24, b24 = reference['24']['median_range'], reference['24']['median_body']
    overlap = [ratio(max(0,min(a['high'],b['high'])-max(a['low'],b['low'])),
        min(a['high']-a['low'],b['high']-b['low'])) for a,b in zip(selected,selected[1:])]
    low, high = min(b['low'] for b in selected), max(b['high'] for b in selected)
    body_low = min(min(b['open'],b['close']) for b in selected)
    body_high = max(max(b['open'],b['close']) for b in selected)
    rows = []
    for b, r, body in zip(selected,ranges,bodies):
        rows.append({**b, 'range':r, 'body':body,
            'range_over_prior24_median':ratio(r,r24), 'body_over_prior24_median':ratio(body,b24),
            'body_fraction_of_range':ratio(body,r),
            'upper_wick':b['high']-max(b['open'],b['close']),
            'lower_wick':min(b['open'],b['close'])-b['low'],
            'close_distance_percent':abs(b['close']-level)/level*100,
            'close_distance_over_prior24_range':ratio(abs(b['close']-level),r24),
            'level_contact':b['low'] <= level <= b['high'],
            'upper_wick_false_breakout_geometry':b['open']<level and b['high']>level and b['close']<level,
            'lower_wick_false_breakout_geometry':b['open']>level and b['low']<level and b['close']>level})
    stats = dict(median_range_over_prior24=ratio(median(ranges),r24),
        median_body_over_prior24=ratio(median(bodies),b24),
        max_range_over_prior24=ratio(max(ranges),r24),
        max_body_over_prior24=ratio(max(bodies),b24),
        range_span_over_prior24=ratio(high-low,r24),
        body_envelope_over_prior24_range=ratio(body_high-body_low,r24),
        close_span_over_prior24_range=ratio(max(b['close'] for b in selected)-min(b['close'] for b in selected),r24),
        absolute_net_displacement_over_prior24_range=ratio(abs(selected[-1]['close']-selected[0]['open']),r24),
        range_span_over_prior8_span=ratio(high-low,
            max(b['high'] for b in past[-8:])-min(b['low'] for b in past[-8:])),
        body_envelope_over_prior8_span=ratio(body_high-body_low,
            max(b['high'] for b in past[-8:])-min(b['low'] for b in past[-8:])),
        mean_adjacent_overlap_fraction=mean(v for v in overlap if v is not None) if any(v is not None for v in overlap) else None,
        max_close_distance_percent=max(r['close_distance_percent'] for r in rows),
        contact_count=sum(r['level_contact'] for r in rows))
    return dict(example=example, start_ms=start, known_at_ms=end, reference_windows=reference,
        prior24_bars=past, selected_bars=rows, statistics=stats,
        adjacent_overlap_fractions=overlap, adhesion_label=True, label_source='explicit_author_example',
        negative_examples_inferred=False, entry_or_trade_direction_label=None,
        references_are_observation_conventions_not_author_thresholds=True,
        numeric_detector_implemented=False)


def chart(cases):
    # Draw data-native OHLC bars, following the project's prior author charts.
    canvas=Image.new('RGB',(2000,1260),'#ffffff');draw=ImageDraw.Draw(canvas)
    fontpath='C:/Windows/Fonts/arial.ttf'
    font=ImageFont.truetype(fontpath,20);small=ImageFont.truetype(fontpath,17)
    title=ImageFont.truetype(fontpath,25)
    for panel,case in enumerate(cases):
        x0=20+(panel%2)*1000;y0=20+(panel//2)*630
        left,right,top,bottom=x0+90,x0+940,y0+80,y0+510
        example=case['example'];rows=case['prior24_bars'][-12:]+case['selected_bars']
        lower=min(min(b['low'] for b in rows),example['level'])
        upper=max(max(b['high'] for b in rows),example['level']);padding=(upper-lower)*.08
        lower-=padding;upper+=padding
        step=(right-left)/len(rows)
        X=lambda i:left+(i+.5)*step
        Y=lambda price:bottom-(price-lower)/(upper-lower)*(bottom-top)
        draw.text((x0+20,y0+5),f"{example['symbol']} | {example['date']} | {example['start_local']}-{example['end_local']} UTC",fill='#182532',font=title)
        draw.text((left,y0+42),'Blue: author level   Yellow: author adhesion window',fill='#555555',font=small)
        draw.rectangle((left+12*step,top,right,bottom),fill='#fff1ce')
        for i in range(6):
            value=lower+(upper-lower)*i/5;y=Y(value)
            draw.line((left,y,right,y),fill='#dedede',width=1)
            draw.text((x0+2,y-10),f'{value:.6g}',fill='#555555',font=small)
        y=Y(example['level']);draw.line((left,y,right,y),fill='#2063c7',width=2)
        draw.text((right-165,y-23),f"Level {example['level']:g}",fill='#2063c7',font=small)
        for i,b in enumerate(rows):
            x=X(i);color='#147d64' if b['close']>=b['open'] else '#ba4b43'
            draw.line((x,Y(b['high']),x,Y(b['low'])),fill=color,width=3)
            draw.line((x-step*.22,Y(b['open']),x,Y(b['open'])),fill=color,width=3)
            draw.line((x,Y(b['close']),x+step*.22,Y(b['close'])),fill=color,width=3)
            if i%2==0:
                stamp=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%H:%M')
                draw.text((x-23,bottom+10),stamp,fill='#555555',font=small)
        draw.text((left,bottom+45),'H1 open time UTC | open tick left, close tick right | 12 prior bars shown',fill='#555555',font=small)
        stats=case['statistics']
        draw.text((left,bottom+75),f"Median body / prior 24: {stats['median_body_over_prior24']:.2f}x; range: {stats['median_range_over_prior24']:.2f}x",fill='#182532',font=font)
    canvas.save(OUT/'author_examples_OHLC.png')


def run():
    author=json.loads((OUT/'author_examples.json').read_text(encoding='utf-8'))
    assert author['timezone']=='UTC' and author['timezone_status']=='confirmed_by_author'
    correction=json.loads((OUT/'author_correction_ETH.json').read_text(encoding='utf-8'))
    for example in author['examples']:
        if example['id']==correction['example_id']:
            example['original_end_local']=example['end_local']
            example['original_bar_count']=example['bar_count']
            for key in ('start_local','end_local','bar_count'):
                example[key]=correction[key]
            example['latest_author_correction']='author_correction_ETH.json'
    cases=[];sources={};checks=[]
    for example in author['examples']:
        path=OUT/'history'/f"{example['symbol']}.json"
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        assert data['symbol']==example['symbol'] and data['category']=='linear' and data['interval']=='1h'
        sources[example['id']]=dict(history_file_sha256=sha(path),source=source_check(data))
        case=describe(data['bars'],example)
        poisoned=deepcopy(data['bars'])
        for b in poisoned:
            if b['close_time_ms']>case['known_at_ms']:
                b.update(open=float('nan'),high=float('nan'),low=float('nan'),close=float('nan'))
        assert describe(poisoned,example)==case
        checks.append(dict(example_id=example['id'],exact_bar_count=True,
            complete_prior24=True,source_verified=True,future_prices_do_not_change_features=True))
        cases.append(case)
    write(OUT/'feature_cases.json',cases)
    fields=['example_id','bar_count','median_range_over_prior24','median_body_over_prior24',
        'max_range_over_prior24','body_envelope_over_prior24_range',
        'range_span_over_prior8_span',
        'mean_adjacent_overlap_fraction','max_close_distance_percent','contact_count']
    with (OUT/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for case in cases:
            row=dict(example_id=case['example']['id'],bar_count=len(case['selected_bars']),**case['statistics'])
            writer.writerow({key:row[key] for key in fields})
    chart(cases)
    write(OUT/'verification.json',dict(checks=checks,source_hashes=sources,
        author_source_sha256=sha(OUT/'author_examples.json'),code_sha256=sha(Path(__file__)),
        author_correction_sha256=sha(OUT/'author_correction_ETH.json'),
        artifacts_sha256={f:sha(OUT/f) for f in ['feature_cases.json','comparison.csv','author_examples_OHLC.png']},
        labels=4,negative_labels=0,original404_splits_unchanged=True,
        examples_are_development_data_not_unseen_validation=True,
        models_fitted=False,runtime_changed=False,universal_thresholds_selected=False))
    print(json.dumps([{**c['example'],'statistics':c['statistics']} for c in cases],indent=2))


if __name__=='__main__':
    run()
