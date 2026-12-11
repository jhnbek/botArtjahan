"""Closed-D1 witnesses, pattern ownership, symmetry and PN availability."""
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.engine.level_discovery import Bar, Level, DiscoveryParams
from candidate.engine.independent_strength import IndependentStrengthComparator
from candidate.engine.level_history import daily_level_history

DAY=86400000
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
ARCHIVE=T/'author_Aug29_neighbor_20261127/validation_plan/final_current/selection_audit.json'


def read(path):
    return json.loads(path.read_bytes())


def check():
    raw=read(MARKET)['bars']
    bars=[Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw]
    archive={r['price']:r for r in read(ARCHIVE)}
    calc=IndependentStrengthComparator()

    def evaluate(series,price,day,side,certs=()):
        close=next(i for i,r in enumerate(raw) if r['open_time'][:10]==day)
        asof=series[close].open_time+DAY
        window,clock=daily_level_history(series[:close+1],interval='1d',as_of_ms=asof)
        start=clock['start_index']
        row=archive[price]
        origin=row['bsu_index']-start
        assert origin>=0 and getattr(window[origin],'high' if side=='H' else 'low')==price
        params=DiscoveryParams(research_PN_lineage_origins=tuple(certs))
        view=calc.calculate(window,Level(price,origin,row['bsu_time'],'resistance' if side=='H' else 'support'),
                            params,as_of_ms=asof)
        episodes=view['existing_level_consolidations']
        for episode in episodes:
            assert episode['first_basis']['known_at_ms']<=window[episode['first_member_index']].open_time
            assert episode['known_at_ms']<=asof
            assert len({x['index'] for x in episode['members']})==len(episode['members'])
            for member in episode['members']:
                assert member['known_at_ms']==window[member['known_index']].open_time+DAY<=asof
        return view, start

    subjects=[]
    for reflected in (False,True):
        series=bars
        kind='H'
        if reflected:
            series=[Bar(b.open_time,149800-b.open,149800-b.low,149800-b.high,149800-b.close,0.) for b in bars]
            kind='L'
        timeline=[]
        for d in range(13,24):
            day=f'2026-04-{d:02}'
            view,start=evaluate(series,74900.,day,kind)
            history=view['existing_level_consolidations']
            def original(local):
                return raw[local+start]['open_time'][:10]
            episodes=[dict(first_known=original(e['known_index']),end=original(e['end_index']) if e['end_index'] is not None else None,
                           basis=e['first_basis']['route'],members=[[original(m['index']),m['geometry']] for m in e['members']])
                      for e in history if original(e['first_member_index'])>='2026-04-14']
            lp=[(e['role'],[original(i) for i in e['indices']]) for e in view['touch_entry_evidence']['LP_confirmations']
                if original(e['index'])>='2026-04-14']
            current=[m[0] for e in episodes for m in e['members']]
            if d in (13,14): assert not episodes
            if d>=16: assert '2026-04-16' in current and episodes[0]['first_known']=='2026-04-15'
            if d>=18: assert episodes[0]['end']=='2026-04-18'
            if d==19: assert all('2026-04-20' not in indices for _,indices in lp)
            if d>=20:
                assert ('false_breakout_two_bar',['2026-04-19','2026-04-20']) in lp
                assert not {'2026-04-19','2026-04-20'}.intersection(current)
            if d>=21: assert ['2026-04-21','wider_wick'] in episodes[-1]['members']
            if d>=22: assert episodes[-1]['end']=='2026-04-22'
            timeline.append(dict(through=day,episodes=episodes,own_LP=lp))
        subjects.append(timeline)
    assert subjects[0]==subjects[1]

    row=archive[117896.7]
    pn=row['independent_strength']['own_PN_lineage_evidence'][0]
    # The calendar window starts at the market source start on these dates.
    controls={}
    for day in ('2025-07-30','2025-08-09','2025-09-20','2025-12-25'):
        v,offset=evaluate(bars,117896.7,day,'H',[pn])
        assert offset==0
        routes=[e for e in v['existing_level_consolidations'] if e['first_basis']['route']=='previously_proved_own_PN_level']
        controls[day]=[dict(first=raw[e['first_member_index']]['open_time'][:10],member_count=len(e['members']),
                            known_at_ms=e['first_basis']['known_at_ms']) for e in routes]
        assert all(e['first_basis']['known_at_ms']==pn['known_at_ms'] for e in routes)
        if day<='2025-08-09': assert not routes
    assert controls['2025-12-25']
    for day in ('2025-08-11','2025-08-15'):
        with_pn,_=evaluate(bars,117896.7,day,'H',[pn])
        without_pn,_=evaluate(bars,117896.7,day,'H')
        index=next(i for i,r in enumerate(raw) if r['open_time'][:10]==day)
        assert any(e['first_member_index']==index for e in with_pn['existing_level_consolidations'])
        assert not any(e['first_member_index']==index for e in without_pn['existing_level_consolidations'])
    forged=deepcopy(pn)
    forged['price']+=1
    v,_=evaluate(bars,117896.7,'2025-12-25','H',[forged])
    assert not any(e['first_basis']['route']=='previously_proved_own_PN_level' for e in v['existing_level_consolidations'])
    return dict(BTC_74900=subjects[0],mirror_identical=True,BTC_117896_7=controls,wrong_PN_owner_rejected=True,
                real_dates_requiring_independent_PN_proof=['2025-08-11','2025-08-15'],
                market_sha256=hashlib.sha256(MARKET.read_bytes()).hexdigest())


if __name__=='__main__':
    result=check()
    (OUT/'prefix_checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Closed daily and reflected observations passed; PN routes',result['BTC_117896_7'])
