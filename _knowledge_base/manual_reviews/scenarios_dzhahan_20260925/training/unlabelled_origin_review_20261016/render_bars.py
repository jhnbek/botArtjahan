"""Render saved real daily OHLC as bars, never synthetic candles."""
from datetime import datetime,timezone
from PIL import Image, ImageDraw, ImageFont
from prepare import OUT,ROOT,RAW,read,write,sha

COLORS=['#276fbf','#b05a00','#7c3e9d']
FONT='C:/Windows/Fonts/arial.ttf'
def font(size):return ImageFont.truetype(FONT,size)
bars=read(RAW)['bars']
def day(b):return datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc)
def price(v):return f'{v:,.1f}'.replace(',',' ')

def panel(draw,box,start,end,lines,marks,title):
    subset=[(i,b) for i,b in enumerate(bars) if start<=day(b).strftime('%Y-%m-%d')<=end]
    left,top,right,bottom=box
    draw.text((left+12,top+8),title,font=font(23),fill='#24364b')
    x0,x1,y0,y1=left+98,right-25,top+(138 if len(lines)>2 else 108),bottom-65
    low=min([b['low'] for _,b in subset]+[p for p,_ in lines])
    high=max([b['high'] for _,b in subset]+[p for p,_ in lines])
    pad=(high-low)*.16; low-=pad;high+=pad
    sx=lambda n:x0+(n+.5)*(x1-x0)/len(subset)
    sy=lambda p:y1-(p-low)/(high-low)*(y1-y0)
    for n in range(6):
        p=low+(high-low)*n/5;y=sy(p)
        draw.line((x0,y,x1,y),fill='#e5eaf0',width=1)
        draw.text((left+5,y-10),price(p).split('.')[0],font=font(17),fill='#526173')
    for n in sorted(set(round(i*(len(subset)-1)/5) for i in range(6))):
        x=sx(n);draw.line((x,y0,x,y1),fill='#eff2f5',width=1)
        draw.text((x-37,y1+15),day(subset[n][1]).strftime('%d.%m.%y'),font=font(16),fill='#526173')
    width=min(7,(x1-x0)/len(subset)*.25)
    for n,(i,b) in enumerate(subset):
        x=sx(n);color='#148767' if b['close']>=b['open'] else '#bd4545'
        draw.line((x,sy(b['low']),x,sy(b['high'])),fill=color,width=3)
        draw.line((x-width,sy(b['open']),x,sy(b['open'])),fill=color,width=3)
        draw.line((x,sy(b['close']),x+width,sy(b['close'])),fill=color,width=3)
    for n,(p,label) in enumerate(lines):
        y=sy(p)
        if n:
            for x in range(int(x0),int(x1),18):draw.line((x,y,min(x+11,x1),y),fill=COLORS[n],width=2)
        else:draw.line((x0,y,x1,y),fill=COLORS[n],width=2)
        draw.line((left+15,top+52+n*25,left+48,top+52+n*25),fill=COLORS[n],width=3)
        draw.text((left+58,top+40+n*25),f'{label}: {price(p)}',font=font(19),fill=COLORS[n])
    for n,(date,kind,label) in enumerate(marks):
        selected=[(j,b) for j,(_,b) in enumerate(subset) if day(b).strftime('%Y-%m-%d')==date]
        if not selected:continue
        j,b=selected[0];x=sx(j);y=sy(b['high' if kind=='H' else 'low'])
        mark_color=COLORS[min(range(len(lines)),key=lambda k:abs(lines[k][0]-b['high' if kind=='H' else 'low']))]
        draw.ellipse((x-6,y-6,x+6,y+6),fill='white',outline=mark_color,width=2)
        tx=max(x0,min(x1-195,x+(30 if n%2 else -195)))
        ty=max(y0+8,min(y1-35,y-75-n*22))
        draw.line((x,y,tx+35,ty+25),fill='#596579',width=1)
        rect=draw.textbbox((tx,ty),label,font=font(19))
        draw.rectangle((rect[0]-5,rect[1]-4,rect[2]+5,rect[3]+4),fill='white',outline='#bfcad6')
        draw.text((tx,ty),label,font=font(19),fill='#24364b')
    draw.rectangle((left,top,right,bottom),outline='#d3dbe4',width=1)
    return dict(start=start,end=end,bar_indices=[i for i,_ in subset],lines=lines,marks=marks)

def render(name,title,panels):
    fig=Image.new('RGB',(2400,1540),'white');draw=ImageDraw.Draw(fig)
    boxes=[(25,100,1188,755),(1212,100,2375,755),(25,780,1188,1435),(1212,780,2375,1435)]
    metadata=[panel(draw,box,*args) for box,args in zip(boxes,panels)]
    draw.text((35,25),title,font=font(32),fill='#172c44')
    draw.text((35,1470),'D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. '
              'Линии алгоритма ещё не оценены автором.',font=font(22),fill='#526173')
    target=OUT/'charts'/f'{name}.png';target.parent.mkdir(exist_ok=True)
    fig.save(target)
    write(f'charts/{name}.json',dict(raw_source=RAW.relative_to(ROOT).as_posix(),raw_sha256=sha(RAW),
        chart_sha256=sha(target),panels=metadata,synthetic_data=False,author_labels_added=False))

def main():
    a=[(83774.3,'H 06.04.2025'),(84244.,'H 05.04.2025')]
    render('BTC_April5_April6','BTC: 5 и 6 апреля 2025 — сравнение исходных баров',[
        ('2025-03-15','2025-05-05',a,[('2025-04-05','H','5 апреля'),('2025-04-06','H','6 апреля')],'Общее движение до и после'),
        ('2025-03-29','2025-04-12',a,[('2025-04-05','H','H 84 244'),('2025-04-06','H','H 83 774,3')],'Исходные бары крупнее'),
        ('2025-04-14','2025-04-27',a,[('2025-04-18','L','18 апреля'),('2025-04-20','L','20 апреля')],'Последующие касания с другой стороны'),
        ('2025-11-15','2025-12-07',a,[('2025-12-01','L','1 декабря')],'Позднее возвращение к ценам')])
    b=[(86099.,'H 13.04.2025')]
    render('BTC_April13_mirror','BTC: 86 099 от 13 апреля 2025 — исходный бар и позднее зеркало',[
        ('2025-03-15','2025-05-05',b,[('2025-04-13','H','13 апреля')],'Общее апрельское движение'),
        ('2025-04-05','2025-04-23',b,[('2025-04-13','H','H 86 099')],'Окружение исходного бара'),
        ('2025-10-25','2025-12-14',b,[('2025-12-02','L','2 декабря')],'Позднее возвращение к линии'),
        ('2025-11-24','2025-12-08',b,[('2025-12-02','L','Поздний минимум')],'Зеркальное касание крупнее')])
    c=[(90599.9,'L 04.01.2026'),(90589.8,'H 13.12.2025')]
    render('BTC_Dec13_Jan4','BTC: 90 589,8 / 90 599,9 — разные опорные бары одной зоны',[
        ('2025-11-15','2026-01-25',c,[('2025-12-13','H','13 декабря'),('2026-01-04','L','4 января')],'Окружение обоих баров'),
        ('2025-12-06','2025-12-23',c,[('2025-12-13','H','H 90 589,8')],'Декабрьская опора'),
        ('2025-12-25','2026-01-13',c,[('2026-01-04','L','L 90 599,9')],'Январская опора'),
        ('2026-01-01','2026-02-10',c,[('2026-01-04','L','4 января')],'Последующее движение; линии почти совпадают')])
    print('Three OHLC bar comparisons rendered with bound source data.')

if __name__=='__main__':main()
