"""Apply dated author supervision to the chart register without changing the historical selector."""
from collections import Counter
from review_data import HERE, PREVIOUS, TRAIN, read, save, digest, stamp
from datetime import datetime

def eligible(fact, clock_ms):
    if fact['formation_timeframe']!='1D':
        raise ValueError('Daily level identity requires a D1 source')
    return stamp(fact['first_available_after_close'])<=clock_ms

def main():
    anchors={v['scenario']:v for v in read(HERE/'D1_anchors.json')}
    prior=read(PREVIOUS/'authored_prices.json')['references']
    for sid,day in [(198,'2026-01-31'),(359,'2026-06-02')]:
        v=next(r for r in prior if r['scenario']==sid)
        ref=v['public_market']['daily']
        file=TRAIN.parent/ref['path']; assert digest(file)==ref['sha256']
        b=next(b for b in read(file)['bars'] if b['open_time'][:10]==day)
        wick='low' if sid==198 else 'high';assert b[wick]==v['price']
        anchors[sid]=dict(scenario=sid,market=v['instrument'],price=v['price'],formation_timeframe='1D',author_date=day,
            exchange_price=b[wick],first_available_after_close=b['close_time'],original_decision=v['scenario_decision'],source=ref,wick=wick)
    reference=read(PREVIOUS/'working_reference.json')
    decisions=read(PREVIOUS/'decision_clock_levels.json')['rows']
    by_case={r['scenario']:r for r in decisions}
    scores=[]
    for r in reference['lines']:
        if r['price_source']!='explicit_author_price':continue
        sid=r['scenario'];fact=anchors[sid];decision=by_case[sid]
        assert fact['price']==r['working_price']==decision['explicit_price']
        r['D1_origin']=fact
        r['eligible_as_dated_target_at_snapshot']=eligible(fact,stamp(r['snapshot']))
        r['eligible_as_dated_target_at_entry']=eligible(fact,stamp(decision['decision']))
        r['chart_use']='retrospective_level_and_entry_study' if sid in (96,99) else 'dated_D1_source'
        scores.append(dict(scenario=sid,level=r['working_price'],snapshot_eligible=r['eligible_as_dated_target_at_snapshot'],
            decision_eligible=r['eligible_as_dated_target_at_entry'],snapshot_selected=decision['pre_signal_day']['selected'],
            decision_selected=decision['at_decision']['selected']))
    reference.update(source_register_sha256=digest(PREVIOUS/'working_reference.json'),latest_author_source_sha256=digest(HERE/'author_replies.json'),
        formation_policy='Only closed D1 bars may establish a daily level. Image timeframe describes the drawing. An estimate from an image is not dated origin evidence.',
        six_reviewed_dated_scores=scores)
    assert sum(r['snapshot_eligible'] for r in scores)==3 and sum(r['decision_eligible'] for r in scores)==4
    save(HERE/'working_reference.json',reference)
    changed=read(PREVIOUS/'departure_effect.json')['dated_snapshot_changes']
    assert len(changed)==9 and all({r['price'] for r in c['added']}=={86148.4} for c in changed)
    save(HERE/'selector_decisions.json',dict(earlier_panel=403,published_changes=len(changed),BTC_rejected_additions=[
        dict(clock=c['clock'],origin=c['added'][0]['origin'],added=86148.4) for c in changed],promote_PN_change=False,
        historical_decision_scores=scores,confirmed_choices=read(HERE/'author_replies.json')['working_choices'],
        independent_non_BTC_turn_replacement_validated=False,
        VIRTUAL='Author rejected both lines. A positive non-BTC transfer has not been established. No changes to native rule.'))

if __name__=='__main__':main()
