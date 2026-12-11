"""Source-bound next comparison; never convert proximity into a rejected label."""
from datetime import datetime, timezone
from PIL import Image,ImageDraw,ImageFont
from prepare import ROOT,T,OUT,read,write,sha

def main():
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(raw_path)['bars']
    bars=[dict(**b,date=datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d')) for b in raw]
    snapshot=read(OUT/'snapshot.json')
    records={r['price']:r for r in snapshot['selection_audit']}
    assert records[117896.7]['stronger_price']==116998.0
    assert records[116998.0]['bsu_time'].startswith('2025-08-23')
    corrections=T/'author_correction_kb_alignment_20261007/levels/journal_corrections.json'
    mentions=[r for r in read(corrections) if '116998' in __import__('json').dumps(r)]
    assert len(mentions)==1 and mentions[0]['id']=='J0242'
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    archived=mentions[0]
    assert sha(journal)==archived['source']['sha256']
    direct=__import__('json').loads(journal.read_text('utf8').splitlines()[241])
    assert direct['price']==115738.1 and direct['action']=='hide_robot_level'
    image=Image.new('RGB',(1600,1040),'#f8fafc');d=ImageDraw.Draw(image)
    def text(x,y,value,size=18,bold=False,color='#334155'):
        font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if bold else 'arial.ttf'),size)
        d.text((x,y),value,font=font,fill=color)
    text(28,20,'BTC · дневные бары 2025 года · Bybit linear · UTC',28,True)
    text(28,65,'Синяя: ваш уровень 117 896,7 / High 10 июля. Оранжевая: 116 998 / High 23 августа.',22)
    text(28,104,'Вертикаль — High–Low; слева открытие, справа закрытие. Показана история для сравнения опор.',18)
    def plot(box,start,end,title,marks):
        x0,y0,x1,y1=box;subset=[b for b in bars if start<=b['date']<=end]
        low=min(b['low'] for b in subset);high=max(b['high'] for b in subset)
        pad=(high-low)*.09;low-=pad;high+=pad
        left=x0+80;right=x1-20;top=y0+45;bottom=y1-45
        def y(value):return bottom-(value-low)/(high-low)*(bottom-top)
        step=(right-left)/len(subset)
        text(x0+5,y0+5,title,22,True)
        for k in range(5):
            value=low+(high-low)*k/4;yy=y(value)
            d.line((left,yy,right,yy),fill='#e2e8f0');text(x0,yy-9,f'{value:,.0f}'.replace(',',' '),16)
        for price,color in [(117896.7,'#2563eb'),(116998.,'#ea580c')]:
            d.line((left,y(price),right,y(price)),fill=color,width=2)
        for i,b in enumerate(subset):
            x=left+(i+.5)*step;w=min(10,step*.30);color='#0f766e' if b['close']>=b['open'] else '#be123c'
            d.line((x,y(b['high']),x,y(b['low'])),fill=color,width=2)
            d.line((x-w,y(b['open']),x,y(b['open'])),fill=color,width=2)
            d.line((x,y(b['close']),x+w,y(b['close'])),fill=color,width=2)
            if b['date'] in marks:
                d.ellipse((x-5,y(b['high'])-5,x+5,y(b['high'])+5),outline='#0f172a',width=2)
                for yy in range(int(top),int(bottom),10):d.line((x,yy,x,yy+3),fill='#94a3b8')
                text(max(left,min(x-30,right-75)),bottom+9,marks[b['date']],16,True)
            elif len(subset)<16:text(x-10,bottom+9,b['date'][8:10],16)
        d.rectangle((left,top,right,bottom),outline='#cbd5e1')
    plot((25,145,1575,570),'2025-07-05','2025-09-30','Общий контекст и подтверждения',
        {'2025-07-10':'10 июля','2025-08-09':'9 авг.','2025-08-23':'23 авг.','2025-09-18':'18 сент.'})
    plot((25,600,790,960),'2025-07-06','2025-07-16','Ваша опора: 10 июля',{'2025-07-10':'10 июля'})
    plot((810,600,1575,960),'2025-08-18','2025-08-29','Выбранная роботом опора: 23 августа',{'2025-08-23':'23 авг.'})
    text(28,988,'Подтверждения 9 августа и 18 сентября у синей линии уже учтены. Вопрос — о сравнении оснований.',18)
    target=OUT/'BTC_117896_vs_116998.png';assert not target.exists();image.save(target)
    write('next_neighbor_comparison.json',dict(
        status='prepared_unresolved_author_comparison',symbol='BTCUSDT',interval='D1',
        preferred_existing_author_line=dict(price=117896.7,origin='2025-07-10',kind='H',
            confirmations=['2025-08-09','2025-09-18']),
        selected_robot_line=dict(price=116998.,origin='2025-08-23',kind='H',
            current_score=records[116998.]['strength_score'],author_selection_label=None),
        current_own_line_score=records[117896.7]['strength_score'],
        gap_percent=(117896.7/116998.-1)*100,
        historical_journal_note=dict(id='J0242',actual_rejected_price=115738.1,
            actual_origin='2025-07-30',reason=direct.get('reason_label'),
            meaning='116998 appears as computed LP2-return context of the rejected115738.1. It is not an author rejection of116998 or a new literal quote.',
            no_negative_label_transferred=True),
        primary_context_reused='author_origin_stop_20261014/primary_contexts.json',
        chart=target.name,chart_sha256=sha(target),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [raw_path,corrections,journal,OUT/'snapshot.json']},
        question='Чем High23августа2025/116998 хуже вашей опоры High10июля/117896.7 при уже учтённых9августа и18сентября? Есть ли у него самостоятельная роль или это локальный возврат после22августа?'))
    print(target)

if __name__=='__main__':main()
