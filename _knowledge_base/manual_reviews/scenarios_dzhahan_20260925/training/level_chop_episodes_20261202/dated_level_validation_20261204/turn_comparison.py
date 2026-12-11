"""Test structural context only for supplemental current-leg turns, leaving the base detector intact."""
from contextlib import contextmanager
import sys
from replay import HERE, TRAINING, DAY, date_of, digest, discover_author_daily_levels, read, save
from frames import MARKET, ROOT
from candidate.engine import current_leg_context as leg
from candidate.engine.level_discovery import Bar, DiscoveryParams, inflection_anchors, swing_pivots

WING=DiscoveryParams().pivot_wing
CUTOFFS=('2025-08-22','2025-12-17','2026-01-14','2026-09-23')
ARCHIVE=ROOT/'_knowledge_base/manual_reviews/channel_review_20260922/review.json'


@contextmanager
def trial_rule(ledger):
    original=leg.current_leg_context

    def require_earlier_swing(bars,index,kind,anchors):
        context=original(bars,index,kind,anchors)
        if context is None:
            return None
        parent=context['parent_index']
        # The complete fractal (both wings) must have been visible before/at the parent bar close.
        previous=[j for j,side in swing_pivots(bars[:parent+1],WING) if side==kind]
        if not previous:
            return context
        swing=previous[-1]
        assert swing+WING<=parent<index and context['parent_confirmation_index']<index
        beyond=(bars[index].close<bars[swing].close if kind=='L' else bars[index].close>bars[swing].close)
        ledger[(index,kind)]=dict(day=date_of(bars[index].open_time),side=kind,
            parent=date_of(bars[parent].open_time),previous_swing=date_of(bars[swing].open_time),
            previous_close=bars[swing].close,current_close=bars[index].close,passes=beyond)
        return context if beyond else None

    leg.current_leg_context=require_earlier_swing
    try:
        yield
    finally:
        leg.current_leg_context=original


def public_roles(audit):
    return {(r['bsu_time'][:10],r['price']):dict(decision=r['decision'],turn=r['confirmed_inflection'],
                types=sorted(r['type_confluence']['types']),reason=r['reasons'],representative=r.get('representative_price'))
            for r in audit}


def labels():
    manual=read(ARCHIVE)['cases']
    all_cases={(r['bsu_date'],r['robot_price']):dict(id=r['id'],turn=r['expected_inflection'],reason=r['reason'])
               for r in manual if r.get('bsu_date') and r['id'] not in ('case_04','case_05','case_06')}
    # Case 04 names March in the note while its row is tied to September. Verify later choices for 05/06 separately.
    benchmark=read(TRAINING/'level_revision_20261013/history/benchmark.json')['records']
    for id_,price in [('M09',81787.),('M13',97963.2),('M14',107432.6),('M19',125849.7)]:
        r=next(r for r in benchmark if r['id']==id_)
        day,=r['expected_origin_dates']
        all_cases[day,price]=dict(id=id_,turn=True,reason=r['saved_author_wording']['note'])
    return all_cases


def full(cutoff):
    bars=[r for r in read(MARKET)['bars'] if r['open_time'][:10]<cutoff]
    at=bars[-1]['open_time_ms']+DAY
    assert date_of(at)==cutoff
    base=public_roles(discover_author_daily_levels(bars,at)['selection_audit'])
    traced={}
    with trial_rule(traced):
        trial=public_roles(discover_author_daily_levels(bars,at)['selection_audit'])
    known=labels()
    changes=[]
    controls=[]
    for key in sorted(base.keys()|trial.keys()|known.keys()):
        day,price=key
        if day>=cutoff:
            continue
        a,b=base.get(key),trial.get(key)
        item=dict(day=day,price=price,native=a,trial=b)
        if a!=b:
            changes.append(item)
        if key in known:
            controls.append(dict(**item,author=known[key]))
    def selected(rows):
        return sorted(p for (_,p),r in rows.items() if r['decision']=='kept')
    before,after=selected(base),selected(trial)
    folder=HERE/'turn_replays'
    folder.mkdir(exist_ok=True)
    save(folder/(cutoff+'.json'),dict(as_of=cutoff,closed_days=len(bars),native_count=len(base),trial_count=len(trial),
        native_working=before,trial_working=after,removed=sorted(set(before)-set(after)),
        added=sorted(set(after)-set(before)),changes=changes,control_cases=controls,context_checks=list(traced.values()),
        archive=ARCHIVE.relative_to(ROOT).as_posix(),archive_sha256=digest(ARCHIVE)))
    print(cutoff,len(changes),'changed working',sorted(set(before)^set(after)),flush=True)


def anchors_only():
    bars=[Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in read(MARKET)['bars']]
    params=DiscoveryParams()
    base=inflection_anchors(bars,params)
    ledger={}
    with trial_rule(ledger):
        trial=inflection_anchors(bars,params)
    rows=[]
    for key in sorted(base.keys()|trial.keys()):
        i,side=key
        native,alt=base.get(key),trial.get(key)
        rows.append(dict(day=date_of(bars[i].open_time),kind=side,price=bars[i].low if side=='L' else bars[i].high,
            native_confirmed=(native or {}).get('status')=='confirmed',trial_confirmed=(alt or {}).get('status')=='confirmed',
            native_known=date_of(bars[native['confirmation_index']].open_time+DAY) if native else None,
            trial_known=date_of(bars[alt['confirmation_index']].open_time+DAY) if alt else None,
            context=ledger.get(key)))
    save(HERE/'turn_anchors.json',dict(price_source=MARKET.relative_to(ROOT).as_posix(),
        bars=len(bars),last_closed_utc=date_of(bars[-1].open_time+DAY),rows=rows,context_checks=list(ledger.values())))


if __name__=='__main__':
    if sys.argv[1]=='anchors':
        anchors_only()
    else:
        for day in sys.argv[1:]:
            if day not in CUTOFFS: raise ValueError(day)
            full(day)
