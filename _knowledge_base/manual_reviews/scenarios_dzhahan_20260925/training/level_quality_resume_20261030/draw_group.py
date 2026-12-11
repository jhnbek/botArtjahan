"""Actual closed BTC bars for the temporal 85 211 group diagnostic."""
from datetime import datetime,timezone
from pathlib import Path
import math
from PIL import Image,ImageDraw,ImageFont
from checkpoint import OUT,T,ROOT,read,save,sha

def main():
    source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=read(source)['bars']
    date=lambda b:datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d')
    bars=[b for b in rows if '2025-11-19'<=date(b)<='2025-12-17']
    marks={'2025-11-24':85211.1,'2025-12-16':85222.0,'2025-12-17':85259.2}
    assert all(next(b for b in bars if date(b)==d)['low']==v for d,v in marks.items())
    image=Image.new('RGB',(1700,950),'#ffffff');draw=ImageDraw.Draw(image)
    fonts={s:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',s) for s in (19,23,28,36)}
    def text(x,y,value,size=23,color='#263447'):draw.text((x,y),value,font=fonts[size],fill=color)
    text(70,28,'BTCUSDT · Bybit · дневные бары · UTC',36)
    text(70,80,'Группа 24 ноября и 16–17 декабря 2025 · доступны только закрытые бары до 18 декабря',28)
    left,right,top,bottom=130,1600,165,765
    lo=min(b['low'] for b in bars);hi=max(b['high'] for b in bars)
    lo-=600;hi+=900
    x=lambda i:left+(i+.5)*(right-left)/len(bars)
    y=lambda value:bottom-(value-lo)/(hi-lo)*(bottom-top)
    def line(points,fill,width=2):draw.line([(round(a),round(b)) for a,b in points],fill=fill,width=width)
    for value in range(math.ceil(lo/2000)*2000,math.floor(hi/2000)*2000+1,2000):
        line([(left,y(value)),(right,y(value))],'#e6ebf2',1)
        text(30,y(value)-12,f'{value:,}'.replace(',',' '),19,'#637084')
    for i,bar in enumerate(bars):
        if date(bar) in marks:
            draw.rectangle((x(i)-14,top,x(i)+14,bottom),fill='#fff2d4')
    for price,color in [(86055.5,'#929eae'),(85211.1,'#235ed3')]:
        line([(left,y(price)),(right,y(price))],color,2)
    for i,bar in enumerate(bars):
        color='#1c896c' if bar['close']>=bar['open'] else '#c34447'
        line([(x(i),y(bar['low'])),(x(i),y(bar['high']))],color,3)
        line([(x(i)-10,y(bar['open'])),(x(i),y(bar['open']))],color,3)
        line([(x(i),y(bar['close'])),(x(i)+10,y(bar['close']))],color,3)
        if date(bar) in marks:
            cy=y(bar['low'])
            draw.ellipse((x(i)-7,cy-7,x(i)+7,cy+7),fill='white',outline='#235ed3',width=3)
            label=date(bar)[8:10]+'.'+date(bar)[5:7]
            offset=42 if i+1<len(bars) and date(bars[i+1]) in marks else 18
            line([(x(i),cy+10),(x(i),bottom+offset-6)],'#235ed3',1)
            text(x(i)-25,bottom+offset,label,19,'#235ed3')
        elif i%3==0 and not any(date(bars[j]) in marks for j in range(max(0,i-1),min(len(bars),i+2))):
            text(x(i)-25,bottom+18,date(bar)[8:10]+'.'+date(bar)[5:7],19,'#637084')
    text(150,top+8,'Серая: 86 055,5 — старая линия от 25 февраля',23,'#64748b')
    text(150,top+40,'Синяя: 85 211,1 — техническая цена авторской группы',23,'#235ed3')
    text(70,835,'Проколы старой линии подавляют три касания другой группы. Это проверка распознавания уровня, не ТВХ.',23)
    text(70,878,'Бары: вертикаль High–Low, слева Open, справа Close. Более поздние данные на рисунке отсутствуют.',23)
    target=OUT/'charts/BTC_85211_closed_Dec17.png';target.parent.mkdir(parents=True,exist_ok=True)
    image.save(target)
    save(OUT/'charts/source.json',dict(source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source),
        actual_OHLC_bars=True,start='2025-11-19',end='2025-12-17',marks=marks,bars=bars,
        image_sha256=sha(target),script_sha256=sha(Path(__file__)),entry_authorization=False))
    print(target)

if __name__=='__main__':main()
