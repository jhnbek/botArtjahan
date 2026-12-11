"""Exact OHLC bar charts with Pillow; no raster editing or inferred prices."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
SOURCE=T/'author_71805_mirror_20261023/mirror_experiment/inputs.json'
DATA=json.loads(SOURCE.read_text(encoding='utf-8-sig'))
BARS=DATA['bars']
FONT=Path('C:/Windows/Fonts/arial.ttf')
BOLD=Path('C:/Windows/Fonts/arialbd.ttf')
COLORS={62810:'#1565c0',63232.7:'#b35400',62240:'#6e4a9e',65770:'#237548'}


def font(size,bold=False):return ImageFont.truetype(str(BOLD if bold else FONT),size)
def number(v):return f'{v:,.1f}'.replace(',',' ').replace('.0','').replace('.',',')
def date(b):return datetime.fromtimestamp(b['open_time']/1000,timezone.utc).strftime('%d.%m')


def dashed(draw,coords,fill,width=2,dash=9):
    x1,y1,x2,y2=coords
    for x in range(int(x1),int(x2),dash*2):draw.line((x,y1,min(x+dash,x2),y2),fill=fill,width=width)


def plot(draw,box,start,end,ymin,ymax,grid,ticks):
    x0,y0,x1,y1=box
    dx=(x1-x0)/(end-start+1)
    x=lambda i:x0+(i-start+.5)*dx
    y=lambda value:y1-(value-ymin)/(ymax-ymin)*(y1-y0)
    draw.rectangle(box,outline='#a7afb7',width=1)
    for q in grid:
        yy=y(q)
        draw.line((x0,yy,x1,yy),fill='#e0e5e9',width=1)
        draw.text((x0-12,yy),number(q),font=font(18),fill='#4a5561',anchor='rm')
    for q,c in COLORS.items():
        if ymin<=q<=ymax:dashed(draw,(x0,y(q),x1,y(q)),c,2)
    for i in range(start,end+1):
        b=BARS[i];xx=x(i);w=min(dx*.26,15)
        draw.line((xx,y(b['high']),xx,y(b['low'])),fill='#16212b',width=3)
        draw.line((xx-w,y(b['open']),xx,y(b['open'])),fill='#16212b',width=3)
        draw.line((xx,y(b['close']),xx+w,y(b['close'])),fill='#16212b',width=3)
    for i in ticks:
        draw.line((x(i),y1,x(i),y1+6),fill='#4a5561',width=1)
        draw.text((x(i),y1+13),date(BARS[i]),font=font(18),fill='#4a5561',anchor='mt')
    return x,y


def note(draw,xy,text,where,color='#243b53',size=20):
    tx,ty=where
    box=draw.multiline_textbbox((tx,ty),text,font=font(size),spacing=4)
    px,py=xy
    qx=max(box[0],min(px,box[2]));qy=max(box[1],min(py,box[3]))
    draw.line((px,py,qx,qy),fill=color,width=2)
    draw.ellipse((px-4,py-4,px+4,py+4),fill=color)
    draw.rectangle((box[0]-5,box[1]-3,box[2]+5,box[3]+3),fill='white')
    draw.multiline_text((tx,ty),text,font=font(size),fill=color,spacing=4)


def legend(draw,y):
    entries=[(62810,'62 810 — линия по Low 12 июня'),(63232.7,'63 232,7 — чужой LP-контекст'),
        (62240,'62 240 — нижняя граница автора'),(65770,'65 770 — верхняя граница автора')]
    for n,(q,text) in enumerate(entries):
        xx=110+(n%2)*770;yy=y+(n//2)*32
        dashed(draw,(xx,yy+12,xx+45,yy+12),COLORS[q],3)
        draw.text((xx+58,yy),text,font=font(19),fill=COLORS[q])


def detail():
    im=Image.new('RGB',(1700,1370),'white');d=ImageDraw.Draw(im)
    d.text((90,24),'BTCUSDT · D1 · 10–22 августа 2026',font=font(30,True),fill='#16212b')
    d.text((90,65),'OHLC-бары: слева Open, справа Close. Даты открытия UTC; каждый бар известен после следующей полуночи.',font=font(19),fill='#4a5561')
    legend(d,105)
    x,y=plot(d,(110,205,1620,685),505,517,61700,80750,range(62000,80001,3000),range(505,518))
    note(d,(x(508),y(BARS[508]['low'])),'13.08: Low 62 810,5\nClose 63 461,9',(230,345),COLORS[62810])
    note(d,(x(514),y(65770)),'19.08: выход выше 65 770\nOpen 64 693,2 → Close 69 305',(750,280),COLORS[65770])
    note(d,(x(515),y(BARS[515]['low'])),'20.08: Low 68 875\nClose 72 992,3\nАвтор: продолжение роста*',(1110,220),'#243b53')
    note(d,(x(516),y(BARS[516]['close'])),'21.08\nClose 78 307,5',(1400,435),'#243b53')
    d.text((110,750),'Увеличение участка 10–18 августа: касание, возвраты и последующий уход',font=font(25,True),fill='#16212b')
    x,y=plot(d,(110,810,1620,1230),505,513,62100,66050,range(62500,66001,500),range(505,514))
    note(d,(x(508),y(BARS[508]['low'])),'13.08\nL 62 810,5',(520,850),COLORS[62810])
    note(d,(x(509),y(BARS[509]['low'])),'14.08\nL 62 505,1',(750,1115),COLORS[63232.7])
    note(d,(x(510),y(BARS[510]['low'])),'15.08\nL 62 883,3',(940,970),'#243b53')
    note(d,(x(511),y(BARS[511]['low'])),'16.08\nL 62 676,4',(1060,1130),'#243b53')
    note(d,(x(512),y(BARS[512]['low'])),'17.08\nL 62 711,4\nC 64 498,1',(1270,995),'#243b53')
    note(d,(x(513),y(BARS[513]['low'])),'18.08: весь бар выше 62 810\nL 64 007,6 / C 64 693,2',(1250,835),'#243b53')
    d.text((110,1295),'* Ответ о 20 августа был дан при разборе линии 68 839. Он не является готовой оценкой силы 62 810.',font=font(19),fill='#4a5561')
    d.text((110,1326),'Движение на графике не разделено на «засчитанную» и «чужую» силу: именно это остаётся предметом разбора.',font=font(19),fill='#4a5561')
    im.save(OUT/'aug10_22_OHLC.png')


def overview():
    im=Image.new('RGB',(1700,900),'white');d=ImageDraw.Draw(im)
    d.text((90,24),'BTCUSDT · D1 · 12 июня — 22 августа 2026',font=font(30,True),fill='#16212b')
    d.text((90,65),'Обзор: исходная цена 62 810, позднее касание и авторский контекст накопления. OHLC-бары, UTC.',font=font(20),fill='#4a5561')
    legend(d,105)
    x,y=plot(d,(110,205,1620,775),446,517,56000,81200,range(56000,80001,3000),[446,453,460,467,474,481,488,495,502,508,514,517])
    note(d,(x(446),y(62810)),'12.06\nLow 62 810',(125,360),COLORS[62810])
    note(d,(x(458),y(63232.7)),'24.06\nHigh 63 232,7',(330,270),COLORS[63232.7])
    note(d,(x(501),y(64137.1)),'06.08: автор указал накопление\nмежду 62 240 и 65 770',(800,400),COLORS[65770])
    note(d,(x(508),y(62810.5)),'13.08: Low 62 810,5',(1140,650),COLORS[62810])
    note(d,(x(509),y(62505.1)),'14.08: Low 62 505,1',(1150,700),COLORS[63232.7])
    note(d,(x(512),y(62711.4)),'16–17.08: проколы 62 810',(1190,740),'#243b53')
    note(d,(x(515),y(BARS[515]['high'])),'20.08: продолжение роста\n(ответ при разборе 68 839)',(1110,235),'#243b53')
    d.text((110,835),'Исторические линии показаны для сопоставления; график не утверждает ранний рабочий допуск или результат сделки.',font=font(19),fill='#4a5561')
    im.save(OUT/'jun12_aug22_overview_OHLC.png')


def combined():
    im=Image.new('RGB',(1700,1870),'white');d=ImageDraw.Draw(im)
    d.text((90,24),'BTCUSDT · линия 62 810 и движение августа 2026',font=font(30,True),fill='#16212b')
    d.text((90,65),'Дневные OHLC-бары: слева Open, справа Close. UTC. Бар известен после следующей полуночи.',font=font(20),fill='#4a5561')
    legend(d,105)
    d.text((110,188),'1. Обзор: 12 июня — 22 августа',font=font(23,True),fill='#16212b')
    x,y=plot(d,(110,230,1620,620),446,517,56000,81200,range(56000,80001,4000),[446,453,460,467,474,481,488,495,502,508,514,517])
    note(d,(x(446),y(62810)),'12.06: Low 62 810',(130,325),COLORS[62810])
    note(d,(x(458),y(63232.7)),'24.06: High 63 232,7',(330,285),COLORS[63232.7])
    note(d,(x(501),y(64137.1)),'06.08: автор указал накопление\nмежду 62 240 и 65 770',(790,340),COLORS[65770])
    note(d,(x(508),y(62810.5)),'13.08: Low 62 810,5',(1140,550),COLORS[62810])
    d.text((110,690),'2. Увеличение 10–18 августа: касание и возвраты',font=font(23,True),fill='#16212b')
    x,y=plot(d,(110,735,1620,1145),505,513,62100,66050,range(62500,66001,500),range(505,514))
    note(d,(x(508),y(BARS[508]['low'])),'13.08\nL 62 810,5 / C 63 461,9',(430,780),COLORS[62810])
    note(d,(x(509),y(BARS[509]['low'])),'14.08\nL 62 505,1',(750,1030),COLORS[63232.7])
    note(d,(x(510),y(BARS[510]['low'])),'15.08\nL 62 883,3',(940,890),'#243b53')
    note(d,(x(511),y(BARS[511]['low'])),'16.08\nL 62 676,4',(1060,1040),'#243b53')
    note(d,(x(512),y(BARS[512]['low'])),'17.08\nL 62 711,4\nC 64 498,1',(1270,925),'#243b53')
    note(d,(x(513),y(BARS[513]['low'])),'18.08: весь бар выше 62 810\nL 64 007,6 / C 64 693,2',(1250,760),'#243b53')
    d.text((110,1215),'3. Весь участок 10–22 августа: последующий рост',font=font(23,True),fill='#16212b')
    x,y=plot(d,(110,1260,1620,1730),505,517,61700,80750,range(62000,80001,3000),range(505,518))
    note(d,(x(508),y(BARS[508]['low'])),'13.08: Low 62 810,5',(230,1415),COLORS[62810])
    note(d,(x(514),y(65770)),'19.08: выход выше 65 770\nOpen 64 693,2 → Close 69 305',(750,1340),COLORS[65770])
    note(d,(x(515),y(BARS[515]['low'])),'20.08: Low 68 875\nClose 72 992,3\nАвтор: продолжение роста*',(1100,1275),'#243b53')
    note(d,(x(516),y(BARS[516]['close'])),'21.08\nClose 78 307,5',(1400,1485),'#243b53')
    d.text((110,1800),'* Ответ о 20 августа относится к разбору 68 839. Самостоятельная рабочая сила 62 810 ещё не оценена автором.',font=font(19),fill='#4a5561')
    d.text((110,1831),'Линии и бары показаны для разбора; график не назначает движение ни нижней опоре, ни верхней границе.',font=font(19),fill='#4a5561')
    im.save(OUT/'62810_three_panel_OHLC.png')


if __name__=='__main__':
    detail();overview();combined()
    manifest={'rendering':'OHLC bars; vertical Low–High, left Open, right Close; no candles',
        'time':'UTC bar-open dates; actual closed availability next00:00UTC',
        'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'source_path':SOURCE.relative_to(ROOT).as_posix(),
        'artifacts':{name:hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in ['aug10_22_OHLC.png','jun12_aug22_overview_OHLC.png','62810_three_panel_OHLC.png','render_charts.py']},
        'source_numeric_values_unmodified':True,'new_author_labels_or_causal_allocations':False}
    (OUT/'chart_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest,ensure_ascii=False))
