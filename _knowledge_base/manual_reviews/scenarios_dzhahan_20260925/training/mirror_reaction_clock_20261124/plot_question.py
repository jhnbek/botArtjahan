"""Actual D1 OHLC bars, as known at 14 January; no future January witnesses."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from datetime import datetime,timezone
import json,hashlib
OUT=Path(__file__).resolve().parent;T=OUT.parent
source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
data=json.loads(source.read_text(encoding='utf-8'))['bars']
bars=[b for b in data if '2025-12-20'<=b['open_time'][:10]<='2026-01-13']
W,H=1500,820;img=Image.new('RGB',(W,H),'#fafbfd');draw=ImageDraw.Draw(img)
font=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',n)
title,normal,small=font(28),font(19),font(16)
draw.text((35,20),'BTC · D1 · уровень 88 560,1 · история до 14 января 2026, 00:00 UTC',font=title,fill='#172b4d')
draw.text((35,65),'Бары: слева — открытие, справа — закрытие. Голубой фон — 3 января.',font=normal,fill='#42526e')
left,right,top,bottom=105,1440,140,650;lo=min(b['low'] for b in bars)-500;hi=max(b['high'] for b in bars)+500
y=lambda value:bottom-(value-lo)/(hi-lo)*(bottom-top)
step=(right-left)/len(bars);x=lambda i:left+step*(i+.5)
for value in range(int(lo)//1000*1000,int(hi)+1000,2000):
 yy=y(value)
 if top<=yy<=bottom:
  draw.line((left,yy,right,yy),fill='#dde3eb');draw.text((20,yy-10),f'{value:,}'.replace(',',' '),font=small,fill='#596780')
for i,b in enumerate(bars):
 if b['open_time'].startswith('2026-01-03'):
  draw.rectangle((x(i)-step/2,top,x(i)+step/2,bottom),fill='#e2edff')
yy=y(88560.1);draw.line((left,yy,right,yy),fill='#145cce',width=3)
draw.text((right-190,yy+6),'88 560,1',font=normal,fill='#145cce')
for i,b in enumerate(bars):
 xx=x(i);color='#087e65' if b['close']>=b['open'] else '#c63345'
 draw.line((xx,y(b['high']),xx,y(b['low'])),fill=color,width=3)
 draw.line((xx-10,y(b['open']),xx,y(b['open'])),fill=color,width=3)
 draw.line((xx,y(b['close']),xx+10,y(b['close'])),fill=color,width=3)
 label=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%d.%m')
 draw.text((xx-22,bottom+12+(i%2)*23),label,font=small,fill='#42526e')
draw.text((35,730),'29 декабря — 2 января: бары проходят через линию. 3 января: весь бар выше неё.',font=normal,fill='#172b4d')
draw.text((35,764),'Вопрос касается возвращения уровня в рабочий набор, а не разрешения немедленного входа.',font=normal,fill='#172b4d')
img.save(OUT/'BTC_88560_January_departure.png')
(OUT/'chart_source.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),price=88560.1,bars=bars),ensure_ascii=False,indent=2),encoding='utf-8')
print('chart saved')
