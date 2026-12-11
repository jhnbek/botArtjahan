"""Draw original Bybit OHLC bars through the signal day, with a separate price legend."""
from datetime import date
from PIL import Image, ImageDraw, ImageFont
from replay import HERE, TRAINING, read, source_cases


def draw_case(sid, levels, panels, *, earlier=None, filename=None):
    c=next(c for c in source_cases() if c['scenario_id']==sid)
    history=read(TRAINING.parent/c['source_daily_cache'])['bars']
    if earlier:
        extra=read(earlier)['bars']
        assert extra[-1]['close_time_ms']==history[0]['open_time_ms']
        history=extra+history
    image=Image.new('RGB',(1460,720),'white')
    draw=ImageDraw.Draw(image)
    colors=['#265db7','#b75a22']

    def text(x,y,s,size=18,anchor='la',color='#243247'):
        draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size),anchor=anchor,fill=color)

    text(36,25,f"№{sid}    {c['market_symbol']}    ·    Дневные бары Bybit, UTC",32)
    for i,(price,description) in enumerate(levels):
        y=88+35*i
        draw.line((38,y+10,82,y+10),fill=colors[i],width=3)
        text(96,y,description,20)
    for j,(start,end,heading,marks) in enumerate(panels):
        a,b=88+724*j,704+724*j
        text(a,185,heading,21)
        bars=[r for r in history if start<=r['open_time'][:10]<=end]
        assert bars and all(r['open_time_ms']<=c['signal_d1_open_time_ms'] for r in bars)
        lo=min([r['low'] for r in bars]+[p for p,_ in levels])
        hi=max([r['high'] for r in bars]+[p for p,_ in levels])
        def y(p):return 525-(p-lo)/(hi-lo)*262
        for k in range(5):
            val=lo+(hi-lo)*k/4
            draw.line((a,y(val),b,y(val)),fill='#d9e0e4')
            text(a-6,y(val),f'{val:.5f}' if val<.01 else f'{val:.3f}',13,'rm')
        for k,(price,_) in enumerate(levels):
            draw.line((a,y(price),b,y(price)),fill=colors[k],width=2)
        for k,r in enumerate(bars):
            x=a+(k+.5)*(b-a)/len(bars)
            col='#07775e' if r['close']>=r['open'] else '#bb4450'
            tick=min(7,.38*(b-a)/len(bars))
            draw.line((x,y(r['low']),x,y(r['high'])),fill=col,width=2)
            draw.line((x-tick,y(r['open']),x,y(r['open'])),fill=col,width=2)
            draw.line((x,y(r['close']),x+tick,y(r['close'])),fill=col,width=2)
            day=r['open_time'][:10]
            if day in marks:
                side=marks[day]
                pos=y(r[side])
                draw.ellipse((x-4,pos-4,x+4,pos+4),outline='#30264b',width=2)
                text(x,558 if side=='low' else 230,date.fromisoformat(day).strftime('%d.%m'),14,'ma')
        text(a,604,date.fromisoformat(start).strftime('%d.%m.%Y'),16)
        text(b,604,date.fromisoformat(end).strftime('%d.%m.%Y'),16,'ra')
    text(36,664,'Кружком отмечены сравниваемые экстремумы. Показана только история до закрытия указанной дневки.',18)
    image.save(HERE/(filename or f'case_{sid}_D1.png'))


if __name__=='__main__':
    draw_case(198,[(.2681,'0,2681 — минимум 31 января; линия на исходном графике около этой цены.')],
        [('2026-01-15','2026-02-12','До ложного пробоя 19 февраля',{'2026-01-31':'low'}),
         ('2026-02-01','2026-02-19','Возвращение цены к линии',{'2026-02-19':'low'})])
    draw_case(218,[(.003952,'0,003952 — минимум 21 ноября 2025, совпадает с синей линией в пределах точности рисунка.'),
                   (.003984,'0,003984 — минимум 2 декабря 2025, рабочая линия робота.')],
        [('2025-11-12','2025-12-10','Ноябрь и декабрь 2025',{'2025-11-21':'low','2025-12-02':'low'}),
         ('2026-04-15','2026-05-14','Последние дни перед разбором',{'2026-05-13':'low','2026-04-26':'high'})])
    report=HERE/'early_contacts.json'
    if report.exists():
        reference=next(r for r in read(report)['rows'] if r['scenario']==198)
        draw_case(198,[(.2681,'Оба минимума равны 0,2681 на одном контракте Bybit ADAUSDT.')],
            [('2023-06-02','2023-06-28','13 июня 2023',{'2023-06-13':'low'}),
             ('2026-01-20','2026-02-10','31 января 2026',{'2026-01-31':'low'})],
            earlier=HERE/reference['cache_file'],filename='case_198_2023_and_2026.png')
