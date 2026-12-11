"""Source-bound OHLC bars for one newly selected, author-unreviewed identity."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent.parent))
import common as c


def main():
    from PIL import Image,ImageDraw,ImageFont
    source=c.OUT/'final_selector_result/snapshot.json'
    prior=c.BASE/'public_result/snapshot.json'
    snapshot=c.read(source);before=c.read(prior)
    row=next(r for r in snapshot['selection_audit'] if r['price']==91227.7)
    old=next(r for r in before['selection_audit'] if r['price']==91227.7)
    journal=c.ROOT/'_knowledge_base/user_level_feedback.jsonl'
    entries=[json.loads(line) for line in journal.read_text(encoding='utf-8-sig').splitlines()]
    exact=[dict(registry_id=f'J{i:04d}',record=r) for i,r in enumerate(entries,1) if r.get('price')==91227.7]
    collage=c.T/'mirror_native_integration_20261023/collateral/review.json'
    previous_audit=next(r for r in c.read(collage)['all89'] if r['price']==91227.7)
    channel_source=c.ROOT/'_knowledge_base/manual_reviews/user_corrections_20260924/review.json'
    C05=next(r for r in c.read(channel_source)['channels'] if r['id']=='C05')
    sources=[source,prior,journal,collage,channel_source,c.MARKET,c.PREFS,Path(__file__),
        c.T/'author_62810_accumulation_20261026/reaction_scope_review/review.json',
        c.T/'general_recovery_20261022/next_bar_review/review.json']
    searches=[
        ['rg','-l','-g','*.md','91227[.,]7|91[ , ]227[.,]7|17 ноября 2025|17\\.11\\.2025','_knowledge_base','knowledge'],
        ['rg','-l','-g','*source*.json','-g','*feedback*.json','-g','questions.json','-g','review.json','-g','*annotation*.json',
         '91227[.,]7|91[ , ]227[.,]7|17 ноября 2025',c.rel(c.T)],
        ['rg','-l','-g','*.json','-g','*.md','-g','*.jsonl','-g','!**/training/**',
         '91227[.,]7|91[ , ]227[.,]7|17 ноября 2025|2025-11-17','_knowledge_base/manual_reviews','knowledge']]
    search_results=[]
    for command in searches:
        done=subprocess.run(command,cwd=c.ROOT,capture_output=True,text=True,encoding='utf-8')
        search_results.append(dict(command=command,returncode=done.returncode,paths=done.stdout.splitlines(),stderr=done.stderr))
    market=[b for b in c.read(c.MARKET)['bars'] if b['open_time_ms']+c.DAY<=snapshot['as_of_ms']]
    m=c.package(c.OUT/'candidate_final','_new91227_bar_review');d=m['engine.level_discovery']
    bars=[d.Bar(b['open_time_ms'],*(b[k] for k in ('open','high','low','close')),0.) for b in market]
    ordinary=[e for e in row['independent_strength']['profile']['events'] if e.get('confirms_level')]
    contact_indices=[e['index'] for e in ordinary]
    dates=[datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc) for b in market]
    ohlc=[dict(global_index=i,date_UTC=dates[i].date().isoformat(),**market[i]) for i in sorted(set(contact_indices+[464,465,466,467]))]
    gaps=[]
    for i in (391,458,700):
        atr=d.atr_at(bars,i)
        gaps.append(dict(as_of_open_date_UTC=dates[i].date().isoformat(),ATR_known_before_this_bar=atr,
            formula='shared author script; preceding closed history only',
            lower_neighbor=88560.1,lower_distance=91227.7-88560.1,lower_gap_percent_of_91227=100*(91227.7-88560.1)/91227.7,
            lower_gap_ATR=(91227.7-88560.1)/atr,upper_neighbor=94000.,upper_distance=94000.-91227.7,
            upper_gap_percent_of_91227=100*(94000.-91227.7)/91227.7,upper_gap_ATR=(94000.-91227.7)/atr))
    image=Image.new('RGB',(1900,1250),'white');draw=ImageDraw.Draw(image)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
    draw.text((55,20),'BTCUSDT · Bybit · D1 · UTC · реальные OHLC-бары',fill='#222222',font=font(30))
    draw.text((55,60),'Черта слева — открытие, справа — закрытие; вертикаль — минимум и максимум.',fill='#333333',font=font(21))
    panels=[('2025-11-12','2025-12-06','Ноябрь–декабрь 2025: возникновение зеркальной группы'),
            ('2026-01-01','2026-02-03','Январь–февраль 2026: дальнейшие касания и движение')]
    plotted=[]
    for panel,(start,end,title) in enumerate(panels):
        selected=[i for i,date in enumerate(dates) if start<=date.date().isoformat()<=end]
        plotted.extend(selected)
        left,right,top,bottom=100,1810,170+panel*510,560+panel*510
        low=min(market[i]['low'] for i in selected)-900.;high=max(market[i]['high'] for i in selected)+1500.
        x=lambda i:left+(right-left)*(i-selected[0]+.6)/(selected[-1]-selected[0]+1.2)
        y=lambda price:bottom-(bottom-top)*(price-low)/(high-low)
        draw.text((left,top-43),title,fill='#222222',font=font(25))
        shaded=[i for i in selected if C05['start']<=dates[i].date().isoformat()<=C05['end']]
        if shaded:draw.rectangle((x(shaded[0])-15,y(C05['upper']),x(shaded[-1])+15,y(C05['lower'])),fill='#f0f1f3')
        grid=2000
        for p in range(int(low/grid)*grid,int(high)+grid,grid):
            if not low<=p<=high:continue
            draw.line((left,y(p),right,y(p)),fill='#dddddd',width=1)
            draw.text((14,y(p)-10),f'{p:,}'.replace(',',' '),fill='#666666',font=font(17))
        for i in selected:
            bar=market[i];xx=x(i);color='#16734b' if bar['close']>=bar['open'] else '#bc4040'
            draw.line((xx,y(bar['low']),xx,y(bar['high'])),fill=color,width=2)
            draw.line((xx-9,y(bar['open']),xx,y(bar['open'])),fill=color,width=3)
            draw.line((xx,y(bar['close']),xx+9,y(bar['close'])),fill=color,width=3)
            if (i-selected[0])%3==0:draw.text((xx-24,bottom+14),dates[i].strftime('%d.%m'),fill='#555555',font=font(18))
        for price,color,label in ((91227.7,'#1765c1','91 227,7'),(88560.1,'#222222','88 560,1'),(94000.,'#8058a0','94 000')):
            draw.line((left,y(price),right,y(price)),fill=color,width=2)
            draw.text((right+7,y(price)-10),label,fill=color,font=font(18))
        for n,e in enumerate(ordinary):
            if e['index'] not in selected:continue
            i=e['index'];label=dates[i].strftime('%d.%m.%Y')+' '+('Low' if e['kind']=='L' else 'High')
            xx,yy=x(i),y(e['price']);delta=70 if e['kind']=='L' else -70
            if i==446:delta=-115
            draw.ellipse((xx-5,yy-5,xx+5,yy+5),fill='white',outline='#1765c1',width=2)
            ty=yy+delta;draw.line((xx,yy,xx,ty),fill='#1765c1',width=1)
            width=draw.textlength(label,font=font(19));draw.rectangle((xx-width/2-3,ty-3,xx+width/2+3,ty+23),fill='white')
            draw.text((xx-width/2,ty),label,fill='#1765c1',font=font(19))
        if start=='2026-01-01':
            for i in (464,465,466):
                xx,yy=x(i),y(market[i]['low']);draw.text((xx-23,yy+12),dates[i].strftime('%d.%m'),fill='#555555',font=font(18))
        draw.rectangle((left,top,right,bottom),outline='#bbbbbb',width=1)
    draw.text((100,1150),'Синяя линия — новая линия робота. Чёрная — сохранённый уровень 88 560,1. Фиолетовая — 94 000.',fill='#333333',font=font(21))
    draw.text((100,1185),'Серый фон — канал 90 025–94 000 из прежнего разбора автора; нижняя граница позже пересмотрена.',fill='#555555',font=font(20))
    chart=OUT/'BTC_91227_real_OHLC_bars.png';image.save(chart)
    question=('BTC, дневные бары: робот теперь выбирает 91 227,7 по минимуму 17 ноября 2025. '
        'Затем он видит касания 29 ноября, 6 и 11 января и 23 января 2026. '
        'Считаете эту линию самостоятельным рабочим уровнем или слабой линией внутри канала? '
        'Если исключаем — что здесь для вас решающее: характер касаний, отсутствие самостоятельного разворота или близость к 88 560,1 и 94 000?')
    report=dict(schema='new91227_author_quality_review_packet_v1',status='author_quality_unknown_no_label_transferred',
        price=91227.7,origin_index=391,origin_date='2025-11-17',exact_journal_records=exact,
        prior_explicit_unknown_label_record=previous_audit,historical_channel_context=C05,
        original_selection=dict(decision=old['decision'],reasons=old['reasons'],stronger_price=old.get('stronger_price')),
        new_selection=dict(decision=row['decision'],reasons=row['reasons']),
        explanation='The existing candidate is newly selected because90597 no longer occupies the stronger-neighbor slot. Its own contacts, formation, score and physical reaction did not improve in this change.',
        exact_dated_ordinary_contacts=ordinary,dated_OHLC=ohlc,neighbor_gaps=gaps,
        open_technical_question='The recorded Jan23-to-Feb1 departure crosses the lower boundary again on Jan29. Attribution of the whole movement to91227 remains unproved; this packet does not assign exclusive credit.',
        nearby_rejections_not_transferred=[dict(registry_id=f'J{i:04d}',price=entries[i-1].get('price'),note=entries[i-1].get('note')) for i in (57,189,190,235)],
        search_scope='All saved Markdown explanations, training source/feedback/questions/review/annotation JSON and manual-review JSON outside training searched; raw inventory hits are not author decisions.',
        searches=search_results,question=question,chart=c.rel(chart),plotted_indices=plotted,
        checks=dict(exact_journal_decision_absent=not exact,previous_audit_calls_identity_unknown=previous_audit['category']=='unknown_author_label_for_this_candidate',
            own_evidence_exact=row['independent_strength']==old['independent_strength'],
            physical_episodes_exact=row['reaction_episodes']==old['reaction_episodes'],
            chart_uses_real_market_bars=True,no_author_decision_inferred=True),
        source_hashes={c.rel(p):c.sha(p) for p in sources},image_sha256=c.sha(chart),trading_permission_given=False)
    c.save(OUT/'review.json',report)
    print(json.dumps(dict(chart=c.rel(chart),checks=report['checks'],contact_indices=contact_indices,gaps=gaps),ensure_ascii=False))


if __name__=='__main__':main()
