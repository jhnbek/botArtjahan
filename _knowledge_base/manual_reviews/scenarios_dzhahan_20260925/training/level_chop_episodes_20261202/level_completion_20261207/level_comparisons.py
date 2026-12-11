"""Draw dated daily OHLC with separate source dates and competing published prices."""
from pathlib import Path
import sys
from local_pair import HERE, STUDY, TRAINING, digest, read
from bar_chart import BLUE, VIOLET, caption, panel
from PIL import Image,ImageDraw

def draw(market,raw,levels,ranges,title,file):
    image=Image.new('RGB',(1480,275+330*len(ranges)),'white')
    d=ImageDraw.Draw(image)
    caption(d,44,30,title,29,bold=True)
    for i,(price,color,description) in enumerate(levels):
        y=85+34*i
        d.line((45,y+11,100,y+11),fill=color,width=3)
        caption(d,114,y,description,21)
    for n,(start,end,marks) in enumerate(ranges):
        span=[r for r in raw if start<=r['open_time'][:10]<=end]
        assert span and span[-1]['open_time'][:10]==end
        ref={r['open_time'][:10]:i for i,r in enumerate(span)}
        top=222+330*n
        caption(d,45,top-39,start+' — '+end+'   ·   D1 UTC',20,bold=True)
        marked=[(ref[day],price,color) for day,price,color in marks]
        every=max(2,len(span)//9)
        labels=[(i,r['open_time'][8:10]+'.'+r['open_time'][5:7]) for i,r in enumerate(span) if i%every==0]
        panel(d,(92,top,1430,top+238),span,levels=[(p,c) for p,c,_ in levels],labels=labels,markers=marked,
              decimals=4 if levels[0][0]<1 else (0 if levels[0][0]>10000 else 3))
    caption(d,46,image.height-48,'Кружки отмечают экстремумы указанных баров. Слева на баре — открытие, справа — закрытие.',17)
    image.save(file)

def ldo():
    source=read(STUDY/'LDO_359_20260523.json');path=TRAINING.parent/source['source']
    assert digest(path)==source['source_sha256']
    raw=read(path)['bars']
    levels=[(.3331,BLUE,'0,3331   ·   ваша линия, максимум 2 июня'),(.3349,'#92672b','0,3349   ·   минимум 17 февраля'),
            (.3421,VIOLET,'0,3421   ·   максимумы 11 и 12 февраля, 11 апреля')]
    dates=[('2026-02-07','2026-02-23',[('2026-02-11',.3421,VIOLET),('2026-02-12',.3421,VIOLET),('2026-02-17',.3349,'#92672b')]),
           ('2026-04-04','2026-04-15',[('2026-04-11',.3421,VIOLET)]),
           ('2026-05-20','2026-06-03',[('2026-06-02',.3331,BLUE)])]
    for _,_,marks in dates:
        for day,p,_ in marks:
            b=next(b for b in raw if b['open_time'][:10]==day)
            assert p in (b['low'],b['high'])
    draw('LDOUSDT',raw,levels,dates,'№359   ·   LDOUSDT   ·   уровни к началу 4 июня 2026',HERE/'LDO_359_neighbors.png')

def btc():
    ref=read(HERE/'local_pair_plan.json')['jobs'][0]
    source=TRAINING.parent/ref['daily'];assert digest(source)==ref['daily_digest']
    levels=[(85211.1,BLUE,'85 211,1   ·   ваш рабочий уровень'),(86148.4,VIOLET,'86 148,4   ·   минимум 2 декабря')]
    raw=read(source)['bars']
    dates=[('2025-11-16','2025-12-07',[('2025-11-24',85211.1,BLUE),('2025-12-02',86148.4,VIOLET)]),
           ('2025-12-10','2025-12-31',[])]
    draw('BTCUSDT',raw,levels,dates,'BTCUSDT   ·   85 211,1 и минимум 2 декабря 2025',HERE/'BTC_86148_85211.png')

if __name__=='__main__':
    ldo();btc()
