"""Read-only source audit and real OHLC charts; no ranking or labels changed."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, subprocess
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MARKET = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
ACTIVE = T/'J0242_quality_20261125'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def rel(p): return p.relative_to(ROOT).as_posix()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name, obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

OUT.mkdir(parents=True,exist_ok=True)
sources = [MARKET]
bars=read(MARKET)['bars']
audit_records={}
for period in ('2026-01-14','current'):
    path=ACTIVE/'replays'/period/'selection_audit.json'
    sources.append(path)
    rows=read(path)
    audit_records[period]={str(price):next(r for r in rows if r['price']==price) for price in (108455.1,107432.6)}
save('active_records.json',audit_records)

patterns=[
    ('exact_and_group_prices',r'(?<![\d\w])108[ ,\x{202f}]?(?:455|421|429)(?:[.,]\d)?(?![\d\w])'),
    ('dated_primary_phrases',r'(?<!\d)3 июля 2025|17 декабря 2024'),
]
search_roots=[ROOT/'knowledge',ROOT/'_knowledge_base/user_level_feedback.jsonl',T]
searches=[]
for name,pattern in patterns:
    args=['rg','-n','--pcre2','--glob','*.md','--glob','*preferences*.json','--glob','*journal*.json*','--glob','*registry*.json*','--glob','*question*.json*','--glob','*feedback*.jsonl','--glob','*inventory*.json','--glob','!J0240_J0236_source_roles_20261127/**',pattern]+[str(p) for p in search_roots]
    done=subprocess.run(args,cwd=ROOT,capture_output=True,encoding='utf-8')
    # Exclude this live review, generated after the source search began.
    lines=[s for s in done.stdout.splitlines() if 'J0240_J0236_source_roles_20261127' not in s]
    searches.append({'id':name,'pattern':pattern,'paths':[rel(p) for p in search_roots],'globs':['*.md','*preferences*.json','*journal*.json*','*registry*.json*','*question*.json*','*feedback*.jsonl','*inventory*.json'],'returncode':done.returncode,'matches':lines,'stderr':done.stderr})
save('source_search.json',searches)

primary=[
('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',39,87,'Историческая встречаемость, зеркало и дополнительные касания усиливают уровень; нет основания автоматически удалить старую реакцию.'),
('knowledge/catalog/lectures/5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515/source_unit-0001.md',489,521,'Оцениваются общий контекст, остановка и начало движения; одного подсчёта касаний недостаточно.'),
('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,645,'Излом отличается от небольшой локальной остановки последующим движением в другую сторону.'),
]
excerpts=[]
for path,start,end,interpretation in primary:
    p=ROOT/path;sources.append(p)
    lines=p.read_text(encoding='utf-8-sig').splitlines()
    excerpts.append({'path':path,'line_start':start,'line_end':end,'sha256':sha(p),'excerpt':'\n'.join(lines[start-1:end]),'scope_interpretation':interpretation})
save('primary_excerpts.json',excerpts)

windows=[
('2024-12-08','2025-01-04','Декабрь 2024: ранний максимум, который усиливает группу робота',{'2024-12-17':('high','17.12.2024 H = 108 421,6')}),
('2025-06-25','2025-07-14','Июнь — июль 2025: точная опора робота и соседние бары',{'2025-07-03':('low','03.07.2025 L = 108 455,1'),'2025-07-05':('high','05.07 H = 108 429,2'),'2025-07-07':('low','07.07 L = 107 449,6')}),
('2025-08-20','2025-09-19','Август — сентябрь 2025: авторский уровень 29 августа',{'2025-08-29':('low','29.08.2025 L = 107 432,6'),'2025-08-30':('low','30.08')}),
('2025-09-20','2025-10-10','Сентябрь — октябрь 2025: поздние возвраты',{'2025-09-25':('low','25.09'),'2025-09-26':('low','26.09'),'2025-10-10':('low','10.10')}),
]
W,H=2200,2300
img=Image.new('RGB',(W,H),'white'); draw=ImageDraw.Draw(img)
font_path='C:/Windows/Fonts/arial.ttf'
font=lambda size:ImageFont.truetype(font_path,size)
blue='#2668b2'; amber='#ad6717'
draw.text((85,20),'BTCUSDT · Bybit linear · реальные дневные OHLC-бары · UTC',font=font(30),fill='#111827')
draw.text((85,62),'Сравнение цен, не готовая оценка силы. Линии показаны и до даты их обнаружения.',font=font(22),fill='#4b5563')
draw.text((85,97),'OHLC-бар: штрих слева — открытие, справа — закрытие; вертикаль — High–Low.',font=font(22),fill='#4b5563')
plotted=[]
for n,(start,end,title,annotations) in enumerate(windows):
    selected=[dict(full_index=i,**b) for i,b in enumerate(bars) if start<=b['open_time'][:10]<=end]
    top=150+n*530; left=135; right=W-45; bottom=top+425
    ymin=min(min(b['low'] for b in selected),107432.6); ymax=max(max(b['high'] for b in selected),108455.1)
    pad=(ymax-ymin)*.15; ymin-=pad;ymax+=pad
    y=lambda value:bottom-(value-ymin)/(ymax-ymin)*(bottom-top-35)
    x=lambda i:left+(right-left)*(i+.5)/len(selected)
    draw.text((left,top),title,font=font(24),fill='#111827')
    for k in range(6):
        value=ymin+(ymax-ymin)*k/5; yy=y(value)
        draw.line((left,yy,right,yy),fill='#e5e7eb',width=1)
        draw.text((10,yy-10),f'{value:,.0f}'.replace(',',' '),font=font(18),fill='#4b5563')
    for value,color,label in [(108455.1,amber,'Робот 108 455,1'),(107432.6,blue,'Автор 107 432,6')]:
        yy=y(value);draw.line((left,yy,right,yy),fill=color,width=3)
        draw.rectangle((right-220,yy-26,right,yy-2),fill='white')
        draw.text((right-215,yy-25),label,font=font(19),fill=color)
    for i,b in enumerate(selected):
        xx=x(i); color='#16836a' if b['close']>=b['open'] else '#b84342'
        tick=min(9,(right-left)/len(selected)*.25)
        draw.line((xx,y(b['low']),xx,y(b['high'])),fill=color,width=3)
        draw.line((xx-tick,y(b['open']),xx,y(b['open'])),fill=color,width=3)
        draw.line((xx,y(b['close']),xx+tick,y(b['close'])),fill=color,width=3)
        day=b['open_time'][:10]
        if i%3==0 or i==len(selected)-1:
            date=datetime.fromisoformat(day).strftime('%d.%m.%Y')
            draw.text((xx-46,bottom+12),date,font=font(16),fill='#4b5563')
        if day in annotations:
            kind,label=annotations[day]; yy=y(b[kind])
            offset=40 if kind=='low' else -55
            if day=='2025-08-30':offset=-45
            if day=='2025-09-26':offset=-65
            tx=max(left,min(xx-90,right-290)); ty=yy+offset
            box=draw.textbbox((tx,ty),label,font=font(18))
            draw.rectangle((box[0]-3,box[1]-2,box[2]+3,box[3]+2),fill='white')
            draw.line((xx,yy,tx+50,ty+(0 if offset>0 else 22)),fill='#475569',width=1)
            draw.ellipse((xx-4,yy-4,xx+4,yy+4),fill='#111827')
            draw.text((tx,ty),label,font=font(18),fill='#111827')
    plotted.append({'start':start,'end':end,'bars':selected})
img.save(OUT/'BTC_108455_vs_107432_OHLC.png')
save('plotted_bars.json',plotted)

compact=[]
for period,rows in audit_records.items():
    for key,r in rows.items():
        own=r['independent_strength'];ev=own['touch_entry_evidence']
        episodes=[]
        for ep in r['reaction_episodes']:
            e=dict(ep)
            e['start_date']=bars[ep['index']]['open_time'][:10]
            e['end_date']=bars[ep['end_index']]['open_time'][:10]
            episodes.append(e)
        compact.append({'period':period,'price':r['price'],'origin':r['bsu_time'],'decision':r['decision'],'reasons':r['reasons'],'strength_score':r['strength_score'],'native_score':r['native_admission_strength_score'],'ordinary_contact_count_own':ev['ordinary_contact_count'],'LP_count_own':ev['LP_pattern_count'],'origin_reactions':own['profile'].get('origin_reactions'),'reaction_episodes_native':episodes,'stronger_price':r.get('stronger_price'),'gap_percent':r.get('gap_percent'),'representative_price':r.get('representative_price')})
save('comparison.json',compact)
save('source_hashes.json',{rel(p):sha(p) for p in sources})
print(json.dumps({'search_matches':{r['id']:len(r['matches']) for r in searches},'chart':rel(OUT/'BTC_108455_vs_107432_OHLC.png'),'sources':len(sources)},ensure_ascii=False))
