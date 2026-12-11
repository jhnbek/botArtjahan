"""Compare known author-selected full-H1 entries after a D1 LP with the new ordinary-breakout price band."""
import runpy
from entry_cases import DAY,HOUR,MINUTE,HERE,TRAINING,inputs,read,save,stamp,utc,digest
from entry_scan import run_job,SCAN_PATH
from frames import ROOT
from bar_chart import BLUE, VIOLET, Image, ImageDraw, caption, panel


def main():
    prior=HERE.parent/'remaining_levels'
    origin=read(prior/'closed_D1_review.json')
    scan=runpy.run_path(str(SCAN_PATH))
    model=scan['load_active_model']()
    ref=next(j for j in read(HERE/'entry_plan.json')['jobs'] if j['local'])
    folder=HERE/'local_controls';folder.mkdir(exist_ok=True)
    rows=[]
    image=Image.new('RGB',(1450,940),'white')
    draw=ImageDraw.Draw(image)
    caption(draw,32,20,'BTCUSDT · Локальный уровень 100 688 после дневного ложного пробоя',31,bold=True)
    caption(draw,34,68,'Синяя линия — уровень. Голубая полоса — 0,2–0,3% выше. Время UTC. Левый штрих бара — открытие, правый — закрытие.',19)
    for f in sorted(prior.glob('closed_D1_minutes*.json')):
        previous=read(f)
        start=stamp(previous['day']+'T00:00:00+00:00')+DAY
        level=previous['level']
        source=next((s for s in origin['entries'] if s['daily_known_at_ms']==start),None)
        binding=None
        if source:
            binding={k:v for k,v in source.items() if k!='question_id'}
            binding.update(schema=origin['schema'],explicit_author_supervision=True,
                source_ref=(prior/'closed_D1_review.json').relative_to(TRAINING).as_posix(),
                source_sha256=digest(prior/'closed_D1_review.json'))
        job=dict(key='local_100688_'+previous['day'],local=True,role='author_local_careful',market='BTCUSDT',level=level,
                 side='long',permission=start,start=start,end=start+30*HOUR,daily=ref['daily'],daily_digest=ref['daily_digest'],
                 hourly='training/'+previous['hourly_source'],hourly_digest=digest(TRAINING/previous['hourly_source']))
        d,h,m,src=inputs(job)
        assert (ROOT/src['minutes']['file']).resolve()==(TRAINING/previous['minute_source']).resolve()
        firsts={}
        for name,review in [('automatic',None),('supplied_author_family',binding)] if binding else [('automatic',None)]:
            prediction=run_job(job,scan,model,family_review=review)
            save(folder/(job['key']+'_'+name+'.json'),prediction)
            firsts[name]=prediction['first_signal']
        row=dict(day=previous['day'],permission=utc(start),previous_source_sha256=digest(f),sources=src,
                 current={name:({k:s[k] for k in ('direction','setup','entry','utc','distance_pct')} if s else None)
                          for name,s in firsts.items()})
        if binding:
            signal=firsts['supplied_author_family']
            comparison=previous['results']['as_supplied_local']['first_signal']
            assert stamp(comparison['utc'])==signal['observed_at_ms'] and comparison['price']==signal['entry']
            known=signal['observed_at_ms']
            returns=[b for b in m if known<=b['open_time_ms']<job['end']]
            first_in_range=next((b for b in returns if b['low']<=level*1.003 and b['high']>=level*1.002),None)
            hit=next((b for b in returns if .002<=b['open']/level-1<=.003),None)
            opposite=next((b for b in h if known<b['close_time_ms']<job['end'] and b['close']<=level),None)
            row['hypothetical_wait_after_confirmation']=dict(
                confirmation_utc=utc(known),dynamic_entry_price_band=[level*1.002,level*1.003],
                first_touched_minute=first_in_range['open_time'] if first_in_range else None,
                first_observed_open=({'utc':hit['open_time'],'price':hit['open'],'distance_pct':100*(hit['open']/level-1)}
                                     if hit else None),
                first_lost_side_close_utc=opposite['close_time'] if opposite else None,
                minimum_after_confirmation=min(b['low'] for b in returns),expiry_utc=utc(job['end']))
            drawn=[b for b in h if start-5*HOUR<=b['open_time_ms']<job['end']]
            assert len(drawn)==35
            top=184 if previous['day']=='2025-06-22' else 590
            day=utc(start)[:10]
            sub=(f"Возврат в 04:08 по {hit['open']:,.1f}".replace(',',' ') if hit else 'За 30 часов цена в полосу не вернулась')
            caption(draw,64,top-67,day+' · H1',25,bold=True)
            caption(draw,64,top-31,'Закрепление в 03:00 по '+str(signal['entry']).replace('.',',')+'. '+sub,19)
            markers=[(7.2,signal['entry'],VIOLET)]
            if hit:markers.append((5+(hit['open_time_ms']-start)/HOUR,hit['open'],'#0f577a'))
            labels=[(i,utc(drawn[i]['open_time_ms'])[11:16]) for i in (1,5,8,11,14,17,20,23,26,29,32,34)]
            panel(draw,(105,top,1396,top+264),drawn,levels=[(level,BLUE)],band=(level*1.002,level*1.003),
                  labels=labels,markers=markers,separator=4.5)
        rows.append(row)
    charts=HERE/'charts';charts.mkdir(exist_ok=True)
    image.save(charts/'BTC_100688_D1_LP_full_H1.png')
    save(HERE/'local_confirmation_controls.json',dict(rows=rows,scope='Author-bound full H1 after a D1 LP and automatic decisions shown '
         'separately. The hypothetical zone is a price observation only; its applicability to this distinct family awaits adjudication.'))


if __name__=='__main__':main()
