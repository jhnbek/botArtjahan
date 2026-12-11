"""Follow documented preferred and declined BTC lines at each available genuine decision date."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from levels import HERE, OLD, TRAINING, digest, get_frame, read, save

PREFERENCES = TRAINING / 'contact_LP_credit_20261202/source_preferences_v53.json'
DAY = 86400000


def identify(side):
    raw = side.get('observed_OHLC_identity') or {}
    if not raw:
        return None
    exact = raw['observed_wick_price']
    assert raw['OHLC'][raw['wick']] == exact
    return dict(price=exact, quoted=side['reference_price'], day=raw['bar_open_UTC'][:10],
                close=raw['actual_close_time_ms'], assigned=side['author_explicitly_assigned_this_BSU'],
                role=side['role'])


def outcome(row, other):
    if row is None:
        return None
    link = None
    if row['representative'] == other['price']:
        link = 'representative'
    elif row['stronger'] == other['price']:
        link = 'stronger_neighbor'
    return dict(published=row['decision']=='kept', turn=row['native_turn'],
                reasons=row['reasons'], direct_link_to_other=link,
                representative=row['representative'], stronger=row['stronger'],
                own_ordinary=len(row['touches']), own_exact=len(row['exact']), own_rebounds=len(row['rebounds']))


def main():
    prefs = read(PREFERENCES)
    pairs = [s for s in prefs['preferences'] if s['strict_pairwise_training_eligible']]
    assert all(s['status']=='explicit' for s in pairs)
    pool, dates = {}, defaultdict(set)
    for folder, file in [(OLD,'combined_plan.json'),(HERE,'plan.json')]:
        plan=read(folder/file)
        for j in plan['jobs']:
            if j['symbol'] == 'BTCUSDT':
                key=j['key']
                pool[key] = get_frame(key, [key] if folder==OLD or key in plan.get('shared_keys',[]) else [])
                dates[key].add('original' if folder==OLD else 'additional')
    counts, outputs = Counter(), []
    for pair in pairs:
        pos, neg = [identify(pair[s]) for s in ('preferred','disfavored')]
        out=dict(id=pair['id'],preferred=pos,disfavored=neg,scope=pair['relation_scope'],
                 source_ids=pair['author_source_ids'],rows=[])
        outputs.append(out)
        if pos is None or neg is None:
            out['unavailable']='No exact dated OHLC identity on both sides.'
            continue
        counts['pairs_with_two_dated_identities'] += 1
        label_dates=[r['date'] for side in ('preferred','disfavored')
                     for r in pair[side].get('other_author_observed_bars',[])]
        source_dates={}
        for source_id in pair['author_source_ids']:
            if source_id not in ('A20261127_AUG29_OVER_JUL3_DATED_CONFIRMATIONS',
                                 'A20261120_74900_OVER_76053_CONTACT_QUALITY'):
                continue
            ref=prefs['sources'][source_id]
            source_path=Path(ref['path'])
            assert digest(source_path)==ref['sha256']
            evidence=read(source_path)
            supplied=list(evidence.get('named_preferred_dates',[]))+list(evidence.get('named_other_dates',[]))
            for reason in evidence.get('author_reasons',[]):
                supplied.extend(reason[k] for k in ('date','start','end') if reason.get(k))
            source_dates[source_id]=sorted(set(supplied))
            label_dates.extend(supplied)
        out['supplemental_dated_author_sources']=source_dates
        latest=max(label_dates+[pos['day'],neg['day']])
        out['last_listed_support_day']=latest
        local=Counter()
        for key,frame in sorted(pool.items()):
            cutoff=frame['job']['at']
            if max(pos['close'], neg['close'])>cutoff:
                continue
            raw={(r['origin'],r['price']):r for r in frame['rows']}
            selected=set(frame['variants']['native'])
            pre, dis = [raw.get((v['day'],v['price'])) for v in (pos,neg)]
            published=[v['price'] in selected for v in (pos,neg)]
            a,b=outcome(pre,neg),outcome(dis,pos)
            state=('preferred_only' if published==[True,False] else 'disfavored_only' if published==[False,True]
                   else 'both' if all(published) else 'neither')
            linkage=[x for x in (('preferred_lost_to_other' if a and a['direct_link_to_other'] else None),
                                 ('disfavored_lost_to_other' if b and b['direct_link_to_other'] else None)) if x]
            assert len(linkage)<=1
            local['closed_origins']+=1
            local['both_in_discovery']+=pre is not None and dis is not None
            local[state]+=1
            if linkage:local[linkage[0]]+=1
            out['rows'].append(dict(clock=key,panels=sorted(dates[key]),published_price_state=state,
                directional_link=linkage,exact_origins=dict(preferred=a,disfavored=b),
                listed_support_closed=latest<datetime.fromtimestamp(cutoff/1000,timezone.utc).date().isoformat(),
                both_origin_bars_in_window=frame['history_start']<=min(pos['day'],neg['day'])))
        counts.update({'pairs_with_any_causal_clock':int(bool(local)),
                       'pairs_with_exact_origins_together':int(local['both_in_discovery']>0),
                       'pairs_with_any_direct_comparison':int(local['preferred_lost_to_other']+local['disfavored_lost_to_other']>0)})
        out['counts']=local
    save(HERE/'historical_pair_validation.json',dict(prefs_sha256=digest(PREFERENCES),strict_pairs=len(pairs),
        unique_BTC_cutoffs=len(pool),counts=counts,pairs=outputs,
        interpretation='Each pair was already explained by the author. Clocks are new historical selection observations. '
                       'A missing candidate is not evidence that native ranking preferred its neighbor. Exact dated wick '
                       'identities are distinguished from quoted prices and unassigned candidate origins. Closing of all '
                       'support dates listed on a pair is reported separately and does not prove that all later evidence '
                       'from the narrative was observable. Portfolio performance is not measured here.'))


if __name__=='__main__':
    main()
