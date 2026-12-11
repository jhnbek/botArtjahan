"""Real frozen OHLC bars: diagnostic context, no scenario/trade or causal label."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
EXPECTED='93a3205ca33754c421b1a9913f1fff542b9b8d204d46a863d2375334554d6a45'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))

def main():
    assert sha(MARKET)==EXPECTED
    data=read(MARKET);bars=data['bars']; by_date={b['open_time'][:10]:b for b in bars}
    # Search actual direct-source fields, not OHLC dates or generated summaries.
    source_pattern=re.compile(r'(?<!\d)26\s*октябр|2025-10-26|26[./]10[./]2025|(?<!\d)115\s?583|(?<!\d)(?:4|04)\s*ноябр',re.I)
    files=subprocess.run(['rg','--files',str(T)],check=True,capture_output=True,text=True,encoding='utf-8').stdout.splitlines()
    searched=[];hits=[]
    fields={'verbatim','exact_text','quote','exact_user_answer','author_quote','user_message','exact_author_text','answer'}
    def quotes(value, pointer=''):
        if isinstance(value,dict):
            for k,v in value.items():
                here=pointer+'/'+k
                if k in fields and isinstance(v,str):yield here,v
                elif isinstance(v,(dict,list)):yield from quotes(v,here)
        elif isinstance(value,list):
            for i,v in enumerate(value):yield from quotes(v,pointer+'/'+str(i))
    for name in files:
        p=Path(name)
        if (p.suffix!='.json' or not any(w in p.name.lower() for w in ['author','reply','instruction','answer'])
            or p.stat().st_size>300000 or any(w in p.parts for w in ['source_checkpoint','candidate','public_result'])):continue
        try:obj=read(p)
        except (ValueError,UnicodeError):continue
        found=list(quotes(obj))
        if not found:continue
        searched.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'direct_quote_fields':len(found)})
        for pointer,text in found:
            if source_pattern.search(text):hits.append({'path':p.relative_to(ROOT).as_posix(),'json_pointer':pointer,'text':text})
    journal_path=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    journal=[json.loads(x) for x in journal_path.read_text(encoding='utf-8-sig').splitlines()]
    journal_hits=[{'row':i+1,'note':r.get('note')} for i,r in enumerate(journal) if source_pattern.search(r.get('note',''))]
    J=journal[241]
    technical_lines=[
        {'price':115749.0,'bar':'2025-10-12','color':'#1764b1','label':'115 749 — максимум 12.10'},
        {'price':117896.7,'bar':'2025-07-10','color':'#d98300','label':'117 896,7 — максимум 10.07'},
        {'price':123742.2,'bar':'2025-08-13','color':'#96509d','label':'123 742,2 — максимум 13.08'},
        {'price':125849.7,'bar':'2025-10-05','color':'#434a54','label':'125 849,7 — максимум 05.10'},
    ]
    for line in technical_lines:
        assert by_date[line['bar']]['high']==line['price']
        line['drawing_start_UTC']=(dt(by_date[line['bar']]['open_time'])+timedelta(days=1)).isoformat()
        line['historical_admission_claimed']=False
    # Pillow is already installed in this environment; no network/package change.
    image=Image.new('RGB',(2700,1680),'white');draw=ImageDraw.Draw(image)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
    normal=font(22);small=font(19);title_font=font(30)
    draw.text((120,30),'BTCUSDT · Bybit Linear · D1 · реальные OHLC-бары · даты UTC',font=font(36),fill='#20252a')
    for n,line in enumerate(technical_lines):
        x=120+(n%2)*1150;y=90+(n//2)*38
        draw.line((x,y+12,x+70,y+12),fill=line['color'],width=3)
        draw.text((x+85,y),line['label'],font=normal,fill=line['color'])
    end=dt('2025-11-10T00:00:00Z')
    panels=[]
    for number,(start,title) in enumerate(zip(['2025-07-01','2025-09-20'],[
        'Общий контекст: 1 июля — 10 ноября 2025',
        'Подробно: 20 сентября — 10 ноября 2025. Выделено 26 октября — 4 ноября'])):
        left,right=145,2580;top,bottom=(210,680) if number==0 else (830,1490)
        draw.text((left,top-48),title,font=title_font,fill='#20252a')
        selected=[b for b in bars if start<=b['open_time'][:10]<='2025-11-10']
        t0=dt(start+'T00:00:00Z')-timedelta(days=1);t1=end+timedelta(days=2)
        low=min(b['low'] for b in selected)-1700;high=max(b['high'] for b in selected)+2200
        X=lambda t,left=left,right=right,t0=t0,t1=t1:left+(t-t0).total_seconds()/(t1-t0).total_seconds()*(right-left)
        Y=lambda price,top=top,bottom=bottom,low=low,high=high:bottom-(price-low)/(high-low)*(bottom-top)
        draw.rectangle((X(dt('2025-10-26T00:00:00Z')),top,X(dt('2025-11-05T00:00:00Z')),bottom),fill='#fff5db')
        for yval in range(int(low//5000+1)*5000,int(high),5000):
            yy=Y(yval);draw.line((left,yy,right,yy),fill='#dce1e5',width=1)
            draw.text((left-112,yy-12),f'{yval:,}'.replace(',',' '),font=small,fill='#56606a')
        day=dt(start+'T00:00:00Z');step=timedelta(days=10 if number==0 else 3)
        while day<=end:
            xx=X(day);draw.line((xx,top,xx,bottom),fill='#e5e8eb',width=1)
            draw.text((xx-26,bottom+12),day.strftime('%d.%m'),font=small,fill='#56606a');day+=step
        draw.rectangle((left,top,right,bottom),outline='#aab3bc',width=1)
        for line in technical_lines:
            x0=X(max(dt(line['drawing_start_UTC']),dt(start+'T00:00:00Z')));x1=X(end+timedelta(days=1));yy=Y(line['price'])
            for xx in range(round(x0),round(x1),18):draw.line((xx,yy,min(xx+11,x1),yy),fill=line['color'],width=2)
        for b in selected:
            x=X(dt(b['open_time']));color='#23845f' if b['close']>=b['open'] else '#bc4244'
            tick=(right-left)/(t1-t0).days*.23
            draw.line((x,Y(b['low']),x,Y(b['high'])),fill=color,width=2 if number==0 else 3)
            draw.line((x-tick,Y(b['open']),x,Y(b['open'])),fill=color,width=3)
            draw.line((x,Y(b['close']),x+tick,Y(b['close'])),fill=color,width=3)
        panels.append((X,Y))
    def annotate(panel,date,field,label,offset):
        X,Y=panels[panel];b=by_date[date];x,y=X(dt(b['open_time'])),Y(b[field]);tx,ty=x+offset[0],y+offset[1]
        bb=draw.textbbox((tx,ty),label,font=small);box=(bb[0]-8,bb[1]-6,bb[2]+8,bb[3]+6)
        draw.line((x,y,(box[0]+box[2])/2,(box[1]+box[3])/2),fill='#606970',width=2)
        draw.ellipse((x-4,y-4,x+4,y+4),fill='#333333')
        draw.rectangle(box,fill='white',outline='#b5bdc4');draw.text((tx,ty),label,font=small,fill='#30363c')
    annotate(0,'2025-08-13','high','13.08: 123 742,2',(-105,-40))
    annotate(0,'2025-10-05','high','05.10: 125 849,7',(-85,-40))
    for date,field,label,offset in [
        ('2025-10-05','high','05.10: максимум 125 849,7',(-180,-32)),
        ('2025-10-12','high','12.10: максимум 115 749',(-120,96)),
        ('2025-10-26','high','26.10: максимум 115 583',(-305,-100)),
        ('2025-10-27','high','27.10: 116 373,3',(70,-62)),
        ('2025-11-04','low','04.11: минимум 98 888,1',(-195,48))]:annotate(1,date,field,label,offset)
    draw.text((120,1570),'Бар: вертикаль = минимум–максимум; штрих слева = открытие; справа = закрытие. Зеленый: закрытие выше открытия.',font=normal,fill='#30363c')
    draw.text((120,1610),'Линии показаны после закрытия указанного бара. Это геометрия, а не доказательство допуска уровня или причины движения.',font=normal,fill='#30363c')
    image.save(OUT/'chart.png')
    dates=['2025-08-13','2025-10-05','2025-10-12','2025-10-25','2025-10-26','2025-10-27','2025-10-28','2025-11-04']
    facts={
        'schema':'J0242_Oct26_real_OHLC_diagnostic_v1','market_source':MARKET.relative_to(ROOT).as_posix(),'market_sha256':EXPECTED,
        'chart_sha256':sha(OUT/'chart.png'),'script_sha256':sha(Path(__file__)),
        'exact_author_reaction_explanation_found':False,
        'search_scope':'Direct quote fields in bounded saved author/reply/instruction/answer JSON plus all journal notes; focused KB/source review from this stage. No claim that every historical conversation archive has been exhausted.',
        'searched_source_files':searched,'possible_text_hits':hits,'journal_note_hits':journal_hits,
        'journal_sha256':sha(journal_path),
        'known_source_fact':{'journal_row':242,'reviewed_origin':J['bsu'],'price':J['price'],'reason_codes':J['reason_codes'],'note':J['note'],
            'Oct26_in_original_source_ordinary_evidence':any(e['time'].startswith('2025-10-26') and e['price']==115583. and e.get('confirms_level') for e in J['structure']['events'])},
        'prior_diagnostic_not_author_quote':{'path':(T/'origin_group_quality_20261120/group_quality_review/README.md').relative_to(ROOT).as_posix(),
            'sha256':sha(T/'origin_group_quality_20261120/group_quality_review/README.md'),
            'meaning':'Already notes Oct26–Nov4 as a computed own-reaction episode; provides no separate direct author explanation of its cause.'},
        'drawn_lines':technical_lines,
        'OHLC':[{'date':d,**{k:by_date[d][k] for k in ['open','high','low','close']}} for d in dates],
        'numeric_observations':{'Oct26_high_distance_below115749_percent':(115749.-by_date['2025-10-26']['high'])/115749.*100,
            'Oct27_high_above115749':by_date['2025-10-27']['high']>115749.,'Oct28_high_above115749':by_date['2025-10-28']['high']>115749.,
            'Oct26_to_Nov4_closes_change_percent':(by_date['2025-11-04']['close']/by_date['2025-10-26']['close']-1)*100},
        'unresolved':'Whether Oct26–Nov4 is an independent rejection of this local group or continuation of earlier decline is not settled by the source refusal or price geometry alone.',
        'new_trading_rule':False,'causal_owner_assigned':False,'entry_or_profitability_evaluated':False,'data_or_candidate_modified':False,
    }
    (OUT/'brief_sourcefacts.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert sha(MARKET)==EXPECTED
    print(json.dumps({'chart':str(OUT/'chart.png'),'source_files_scanned':len(searched),'possible_quote_hits':len(hits),
        'journal_note_hits':len(journal_hits),'chart_sha256':facts['chart_sha256']},ensure_ascii=False))

if __name__=='__main__':main()
