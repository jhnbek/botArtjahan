"""Compare the three returned December origins with the saved author sources."""
import json
from PIL import Image, ImageDraw, ImageFont
from check_pair import OUT, PRIOR, ROOT, T, binding, read, save


def draw_bars(history, price, contacts):
    panels = [('2024-11-22','2025-01-15'), ('2025-04-18','2025-05-09'), ('2025-11-12','2025-12-24')]
    image = Image.new('RGB',(1536,600),'white')
    draw = ImageDraw.Draw(image)
    def font(n):
        return ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
    draw.text((28,16),'BTCUSDT · 95 420,3 по минимуму 29 ноября 2024',font=font(28),fill='#152d3a')
    for (start,end),(left,right) in zip(panels,[(60,675),(721,995),(1042,1514)]):
        rows = [b for b in history if start <= b['open_time'][:10] <= end]
        low = min(min(b['low'] for b in rows),price)
        high = max(max(b['high'] for b in rows),price)
        def y(v):
            return round(475-365*(v-low)/(high-low))
        draw.text((left,70),start+'  —  '+end,font=font(17),fill='#354956')
        for tick in range(int(low//2000+1)*2000,int(high)+1,2000):
            draw.line((left,y(tick),right,y(tick)),fill='#e0e5e8')
            draw.text((left-3,y(tick)),str(tick//1000)+'к',font=font(13),anchor='rm',fill='#60747b')
        draw.line((left,y(price),right,y(price)),fill='#2657ac',width=2)
        dx=(right-left)/(len(rows)+1)
        for index,row in enumerate(rows):
            x=round(left+(index+1)*dx)
            day=row['open_time'][:10]
            o,h,low_bar,c=(row[k] for k in ('open','high','low','close'))
            color='#237565' if c>=o else '#934f4a'
            draw.line((x,y(h),x,y(low_bar)),fill=color,width=2)
            draw.line((x-round(dx*.3),y(o),x,y(o)),fill=color,width=2)
            draw.line((x,y(c),x+round(dx*.3),y(c)),fill=color,width=2)
            if index % 7 == 0:
                draw.text((x,491),day[8:]+'.'+day[5:7],font=font(12),anchor='mt',fill='#425965')
            if day in contacts:
                draw.ellipse((x-3,523,x+3,529),fill='#2657ac')
    draw.text((28,552),'D1 · Bybit · UTC. Слева на баре — открытие, справа — закрытие. Синие точки под барами отмечают касания и подходы, найденные роботом.',
              font=font(16),fill='#354956')
    image.save(OUT/'BTC_95420_D1.png')


def main():
    prefs=read(OUT/'source_preferences_v51.json')
    before=read(PRIOR/'2025-12-25_before.json')
    trial=read(PRIOR/'2025-12-25_spacing_last.json')
    added=set(trial['catalog']['native_working'])-set(before['catalog']['native_working'])
    assert added=={95420.3,100688,117896.7}
    audit_file=T/'Dec25_replay_20261127/selection/trial/selection_audit.json'
    rows={r['price']:r for r in read(audit_file)}
    def confirmations(row):
        return [dict(date=e['time'][:10],kind=e['kind'],role=e['role'])
                for e in row['independent_strength']['profile']['events'] if e.get('confirms_level')]
    cases={}
    for price in sorted(added):
        row=rows[price]
        native=next(r for r in trial['decisions'] if r['price']==price)
        assert native['decision']=='kept' and native['origin']==row['bsu_time']
        cases[price]=dict(origin=row['bsu_time'], contacts=confirmations(row),
                          previously_displaced_by=row['stronger_price'])
    local=next(r for r in prefs['author_optional_working_level_reviews'] if r.get('price')==100688)
    assert local['bsu_date']==cases[100688]['origin'][:10] and local['usage_role']=='local'
    cases[100688].update(author_role='local',source=local['id'])
    july='A20261015_PN_FOUNDATION_OVER_CHOP_EDGE'
    assert cases[117896.7]['origin'][:10]=='2025-07-10' and '10 июля' in prefs['sources'][july]['quote']
    cases[117896.7].update(source=july,author_basis='July 10 PN bar preferred over local July channel edge')
    inventory_file=T/'level_group_coverage_20261123/source_inventory.json'
    registry=read(inventory_file)['records']
    matches=[r['id'] for r in registry if r['target'].get('price')==95420.3]
    other=next(r for r in registry if r['id']=='LEVEL-J0237')
    journal=ROOT/other['author_source']['path']
    original=json.loads(journal.read_text(encoding='utf-8-sig').splitlines()[other['author_source']['line']-1])
    assert binding(journal)['sha256']==other['author_source']['sha256']
    assert original['price']==95700.1 and original['bsu']['time'][:10]=='2025-05-03'
    assert not matches and {c['date'] for c in confirmations(rows[95700.1])}.isdisjoint(
        c['date'] for c in cases[95420.3]['contacts'])
    cases[95420.3].update(status='awaiting_author',exact_target_matches_in_385_records=matches,
                         distinct_rejected_origin=dict(id=other['id'],price=original['price'],
                             bar=original['bsu']['time'],reasons=original['reason_labels']))
    market_file=ROOT/prefs['market_source']['path']
    history=read(market_file)['bars']
    draw_bars(history,95420.3,{c['date'] for c in cases[95420.3]['contacts']})
    save(OUT/'december_origins.json',dict(as_of_ms=trial['as_of_ms'],added_origins=cases,
         source_files=[binding(p) for p in (inventory_file,journal,audit_file,market_file,PRIOR/'2025-12-25_spacing_last.json',
                                            PRIOR/'2025-12-25_before.json',OUT/'source_preferences_v51.json')]))


if __name__=='__main__':
    main()
