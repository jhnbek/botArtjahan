"""Actual closed OHLC bars for unresolved date-to-author-line mapping; no selector."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge/catalog/lectures').is_dir())
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
DAY = 86400000
bindings = {}


def bind(p):
    bindings[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))


market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
snap = read(T/'author_mar2_noise_20261023/result_monotonic/snapshot.json')
manual = read(ROOT/'_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json')
l19 = next(x for x in manual['levels'] if x['id'] == 'L19')
old = read(ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json')['examples'][4]
bind(ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/facts.md')
primary = bind(ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md')
primary_lines = primary.read_text(encoding='utf-8').splitlines()
bind(Path(__file__))
bars = [b for b in market['bars'] if b['open_time_ms']+DAY <= snap['as_of_ms']]
targets = {470: ('L', '04.02 L 71 805,2', '#6940a7'),
           504: ('H', '10.03 H 71 762,8', '#20739c'),
           517: ('H', '23.03 H 71 788', '#b47417')}
W,H = 2200,1650
image = Image.new('RGB',(W,H),'white')
draw = ImageDraw.Draw(image)
fonts = {}


def text(x,y,s,size=22,color='#182635',bold=False):
    if (size,bold) not in fonts:
        fonts[size,bold] = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
    draw.text((round(x),round(y)),s,font=fonts[size,bold],fill=color)


def line(points,color='#dfe5ec',width=1):
    draw.line([(round(x),round(y)) for x,y in points],fill=color,width=width)


def dashed(x0,x1,y,color,width=2):
    x=x0
    while x<x1:
        line([(x,y),(min(x+12,x1),y)],color,width)
        x+=21


def fmt(v):
    return f'{v:,.1f}'.replace(',',' ').replace('.',',').removesuffix(',0')


panels=[]
plotted=[]


def panel(x,y,w,h,start,end,title,every,zoom=False):
    ids=[i for i,b in enumerate(bars) if start<=b['open_time'][:10]<=end]
    plotted.extend(ids)
    low=min(bars[i]['low'] for i in ids); high=max(max(bars[i]['high'] for i in ids),74567.3)
    pad=(high-low)*.09;low-=pad;high+=pad
    left,right,top,bottom=x+94,x+w-23,y+57,y+h-52
    xx=lambda n:left+(right-left)*(n+.5)/len(ids)
    yy=lambda v:bottom-(v-low)/(high-low)*(bottom-top)
    text(x+3,y,title,26,bold=True)
    step=2000 if high-low<16000 else 5000
    for v in range(math.ceil(low/step)*step,math.floor(high/step)*step+1,step):
        line([(left,yy(v)),(right,yy(v))]);text(x,yy(v)-13,fmt(v),19,'#647382')
    dashed(left,right,yy(71816.07473885626),'#648176',2)
    line([(left,yy(71805.2)),(right,yy(71805.2))],'#9c83bf',1)
    dashed(left,right,yy(74567.3),'#a1a7ae',1)
    text(right-220,yy(74567.3)-26,'02.02 L 74 567,3',19,'#7c858e')
    for n,i in enumerate(ids):
        b=bars[i];xc=xx(n);color='#087f67' if b['close']>=b['open'] else '#c94945'
        tick=min(12,(right-left)/len(ids)*.28)
        line([(xc,yy(b['low'])),(xc,yy(b['high']))],color,3)
        line([(xc-tick,yy(b['open'])),(xc,yy(b['open']))],color,3)
        line([(xc,yy(b['close'])),(xc+tick,yy(b['close']))],color,3)
        if n%every==0 or (n==len(ids)-1 and n%every>=2):
            text(xc-26,bottom+13,b['open_time'][8:10]+'.'+b['open_time'][5:7],18,'#647382')
        if i in targets:
            kind,label,highlight=targets[i];v=b['low' if kind=='L' else 'high'];yp=yy(v)
            draw.ellipse((xc-6,yp-6,xc+6,yp+6),fill='white',outline=highlight,width=3)
            tx=max(left+3,min(xc-88,right-228))
            ty=yp+43 if kind=='L' else yp-59
            line([(xc,yp+(8 if kind=='L' else -8)),(xc,ty+(0 if kind=='L' else 25)),(tx+12,ty+(0 if kind=='L' else 25))],highlight,2)
            text(tx,ty,label,21,highlight,True)
    panels.append(dict(title=title,start=start,end=end,bar_indices=ids,price_axis_min=low,price_axis_max=high))


text(38,23,'BTC: уточнение баров ранее принятой области около 71 805',35,bold=True)
text(38,74,'Реальные D1 OHLC-бары (UTC): слева Open, справа Close, вертикаль Low–High. Это не свечи.',24)
text(38,113,'Область L19 ≈71 805 уже принята; ручная координата 71 816,0747. БСУ и даты подтверждений в L19 не назначены.',22)
text(38,149,'Цветные отметки — три даты из старого разбора с неустановленной привязкой. Серый 74 567,3 — другая линия для контекста.',21,'#647382')
panel(30,198,2140,487,'2026-02-01','2026-03-31','1. Общий контекст: февраль — март 2026',4)
panel(30,724,1040,536,'2026-02-02','2026-02-07','2. Возможная исходная точка: 4 февраля',1,True)
panel(1125,724,1045,536,'2026-03-08','2026-03-28','3. Возможные подтверждения: 10 и 23 марта',2,True)
text(43,1293,'Дата / отмеченный хвост',23,bold=True)
for x,label in [(560,'Open'),(890,'High'),(1220,'Low'),(1550,'Close')]:text(x,1293,label,23,bold=True)
for row,(i,(kind,label,color)) in enumerate(targets.items()):
    y=1332+row*39;text(43,y,label,23,color,True)
    for col,key in enumerate(('open','high','low','close')):text(560+col*330,y,fmt(bars[i][key]),23)
text(43,1462,'Неустановленная связь: даты 04.02, 10.03 и 23.03 были сохранены в другом разборе (84 288, example 4).',22)
text(43,1497,'Вопрос — относятся ли эти бары к L19 и каковы их роли. Принятие самой области 71 805 повторно не спрашивается.',21)
text(43,1533,'Линия 71 805,2 на графике — точный Low 4 февраля; она не объявляется авторской БСУ. Чужие LP/chop здесь не размечены.',20,'#647382')
text(43,1568,'Источник: сохранённые исторические Bybit BTCUSDT D1, только закрытые бары. Цены и бары не дорисованы.',20,'#647382')
png=OUT/'chart.png';image.save(png)

observations=[dict(index=i,date=bars[i]['open_time'][:10],highlighted_kind=kind,
                   OHLC={k:bars[i][k] for k in ('open','high','low','close')},
                   actual_close_ms=bars[i]['open_time_ms']+DAY)
              for i,(kind,_,_) in targets.items()]
question=('Область около 71 805 вы уже приняли. Уточню только привязку баров: '
          'правильно ли понимать, что минимум 4 февраля 2026 — 71 805,2 — является её основой, '
          'а максимумы 10 марта — 71 762,8 — и 23 марта — 71 788 — её подтверждениями? '
          'Эти три даты сохранились в другом разборе, поэтому хочу правильно связать их с вашей линией, не назначая роли самостоятельно.')
checks={
    'closed_market_count_701':len(bars)==701,
    'all_plotted_bars_closed':all(bars[i]['open_time_ms']+DAY<=snap['as_of_ms'] for i in plotted),
    'exact_dates_and_wicks':[(bars[i]['open_time'][:10],bars[i]['low' if k=='L' else 'high']) for i,(k,_,_) in targets.items()]==[('2026-02-04',71805.2),('2026-03-10',71762.8),('2026-03-23',71788)],
    'L19_accepted_quote_bound':l19['price_approx']==71805 and l19['manual_price']==71816.07473885626,
    'L19_no_author_BSU_or_dates':l19['bsu_date'] is None and l19['touches']==[],
    'old_mapping_still_unresolved':old['robot_price']==84288 and old['pending_clarification'] is True,
    'three_requested_panels':len(panels)==3,
    'source_bindings_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items()),
}
report=dict(schema='L19_unresolved_bar_mapping_actual_OHLC_chart_v1',
    scope=dict(question_sent=False,labels_changed=False,selector_PN_or_candidate_executed=False,
               assigned_author_BSU=False,mapping_confirmed=False,renderer='Pillow actual OHLC bars; no candle bodies',
               as_of_ms=snap['as_of_ms'],source_closed_count=len(bars)),
    question_plain=question,observations=observations,panels=panels,
    plotted_bars=[dict(index=i,date=bars[i]['open_time'][:10],**{k:bars[i][k] for k in ('open','high','low','close')}) for i in sorted(set(plotted))],
    accepted_manual_context=dict(path='_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json',json_pointer='/levels/17',record=l19),
    unresolved_mapping=dict(path='_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json',json_pointer='/examples/4',record=old),
    primary_context=dict(path=primary.relative_to(ROOT).as_posix(),lines=[77,91],text='\n'.join(primary_lines[76:91]),
                         meaning='An ordinary historical wick can gain a mirror role after a later opposite-side contact.',
                         limits='This primary example does not assign these three BTC dates to L19, authorize foreign LP strength, or prove working quality.'),
    interpretation_limits=['Accepted price context is known; the historical origin/contact association remains a question.',
                           'Low4Feb is not assigned as an author BSU. Neither March date is marked as an author-confirmed L19 contact.',
                           'The gray74567.3 line is only the observed Low2Feb context; no final foreign role is asserted by this chart.',
                           'Manual71816.0747 and approximate71805 are not a new tolerance band. Axes use separate displayed scales.'],
    chart=dict(path=png.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(png.read_bytes()).hexdigest(),width=W,height=H),
    checks=checks,all_checks_passed=all(checks.values()),source_hashes=bindings)
(OUT/'chart.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),sources=len(bindings),
                     report_sha256=hashlib.sha256((OUT/'chart.json').read_bytes()).hexdigest())))
assert report['all_checks_passed'],checks
