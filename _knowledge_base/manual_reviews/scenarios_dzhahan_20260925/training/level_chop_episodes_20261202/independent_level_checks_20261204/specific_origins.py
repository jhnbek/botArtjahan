"""Dated evidence for remaining questions about real alternative origins."""
from pathlib import Path
from unittest.mock import patch
from entry_cases import HERE, OLD, TRAINING, DAY, digest, read, save
from frames import compact
from replay import date_of, WINDOW
from bar_chart import BLUE,VIOLET,Image,ImageDraw,caption,panel
import group_trial


def draw_pepe():
    record=read(HERE/'turn_sources/1000PEPEUSDT_2025-09-01.json')
    job=record['configuration']['item']['job']
    path=TRAINING.parent/job['source']
    assert digest(path)==job['source_sha256']
    bars=read(path)['bars']
    evidence=next(r for r in record['earlier_swing_checks'] if r['day']=='2024-11-04' and r['price']==.0077094)
    assert not evidence['passes']
    levels=[(.0077094,BLUE),(.007868,VIOLET)]
    im=Image.new('RGB',(1450,990),'white');draw=ImageDraw.Draw(im)
    caption(draw,36,20,'1000PEPEUSDT · Две опоры на дневных барах 3 и 4 ноября 2024',32,bold=True)
    caption(draw,38,73,'Синяя линия — минимум 4 ноября, 0,0077094. Фиолетовая — минимум 3 ноября, 0,0078680.',22)
    for start,end,top,bottom,title,days in [
        ('2024-09-12','2024-11-10',171,461,'Предыдущее движение и ноябрьский разворот',
         ('2024-09-18','2024-09-28','2024-10-10','2024-10-20','2024-11-04')),
        ('2024-10-29','2024-11-10',610,899,'Ноябрьские бары крупнее',
         ('2024-10-29','2024-10-31','2024-11-02','2024-11-04','2024-11-06','2024-11-08','2024-11-10'))]:
        span=[b for b in bars if start<=b['open_time'][:10]<=end]
        idx={b['open_time'][:10]:i for i,b in enumerate(span)}
        caption(draw,63,top-43,title,24,bold=True)
        panel(draw,(153,top,1390,bottom),span,levels=levels,decimals=7,
              labels=[(idx[d],d[8:10]+'.'+d[5:7]) for d in days],
              markers=[(idx['2024-11-04'],.0077094,BLUE),(idx['2024-11-03'],.007868,VIOLET)])
    caption(draw,36,947,'Bybit linear · UTC · Левый штрих — открытие, правый — закрытие. Кружки отмечают минимумы двух баров.',18)
    (HERE/'charts').mkdir(exist_ok=True)
    im.save(HERE/'charts/1000PEPE_Nov_2024_turn.png')


def draw_ldo():
    record_file=HERE/'pn_admission/LDOUSDT_2026-06-04.json'
    record=read(record_file)
    job=record['configuration']['item']['job']
    source=TRAINING.parent/job['source']
    assert digest(source)==job['source_sha256']
    raw=[b for b in read(source)['bars'] if b['close_time_ms']<=job['at']]
    assert raw[-1]['open_time'][:10]=='2026-06-03'
    price=.3248
    origin=next(c for c in record['candidates'] if c['price']==price)
    assert origin['wick']=='L' and origin['origin']=='2026-05-23' and price in record['added']
    line=min((c for c in record['chart_lines'] if c['timeframe']=='1D'),key=lambda c:abs(c['center']-price))
    source_chart=TRAINING.parent/'images/1D_359.jpg'
    im=Image.new('RGB',(1450,990),'white');draw=ImageDraw.Draw(im)
    caption(draw,36,20,'№359 · LDOUSDT · Какая роль у минимума 23 мая 2026?',32,bold=True)
    caption(draw,38,76,'Фиолетовая — проверяемая линия 0,3248. Синяя — ближайшая линия с вашего графика, около 0,3327.',21)
    for start,top,bottom,title,labels in [
        ('2026-04-06',171,461,'Уровни на дневных барах перед открытием 4 июня',
         ('2026-04-06','2026-04-16','2026-04-26','2026-05-06','2026-05-16','2026-05-26','2026-06-03')),
        ('2026-05-17',610,899,'Участок с минимумом 23 мая и повторными проходами в конце мая',
         ('2026-05-17','2026-05-20','2026-05-23','2026-05-26','2026-05-29','2026-06-01','2026-06-03'))]:
        bars=[b for b in raw if b['open_time'][:10]>=start]
        idx={b['open_time'][:10]:i for i,b in enumerate(bars)}
        caption(draw,63,top-43,title,24,bold=True)
        panel(draw,(145,top,1390,bottom),bars,levels=[(line['center'],BLUE),(price,VIOLET)],decimals=4,
              labels=[(idx[d],d[8:]+'.'+d[5:7]) for d in labels],markers=[(idx[origin['origin']],price,VIOLET)])
    caption(draw,36,947,'Bybit linear · UTC · Левый штрих — открытие, правый — закрытие. Кружок отмечает минимум 23 мая.',18)
    im.save(HERE/'charts/LDO_359_20260523.png')
    save(HERE/'LDO_359_20260523.json',dict(chart_cutoff_utc='2026-06-04T00:00:00Z',last_completed_D1='2026-06-03',
        candidate=origin,adjacent_chart_line=line,decision_source=record_file.name,decision_sha256=digest(record_file),
        source_chart=str(source_chart.relative_to(TRAINING.parent).as_posix()),source_chart_sha256=digest(source_chart),
        source=job['source'],source_sha256=job['source_sha256'],original=record['original'],experimental=record['selected']))


def ada():
    key='ADAUSDT_2026-04-19'
    rec=read(HERE/'groups'/(key+'.json'))
    job=rec['config']['job'];at=job['at'];p=TRAINING.parent/job['source']
    assert digest(p)==job['source_sha256']
    raw=[b for b in read(p)['bars'] if at-WINDOW*DAY<=b['open_time_ms'] and b['close_time_ms']<=at]
    found={}
    native=group_trial.public_roles
    def inspect(audit):
        roles=native(audit)
        target=next(r for r in audit if r['price']==.2681)
        found['original_target_fields']={k:v for k,v in target.items() if k in ('stronger_price','representative_price','gap_percent',
            'reasons','decision','level_spacing','distance_atr','as_of_atr','minimum_distance_atr','same_area_representative')}
        near=[r for r in audit if abs(r['price']-.2681)<=.017 and (r['price']==.2681 or r['decision']=='kept' or r['price']==target.get('stronger_price'))]
        for r in near:
            c=compact(r,raw)
            c['spacing']={k:v for k,v in r.items() if ('spacing' in k or 'snapshot_atr' in k or 'stronger' in k or 'gap_' in k)
                          and (v is None or isinstance(v,(str,float,int,bool)))}
            found.setdefault('candidates',[]).append(c)
        return roles
    with patch.object(group_trial,'public_roles',inspect):
        rows,proofs,_=group_trial.trial(raw,at)
    assert [(k[0],k[1]) for k in proofs]==[(e['day'],e['price']) for e in rec['qualified']]
    assert sorted(p for (day,p),r in rows.items() if r['decision']=='kept')==rec['trial']
    save(HERE/'ADA_Apr19_neighbors.json',dict(clock=key,group_trial_sha256=digest(HERE/'groups'/(key+'.json')),**found))
    print(found['original_target_fields'],[(r['origin'],r['price'],r['spacing']) for r in found['candidates']],flush=True)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='pepe':draw_pepe()
    elif sys.argv[1]=='ada':ada()
    elif sys.argv[1]=='ldo':draw_ldo()
    else:raise ValueError(sys.argv)
