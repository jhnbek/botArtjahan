"""Plot saved OHLC bars; annotation prices are review evidence, not detector inputs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
SOURCE=OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
data=json.loads(SOURCE.read_text('utf-8'))['bars']
def date(row): return datetime.fromtimestamp(row['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d')
rows=[r for r in data if '2025-07-01'<=date(r)<='2025-09-30']
image=Image.new('RGB',(1800,990),'white')
d=ImageDraw.Draw(image)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
title=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30)
left,right,top,bottom=115,1765,140,800
low,high=105000,126000
def y(value):return bottom-(value-low)/(high-low)*(bottom-top)
def x(index):return left+(index+.5)*(right-left)/len(rows)
d.text((30,20),'BTCUSDT · Bybit · D1 · даты UTC · бары OHLC',fill='#173d72',font=title)
d.text((30,70),'Авторская оценка: 29.08 — самостоятельный излом; 17.09 — локальный разворот внутри канала.',fill='#333333',font=font)
for price in range(106000,126001,2000):
    d.line((left,y(price),right,y(price)),fill='#e5e9ee')
    d.text((15,y(price)-10),f'{price:,}'.replace(',',' '),fill='#555555',font=small)
for when,color in [('2025-08-29','#fff1bc'),('2025-09-17','#ffe0e4')]:
    i=next(i for i,r in enumerate(rows) if date(r)==when)
    d.rectangle((x(i)-9,top,x(i)+9,bottom),fill=color)
for i,r in enumerate(rows):
    color='#147d64' if r['close']>=r['open'] else '#bc3844'
    d.line((x(i),y(r['high']),x(i),y(r['low'])),fill=color,width=2)
    d.line((x(i)-5,y(r['open']),x(i),y(r['open'])),fill=color,width=2)
    d.line((x(i),y(r['close']),x(i)+5,y(r['close'])),fill=color,width=2)
    if i%7==0:
        d.text((x(i)-25,bottom+12),date(r)[8:]+'.'+date(r)[5:7],fill='#555555',font=small)
for price,color,label in [(107432.6,'#245aad','107 432,6 · Low 29.08'),(117239.5,'#a13e67','117 239,5 · High 17.09')]:
    d.line((left,y(price),right,y(price)),fill=color,width=2)
    d.rectangle((left+5,y(price)-28,left+300,y(price)-3),fill='white')
    d.text((left+8,y(price)-27),label,fill=color,font=font)
d.text((30,861),'Излом проверяется по закрытым барам. Последующий хвост ЛП сам по себе не переносит исходную опору.',fill='#333333',font=font)
d.text((30,902),'Проверяемое различие: самостоятельный разворот и локальная волна внутри более широкого движения.',fill='#333333',font=font)
d.text((30,945),'Штрих слева — открытие бара, справа — закрытие. Источник: сохранённая биржевая история проекта.',fill='#555555',font=small)
out=OUT/'BTC_origin_comparison.png'
if out.exists():raise FileExistsError(out)
image.save(out)
(OUT/'chart_provenance.json').write_text(json.dumps(dict(source=str(SOURCE.relative_to(OUT.parent)),
    source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),dates=[date(r) for r in rows],
    bars=len(rows),chart_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
    annotations='Source-reviewed labels only; no chart price/date is passed to detector'),indent=2)+'\n','utf-8')
print(out)
