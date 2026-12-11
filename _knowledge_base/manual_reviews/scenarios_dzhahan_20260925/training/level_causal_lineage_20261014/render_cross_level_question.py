"""OHLC bars from the saved market snapshot; no synthetic price data."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
T = D.parent
source = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
rows = [b for b in json.loads(source.read_text('utf8'))['bars']
        if '2026-06-24' <= b['open_time'][:10] <= '2026-07-06']
assert len(rows) == 13
im = Image.new('RGB', (1500, 930), '#f7f9fc')
dr = ImageDraw.Draw(im)
def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),size)
def txt(x,y,s,size=23,color='#213147',bold=False):
    dr.text((x,y),s,fill=color,font=font(size,bold))
txt(50,24,'BTC · дневные бары · 24 июня — 6 июля 2026 · UTC',31,bold=True)
txt(50,72,'Один бар относительно двух ранее возникших уровней',24)
left,right,top,bottom=110,1260,145,740
lo,hi=57000,65000
def yp(p): return bottom-(p-lo)/(hi-lo)*(bottom-top)
def xp(i): return left+45+i*(right-left-90)/12
for p in range(57000,65001,1000):
    y=yp(p);dr.line((left,y,right,y),fill='#dfe5ed',width=1)
    txt(15,y-12,f'{p:,}'.replace(',',' '),19)
dr.rectangle((xp(6)-32,top,xp(7)+32,bottom),fill='#fff1d8')
for p,label,c in [(58042.6,'58 042,6','#1768b6'),(59081.4,'59 081,4','#b96b08')]:
    y=yp(p);dr.line((left,y,right,y),fill=c,width=3)
    txt(right+10,y-13,label,23,c,True)
for i,b in enumerate(rows):
    x=xp(i);c='#21704e' if b['close']>=b['open'] else '#af4048'
    dr.line((x,yp(b['high']),x,yp(b['low'])),fill=c,width=4)
    dr.line((x-14,yp(b['open']),x,yp(b['open'])),fill=c,width=4)
    dr.line((x,yp(b['close']),x+14,yp(b['close'])),fill=c,width=4)
    txt(x-27,bottom+14,b['open_time'][8:10]+'.'+b['open_time'][5:7],18)
for i,label in [(1,'25 июня: low 58 042,6'),(6,'30 июня: low 58 156,7')]:
    x=xp(i);y=yp(rows[i]['low']);dr.ellipse((x-7,y-7,x+7,y+7),outline='#1768b6',width=3)
    tx=x-50 if i==1 else x-105
    ty=bottom+52 if i==1 else bottom+89
    dr.line((x,y+12,x,ty-5),fill='#1768b6',width=1)
    txt(tx,ty,label,21,'#1768b6')
txt(50,855,'Штрих слева — открытие; справа — закрытие. Выделены 30 июня и 1 июля.',21)
txt(50,888,'Источник: сохранённая биржевая история проекта. Линии показаны для уточнения методики.',19)
im.save(D/'BTC_June30_two_levels.png')
(D/'BTC_June30_chart_rows.json').write_text(json.dumps(dict(
    source=source.relative_to(T).as_posix(),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    chart='BTC_June30_two_levels.png',time_zone='UTC',rows=rows),ensure_ascii=False,indent=2)+'\n','utf8')
print('Saved 13 real OHLC bars and provenance.')
