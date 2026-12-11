"""Real D1 OHLC bars using the existing project Pillow rendering style."""
from common import *
from PIL import Image,ImageDraw,ImageFont

bars=read(MARKET)['bars'];dates=[b['open_time'][:10] for b in bars]
image=Image.new('RGB',(1900,1250),'white');draw=ImageDraw.Draw(image)
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
draw.text((55,20),'BTCUSDT · Bybit · D1 · UTC · реальные OHLC-бары',fill='#222222',font=font(30))
draw.text((55,60),'Черта слева — открытие, справа — закрытие; вертикаль — минимум и максимум.',fill='#333333',font=font(21))
windows=[('2025-11-19','2026-01-26'),('2025-12-09','2026-01-04')]
touches={'2025-12-01','2025-12-14','2025-12-17','2025-12-29','2026-01-22'}
used=[]
for panel,(start,end) in enumerate(windows):
    seq=[i for i,b in enumerate(bars) if start<=dates[i]<=end];used.extend(seq)
    left,right,top,bottom=100,1780,170+panel*510,560+panel*510
    low=min(bars[i]['low'] for i in seq)-700;high=max(bars[i]['high'] for i in seq)+2200
    x=lambda i:left+(right-left)*(i-seq[0]+.6)/(seq[-1]-seq[0]+1.2)
    y=lambda p:bottom-(bottom-top)*(p-low)/(high-low)
    draw.text((left,top-43),f'{start} — {end}: '+('общий контекст' if panel==0 else 'подробнее декабрь'),fill='#222222',font=font(25))
    for p in range(int(low/2000)*2000,int(high)+2000,2000):
        if not low<=p<=high:continue
        draw.line((left,y(p),right,y(p)),fill='#dddddd',width=1)
        draw.text((14,y(p)-10),f'{p:,}'.replace(',',' '),fill='#666666',font=font(17))
    for i in seq:
        b=bars[i];xx=x(i);color='#16734b' if b['close']>=b['open'] else '#bc4040'
        draw.line((xx,y(b['low']),xx,y(b['high'])),fill=color,width=2)
        arm=5 if panel==0 else 9
        draw.line((xx-arm,y(b['open']),xx,y(b['open'])),fill=color,width=3)
        draw.line((xx,y(b['close']),xx+arm,y(b['close'])),fill=color,width=3)
        if (i-seq[0])%(6 if panel==0 else 2)==0:
            draw.text((xx-24,bottom+14),dates[i][8:10]+'.'+dates[i][5:7],fill='#555555',font=font(18))
    for price,color,label in ((90422.,'#1765c1','90 422'),(88560.1,'#222222','88 560,1'),(94000.,'#8058a0','94 000')):
        if not low<=price<=high:continue
        draw.line((left,y(price),right,y(price)),fill=color,width=2)
        draw.text((right+7,y(price)-10),label,fill=color,font=font(18))
    for n,i in enumerate(j for j in seq if dates[j] in touches):
        xx,yy=x(i),y(bars[i]['high']);ty=yy-(55 if n%2==0 else 95)
        label=dates[i][8:10]+'.'+dates[i][5:7]+'.'+dates[i][:4]
        draw.ellipse((xx-5,yy-5,xx+5,yy+5),fill='white',outline='#1765c1',width=2)
        draw.line((xx,yy,xx,ty),fill='#1765c1',width=1)
        width=draw.textlength(label,font=font(19))
        draw.rectangle((xx-width/2-3,ty-3,xx+width/2+3,ty+23),fill='white')
        draw.text((xx-width/2,ty),label,fill='#1765c1',font=font(19))
    draw.rectangle((left,top,right,bottom),outline='#bbbbbb',width=1)
draw.text((100,1150),'Синяя линия — кандидат 90 422, High 29 декабря 2025. Отмечены максимумы баров касаний.',fill='#333333',font=font(21))
draw.text((100,1185),'Чёрная — принятый уровень 88 560,1. Фиолетовая — соседняя линия 94 000.',fill='#555555',font=font(20))
path=OUT/'new90422_real_OHLC_bars.png';image.save(path)
save(OUT/'new90422_chart_source.json',dict(chart=rel(path),chart_sha256=sha(path),
    source=rel(MARKET),source_sha256=sha(MARKET),bar_indices=sorted(set(used)),
    renderer=rel(Path(__file__)),renderer_sha256=sha(Path(__file__)),bars='actual_D1_OHLC',timezone='UTC'))
print(path)
