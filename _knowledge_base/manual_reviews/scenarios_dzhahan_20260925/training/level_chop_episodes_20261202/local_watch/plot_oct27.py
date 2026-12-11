"""Draw the decision-time chart or align the author's completed D1 with its H1 detail."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent/'knowledge_bot').is_dir())
read = lambda path: json.loads(path.read_bytes())
signal = read(HERE / 'entry_114710_2025-10-26.json')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--author-view', action='store_true', help='include the completed daily bar marked by the author')
author_view = parser.parse_args().author_view
daily = read(TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
hourly = read(ROOT/signal['hourly']['file'])['bars']
im = Image.new('RGB',(1260,610),'white')
draw = ImageDraw.Draw(im)


def label(xy, value, size=17, color='#243242', anchor='la'):
    draw.text(xy,value,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size),anchor=anchor)


def bars_panel(left,right,bars,low,high,ticks,title,labels):
    def y(price):
        return 458-(price-low)/(high-low)*278
    label((left,120),title,21)
    for tick in ticks:
        draw.line((left,y(tick),right,y(tick)),fill='#dce2e5')
        label((left-8,y(tick)),f'{tick:,}'.replace(',',' '),15,anchor='rm')
    yy=y(114710)
    draw.line((left,yy,right,yy),fill='#24568e',width=2)
    label((right,yy-3),'114 710',15,'#24568e','rb')
    centers = []
    for i,(bar,caption) in enumerate(zip(bars,labels)):
        x=left+22+(right-left-89)*i/(len(bars)-1)
        centers.append(x)
        color='#156655' if bar['close'] >= bar['open'] else '#a74740'
        draw.line((x,y(bar['high']),x,y(bar['low'])), fill=color,width=3)
        draw.line((x-8,y(bar['open']),x,y(bar['open'])),fill=color,width=4)
        draw.line((x,y(bar['close']),x+8,y(bar['close'])),fill=color,width=4)
        label((x,469),caption,15,anchor='ma')
    return centers, y


label((30,22),'BTCUSDT  ·  Локальный уровень 114 710  ·  27 октября 2025',29)
label((30,71),'Бары Bybit, UTC. Черта слева — открытие, справа — закрытие.',18)
if author_view:
    days = [b for b in daily if '2025-10-23' <= b['open_time'][:10] <= '2025-10-28']
    marked = next(b for b in days if b['open_time'][:10]=='2025-10-27')
    daily_hours = [b for b in hourly if b['open_time'][:10]=='2025-10-27']
    assert len(daily_hours)==24
    assert [daily_hours[0]['open'],max(b['high'] for b in daily_hours),min(b['low'] for b in daily_hours),
            daily_hours[-1]['close']]==[marked[k] for k in ('open','high','low','close')]
    dx,dy = bars_panel(92,581,days,106500,117500,[108000,110000,112000,114000,116000],
                       'Дневные бары · после закрытия дня',[b['open_time'][8:10] for b in days])
    xx = dx[days.index(marked)]
    tip = dy(marked['high'])-4
    draw.line((xx,tip-28,xx,tip-8),fill='#17232f',width=4)
    draw.polygon([(xx-6,tip-10),(xx+6,tip-10),(xx,tip)],fill='#17232f')
    label((xx,tip-31),'Ваш бар',16,anchor='mb')
    early = daily_hours[:3]
    hx,hy = bars_panel(716,1224,early,114200,115550,[114250,114500,114750,115000,115250,115500],
                       '27 октября · первые три часа',['00:00','01:00','02:00'])
    close = early[-1]['close']
    assert close==signal['first_signal']['price'] and early[-1]['low']>signal['level']
    xx,yy=hx[-1]+8,hy(close)
    draw.ellipse((xx-5,yy-5,xx+5,yy+5), fill='#243242')
    label((30,515),'Слева бар под стрелкой закрылся по 114 061,3, ниже линии. Его закрытие стало известно в конце дня.',18)
    label((30,553),'Справа точкой отмечено закрытие H1 в 03:00 по 114 832,9. Здесь модель выдала лишний лонг.',18)
    im.save(HERE/'BTC_114710_Oct27_D1_H1.png')
    raise SystemExit(0)
d = [b for b in daily if '2025-10-21' <= b['open_time'][:10] <= '2025-10-26']
bars_panel(92,581,d,105000,116500,[106000,108000,110000,112000,114000,116000],
           'Дневные бары до закрытия 26 октября',[b['open_time'][8:10] for b in d])
h = [b for b in hourly if '2025-10-26T22:00:00Z' <= b['open_time'] <= '2025-10-27T02:00:00Z']
bars_panel(716,1224,h,113300,115650,[113500,114000,114500,115000,115500],
           'Часовые бары по времени открытия',[b['open_time'][11:16] for b in h])
label((30,520),'D1 26 октября закрылся под уровнем. На H1 бар 02:00–03:00 впервые после закрытия D1 целиком выше него.',19)
label((30,560),'Сигнал модели в 03:00 UTC по 114 832,9. Показаны только бары, закрытые к этому моменту.',18)
im.save(HERE/'BTC_114710_Oct27.png')
