"""Actual BTC D1 OHLC bars for the unresolved detail of historical review J53."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import math
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
BASE=T/'foundation_quality_20261027'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def date(row):return datetime.fromtimestamp(row['open_time_ms']/1000,timezone.utc).date().isoformat()

def main():
    rows=read(MARKET)['bars'];quote=88560.1
    actual=next(b for b in rows if date(b)=='2025-04-02')
    assert actual['high']==quote
    raw=read(BASE/'result/preselection.json')
    profile=next(r for r in raw if r['price']==quote)['structure']
    contacts={e['time'][:10]:e for e in profile['events'] if e.get('confirms_level')}
    windows=[('2025-02-15','2025-04-30','Окружение бара 2 апреля 2025'),
             ('2025-03-25','2025-04-10','Крупнее: 25 марта — 10 апреля 2025'),
             ('2025-11-15','2025-12-31','Поздние контакты, которые учитывает робот: ноябрь — декабрь 2025')]
    image=Image.new('RGB',(2300,1800),'white');draw=ImageDraw.Draw(image)
    fonts={}
    def text(x,y,label,size=22,color='#253346',bold=False):
        key=(size,bold)
        if key not in fonts:
            fonts[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
        draw.text((round(x),round(y)),label,font=fonts[key],fill=color)
    def line(points,color='#dfe4eb',width=1):
        draw.line([(round(x),round(y)) for x,y in points],fill=color,width=width)
    text(80,25,'BTCUSDT · Bybit linear · D1 · UTC',36,bold=True)
    text(80,72,'Линия робота 88 560,1 — максимум 2 апреля 2025',32,bold=True)
    payload=[]
    for panel,(start,end,title) in enumerate(windows):
        bars=[r for r in rows if start<=date(r)<=end]
        payload.append(dict(start=start,end=end,bars=bars))
        left,right,top,bottom=150,2200,180+panel*490,570+panel*490
        low=min(b['low'] for b in bars);high=max(b['high'] for b in bars)
        margin=(high-low)*.13;low-=margin;high+=margin
        xx=lambda i:left+(right-left)*(i+.5)/len(bars)
        yy=lambda v:bottom-(v-low)/(high-low)*(bottom-top)
        text(80,top-48,title,27,bold=True)
        tickstep=2000 if high-low<18000 else 5000
        for v in range(math.ceil(low/tickstep)*tickstep,math.floor(high/tickstep)*tickstep+1,tickstep):
            line([(left,yy(v)),(right,yy(v))]);text(48,yy(v)-12,f'{v:,}'.replace(',',' '),21,'#65758a')
        for x in range(left,right,22):
            line([(x,yy(quote)),(min(x+13,right),yy(quote))],'#2457b8',2)
        text(right-135,yy(quote)-27,'88 560,1',24,'#2457b8',True)
        for i,b in enumerate(bars):
            color='#20775f' if b['close']>=b['open'] else '#bd3d3a'
            x=xx(i);tick=min(18,(right-left)/len(bars)*.25)
            if date(b)=='2025-04-02':
                draw.rectangle((round(x-tick-3),top,round(x+tick+3),bottom),fill='#fff5db')
            line([(x,yy(b['low'])),(x,yy(b['high']))],color,3)
            line([(x-tick,yy(b['open'])),(x,yy(b['open']))],color,3)
            line([(x,yy(b['close'])),(x+tick,yy(b['close']))],color,3)
        step=7 if len(bars)>30 else 2
        xs=list(range(0,len(bars),step))
        if xs[-1]!=len(bars)-1:xs.append(len(bars)-1)
        for i in xs:
            text(xx(i)-29,bottom+12,datetime.fromtimestamp(bars[i]['open_time_ms']/1000,timezone.utc).strftime('%d.%m'),20,'#65758a')
        for i,b in enumerate(bars):
            key=date(b)
            if key=='2025-04-02':
                x,y=xx(i),yy(b['high']);tx=max(left+10,x-180);ty=max(top+8,y-76)
                line([(x,y-5),(x,ty+28),(tx+100,ty+28)],'#4d535f',2)
                draw.rectangle((tx-5,ty-3,tx+210,ty+27),fill='white')
                text(tx,ty,'2 апреля: High',23,bold=True)
            elif key in contacts and start>='2025-11-01':
                e=contacts[key];value=b['high'] if e['kind']=='H' else b['low']
                x,y=xx(i),yy(value);ty=y-53 if e['kind']=='H' else y+35
                draw.ellipse((x-6,y-6,x+6,y+6),fill='white',outline='#2457b8',width=3)
                line([(x,y-9 if e['kind']=='H' else y+9),(x,ty+24 if e['kind']=='H' else ty)],'#718096',2)
                draw.rectangle((x-31,ty-2,x+34,ty+26),fill='white')
                text(x-28,ty,datetime.fromisoformat(key).strftime('%d.%m'),21,'#2457b8')
    text(80,1650,'Вертикаль — High–Low; штрих слева — Open; справа — Close. Сохранённая биржевая история.',25)
    text(80,1690,'Показана только проверяемая линия; основные границы канала здесь не назначены.',25)
    target=OUT/'charts/BTC_88560_Apr2_2025_OHLC.png';target.parent.mkdir(parents=True,exist_ok=True)
    image.save(target)
    sources=[MARKET,BASE/'result/preselection.json',BASE/'result/snapshot.json',Path(__file__)]
    save(OUT/'charts/chart_source.json',dict(symbol='BTCUSDT',exchange='bybit',market='linear',
        interval='1d',timezone='UTC',price=quote,technical_origin=actual,windows=payload,
        annotated_contacts=contacts,chart_sha256=sha(target),chart_type='OHLC_bars_not_candles',
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources},
        new_author_labels=False,author_channel_boundaries_assigned=False))
    print(target)

if __name__=='__main__':main()
