"""Verify the author's WLD reference on its original bar clock and preserve the literal date."""
import hashlib
import json
from dated_levels import HERE, MARKET, TRAINING, discover_author_daily_levels

def read(path):
    return json.loads(path.read_bytes())


def main():
    author=read(HERE/'WLD_author.json')
    path=HERE.parent/'remaining_levels/WLDUSDT_2024-09-25_from_2024-01-01.json'
    replay=read(path)
    source=TRAINING/replay['source']
    market=read(source)
    assert market['identity']['symbol']==author['symbol'] and market['identity']['category']==author['category']
    assert replay['cutoff']==author['as_of_utc'][:10]
    by_day={b['open_time'][:10]:b for b in market['bars']}
    level=author['working_reference']
    robot=author['robot_reference']
    inspected={}
    dates=[*author['anchors'],author['september_date_in_question'],author['explicit_september_date']]
    for day in sorted(dates):
        bar=by_day[day]
        side=min(('low','high'),key=lambda k:abs(bar[k]-level))
        inspected[day]=dict(known_at=bar['close_time'],within_original_history=bar['close_time']<=author['as_of_utc'],
            open=bar['open'],high=bar['high'],low=bar['low'],close=bar['close'],
            nearest_extreme=side,distance_percent=100*(bar[side]/level-1))
    assert inspected['2024-10-23']['low']>level and inspected['2024-10-29']['high']<level
    assert inspected['2024-11-14']['within_original_history'] is False
    assert inspected['2024-09-25']['high']==level and inspected['2025-09-25']['high']==1.3549
    prefix=[b for day,b in sorted(by_day.items()) if '2024-01-01'<=day<replay['cutoff']]
    assert len(prefix)==replay['closed_D1'] and prefix[-1]['close_time']==author['as_of_utc']
    contacts={str(price):[dict(day=b['open_time'][:10],side=k) for b in prefix
                for k in ('low','high') if b[k]==price] for price in (level,robot)}
    assert replay['nearest_working']['price']==robot
    assert not any(r['decision']=='kept' for r in replay['audit_rows_at_price'] if r['price']==level)
    report=dict(author_source='WLD_author.json',exchange_source=replay['source'],
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),cutoff=author['as_of_utc'],
        author_working_price=level,robot_working_price=robot,
        selection_discrepancy_price=robot-level,gap_pct=100*(robot/level-1),author_reason=author['author_rationale'],
        dated_OHLC=inspected,exact_wicks_known_at_cutoff=contacts,
        september_2024_interpretation='matches the question and OHLC; literal 2025 date recorded separately',
        november_used_for_2024_10_30_selection=False,
        author_confirms_september_bar_as_inflection=None,
        numerator_is_one_independently_reviewed_reference=True,autonomous_exact_selection_matches=False)
    archive=TRAINING/'contact_LP_credit_20261202/source_preferences_v53.json'
    prefs=read(archive)['preferences']
    btc=read(MARKET)['bars']
    def exact_days(price):
        return [b['open_time'][:10] for b in btc if price in (b['high'],b['low'])]
    controls=[]
    for pair in prefs:
        if pair.get('status')!='explicit' or not pair.get('strict_pairwise_training_eligible') or pair.get('pairwise_label')!=1:
            continue
        wanted,other=(pair[k]['reference_price'] for k in ('preferred','disfavored'))
        a,b=exact_days(wanted),exact_days(other)
        controls.append(dict(id=pair['id'],preferred=wanted,other=other,preferred_exact_days=a,
            other_exact_days=b,result='supports' if len(a)>len(b) else 'opposes' if len(a)<len(b) else 'tie'))
    report['exact_repetition_control']=dict(reference_source=archive.relative_to(TRAINING).as_posix(),
        market_source=MARKET.relative_to(TRAINING).as_posix(),last_closed_day=btc[-1]['open_time'][:10],
        retrospective=True,close_repetitions_and_reactions_scored=False,comparisons=controls,
        counts={key:sum(r['result']==key for r in controls) for key in ('supports','opposes','tie')})
    (HERE/'WLD_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    snap=discover_author_daily_levels(prefix,prefix[-1]['close_time_ms'])
    native=[r for r in snap['selection_audit'] if r['decision']=='kept']
    assert snap['no_teacher_inputs'] and sum(r['price']==robot for r in native)==1
    assert not any(r['price']==level for r in native)
    assert any(r['price']==robot and r['bsu_time'][:10]=='2024-07-23' for r in native)
    working=[dict(display_price=level if r['price']==robot else r['price'],
                  native_price=r['price'],native_origin=r['bsu_time'][:10],
                  author_review='WLD_author.json' if r['price']==robot else None) for r in native]
    assert len(set(r['display_price'] for r in working))==len(native)
    assert set(r['display_price'] for r in working)^set(r['price'] for r in native)=={level,robot}
    view=dict(market=author['symbol'],interval='D1',as_of_utc=author['as_of_utc'],
        scope='author-reviewed chart at the original date',independent_automatic_prediction=False,
        review='WLD_author.json',verification='WLD_check.json',native_working_count=len(native),
        reviewed_chart_levels=working,automatic_order_execution_allowed=False)
    (HERE/'WLD_working_2024-10-30.json').write_text(json.dumps(view,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Reviewed WLD chart:',len(working),'levels, one representative changed.')



if __name__=='__main__':
    main()
