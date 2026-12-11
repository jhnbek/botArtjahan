"""Actual saved D1 OHLC bars for an unreviewed63770 group; no detector execution."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import math
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
BASE=T/'foundation_quality_20261027/result'
COVERAGE=T/'bar_quality_review_20261027/coverage_review/review.json'
CONSENSUS=ROOT/'_knowledge_base/manual_reviews/price_consensus_20260923/review.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
date=lambda b:datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()

def save(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def find_id(x,wanted):
    found=[]
    if isinstance(x,dict):
        if x.get('id')==wanted:found.append(x)
        for v in x.values():found.extend(find_id(v,wanted))
    elif isinstance(x,list):
        for v in x:found.extend(find_id(v,wanted))
    return found

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    snapshot=read(BASE/'snapshot.json');rows=read(MARKET)['bars'][:snapshot['closed_D1_count']]
    raw=next(r for r in read(BASE/'preselection.json') if r['price']==63770.0)
    coverage=next(r for r in read(COVERAGE)['working_rows'] if r['price']==63770.0)
    global_origin=next(i for i,b in enumerate(rows) if date(b)==raw['bsu_time'][:10])
    offset=global_origin-raw['bsu_index']
    contacts=[]
    for event in raw['structure']['events']:
        if event.get('confirms_level') and not event.get('entry_context_only'):
            i=event['index']+offset;b=rows[i]
            assert date(b)==event['time'][:10]
            assert b['high' if event['kind']=='H' else 'low']==event['price']
            contacts.append(dict(date_UTC=date(b),full_bar_ordinal=i,native_local_index=event['index'],
                kind=event['kind'],observed_price=event['price'],native_role=event['role'],
                known_full_bar_ordinal=event['known_index']+offset,
                role_scope='native ordinary contact, not author approval or exact touch claim',OHLC=b))
    by_date={c['date_UTC']:c for c in contacts}
    windows=[('2026-02-15','2026-03-05','Февраль — март 2026: исторические минимумы около линии'),
             ('2026-07-01','2026-08-20','Июль — август 2026: колебания вокруг линии и максимум 2 августа')]
    channel=find_id(read(CONSENSUS),'C09')[0]
    assert channel['lower']==62240 and channel['upper']==65770
    image=Image.new('RGB',(2300,1630),'white');draw=ImageDraw.Draw(image);fonts={}

    def text(x,y,s,size=23,color='#253346',bold=False):
        key=(size,bold)
        if key not in fonts:fonts[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
        draw.text((round(x),round(y)),s,font=fonts[key],fill=color)

    def line(points,color='#dfe4eb',width=1):
        draw.line([(round(x),round(y)) for x,y in points],fill=color,width=width)

    def label(x,y,s,color='#2457b8',size=23):
        key=(size,True)
        if key not in fonts:fonts[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size)
        box=draw.textbbox((0,0),s,font=fonts[key]);width=box[2]-box[0]
        draw.rectangle((round(x-5),round(y-2),round(x+width+5),round(y+size+8)),fill='white')
        text(x,y,s,size,color,True)

    text(80,25,'BTCUSDT · Bybit linear · D1 · UTC',36,bold=True)
    text(80,76,'Группа около 63 770: 23 февраля и 2 августа 2026',32,bold=True)
    text(80,122,'Синяя — линия робота; серые — авторские границы июльско-августовского канала 62 240 / 65 770.',25)
    panels=[]
    for panel,(start,end,title) in enumerate(windows):
        bars=[b for b in rows if start<=date(b)<=end]
        panels.append(dict(start=start,end=end,bars=bars))
        left,right,top,bottom=155,2170,240+panel*590,700+panel*590
        low=min([62240]+[b['low'] for b in bars]);high=max([65770]+[b['high'] for b in bars])
        margin=(high-low)*.13;low-=margin;high+=margin
        xx=lambda i:left+(right-left)*(i+.5)/len(bars)
        yy=lambda p:bottom-(p-low)/(high-low)*(bottom-top)
        text(80,top-54,title,28,bold=True)
        for value in range(math.ceil(low/2000)*2000,math.floor(high/2000)*2000+1,2000):
            line([(left,yy(value)),(right,yy(value))]);text(40,yy(value)-12,f'{value:,}'.replace(',',' '),22,'#65758a')
        for i,b in enumerate(bars):
            if date(b) in by_date:
                x=xx(i);width=(right-left)/len(bars)*.65
                shade='#fff0ce' if date(b) in ('2026-02-23','2026-08-02') else '#eef4ff'
                draw.rectangle((round(x-width/2),top,round(x+width/2),bottom),fill=shade)
        for value,name,color in [(62240,'62 240','#7b8796'),(65770,'65 770','#7b8796'),(63770,'63 770','#2457b8')]:
            for x in range(left,right,24):line([(x,yy(value)),(min(x+14,right),yy(value))],color,2)
            label(right+12,yy(value)-13,name,color,23)
        for i,b in enumerate(bars):
            x=xx(i);tick=min(18,(right-left)/len(bars)*.25)
            color='#20775f' if b['close']>=b['open'] else '#bd3d3a'
            line([(x,yy(b['low'])),(x,yy(b['high']))],color,3)
            line([(x-tick,yy(b['open'])),(x,yy(b['open']))],color,3)
            line([(x,yy(b['close'])),(x+tick,yy(b['close']))],color,3)
            key=date(b)
            if key in by_date:
                c=by_date[key];y=yy(c['observed_price'])
                draw.ellipse((x-6,y-6,x+6,y+6),fill='white',outline='#2457b8',width=3)
                main=key in ('2026-02-23','2026-08-02')
                day=datetime.fromisoformat(key).strftime('%d.%m')
                suffix=(f" · {'Low' if c['kind']=='L' else 'High'} {c['observed_price']:g}" if main else '')
                ty=y+(42 if c['kind']=='L' else -63)
                shift={'2026-02-25':70,'2026-07-11':15,'2026-07-18':0,'2026-08-02':-50}.get(key,-40)
                if key=='2026-02-25':ty+=36
                if key=='2026-07-11':ty+=30
                line([(x,y+8 if c['kind']=='L' else y-8),(x+shift,ty if c['kind']=='L' else ty+25)],'#718096',2)
                label(x+shift,ty,day+suffix,size=23 if main else 21)
        for i in range(0,len(bars),5):text(xx(i)-30,bottom+16,datetime.fromisoformat(date(bars[i])).strftime('%d.%m'),21,'#65758a')
    text(80,1390,'Кружки — обычные контакты в профиле робота; они не означают авторского одобрения.',25)
    text(80,1434,'23.02: Low 63 833. 02.08: High 63 770. Проверяется группа, а не обязательный единственный БСУ.',25)
    text(80,1478,'Границы 62 240 / 65 770 служат контекстом; нахождение между ними само по себе не является отказом.',24)
    text(80,1522,'OHLC: вертикаль High–Low; штрих слева Open, справа Close. Только реальные сохранённые бары.',24)
    png=OUT/'BTC_63770_group_OHLC.png';image.save(png)
    visible=[c for c in contacts if any(a<=c['date_UTC']<=b for a,b,_ in windows)]
    checks={
        'market_closed_701':len(rows)==701,
        'all_drawn_bars_closed':all(b['open_time_ms']+86400000<=snapshot['as_of_ms'] for p in panels for b in p['bars']),
        'exact_high_Aug2':rows[global_origin]['high']==63770 and date(rows[global_origin])=='2026-08-02',
        'exact_low_Feb23':by_date['2026-02-23']['observed_price']==63833 and by_date['2026-02-23']['kind']=='L',
        'local_global_offset_152':offset==152,
        'all_native_ordinary_contacts_visible':len(visible)==len(contacts)==6,
        'coverage_unlabelled_group':coverage['coverage_class']=='genuinely_unlabelled_working_group',
        'coverage_origin_identity_matches':coverage['technical_price_endpoint']['global_ordinal']==global_origin,
        'author_channel_boundaries_exact':channel['lower']==62240 and channel['upper']==65770,
        'not_author_single_strong_BSU':coverage['native_evidence_not_author_approval']['original_foundation_valid'] is False,
    }
    assert all(checks.values()),checks
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in [MARKET,BASE/'snapshot.json',BASE/'preselection.json',COVERAGE,CONSENSUS,Path(__file__)]}
    save('source.json',dict(schema='real_OHLC_63770_group_question_chart_v1',all_checks_passed=True,checks=checks,
        chart_type='OHLC_bars_not_candles',chart_sha256=sha(png),symbol='BTCUSDT',exchange='bybit',market='linear',interval='1d',timezone='UTC',
        quote=63770.0,windows=panels,all_native_ordinary_contacts=contacts,annotated_contacts=visible,
        native_evidence=coverage['native_evidence_not_author_approval'],author_channel=channel,
        native_origin_is_technical_coordinate_not_author_single_BSU=True,
        author_approval_or_rejection_created=False,source_hashes=hashes))
    save('queue.json',dict(schema='unasked_63770_group_review_v1',status='NOT_ASKED',price=63770.0,
        chart=png.relative_to(ROOT).as_posix(),source_json=(OUT/'source.json').relative_to(ROOT).as_posix(),
        proposed_question='По линии около 63 770 робот объединяет минимум 23 февраля 2026 (63 833) и максимум 2 августа (63 770), а также отмеченные на графике касания. Вы оставили бы эту группу как рабочий уровень? Если нет, какие бары или свойства участка показывают причину отказа?',
        author_working_label=None,author_existence_label=None,automatic_question_sent=False,
        no_labels_transferred_from_63869_5_or_64250=True,
        source_hashes={**hashes,png.relative_to(ROOT).as_posix():sha(png),(OUT/'source.json').relative_to(ROOT).as_posix():sha(OUT/'source.json')}))
    print(json.dumps(dict(chart=str(png),all_checks_passed=True,checks=len(checks),contacts=len(visible),status='NOT_ASKED'),ensure_ascii=False))

if __name__=='__main__':main()
