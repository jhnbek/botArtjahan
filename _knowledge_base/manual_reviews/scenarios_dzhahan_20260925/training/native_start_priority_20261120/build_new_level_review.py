"""Real OHLC bars for two newly selected lines; no author label inferred."""
from PIL import Image, ImageDraw, ImageFont
from common import *


def main():
    out=OUT/'new_level_review'
    assert not (OUT/'completion_report.json').exists()
    market=read(MARKET)['bars']
    snapshot=read(OUT/'public_result/snapshot.json')
    regular=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
    title=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',29)
    configs=[
        (115750.0, [('2025-07-01','2025-08-28'),('2025-09-01','2025-10-30')],
         [(115750.0,'Робот: 115 750 — минимум 15.07.2025','#2864dc'),
          (117896.7,'117 896,7 — подтверждённый основной','#248444'),
          (114710.0,'114 710 — условный локальный','#af6f10')],
         ['2025-07-15','2025-07-30','2025-08-08','2025-08-24','2025-09-21','2025-10-12','2025-10-26']),
        (90597.0, [('2025-11-20','2025-12-31'),('2026-01-01','2026-01-31')],
         [(90597.0,'Робот: 90 597 — максимум 28.01.2026','#2864dc'),
          (88560.1,'88 560,1 — выбранный автором','#248444'),
          (94000.0,'94 000 — соседний рабочий','#af6f10')],
         ['2025-12-13','2025-12-22','2026-01-10','2026-01-28']),
    ]
    summaries=[]
    for price,windows,levels,marks in configs:
        row=next(r for r in snapshot['selection_audit'] if r['price']==price)
        canvas=Image.new('RGB',(1900,1320),'#f8fafc')
        draw=ImageDraw.Draw(canvas)
        draw.text((65,25),f'BTC / D1 / UTC. Новая линия робота: {price:,.0f}'.replace(',',' '),font=title,fill='#243248')
        for n,(_,label,color) in enumerate(levels):
            draw.text((65+n*590,75),label,font=regular,fill=color)
        observed=[]
        for panel,(start,end) in enumerate(windows):
            bars=[b for b in market if start<=b['open_time'][:10]<=end]
            left,right,top,bottom=85,1780,170+panel*550,620+panel*550
            lower=min(min(b['low'] for b in bars),min(v[0] for v in levels))
            upper=max(max(b['high'] for b in bars),max(v[0] for v in levels))
            margin=(upper-lower)*.12
            lo,hi=lower-margin,upper+margin
            x=lambda n:left+(n+.5)*(right-left)/len(bars)
            y=lambda v:bottom-(v-lo)/(hi-lo)*(bottom-top)
            draw.text((left,top-38),f'{start} — {end}',font=regular,fill='#243248')
            draw.rectangle((left,top,right,bottom),fill='white',outline='#cad2de')
            for tick in range(6):
                value=lo+(hi-lo)*tick/5;yy=y(value)
                draw.line((left,yy,right,yy),fill='#e2e6ec',width=1)
                draw.text((right+8,yy-10),f'{value:,.0f}'.replace(',',' '),font=small,fill='#4b566a')
            for level,_,color in levels:
                draw.line((left,y(level),right,y(level)),fill=color,width=2)
            for i,b in enumerate(bars):
                xx=x(i)
                color='#16734c' if b['close']>=b['open'] else '#b23a3a'
                width=min(7,(right-left)/len(bars)*.28)
                draw.line((xx,y(b['low']),xx,y(b['high'])),fill=color,width=2)
                draw.line((xx-width,y(b['open']),xx,y(b['open'])),fill=color,width=2)
                draw.line((xx,y(b['close']),xx+width,y(b['close'])),fill=color,width=2)
                if i%4==0 or i==len(bars)-1:
                    draw.text((xx,bottom+14),b['open_time'][8:10]+'.'+b['open_time'][5:7],anchor='mt',font=small,fill='#4b566a')
                if b['open_time'][:10] in marks:
                    low_contact=price==115750 and b['open_time'][:10] in ('2025-07-15','2025-07-30','2025-08-08')
                    point=b['low'] if low_contact else b['high']
                    yy=y(point)
                    draw.ellipse((xx-4,yy-4,xx+4,yy+4),fill='white',outline='#202020',width=2)
                    draw.text((xx,yy+11 if low_contact else yy-25),b['open_time'][8:10]+'.'+b['open_time'][5:7],anchor='mt',font=small,fill='#202020')
                    observed.append({k:b[k] for k in ('open_time','open','high','low','close')})
        draw.text((65,1240),'Реальные OHLC-бары: открытие слева, закрытие справа. Отмеченные даты — наблюдения, не оценка прибыльности ТВХ.',font=regular,fill='#243248')
        status=('Сопоставлена с ранее отвергнутой группой 115 738,1. Причину отказа повторно не спрашиваем.'
                if price==115750 else 'Новая линия ещё не получила авторской оценки. Остальные линии показаны для сравнения.')
        draw.text((65,1280),status,font=regular,fill='#243248')
        path=out/f'BTC_{int(price)}_OHLC.png';path.parent.mkdir(parents=True,exist_ok=True)
        canvas.save(path)
        ev=row['independent_strength']['touch_entry_evidence']
        summaries.append(dict(price=price,bsu_time=row['bsu_time'],bsu_index=row['bsu_index'],
            kind=row['independent_strength']['profile']['kind'],decision=row['decision'],
            score=row['strength_score'],contacts=ev['ordinary_contact_count'],LP_patterns=ev['LP_pattern_count'],
            author_status='same_group_as_historical_rejection_requires_algorithm_fix' if price==115750 else 'unreviewed',profitable_trades_proved=False,
            historical_entry_availability_proved=False,chart=rel(path),annotated_bars=observed))
    sources=[MARKET,OUT/'public_result/snapshot.json',BASE/'source_preferences_v41.json',Path(__file__)]
    save(out/'data.json',dict(new_lines=summaries,source_hashes={rel(p):sha(p) for p in sources}))
    print('Created two real OHLC comparisons; new lines remain unreviewed.')


if __name__=='__main__':main()
