"""OHLC bars and dated level roles from the checked market replay."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parent
raw=json.loads((out.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').read_bytes())['bars']
bars=[r for r in raw if '2026-04-13'<=r['open_time'][:10]<='2026-04-23']
im=Image.new('RGB',(1150,600),'white')
d=ImageDraw.Draw(im)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
def y(value):
    return round(450-(value-70000)*328/10000)
def x(i):
    return 125+89*i
d.text((30,18),'BTCUSDT  ·  74 900  ·  апрель 2026',font=font(29),fill='#17232f')
d.text((31,60),'Дневные бары Bybit, UTC. Черта слева — открытие, справа — закрытие.',font=font(18),fill='#394957')
for a,b,label,color in ((1,4,'14–17 · распил','#edf3f9'),(6,7,'19–20 · ЛП','#fcf1d8'),(8,8,'21 · касание','#edf3f9')):
    left,right=x(a)-40,x(b)+40
    d.rectangle((left,108,right,451), fill=color)
    d.text(((left+right)//2,108),label,anchor='ma',fill='#354554',font=font(14))
for tick in (70000,72000,74000,76000,78000,80000):
    d.line((82,y(tick),1090,y(tick)), fill='#d4dde2')
    d.text((73,y(tick)),f'{tick:,}'.replace(',',' '),anchor='rm',font=font(15),fill='#4e5e67')
d.line((82,y(74900),1100,y(74900)), fill='#265dbc',width=3)
d.text((1100,y(74900)-6),'74 900',anchor='rb',font=font(16),fill='#265dbc')
for i,r in enumerate(bars):
    xx=x(i); color='#116c57' if r['close']>=r['open'] else '#a54339'
    d.line((xx,y(r['high']),xx,y(r['low'])),fill=color,width=3)
    d.line((xx-12,y(r['open']),xx,y(r['open'])),fill=color,width=4)
    d.line((xx,y(r['close']),xx+12,y(r['close'])),fill=color,width=4)
    d.text((xx,462),r['open_time'][8:10],anchor='ma',font=font(18),fill='#17232f')
d.text((32,512),'18 апреля весь бар выше уровня. 19 апреля закрытие ниже, 20 апреля — снова выше.',font=font(20),fill='#17232f')
d.text((32,550),'21 апреля минимум 74 769,6. Следующий бар, 22 апреля, целиком остался выше 74 900.',font=font(19),fill='#354554')
im.save(out/'BTC_74900_April.png')
