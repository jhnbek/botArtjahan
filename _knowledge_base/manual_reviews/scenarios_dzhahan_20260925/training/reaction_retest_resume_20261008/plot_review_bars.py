"""OHLC bars from verified history for the pending reaction-timing question."""
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from PIL import Image, ImageDraw, ImageFont
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.train_market_scenario_models import load_prepared_cases

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION)[0]}
    im=Image.new('RGB',(1800,1190),'white');draw=ImageDraw.Draw(im)
    font_path='C:/Windows/Fonts/arial.ttf'
    font=lambda size:ImageFont.truetype(font_path,size)
    draw.text((55,22),'Первое закрытие над уровнем → возврат под → повторное закрытие над',fill='#24364b',font=font(29))
    sources={};records=[]
    for panel,(sid,hours,date) in enumerate([(185,3,'16 марта 2026'),(307,6,'20 апреля 2025')]):
        c=cases[sid];permission=c['signal_d1_open_time_ms']+DAY
        h=load_case_history(COLLECTION,c,'hourly')
        source=COLLECTION/c['source_hourly_cache'];assert sha(source)==c['source_hourly_cache_sha256']
        sources[source.relative_to(ROOT).as_posix()]=sha(source)
        bars=[b for b in h if permission<=b['open_time_ms'] and b['close_time_ms']<=permission+hours*HOUR]
        assert len(bars)==hours
        top=110+panel*530;bottom=top+360;left=140;right=1720
        low=min(b['low'] for b in bars);high=max(b['high'] for b in bars);pad=(high-low)*.16
        low-=pad;high+=pad
        y=lambda value:bottom-(value-low)/(high-low)*(bottom-top)
        x=lambda i:left+(i+.5)/hours*(right-left)
        draw.text((55,top-48),f"№{sid} · {c['market_symbol']} · {date} · H1, UTC",fill='#24364b',font=font(28))
        for j in range(6):
            price=low+(high-low)*j/5;yy=y(price)
            draw.line((left,yy,right,yy),fill='#e6e9ed',width=1)
            text=f'{price:.5f}' if sid==185 else f'{price:.2f}'
            draw.text((20,yy-12),text,fill='#667586',font=font(22))
        draw.line((left,y(c['level']),right,y(c['level'])),fill='#275fb7',width=3)
        label=f"Уровень {c['level']:.6f}"
        draw.text((left+5,y(c['level'])-30),label,fill='#275fb7',font=font(22))
        for i,b in enumerate(bars):
            color='#16806a' if b['close']>=b['open'] else '#bc4848'
            xx=x(i)
            draw.line((xx,y(b['low']),xx,y(b['high'])),fill=color,width=5)
            draw.line((xx-24,y(b['open']),xx,y(b['open'])),fill=color,width=5)
            draw.line((xx,y(b['close']),xx+24,y(b['close'])),fill=color,width=5)
            draw.text((xx-72,bottom+15),f'{i:02}:00–{i+1:02}:00',fill='#35475b',font=font(21))
            if (sid==185) or i>=3:
                fmt=f"{b['close']:.5f}" if sid==185 else f"{b['close']:.2f}"
                draw.text((xx-68,bottom+49),f'Close {fmt}',fill=color,font=font(20))
        draw.text((left,bottom+90),'Засечка слева — открытие, справа — закрытие. Синим показан рабочий уровень.',fill='#536477',font=font(21))
        records.append(dict(scenario_id=sid,level=c['level'],bars=bars,
            chart_only_not_new_entry_supervision=True))
    im.save(OUT/'reaction_185_307_bars.png')
    (OUT/'chart_sources.json').write_text(json.dumps(dict(source_sha256=sources,
        rows=records,image_sha256=sha(OUT/'reaction_185_307_bars.png'),script_sha256=sha(Path(__file__))),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Saved reaction_185_307_bars.png')

if __name__=='__main__':main()
