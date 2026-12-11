"""Resolve the native BTC rival chains, independently verify WLD control clocks and compare XAUT stop choices."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from candidate_validation import HERE, digest, market_input, read
from december_selection import publish_record
from later_wick_availability import older_repository_history
from own_contact_cycles import describe

DAY = 86_400_000


def btc(record):
    source = record('BTC_pair_origin_decisions.json')
    assert source['eligible_clocks'] == source['completed_clocks'] and not source['pending']
    decisions = {}
    seen = defaultdict(list)
    for r in source['rows']:
        if r['outcome'] != 'neither':
            continue
        key = r['key']
        if key not in decisions:
            decisions[key] = record('BTC_pair_origins/'+key+'.json')
        q = r['prices'][0]
        seen[key,q].append(r['pair'])
    reasons = Counter()
    details = []
    for (key, q), pair_ids in sorted(seen.items()):
        d = decisions[key]
        path = []
        current = q
        while True:
            if current in path:
                terminal = 'cyclic'
                break
            path.append(current)
            r = d['details'][str(current)]
            if not r['raw']:
                terminal = 'no_native_origin'
                break
            if r['decision']=='kept':
                terminal = 'working_neighbor'
                break
            if r['compared_to'] is None:
                terminal = '+'.join(r['reasons'])
                break
            current = r['compared_to']
        reasons[terminal]+=1
        details.append(dict(key=key, preferred=q, pair_labels=pair_ids, path=path, terminal=terminal))
    assert sum(len(v) for v in seen.values())==45 and sum(reasons.values())==len(details)
    direct_pairs=Counter(r['pair'] for r in source['rows'] if r['direct_competitor'])
    return dict(observed=source['counts'], direct=source['categories']['direct_competitor'],direct_pair_ids=direct_pairs,
                missed_pair_dates=45, distinct_missed_price_dates=len(details),
                missed_by_price=Counter(str(q) for _,q in seen), terminal=reason_counts(reasons), details=details)


def reason_counts(counts):
    return dict(sorted(counts.items()))


def wld(record):
    records=[]
    folder=HERE/'mirror_prior_gate'
    prior=HERE/'confirmed_mirror_own_reactions'
    assert {f.name for f in folder.glob('*.json')}=={f.name for f in prior.glob('*.json')}
    for file in sorted(folder.glob('*.json')):
        r=record('mirror_prior_gate/'+file.name)
        cfg=r['configuration']
        assert cfg['study']==digest(HERE/'mirror_prior_gate.py') and cfg['previous']==digest(prior/file.name)
        raw,_,_,refs=market_input(cfg['key'])
        if file.name.startswith('from_listing'):
            extra,ref=older_repository_history(cfg['key'].partition('_')[0], raw[0]['open_time_ms'])
            raw,refs=extra+raw,[ref,*refs]
        else:
            raw=raw[-365:]
        bars=[b for b in raw if b['close_time_ms']<=cfg['clock']]
        assert cfg['sources']==refs and len(bars)==cfg['supplied_D1']
        assert bars[-1]['close_time_ms']==cfg['clock']
        from all_wick_scope import modules
        working,_=modules()[-1].daily_level_history(bars,interval='1d',as_of_ms=cfg['clock'])
        for accepted in r['gated']:
            q,origin=accepted['price'],accepted['origin']
            history=[b for b in working if b['close_time_ms']<=origin]
            eps=describe(history,q)['early_movements']
            assert len(eps)>=2 and all(a['end']<b['start'] for a,b in zip(eps,eps[1:]))
            assert accepted['mirror_closed'] < accepted['foreign_LP2_closed'] <= cfg['clock']
        for blocked in r['blocked']:
            history=[b for b in bars if blocked['window_start']<=b['open_time_ms'] and b['close_time_ms']<=blocked['origin']]
            proof=describe(history,blocked['price'])['early_movements'] if history else []
            assert proof==blocked['prior_episodes'] and len(proof)<2
        for e in r['recovered_reactions']:
            assert e['known_at_ms']<=cfg['clock'] and e['known_at_ms']>=e['foreign']['foreign_LP2_closed']
        records.append(dict(name=file.stem,clock=cfg['clock'],admitted=[o['price'] for o in r['gated']],
                            rejected=[o['price'] for o in r['blocked']],changes=r['changes']))
    controls=[r for r in records if r['name'].startswith('panel_')]
    return dict(control_count=len(controls), controls_with_changes=[r['name'] for r in controls if any(r['changes'].values())],
                dates=records)


def xaut(record):
    result=record('XAUT275_successful_entries.json')
    rows=result['completed_prices']
    assert len(rows)==len(result['all_prices'])==5 and result['target_R']==3
    assert [r['price'] for r in rows]==result['all_prices']
    signatures=[]
    for r in rows:
        signals=r['signals']
        outcomes={}
        for variant, counts in r['counts'].items():
            outcomes[variant]=[s['exits'][variant]['result'] for s in signals]
            assert dict(Counter(outcomes[variant]))==counts
        ids=[(s['signal']['utc'],s['signal']['direction'],s['signal']['entry']) for s in signals]
        assert len(set(ids))==len(ids)
        signatures.append((ids,outcomes))
        for row in signals:
            s=row['signal']
            assert s['permission_ms']<=s['observed_at_ms'] and abs(s['entry']/r['price']-1)<=.003
            assert result['utc_start']<=s['utc']<result['cutoff']
            for e in row['exits'].values():
                if e['result']!='no_causal_stop':
                    assert s['utc']<=e['known_utc']<=result['cutoff']
    assert signatures[1:]==[signatures[1]]*4
    return dict(utc_start=result['utc_start'], as_of=result['cutoff'], target_R=result['target_R'],
                lower=dict(price=rows[0]['price'], signals=signatures[0][0], counts=rows[0]['counts']),
                upper=dict(tested=[r['price'] for r in rows[1:]], signals=signatures[1][0], counts=rows[1]['counts']))


def main():
    references={}
    def record(name):
        references[name]=digest(HERE/name)
        return read(HERE/name)
    out=dict(BTC=btc(record), mirror=wld(record), XAUT275=xaut(record), source_sha256=references,
             method=digest(Path(__file__)))
    publish_record(HERE/'completed_author_comparisons.json',out)
    print(out['BTC']['distinct_missed_price_dates'],out['BTC']['terminal'],out['mirror']['control_count'],
          out['mirror']['controls_with_changes'], 'upper/lower fills', len(out['XAUT275']['upper']['signals']),len(out['XAUT275']['lower']['signals']),flush=True)


if __name__=='__main__':
    main()
