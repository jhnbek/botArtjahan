"""Compare two actual wick prices on their common, independently observed contacts."""
from collections import Counter, defaultdict
from math import fsum, isclose
from frames import HERE, STAGE, TRAINING, MARKET, PARAMS, date_of, load_frames, read, same_price_zone, save


def contact_keys(row):
    return {(day,side) for day,side,_ in row['touches']}


def rebound_keys(row):
    return {(day,side) for day,side,_ in row['rebounds']}


def compare(left,right,history):
    common=sorted(contact_keys(left) & contact_keys(right))
    rebounds=sorted(set(common) & rebound_keys(left) & rebound_keys(right))
    prices=[history[day]['low' if side=='L' else 'high'] for day,side in common]
    def metrics(row):
        gaps=[abs(x-row['price']) for x in prices]
        return dict(price=row['price'],origin=row['origin'],exact=sum(x==row['price'] for x in prices),
                    total_wick_error=fsum(gaps),independent_mirror=row['mirror_pair'])
    a,b=metrics(left),metrics(right)
    mirror={side for _,side in common}=={'L','H'}
    zone=(same_price_zone(left['zone'],right['zone'],PARAMS)
          and same_price_zone(right['zone'],left['zone'],PARAMS))
    preferred=None
    if zone and mirror and rebounds and a['independent_mirror'] and b['independent_mirror']:
        for x,y in ((a,b),(b,a)):
            if (x['exact']>y['exact'] and x['total_wick_error']<y['total_wick_error']
                    and not isclose(x['total_wick_error'],y['total_wick_error'],abs_tol=1e-9,rel_tol=1e-12)):
                preferred=x['price']
    return dict(left=a,right=b,common_contacts=common,common_rebounds=rebounds,
        common_mirror=mirror,same_zone_both_directions=zone,preferred=preferred)


def run(frames, destination=HERE, check_labels=True):
    btc=read(MARKET)['bars']
    wld_source=read(next((STAGE/'remaining_levels').glob('WLDUSDT*_from_2024*')))['source']
    wld=read(TRAINING/wld_source)['bars']
    data=[]
    proposals={}
    tasks=defaultdict(list)
    for frame in frames:
        tag=frame['tag']
        symbol=frame.get('symbol', 'WLDUSDT' if tag=='WLD' else 'BTCUSDT')
        if symbol in ('WLDUSDT','BTCUSDT'):
            bars=wld if symbol=='WLDUSDT' else btc
        else:
            bars=read(TRAINING/frame['history_ref'])['bars']
        history={b['open_time'][:10]:b for b in bars
                 if b['open_time_ms']+86400000<=frame['cutoff']}
        by_price={r['price']:r for r in frame['rows']}
        working={p for p,r in by_price.items() if r['decision']=='kept'}
        suggestions=defaultdict(set)
        for kept in sorted(working):
            for r in frame['rows']:
                if r['price'] in working:
                    continue
                winner=by_price[kept]
                if not same_price_zone(r['zone'],winner['zone'],PARAMS):
                    continue
                result=compare(r,winner,history)
                if result['preferred']==r['price']:
                    suggestions[kept].add(r['price'])
                tasks[(symbol,r['price'],r['origin'],kept,winner['origin'])].append(dict(
                    frame=tag,at=date_of(frame['cutoff']),native_reason=r['reasons'],**result))
        # Never cascade moves or guess the winner of a many-to-one competition.
        owners=Counter(p for alternatives in suggestions.values() for p in alternatives)
        moves={p:next(iter(alternatives)) for p,alternatives in suggestions.items() if
               len(alternatives)==1 and owners[next(iter(alternatives))]==1}
        trial=(working-moves.keys())|set(moves.values())
        assert len(trial)==len(working)
        proposals[tag]=moves
        data.append(dict(frame=tag,cutoff=date_of(frame['cutoff']),native=sorted(working),trial=sorted(trial),
            proposed_replacements=[dict(native=old,trial=new) for old,new in sorted(moves.items())],
            ambiguous=[dict(native=p,alternatives=sorted(a)) for p,a in suggestions.items() if p not in moves]))
    prefs=read(TRAINING/'contact_LP_credit_20261202/source_preferences_v53.json')
    comparisons=[]
    for review in prefs['preferences'] if check_labels else []:
        if not (review.get('status')=='explicit' and review.get('strict_pairwise_training_eligible')
                and review.get('pairwise_label')==1):
            continue
        good,bad=(review[k]['reference_price'] for k in ('preferred','disfavored'))
        anchors=[review[k].get('observed_OHLC_identity') or {} for k in ('preferred','disfavored')]
        case=dict(id=review['id'],author_choice=good,alternative=bad,frames=[])
        for frame in frames:
            if frame['tag']=='WLD':
                continue
            rows={r['price']:r for r in frame['rows']}
            if good not in rows or bad not in rows:
                continue
            if any(a.get('bar_open_UTC') and rows[p]['origin']!=a['bar_open_UTC'][:10]
                   for p,a in zip((good,bad),anchors)):
                continue
            history={b['open_time'][:10]:b for b in btc if b['open_time_ms']+86400000<=frame['cutoff']}
            comp=compare(rows[good],rows[bad],history)
            case['frames'].append(dict(frame=frame['tag'],**comp))
        comparisons.append(case)
    report=dict(method='Price comparison only in a native zone: same ordinary contacts on both sides, '
        'a shared independently confirmed rebound, an own mirror for both, more exact shared wicks and '
        'less total price error. Ambiguous substitutions are left unchanged.',
        frames=data,independent_review_pairs=comparisons,unique_geometry_pairs=len(tasks),
        pair_observations=sum(map(len,tasks.values())),
        comparisons=[dict(market=k[0],candidate=k[1],candidate_origin=k[2],native=k[3],
            native_origin=k[4],observations=v) for k,v in sorted(tasks.items())])
    save(destination/'price_comparisons.json',report)
    print('Direct price pairs',len(tasks),'frame observations',report['pair_observations'])
    for f in data:print(f['frame'],f['proposed_replacements'])
    return report


if __name__=='__main__':
    run(load_frames())
