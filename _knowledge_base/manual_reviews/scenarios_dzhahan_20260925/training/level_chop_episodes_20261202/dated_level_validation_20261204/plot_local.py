"""Decision-only daily and hourly BTC bars; the daily permission time equals the marked H1 close."""
from PIL import Image, ImageDraw, ImageFont
from replay import HERE, TRAINING, read
from frames import ROOT


def make():
    case=next(r for r in read(HERE/'local_entry_evidence.json')['cases'] if r['day']=='2025-09-22')
    report=read(HERE/case['source'])
    at=case['condition']['decision_time_ms']
    daily=read(TRAINING/'bybit_history/bybit_linear_BTCUSDT_1d_1704067200000_1790467200000.json')['bars']
    hours=read(ROOT/report['hourly']['file'])['bars']
    image=Image.new('RGB',(1370,620),'white')
    draw=ImageDraw.Draw(image)
    def text(x,y,s,size=18,anchor='la',color='#243247'):
        draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size),anchor=anchor,fill=color)
    text(32,22,'BTCUSDT    ·    Локальный уровень 114 710',32)
    text(34,81,'Состояние на 23 сентября 2025, 00:00 UTC. Справа виден последний закрытый час.',21)
    for j,(bars,length,title) in enumerate(((daily,14,'Дневные бары'),(hours,24,'Часовые бары 22 сентября'))):
        visible=[b for b in bars if b['close_time_ms']<=at][-length:]
        assert visible[-1]['close_time_ms']==at and len(visible)==length
        a,b=88+675*j,646+675*j
        text(a,147,title,20)
        low=min(min(r['low'] for r in visible),case['level'])
        high=max(max(r['high'] for r in visible),case['level'])
        def y(v):return 451-(v-low)/(high-low)*240
        for i in range(5):
            val=low+(high-low)*i/4
            draw.line((a,y(val),b,y(val)),fill='#d9dfe3')
            text(a-6,y(val),f'{val:,.0f}'.replace(',',' '),14,'rm')
        draw.line((a,y(case['level']),b,y(case['level'])),fill='#2862aa',width=2)
        for i,r in enumerate(visible):
            x=a+(i+.5)*(b-a)/length
            col='#067861' if r['close']>=r['open'] else '#b4414a'
            tick=min(7,.34*(b-a)/length)
            draw.line((x,y(r['low']),x,y(r['high'])),fill=col,width=2)
            draw.line((x-tick,y(r['open']),x,y(r['open'])),fill=col,width=2)
            draw.line((x,y(r['close']),x+tick,y(r['close'])),fill=col,width=2)
            if i==length-1:
                draw.ellipse((x+tick-4,y(r['close'])-4,x+tick+4,y(r['close'])+4),outline='#33284f',width=2)
        dates=[r['open_time'][8:10]+'.09' if j==0 else r['open_time'][11:16] for r in (visible[0],visible[-1])]
        text(a,480,dates[0],16)
        text(b,480,dates[-1],16,'ra')
    text(34,548,'Синяя линия — 114 710. Закрытие D1 и последнего H1 — 112 600,7, на 1,84% ниже уровня.',21)
    image.save(HERE/'BTC_114710_2025-09-23.png')


if __name__=='__main__': make()
