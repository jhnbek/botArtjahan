"""Author review charts with OHLC bars and the quote observable at the decision."""
import sys
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from check import HERE, MARKET, TRAINING, DAY, read


def plot(day):
    report=read(HERE/f'minutes_{day}.json')
    hit=report['results']['as_supplied_local']['first_signal']
    if hit is None:
        return
    at=int(datetime.fromisoformat(hit['utc']).timestamp()*1000)
    daily=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=at][-8:]
    unit='H1' if hit['trigger']=='full_closed_H1' else 'M1'
    source=report['hourly_source'] if unit=='H1' else report['minute_source']
    bars=[b for b in read(TRAINING/source)['bars'] if b['close_time_ms']<=at][-12:]
    image=Image.new('RGB',(1330,550),'white')
    draw=ImageDraw.Draw(image)
    def label(x,y,s,size=17,anchor='la',color='#243242'):
        draw.text((x,y),s,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size),anchor=anchor)

    def panel(left,right,data,title,clock,mark=False):
        label(left,96,title,21)
        level=report['level']
        low=min([level,hit['price']]+[b['low'] for b in data])
        high=max([level,hit['price']]+[b['high'] for b in data])
        pad=.14*(high-low)
        def y(price):
            return 404-(price-low+pad)/(high-low+2*pad)*248
        for val in (low,high):
            if abs(y(val)-y(level))<16:
                continue
            draw.line((left,y(val),right,y(val)),fill='#e0e5e9')
            label(left-6,y(val),f'{val:,.0f}'.replace(',',' '),13,'rm')
        draw.line((left,y(level),right,y(level)),fill='#265db3',width=2)
        label(left-6,y(level),'100 688',14,'rm','#265db3')
        step=(right-left-34)/(len(data) if mark else len(data)-1)
        for i,b in enumerate(data):
            x=left+12+i*step
            color='#146655' if b['close']>=b['open'] else '#a34138'
            draw.line((x,y(b['low']),x,y(b['high'])),fill=color,width=3)
            draw.line((x-6,y(b['open']),x,y(b['open'])),fill=color,width=3)
            draw.line((x,y(b['close']),x+6,y(b['close'])),fill=color,width=3)
            if i%2==0 or i==len(data)-1:
                stamp=b['open_time']
                label(x,423,stamp[11:16] if clock else stamp[8:10]+'.'+stamp[5:7],13,'ma')
        if mark:
            x=left+12+len(data)*step
            yy=y(hit['price'])
            draw.ellipse((x-5,yy-5,x+5,yy+5),fill='#25262a')
            label(x,yy-11,'ТВХ?',15,'mb')
    label(30,20,'BTCUSDT  ·  Локальный уровень 100 688',29)
    label(30,64,'Bybit  ·  UTC  ·  Слева у бара открытие, справа закрытие.',17)
    panel(86,618,daily,'Дневные бары до сигнала · '+day[:7],False)
    panel(733,1285,bars,unit+' · время открытия',True,True)
    label(30,484,f"Сигнал модели {hit['utc'][:10]} в {hit['utc'][11:16]} UTC. Цена {hit['price']:,.1f}.".replace(',',' '),20)
    image.save(HERE/f'BTC_100688_{day}.png')


if __name__=='__main__':
    plot(sys.argv[1])
