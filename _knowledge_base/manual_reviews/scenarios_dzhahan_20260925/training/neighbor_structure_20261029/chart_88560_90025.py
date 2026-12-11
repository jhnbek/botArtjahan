"""Draw two real BTC price groups with OHLC bars, never synthetic chart art."""
from datetime import datetime, timezone
import math
from PIL import Image, ImageDraw, ImageFont
from common import OUT, MARKET, read, save, sha, rel


def day(row):
    return datetime.fromtimestamp(row['open_time_ms']/1000,timezone.utc).date().isoformat()


def main():
    rows=read(MARKET)['bars']
    windows=[('2025-03-20','2025-04-12','Март — апрель 2025: максимум 2 апреля',{'2025-04-02'}),
        ('2025-11-15','2025-12-05','Ноябрь — декабрь 2025: группа 27–29 ноября',
         {'2025-11-27','2025-11-28','2025-11-29'}),
        ('2026-01-05','2026-01-18','Январь 2026: повторное касание 12 января',{'2026-01-12'})]
    chart=Image.new('RGB',(2000,1480),'white')
    draw=ImageDraw.Draw(chart)
    fonts={}
    def text(x,y,value,size=21,color='#243349',bold=False):
        key=(size,bold)
        if key not in fonts:
            fonts[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
        draw.text((round(x),round(y)),value,fill=color,font=fonts[key])
    def line(points,color='#e0e6ed',width=1):
        draw.line([(round(x),round(y)) for x,y in points],fill=color,width=width)
    text(70,20,'BTCUSDT · Bybit linear · D1 · UTC — сравнение групп касаний',32,bold=True)
    text(70,65,'Синяя линия: 88 560,1. Фиолетовая: 90 025. Реальные дневные бары.',24)
    payload=[]
    for n,(start,end,title,marked) in enumerate(windows):
        bars=[b for b in rows if start<=day(b)<=end]
        payload.append(dict(start=start,end=end,bars=bars,highlighted_days=sorted(marked)))
        left,right,top,bottom=135,1900,160+n*405,480+n*405
        low=min(min(b['low'] for b in bars),88560.1)
        high=max(max(b['high'] for b in bars),90025)
        margin=(high-low)*.12
        low-=margin;high+=margin
        yy=lambda p:bottom-(p-low)/(high-low)*(bottom-top)
        xx=lambda i:left+(right-left)*(i+.5)/len(bars)
        text(70,top-43,title,26,bold=True)
        for i,b in enumerate(bars):
            if day(b) in marked:
                half=(right-left)/len(bars)*.42
                draw.rectangle((xx(i)-half,top,xx(i)+half,bottom),fill='#fff4d8')
        step=2000
        for v in range(math.ceil(low/step)*step,math.floor(high/step)*step+1,step):
            line([(left,yy(v)),(right,yy(v))])
            text(35,yy(v)-13,f'{v:,}'.replace(',',' '),19,'#6b7b8e')
        for quote,label,color in [(88560.1,'88 560,1','#2457b8'),(90025,'90 025','#8635ad')]:
            for x in range(left,right,24):
                line([(x,yy(quote)),(min(x+15,right),yy(quote))],color,2)
            text(right-120,yy(quote)-26,label,23,color,True)
        for i,b in enumerate(bars):
            x=xx(i);tick=min(15,(right-left)/len(bars)*.22)
            color='#20775f' if b['close']>=b['open'] else '#bd3d3a'
            line([(x,yy(b['low'])),(x,yy(b['high']))],color,3)
            line([(x-tick,yy(b['open'])),(x,yy(b['open']))],color,3)
            line([(x,yy(b['close'])),(x+tick,yy(b['close']))],color,3)
            if i%2==0 or day(b) in marked:
                text(x-28,bottom+12,day(b)[8:10]+'.'+day(b)[5:7],19,
                     '#243349' if day(b) in marked else '#6b7b8e',day(b) in marked)
    text(70,1400,'Бар: вертикаль High–Low, штрих слева Open, справа Close. Жёлтым отмечены сравниваемые дни.',22)
    path=OUT/'charts/BTC_88560_vs_90025_OHLC.png'
    path.parent.mkdir(parents=True,exist_ok=True)
    chart.save(path)
    save(OUT/'charts/source.json',dict(chart_type='OHLC_bars_not_candles',symbol='BTCUSDT',interval='1d',
        timezone='UTC',windows=payload,chart_sha256=sha(path),
        source_hashes={rel(p):sha(p) for p in [MARKET,OUT/'chart_88560_90025.py']},
        chart_is_retrospective_comparison_not_historical_level_availability=True))
    print(path)


if __name__=='__main__':
    main()
