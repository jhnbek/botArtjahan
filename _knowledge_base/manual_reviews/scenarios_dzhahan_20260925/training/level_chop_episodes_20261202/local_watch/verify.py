"""Reconcile local-watch availability, the daily pattern, and the optional execution replay."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAINING = HERE.parent.parent
ROOT = next(parent for parent in TRAINING.parents if (parent/'knowledge_bot').is_dir())
sys.path[:0] = [str(ROOT),str(TRAINING/'level_chop_context_20261014')]
from chop_context import spans_level, separated_prebar, qualifying_two_bar_return
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites

DAY=86400000


def read(path):
    return json.loads(path.read_bytes())


def at(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)


def watch(day, price):
    report=read(HERE/f'watch_{day}.json')
    assert report['cutoff_utc']==day+'T00:00:00Z' and not report['main_chart_uses_teacher_inputs']
    return next(x for x in report['historical_local_watch'] if x['price']==price)


def main():
    level=115583.
    source=TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars=read(source)['bars']
    usage=read(TRAINING/'author_oct26_reaction_20261123/author_local_usage.json')
    assert usage['local_reference_allowed'] and not usage['major_working_level_selected']
    assert usage['scope']['observed_price']==level
    kb=read(TRAINING/'author_oct26_reaction_20261123/primary_source_review.json')
    for ctx in kb['contexts']:
        assert hashlib.sha256((ROOT/ctx['path']).read_bytes()).hexdigest()==ctx['sha256']
    i=next(i for i,b in enumerate(bars) if b['open_time'][:10]==usage['scope']['date'])
    assert bars[i]['high']==level
    touched=[j for j in range(i+1,len(bars)) if bars[j]['low']<=level<=bars[j]['high']]
    assert touched==[i+1,i+2]
    events=[]
    for j in touched:
        b=bars[j]
        assert spans_level(b,level)
        closed=[dict(r,close_time_ms=r['open_time_ms']+DAY) for r in bars[:j+1]]
        clock=b['open_time_ms']+DAY
        ledger=build_daily_prerequisite_ledger(closed,level,clock,b['open_time_ms'],market_symbol='BTCUSDT',
                market_category='linear',daily_scale_method=AUTHOR_DAILY_SCALE)
        assessment=count_prerequisites(ledger['facts'],clock)
        votes=[(v['prerequisite_id'],v['direction']) for v in assessment['votes']]
        previous_clear=separated_prebar(bars,j,level)
        false_breakout=any(k=='D1.false_breakout' for k,_ in votes)
        assert not any(qualifying_two_bar_return(bars,j-1,level,upper,end=j+1) for upper in (True,False))
        assert false_breakout==previous_clear
        events.append(dict(date=b['open_time'][:10],closed_back_below=b['close']<level,previous_clear=previous_clear,
                           daily_false_breakout=false_breakout,votes=votes))
    assert [r['daily_false_breakout'] for r in events]==[True,False]
    dates=['2025-10-26','2025-10-27','2025-10-28','2025-10-29','2025-10-30']
    history=[watch(d,level) for d in dates]
    assert [v['available'] for v in history]==[False,False,False,False,True]
    assert history[-1]['qualification_bar'].startswith('2025-10-29')
    later=[b for b in bars if b['open_time_ms']>=at(dates[-1])]
    assert all(b['high']<level for b in later)
    window_end=at(events[0]['date'])+DAY+30*3600000
    assert window_end<at(dates[-1])
    replays=[]
    for price,day in [(114710.,'2025-08-21'),(114710.,'2025-10-26'),(level,'2025-10-27')]:
        entry=read(HERE/f'entry_{int(price)}_{day}.json')
        row=watch(day,price)
        signal=entry['first_signal']
        replays.append(dict(price=price,scenario_D1=day,available_pre_scenario=row['available'],
                            native_selected=row['native_selected'],conditional_model_signal=signal,
                            minute_opens=entry['observations'],
                            signal_eligible_from_watch=signal if row['available'] else None))
    assert replays[0]['minute_opens']==1800 and replays[0]['conditional_model_signal'] is None
    assert replays[1]['signal_eligible_from_watch']['direction']=='long'
    assert replays[2]['signal_eligible_from_watch'] is None and replays[2]['conditional_model_signal']['direction']=='short'
    assert watch('2025-09-15',114710.)['available']
    last=bars[-1]['open_time'][:10]
    group=read(HERE/'january_group.json')
    rows=group['candidates']
    selected=next(r for r in rows if r['price']==92001.6)
    assert selected['selected'] and selected['group_includes_origin']
    technical=next(r for r in rows if r['price']==91981.4)
    assert not technical['selected'] and selected['reaction_bars']==technical['reaction_bars']
    transfers=[]
    for symbol in ('ETHUSDT','SOLUSDT'):
        report=read(HERE/f'transfer_{symbol}_2025.json')
        pairs=report['comparisons']
        transfers.append(dict(symbol=symbol,raw=report['raw'],pairs=len(pairs),
            turn=sum(r['candidate_has_confirmed_turn'] for r in pairs),
            both=sum(r['candidate_has_confirmed_turn'] and r['incumbent_native_mirror_only_route'] for r in pairs),
            preferred=sum(r['preferred'] for r in pairs),independent_author_validation=False))
    result=dict(author_local_source=usage['id'],primary_knowledge=[c['path'] for c in kb['contexts']],
        history_starts=bars[0]['open_time'][:10],history_ends=last,origin=usage['scope']['date'],
        contacts_after_origin=events,first_local_watch_utc=dates[-1]+'T00:00:00Z',
        after_watch_closed_bars=len(later),after_watch_maximum=max(b['high'] for b in later),
        expired_window_utc=datetime.fromtimestamp(window_end/1000,timezone.utc).isoformat(),
        model_observations=replays, local_author_quality_is_still_discretionary=True,
        group_basis=selected,peer_sharing_reactions=technical,cross_market=transfers)
    (HERE/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(last,len(later),selected['same_side_group'],transfers)


if __name__=='__main__':
    main()
