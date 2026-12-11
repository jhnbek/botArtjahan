"""Checkpoint source context and draw the actual two-line OHLC comparison."""
from pathlib import Path
from datetime import datetime,timezone
import json, hashlib, shutil
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def write(name,data):
    p=OUT/name
    assert not p.exists(),p
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json']})
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=read(raw_path)['bars']
    bars=[dict(**b,date=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d')) for b in rows]
    image=Image.new('RGB',(1460,910),'#f8fafc');d=ImageDraw.Draw(image)
    def text(x,y,s,size=18,bold=False,color='#334155'):
        f=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),size)
        d.text((x,y),s,font=f,fill=color)
    text(30,20,'BTC · D1 · Bybit linear · UTC',28,True)
    text(30,65,'Синяя: ваш уровень 117 896,7. Оранжевая: линия робота 117 374,5.',23)
    text(30,103,'Реальные бары: слева открытие, справа закрытие; вертикаль — весь High–Low.',18)
    used=[]
    def plot(box,start,end,title,marks):
        x0,y0,x1,y1=box;subset=[b for b in bars if start<=b['date']<=end];used.extend(b['date'] for b in subset)
        low=min(b['low'] for b in subset);high=max(b['high'] for b in subset);pad=(high-low)*.08
        low-=pad;high+=pad;left=x0+80;right=x1-15;top=y0+45;bottom=y1-45
        def y(v):return bottom-(v-low)/(high-low)*(bottom-top)
        step=(right-left)/len(subset)
        text(x0+5,y0+5,title,22,True)
        for k in range(5):
            val=low+(high-low)*k/4;yy=y(val)
            d.line((left,yy,right,yy),fill='#e2e8f0');text(x0,yy-9,f'{val:,.0f}'.replace(',',' '),16)
        for price,color in [(117896.7,'#2563eb'),(117374.5,'#ea580c')]:
            d.line((left,y(price),right,y(price)),fill=color,width=2)
        for i,b in enumerate(subset):
            x=left+(i+.5)*step;w=min(10,step*.32);color='#0f766e' if b['close']>=b['open'] else '#be123c'
            d.line((x,y(b['high']),x,y(b['low'])),fill=color,width=2)
            d.line((x-w,y(b['open']),x,y(b['open'])),fill=color,width=2)
            d.line((x,y(b['close']),x+w,y(b['close'])),fill=color,width=2)
            if b['date'] in marks:
                d.ellipse((x-5,y(b['high'])-5,x+5,y(b['high'])+5),outline='#0f172a',width=2)
                for yy in range(int(top),int(bottom),9):d.line((x,yy,x,yy+3),fill='#94a3b8')
                text(max(left,min(x-32,right-75)),bottom+9,marks[b['date']],16,True)
            elif len(subset)<12:text(x-17,bottom+9,b['date'][8:10],16)
        d.rectangle((left,top,right,bottom),outline='#cbd5e1')
    plot((25,145,1435,475),'2025-07-05','2025-09-23','Основание и последующие подтверждения',
         {'2025-07-10':'10 июля','2025-08-09':'9 авг.','2025-08-22':'22 авг.','2025-09-18':'18 сент.'})
    plot((25,500,955,855),'2025-09-14','2025-09-21','Бар 18 сентября относительно двух линий',{'2025-09-18':'18 сент.'})
    text(990,545,'18 сентября 2025',23,True)
    for n,s in enumerate(['Open: 116 400,2','High: 117 884,0','Low: 115 980,1','Close: 117 023,5']):text(990,590+n*32,s,22)
    text(990,740,'До вашей линии: 12,7 (0,0108%).',18)
    text(990,776,'Выход за нижнюю: 509,5 (0,434%).',18)
    dest=OUT/'BTC_117896_foreign_LP.png';assert not dest.exists();image.save(dest)
    event=next(b for b in bars if b['date']=='2025-09-18')
    prior=next(b for b in bars if b['date']=='2025-09-17')
    assert prior['high']<117374.5 and event['open']<117374.5 and event['close']<117374.5<event['high']<117896.7
    write('foreign_LP_question_context.json',dict(
        status='awaiting_author_scope_clarification',symbol='BTCUSDT',interval='D1',
        own_level=117896.7,foreign_robot_level=117374.5,event=event,prior=prior,
        question='Считать ли High18сентября117884 обычным подтверждением117896.7, если относительно117374.5 тот же бар являетсяЛП? Если нижняя линия сама выбрана неверно, уточнить её опору22августа.',
        source_bindings={raw_path.relative_to(ROOT).as_posix():sha(raw_path),
            (T/'level_neighbor_priority_20261014/foreign_event_diagnostic.json').relative_to(ROOT).as_posix():sha(T/'level_neighbor_priority_20261014/foreign_event_diagnostic.json'),
            '_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json':sha(ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json')},
        author_scope_not_inferred=True,general_exception_not_installed=True,
        chart=dest.name,chart_sha256=sha(dest),chart_dates=sorted(set(used))))
    print(dest)

if __name__=='__main__':main()
