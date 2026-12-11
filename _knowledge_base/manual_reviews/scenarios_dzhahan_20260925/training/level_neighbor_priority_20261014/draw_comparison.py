"""Draw actual OHLC bars for the author's review; no candles or synthetic prices."""
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from replay import OUT, T, read, write, sha


def main():
    source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars = read(source)['bars']
    for bar in bars:
        bar['date'] = datetime.fromtimestamp(bar['open_time_ms']/1000, timezone.utc).strftime('%Y-%m-%d')
    image = Image.new('RGB', (1500, 1080), '#f8fafc')
    draw = ImageDraw.Draw(image)
    regular = 'C:/Windows/Fonts/arial.ttf'
    bold = 'C:/Windows/Fonts/arialbd.ttf'
    def font(n, heavy=False):
        return ImageFont.truetype(bold if heavy else regular, n)
    def text(x, y, value, size=19, color='#334155', heavy=False):
        draw.text((x,y), value, font=font(size,heavy), fill=color)
    text(35,20,'BTC · дневные бары · Bybit linear · UTC',30,heavy=True)
    text(35,62,'Синяя: ваша опора 29 августа — 107 432,6. Оранжевая: сосед робота 19 мая — 107 134,3.',22)
    text(35,98,'Штрих слева — открытие; справа — закрытие. Вертикальная линия — High–Low.',19)
    used=[]
    def panel(box,start,end,title,marks):
        x0,y0,x1,y1=box
        values=[b for b in bars if start <= b['date'] <= end]
        used.extend(b['date'] for b in values)
        lo=min(b['low'] for b in values); hi=max(b['high'] for b in values)
        margin=(hi-lo)*.09
        lo-=margin; hi+=margin
        left=x0+80; right=x1-12; top=y0+48; bottom=y1-48
        text(x0+8,y0+5,title,23,heavy=True)
        def y(price): return bottom-(price-lo)/(hi-lo)*(bottom-top)
        step=(right-left)/len(values)
        for k in range(5):
            price=lo+(hi-lo)*k/4
            yy=y(price)
            draw.line((left,yy,right,yy),fill='#e2e8f0',width=1)
            text(x0+2,yy-9,f'{price:,.0f}'.replace(',',' '),16)
        for price,color in [(107432.6,'#2563eb'),(107134.3,'#ea580c')]:
            draw.line((left,y(price),right,y(price)),fill=color,width=2)
        for i,b in enumerate(values):
            x=left+(i+.5)*step
            color='#0f766e' if b['close']>=b['open'] else '#be123c'
            w=max(2,min(11,step*.34))
            draw.line((x,y(b['high']),x,y(b['low'])),fill=color,width=2)
            draw.line((x-w,y(b['open']),x,y(b['open'])),fill=color,width=2)
            draw.line((x,y(b['close']),x+w,y(b['close'])),fill=color,width=2)
            if b['date'] in marks:
                label=marks[b['date']]
                extreme = b['high'] if b['date']=='2025-05-19' else b['low']
                draw.ellipse((x-5,y(extreme)-5,x+5,y(extreme)+5),outline='#1e293b',width=2)
                for yy in range(int(top),int(bottom),8):
                    draw.line((x,yy,x,yy+3),fill='#94a3b8',width=1)
                text(max(left,min(x-27,right-70)),bottom+8,label,16,heavy=True)
            elif len(values)<18:
                text(x-18,bottom+8,b['date'][8:10],16)
        draw.rectangle((left,top,right,bottom),outline='#cbd5e1',width=1)
    panel((25,145,1475,615),'2025-05-12','2025-09-04','Общий контекст: май — сентябрь 2025',
          {'2025-05-19':'19 мая','2025-07-07':'7 июля','2025-08-29':'29 авг.'})
    panel((25,635,740,1010),'2025-05-15','2025-05-25','Опора робота: максимум 19 мая',{'2025-05-19':'19 мая'})
    panel((760,635,1475,1010),'2025-08-25','2025-09-04','Ваша опора: минимум 29 августа',{'2025-08-29':'29 авг.'})
    text(35,1025,'Исторические подтверждения вашей линии: 20 мая и 7 июля. Данные и даты взяты из сохранённой биржевой истории.',18)
    dest=OUT/'BTC_107432_vs_107134_v2.png'
    assert not dest.exists()
    image.save(dest)
    write('chart_binding_v2.json', dict(source=str(source),source_sha256=sha(source),
        bars_used=sorted(set(used)), image_sha256=sha(dest),
        representation='OHLC bars: left open/right close; actual unmodified exchange prices',
        level_choice_not_inferred_from_image=True))
    print(dest)


if __name__=='__main__': main()
