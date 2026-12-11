"""Show only the daily bars that were closed at the WLD comparison."""
from datetime import date
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent/'remaining_levels/WLDUSDT_2024-09-25_from_2024-01-01.json'
report = json.loads(REPORT.read_bytes())
bars = json.loads((HERE.parent.parent/report['source']).read_bytes())['bars']
cutoff = report['cutoff']
price = report['target']['price']
img = Image.new('RGB',(1340,740),'white')
draw = ImageDraw.Draw(img)


def label(xy, value, size=16, anchor='la', color='#263141'):
    draw.text(xy,value,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size),anchor=anchor)


def panel(left,right,start,end,title,marks):
    rows=[b for b in bars if start<=b['open_time'][:10]<=end and b['open_time'][:10]<cutoff]
    top,bottom=155,577
    pmin,pmax=min(b['low'] for b in rows),max(b['high'] for b in rows)
    margin=(pmax-pmin)*0.065
    lo,hi=pmin-margin,pmax+margin
    def y(value):
        return bottom-(value-lo)/(hi-lo)*(bottom-top)
    label((left,105),title,20)
    for i in range(5):
        val=pmin+(pmax-pmin)*i/4
        draw.line((left,y(val),right,y(val)),fill='#d8dce1')
        label((left-7,y(val)),f'{val:.3f}',14,'rm')
    draw.line((left,y(price),right,y(price)),fill='#2464b3',width=2)
    label((right,y(price)-3),'2,145',16,'rb','#195194')
    step=(right-left-20)/len(rows)
    for i,b in enumerate(rows):
        x=left+10+(i+0.5)*step
        col='#08785f' if b['close']>=b['open'] else '#b93641'
        tick=min(step*0.4,7)
        draw.line((x,y(b['low']),x,y(b['high'])),fill=col,width=2)
        draw.line((x-tick,y(b['open']),x,y(b['open'])),fill=col,width=2)
        draw.line((x,y(b['close']),x+tick,y(b['close'])),fill=col,width=2)
        day=b['open_time'][:10]
        if day in ('2024-07-03','2024-07-23','2024-10-23'):
            if day=='2024-07-23':
                assert b['low']==report['nearest_working']['price']==2.148
            draw.ellipse((x-3,y(b['low'])-3,x+3,y(b['low'])+3),fill='#403080')
            label((x,y(b['low'])+21),date.fromisoformat(day).strftime('%d.%m'),14,'ma','#403080')
        if day in marks:
            draw.line((x,y(b['high'])-27,x,y(b['high'])-5), fill='#424c58',width=1)
            label((x,y(b['high'])-29),date.fromisoformat(day).strftime('%d.%m'),14,'mb')
    for x,day,anchor in ((left,start,'la'),(right,end,'ra')):
        label((x,bottom+11),date.fromisoformat(day).strftime('%d.%m.%Y'),14,anchor)


label((30,22),'WLDUSDT  ·  Уровень 2,145 на закрытии 29 октября 2024',30)
panel(76,804,'2024-06-27','2024-10-29','Дневные бары Bybit, UTC',{'2024-08-01','2024-09-25','2024-10-29'})
panel(904,1310,'2024-09-20','2024-10-04','Участок с максимумом 25 сентября',{'2024-09-25'})
label((38,638),'Максимумы 1 августа и 25 сентября — 2,145. Максимум 29 октября — 2,143.',20)
label((38,678),'Соседняя линия робота — 2,148 по минимуму 23 июля. Расстояние между линиями — 0,14%.',17)
img.save(HERE/'WLD_2145.png')
