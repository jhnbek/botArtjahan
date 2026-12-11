"""Draw real saved UTC OHLC with installed Pillow; no invented prices."""
from common import *
from PIL import Image, ImageDraw, ImageFont

bars=read(MARKET)['bars']; image=Image.new('RGB',(2300,1500),'white');draw=ImageDraw.Draw(image)
font=lambda s:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',s)
draw.text((100,25),'BTCUSDT • Bybit • D1 • реальные OHLC-бары • 2025 год • UTC',font=font(32),fill='#20252a')
draw.text((100,80),'Синяя: 88 560,1 — High 2 апреля. Оранжевая: 85 007,7 — Low ПН-бара 2 марта.',font=font(25),fill='#20252a')
for n,(start,end,title) in enumerate([
 ('2025-02-25','2025-04-23','Общий контекст: 25 февраля — 23 апреля 2025'),
 ('2025-03-27','2025-04-23','Крупнее: бары 1–2 апреля и последующее движение')]):
 selected=[b for b in bars if start<=b['open_time'][:10]<=end]
 left,right=140,2170;top,bottom=(190,640) if n==0 else (820,1290)
 lo=min(b['low'] for b in selected)-1200;hi=max(b['high'] for b in selected)+1600
 X=lambda i:left+(i+.5)*(right-left)/len(selected)
 Y=lambda price:bottom-(price-lo)/(hi-lo)*(bottom-top)
 draw.text((left,top-48),title,font=font(28),fill='#20252a')
 for val in range(int(lo//2000+1)*2000,int(hi),2000):
  yy=Y(val);draw.line((left,yy,right,yy),fill='#e1e5e9',width=1)
  draw.text((left-115,yy-12),f'{val:,}'.replace(',',' '),font=font(20),fill='#5f6870')
 for i,b in enumerate(selected):
  x=X(i);date=b['open_time'][:10]
  if date in ('2025-04-01','2025-04-02'):
   width=(right-left)/len(selected);draw.rectangle((x-width*.48,top,x+width*.48,bottom),fill='#fff2d5')
 for price,color in [(88560.1,'#2563eb'),(85007.7,'#d48718')]:
  y=Y(price)
  for x in range(left,right,22):draw.line((x,y,min(x+14,right),y),fill=color,width=3)
  draw.text((left+16,y+8),f'{price:,.1f}'.replace(',',' '),font=font(24),fill=color)
 for i,b in enumerate(selected):
  x=X(i);date=b['open_time'][:10];tick=(right-left)/len(selected)*.25
  c='#15845c' if b['close']>=b['open'] else '#bb3d47'
  draw.line((x,Y(b['low']),x,Y(b['high'])),fill=c,width=3)
  draw.line((x-tick,Y(b['open']),x,Y(b['open'])),fill=c,width=3)
  draw.line((x,Y(b['close']),x+tick,Y(b['close'])),fill=c,width=3)
  if i % (6 if n==0 else 3)==0:
   draw.text((x-30,bottom+14),date[8:10]+'.'+date[5:7],font=font(20),fill='#4b5563')
  if date in ('2025-03-02','2025-04-02','2025-04-21'):
   draw.text((x-32,Y(b['high'])-32),date[8:10]+'.'+date[5:7],font=font(22),fill='#20252a')
 draw.rectangle((left,top,right,bottom),outline='#9ca3af',width=1)
draw.text((140,1380),'Open — короткая черта слева; Close — справа. 1–2 апреля выделены светлым фоном.',font=font(23),fill='#20252a')
draw.text((140,1420),'Линии показаны для сравнения; это не утверждение об их историческом торговом допуске.',font=font(23),fill='#5f6870')
image.save(OUT/'BTC_88560_Apr2_origin.png')
save(OUT/'chart_source.json',dict(market=rel(MARKET),market_sha256=sha(MARKET),
 script=rel(Path(__file__)),script_sha256=sha(Path(__file__)),image=rel(OUT/'BTC_88560_Apr2_origin.png'),
 image_sha256=sha(OUT/'BTC_88560_Apr2_origin.png'),actual_OHLC=True,timezone='UTC',synthetic_data=False))
