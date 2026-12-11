"""Extract the competing published neighbor on the first newly qualifying VIRTUAL snapshot."""
from recent_turns import HERE,DAY,Bar,Counter,sources,saved_sources,raw_windows,inspect_window,discover_author_daily_levels,save
from level_comparisons import draw,BLUE,VIOLET

def main():
    spec=next(s for s in sources() if s['symbol']=='VIRTUALUSDT')
    past,_,new=saved_sources(spec);full=past[-364:]+new
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in full]
    windows=raw_windows(bars)
    for end in range(365,len(bars)+1):
        if end not in windows:continue
        found=inspect_window(bars,end-365,end,windows[end],Counter())
        if found:break
    assert found
    sliced=full[end-365:end];at=sliced[-1]['close_time_ms'];records=discover_author_daily_levels(sliced,at)['selection_audit']
    selected=[r for r in records if r['decision']=='kept']
    def brief(row):
        own=row['independent_strength'];events=own['touch_entry_evidence']
        total=events['ordinary_contacts']
        return dict(origin=row['bsu_time'][:10],price=row['price'],decision=row['decision'],reasons=row['reasons'],
            turn=row['confirmed_inflection'],native_roles=row.get('types'),counts=[events['ordinary_contact_count'],events['LP_pattern_count']],
            ordinary=[(sliced[e['index']]['open_time'][:10],e['kind']) for e in total],
            group=row.get('representative_price'),stronger=row.get('stronger_price'))
    result=[]
    for t in found:
        prior=next((r for r in records if r['price']==t['price'] and r['bsu_time'][:10]==t['origin']),None)
        near=sorted((r for r in selected if r['price']!=t['price']),key=lambda r:abs(r['price']-t['price']))
        result.append(dict(target=t,actual_record=brief(prior) if prior else None,nearest_working=[brief(v) for v in near[:2]]))
    save(HERE/'VIRTUAL_turn_group.json',dict(cutoff=sliced[-1]['close_time'],subject=result))
    if len(result)==1 and result[0]['nearest_working']:
        t=result[0]['target'];neighbor=result[0]['nearest_working'][0]
        lv=t['price'];rv=neighbor['price']
        assert (t['origin'],lv,neighbor['origin'],rv)==('2026-07-16',0.6642,'2026-03-30',0.678)
        levels=[(lv,BLUE,'0,6642   ·   максимум 16 июля 2026'),(rv,VIOLET,'0,6780   ·   максимум 30 марта 2026')]
        ranges=[('2026-02-01','2026-04-21',[('2026-03-30',rv,VIOLET)]),
                ('2026-07-04','2026-08-04',[('2026-07-16',lv,BLUE)]),
                ('2026-09-02','2026-09-27',[])]
        draw('VIRTUALUSDT',sliced,levels,ranges,'VIRTUALUSDT   ·   сравнение соседних уровней к 28 сентября 2026',HERE/'VIRTUAL_06642_06780.png')
    print([(r['target'],r['actual_record'] and r['actual_record']['decision'],[(v['price'],v['origin']) for v in r['nearest_working']]) for r in result])
if __name__=='__main__':main()
