"""Show the full decision day and its final H1 bar on separate price scales."""
from PIL import Image, ImageDraw, ImageFont
from replay import HERE, read
from frames import ROOT


def make():
    case=next(r for r in read(HERE/'local_entry_evidence.json')['cases'] if r['day']=='2025-09-22')
    source=read(HERE/case['source'])
    day=case['condition']['daily_signal_bar']
    bars=[b for b in read(ROOT/source['hourly']['file'])['bars'] if
          day['open_time_ms']<=b['open_time_ms']<day['close_time_ms']]
    assert len(bars)==24 and bars[-1]['close_time_ms']==day['close_time_ms']
    assert [bars[0]['open'],max(b['high'] for b in bars),min(b['low'] for b in bars),bars[-1]['close']]==[day[k] for k in ('open','high','low','close')]
    im=Image.new('RGB',(1480,1110),'white')
    draw=ImageDraw.Draw(im)
    black='#172b3a';blue='#205fc3';gold='#8b4b06'
    def label(x,y,s,size=22,anchor='la',color=black,bold=False):
        font=ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',size)
        draw.text((x,y),s,font=font,anchor=anchor,fill=color)
    label(45,23,'BTCUSDT   ·   На каком H1 закрылась дневка 22 сентября 2025',37,bold=True)
    label(46,85,'Последний бар открылся в 23:00 22 сентября и закрылся в 00:00 23 сентября. Время UTC.',25)
    def plot(sub,top,bottom,x0,x1,marks,short):
        low,high=marks[0],marks[-1]
        y=lambda v:bottom-(v-low)*(bottom-top)/(high-low)
        step=(x1-x0)/len(sub)
        last_x=x1-step/2
        draw.rectangle((x1-step,top,x1,bottom),fill='#fff0d4')
        for val in marks:
            draw.line((x0,y(val),x1,y(val)),fill='#d8e1e8')
            label(x0-12,y(val),f'{val:,}'.replace(',',' '),17,'rm')
        if not short:
            ly=y(case['level'])
            draw.line((x0,ly,x1,ly),fill=blue,width=3)
            label(x1+14,ly,'114 710',21,'lm',blue,True)
        for i,b in enumerate(sub):
            x=x0+(i+.5)*step
            width=3 if not short else 4
            tick=min(int(.29*step),21)
            c='#007466' if b['close']>=b['open'] else '#ae3848'
            draw.line((x,y(b['high']),x,y(b['low'])),fill=c,width=width)
            draw.line((x-tick,y(b['open']),x,y(b['open'])),fill=c,width=width)
            draw.line((x,y(b['close']),x+tick,y(b['close'])),fill=c,width=width)
            label_day=b['open_time'][11:16]
            if short or i%3==0 or i==len(sub)-1:
                label(x,bottom+12,label_day,18,'ma',gold if i==len(sub)-1 else black,i==len(sub)-1)
        cx,cy=last_x+tick,y(sub[-1]['close'])
        draw.ellipse((cx-6,cy-6,cx+6,cy+6),outline=gold,width=3)
        if short:
            draw.line((cx+8,cy,x1+35,cy),fill=gold,width=3)
            draw.polygon([(cx+5,cy),(cx+17,cy-6),(cx+17,cy+6)],fill=gold)
            label(x1+43,cy-30,'Закрытие H1 и D1',23,color=gold,bold=True)
            label(x1+43,cy+3,'112 600,7',32,color=gold,bold=True)
        draw.line((x1,top,x1,bottom),fill=gold,width=2)
    label(45,157,'Вся дневка по часовым барам',26,bold=True)
    plot(bars,220,475,125,1270,[111000,112000,113000,114000,115000,116000],False)
    label(125,537,'Внизу указано время открытия каждого подписанного бара.',20)
    label(45,607,'Последние шесть часов крупнее',27,bold=True)
    lows=[b['low'] for b in bars[-6:]]
    highs=[b['high'] for b in bars[-6:]]
    tick=100
    marks=list(range(int(min(lows)//tick)*tick,int(max(highs)//tick+2)*tick,tick))
    plot(bars[-6:],675,900,125,1090,marks,True)
    label(125,954,'Последний H1',21,color=gold,bold=True)
    label(323,954,'открытие 112 581,0     максимум 112 690,9     минимум 112 530,0     закрытие 112 600,7',21)
    label(45,1025,'Левая черта бара показывает открытие. Правая черта показывает закрытие.',24,bold=True)
    label(45,1066,'Кольцо и стрелка указывают на правую черту бара 23:00–00:00.',23,color=gold)
    im.save(HERE/'BTC_114710_22sep_last_hour.png')


def make_entry():
    result=read(HERE/'BTC_114710_author_intraday.json')
    case=next(r for r in read(HERE/'local_entry_evidence.json')['cases'] if r['day']=='2025-09-22')
    bars=read(ROOT/read(HERE/case['source'])['hourly']['file'])['bars']
    end=result['confirmation_H1']['close_time_ms']
    bars=[b for b in bars if b['close_time_ms']<=end][-5:]
    im=Image.new('RGB',(1280,950),'white');d=ImageDraw.Draw(im)
    def label(x,y,s,n=21,anchor='la',color='#192e3d',bold=False):
        font=ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',n)
        d.text((x,y),s,font=font,anchor=anchor,fill=color)
    label(40,25,'BTC 114 710   ·   Подтверждение H1 и цена входа',34,bold=True)
    label(40,83,'22 сентября 2025, UTC. Первый час пробил уровень, второй целиком закрылся ниже.',24)
    x0,x1=140,940
    y=lambda v:555-(v-114000)*.25
    step=(x1-x0)/len(bars)
    d.rectangle((x1-step,155,x1,555),fill='#fff1d8')
    low,high=result['zone']
    d.rectangle((x0,y(high),x1,y(low)),fill='#d8efea')
    for v in range(114000,115601,200):
        d.line((x0,y(v),x1,y(v)),fill='#dce3e8')
        label(x0-12,y(v),f'{v:,}'.replace(',',' '),17,'rm')
    ly=y(result['level'])
    d.line((x0,ly,x1+15,ly),fill='#205fc3',width=3)
    label(x1+22,ly-22,'Уровень 114 710',21,color='#205fc3',bold=True)
    for i,b in enumerate(bars):
        x=x0+(i+.5)*step;c='#007466' if b['close']>=b['open'] else '#ae3848'
        d.line((x,y(b['high']),x,y(b['low'])),fill=c,width=4)
        d.line((x-19,y(b['open']),x,y(b['open'])),fill=c,width=4)
        d.line((x,y(b['close']),x+19,y(b['close'])),fill=c,width=4)
        label(x,574,b['open_time'][11:16],19,'ma',bold=i==len(bars)-1)
        label(x,606,b['open_time'][8:10]+'.09',17,'ma')
    cx,cy=x+19,y(bars[-1]['close'])
    d.ellipse((cx-7,cy-7,cx+7,cy+7),outline='#8b4b06',width=3)
    d.line((cx+8,cy,x1+20,cy),fill='#8b4b06',width=3)
    d.polygon([(cx+5,cy),(cx+18,cy-6),(cx+18,cy+6)],fill='#8b4b06')
    label(x1+30,cy-37,'Подтверждение в 02:00',20,color='#8b4b06',bold=True)
    label(x1+30,cy+1,'114 204,3',28,color='#8b4b06',bold=True)
    label(x1+22,ly+18,'Хай часа 114 692,7',20)
    label(x1+22,y(high)+4,'Зона возврата',19,color='#006b56',bold=True)
    label(40,651,'На оси указано открытие H1. Шорт подтвердился в 02:00, но 114 204,3 было в 0,441% от уровня.',21)
    d.rounded_rectangle((40,712,1240,913),radius=12,fill='#eff7f4')
    label(62,729,'Что видно по минутным барам после закрытия H1',24,bold=True)
    minute=result['first_minute_range_in_zone']
    def price(v):
        return f'{v:,.1f}'.replace(',',' ').replace('.',',')
    label(62,777,'02:00–02:01',22,bold=True)
    label(242,777,f"Цена выросла до {price(minute['high'])} и вошла в зону. Точная секунда неизвестна.",22)
    label(62,819,'02:01',22,bold=True,color='#006b56')
    label(242,819,f"Открытие минуты {price(result['first_eligible_M1_open'])} — шорт разрешён, расстояние 0,274%.",22,color='#006b56')
    label(62,865,'Зелёная полоса показывает зону возврата 0,2–0,3% ниже линии, от 114 365,87 до 114 480,58.',21)
    im.save(HERE/'BTC_114710_22sep_0200_entry.png')


if __name__=='__main__':
    make()
    if (HERE/'BTC_114710_author_intraday.json').is_file():make_entry()
