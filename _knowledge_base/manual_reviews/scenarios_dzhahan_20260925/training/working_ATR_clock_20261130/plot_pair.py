"""Daily OHLC bars for the September working-set comparison."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
source = OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
history = json.loads(source.read_bytes())['bars']
panels = [('2026-01-27','2026-02-06'), ('2026-04-19','2026-05-15'),
          ('2026-08-27','2026-09-22')]
levels = [(81787, '#195bb3', '81 787 · максимум 5 мая'),
          (79388.5, '#a44711', '79 388,5 · максимум 1 февраля')]
image = Image.new('RGB', (1510,620), 'white')
draw = ImageDraw.Draw(image)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size)
draw.text((30,12), 'BTC · Сравнение уровней к утру 23 сентября 2026', fill='#182932', font=font(27))
for index, (price, color, label) in enumerate(levels):
    x = 40 + index*490
    draw.line((x,77,x+40,77), fill=color, width=3)
    draw.text((x+50,62),label,fill=color,font=font(20))
for (left,right), (start, end) in zip([(76,367),(430,925),(983,1490)], panels):
    visible = [r for r in history if start <= r['open_time'][:10] <= end]
    low_tick = int(min(min(r['low'] for r in visible), levels[1][0])//2000)*2000
    high_tick = int(max(max(r['high'] for r in visible), levels[0][0])//2000+1)*2000
    def y(price):
        return round(520-384*(price-low_tick)/(high_tick-low_tick))
    for tick in range(low_tick, high_tick+1, 2000):
        draw.line((left,y(tick),right,y(tick)),fill='#dde4e7')
        draw.text((left-4,y(tick)),f'{tick//1000} тыс.',font=font(13),anchor='rm',fill='#58696f')
    draw.text((left,103), f'{start[8:]}.{start[5:7]} – {end[8:]}.{end[5:7]}.2026',fill='#33434c',font=font(18))
    for price,color,label in levels:
        draw.line((left,y(price),right,y(price)),fill=color,width=2)
    step = (right-left)/(len(visible)+1)
    for index,row in enumerate(visible):
        x = round(left+(index+1)*step)
        o, h, low, c = (row[k] for k in ('open','high','low','close'))
        color = '#147467' if c >= o else '#8d394a'
        draw.line((x,y(low),x,y(h)),fill=color,width=2)
        draw.line((x-round(step*.3),y(o),x,y(o)),fill=color,width=2)
        draw.line((x,y(c),x+round(step*.3),y(c)),fill=color,width=2)
        if index%4 == 0:
            draw.text((x,533),row['open_time'][8:10]+'.'+row['open_time'][5:7],anchor='mt',font=font(13),fill='#45555d')
draw.text((30,579),'Дневные бары Bybit, UTC. Слева на баре — открытие, справа — закрытие. Вертикальные шкалы подписаны для каждого периода.',
          fill='#33434c',font=font(17))
image.save(OUT/'BTC_81787_79388.png')
