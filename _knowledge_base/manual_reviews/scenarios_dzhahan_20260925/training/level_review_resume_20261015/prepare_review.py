"""Source-bound BTC comparison for the next author review; no detector changes."""
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib, json, shutil

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'countertrend_origin_20261014'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    p=OUT/name
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json']})
    preferences=read(BASE/'source_preferences_v4.json')
    pair=next(p for p in preferences['preferences'] if p['id']=='P120_119844')
    sources={sid:preferences['sources'][sid] for sid in pair['author_source_ids']}
    for s in sources.values():assert sha(ROOT/s['path'])==s['sha256']
    contexts={cid:preferences['primary_contexts'][cid] for cid in pair['primary_context_ids']}
    for c in contexts.values():
        p=ROOT/c['path'];assert sha(p)==c['sha256']
        assert '\n'.join(p.read_text('utf8').splitlines()[c['line_start']-1:c['line_end']])==c['excerpt']
    source=ROOT/pair['preferred']['observed_OHLC_identity']['source_path']
    assert sha(source)==pair['preferred']['observed_OHLC_identity']['source_sha256']
    bars=read(source)['bars']
    dated=[{**b,'date':datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).strftime('%Y-%m-%d')} for b in bars]
    rows={r['price']:r for r in read(BASE/'snapshot.json')['selection_audit']}
    assert rows[119844.9]['decision']=='kept'
    assert rows[120321.]['stronger_price']==119844.9
    write('source_review.json',dict(schema='BTC_author_neighbor_review_pending_v1',
        user_request='продолжи работу с уровнями. Можешь спросить у меня почему я не выбираю бары, которые выбирает робот',
        recorded_utc=datetime.now(timezone.utc).isoformat(),preference_source=dict(path=(BASE/'source_preferences_v4.json').relative_to(ROOT).as_posix(),sha256=sha(BASE/'source_preferences_v4.json')),
        pair=pair,sources=sources,primary_contexts=contexts,
        latest_rows={str(price):rows[price] for price in [120321.,119844.9]},
        established=['The author selected price120321 and named confirmations15/16/23July.',
            'The July28 bar119844.9 was rejected in inflection review as internal channel noise.',
            'The current candidate selects119844.9 as a limit level, not as an inflection.'],
        unresolved=['Direct choice between the two exact origins and the reason beyond the saved channel label.',
            'An explicit author assignment of July22 as BSU is not supplied by a price match alone.'],
        not_reasked=['May19 vs Aug29','July10 vs Aug22','July10 vs Aug23','Sep18 own-level confirmation'],
        old_LP_strength_lecture_superseded_by_latest_author_rule=True,
        detector_changed=False,author_new_answer_received=False))
    image=Image.new('RGB',(1600,1200),'#f8fafc');draw=ImageDraw.Draw(image)
    def font(n,bold=False):return ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',n)
    def text(x,y,s,n=20,c='#334155',bold=False):draw.text((x,y),s,font=font(n,bold),fill=c)
    text(35,20,'BTC · дневные бары · Bybit linear · UTC',30,bold=True)
    text(35,68,'120 321 — ваша линия; совпадает с максимумом 22 июля',24,'#2563eb',True)
    text(35,103,'119 844,9 — текущий выбор робота: максимум 28 июля',24,'#ea580c',True)
    text(35,140,'Штрих слева — открытие, справа — закрытие; вертикаль — полный диапазон бара.',20)
    used=[]
    def panel(box,start,end,title,detail=False):
        x0,y0,x1,y1=box
        values=[b for b in dated if start<=b['date']<=end];used.extend(b['date'] for b in values)
        lo=min(b['low'] for b in values);hi=max(b['high'] for b in values);margin=(hi-lo)*.1;lo-=margin;hi+=margin
        left=x0+100;right=x1-20;top=y0+50;bottom=y1-55
        step=(right-left)/len(values)
        def y(v):return bottom-(v-lo)/(hi-lo)*(bottom-top)
        text(x0+10,y0+7,title,23,bold=True)
        for k in range(6):
            price=lo+(hi-lo)*k/5;yy=y(price)
            draw.line((left,yy,right,yy),fill='#e2e8f0',width=1)
            text(x0+8,yy-10,f'{price:,.0f}'.replace(',',' '),16)
        for price,color in [(120321.,'#2563eb'),(119844.9,'#ea580c')]:
            draw.line((left,y(price),right,y(price)),fill=color,width=2)
        for i,b in enumerate(values):
            x=left+(i+.5)*step;w=min(12,step*.30);color='#0f766e' if b['close']>=b['open'] else '#be123c'
            draw.line((x,y(b['high']),x,y(b['low'])),fill=color,width=3 if detail else 2)
            draw.line((x-w,y(b['open']),x,y(b['open'])),fill=color,width=3 if detail else 2)
            draw.line((x,y(b['close']),x+w,y(b['close'])),fill=color,width=3 if detail else 2)
            marked=b['date'] in ['2025-07-22','2025-07-28']
            if marked:
                color='#2563eb' if b['date']=='2025-07-22' else '#ea580c'
                draw.ellipse((x-7,y(b['high'])-7,x+7,y(b['high'])+7),outline=color,width=3)
                for yy in range(int(top),int(bottom),9):draw.line((x,yy,x,yy+3),fill='#94a3b8',width=1)
                text(x-22,bottom+9,b['date'][8:]+'/'+b['date'][5:7],17,color,True)
            elif detail or i%5==0:
                text(x-21,bottom+9,b['date'][8:]+'/'+b['date'][5:7],16)
            if detail and b['date'] in ['2025-07-15','2025-07-16','2025-07-23']:
                draw.ellipse((x-4,y(b['high'])-4,x+4,y(b['high'])+4),fill='#2563eb')
        draw.rectangle((left,top,right,bottom),outline='#cbd5e1',width=1)
    panel((25,180,1575,660),'2025-07-01','2025-08-10','Общий контекст: июль — начало августа 2025')
    panel((25,685,1575,1120),'2025-07-13','2025-08-02','Крупнее: 22 и 28 июля; синие точки — названные вами подтверждения 15, 16 и 23 июля',True)
    text(35,1140,'Исходная биржевая история сохранена без изменения цен. Цвет бара: зелёный — Close ≥ Open; красный — Close < Open.',18)
    dest=OUT/'BTC_120321_vs_119844_bars.png';image.save(dest)
    write('chart_binding.json',dict(source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source),
        image_sha256=sha(dest),bars_used=sorted(set(used)),actual_OHLC=True,representation='OHLC bars, not candles',
        author_BSU_assignment_not_inferred=True,confirmations_are_user_named_not_new_detector_claims=True))
    print(dest)

if __name__=='__main__':main()
