"""Actual OHLC bars named by the author; no generated or reconstructed prices."""
from common import *
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont

bars=read(MARKET)['bars'];price=read(OUT/'author_reply.json')['price']
date=lambda b:datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()
named={r['date'] for r in read(OUT/'author_reply.json')['observations']}
panels=[('2025-03-29','2025-04-08'),('2025-11-15','2025-11-28'),
        ('2025-12-02','2025-12-09'),('2026-01-18','2026-01-26')]
chart=Image.new('RGB',(2100,1500),'white');draw=ImageDraw.Draw(chart)
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
draw.text((70,20),'BTC D1 — подтверждения уровня 88 560,1, названные автором',font=font(30),fill='#20252a')
draw.text((70,70),'Реальные OHLC-бары. Синим выделены указанные даты. Время UTC.',font=font(24),fill='#20252a')
for n,(start,end) in enumerate(panels):
    selected=[b for b in bars if start<=date(b)<=end]
    left=120+(n%2)*1030;right=left+880;top=200+(n//2)*620;bottom=top+470
    lo=min(price,min(b['low'] for b in selected));hi=max(price,max(b['high'] for b in selected))
    padding=(hi-lo)*.12;lo-=padding;hi+=padding
    X=lambda i:left+(i+.5)*(right-left)/len(selected)
    Y=lambda v:bottom-(v-lo)/(hi-lo)*(bottom-top)
    draw.text((left,top-50),f'{start} — {end}',font=font(25),fill='#20252a')
    for i in range(5):
        v=lo+(hi-lo)*(i+1)/6;y=Y(v)
        draw.line((left,y,right,y),fill='#e5e7eb',width=1)
        draw.text((left-110,y-13),f'{v:,.0f}'.replace(',',' '),font=font(21),fill='#596773')
    for i,b in enumerate(selected):
        if date(b) in named:
            x=X(i);w=(right-left)/len(selected)
            draw.rectangle((x-w*.43,top,x+w*.43,bottom),fill='#edf5fc')
    y=Y(price)
    for x in range(left,right,22):draw.line((x,y,min(x+13,right),y),fill='#1268b1',width=2)
    for i,b in enumerate(selected):
        x=X(i);tick=(right-left)/len(selected)*.24
        color='#1268b1' if date(b) in named else '#596773'
        draw.line((x,Y(b['low']),x,Y(b['high'])),fill=color,width=4)
        draw.line((x-tick,Y(b['open']),x,Y(b['open'])),fill=color,width=4)
        draw.line((x,Y(b['close']),x+tick,Y(b['close'])),fill=color,width=4)
        draw.text((x-23,bottom+17),date(b)[8:10]+'.'+date(b)[5:7],font=font(19),fill=color)
    draw.rectangle((left,top,right,bottom),outline='#9ca3af',width=1)
draw.text((120,1410),'Короткая черта слева — открытие бара; справа — закрытие. Все панели показывают одну линию 88 560,1.',font=font(24),fill='#20252a')
chart.save(OUT/'BTC_88560_author_group.png')
save(OUT/'chart_source.json',dict(source_path=rel(MARKET),source_sha256=sha(MARKET),
    author_reply_sha256=sha(OUT/'author_reply.json'),panels=panels,actual_OHLC_only=True,
    output_sha256=sha(OUT/'BTC_88560_author_group.png')))
print('OHLC chart saved.')
