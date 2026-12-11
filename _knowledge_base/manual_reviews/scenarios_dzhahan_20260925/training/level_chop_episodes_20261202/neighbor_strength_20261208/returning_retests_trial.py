"""Paired public D1 selector trial for previously observed mirror areas and returning foreign chop."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
from candidate_validation import HERE, market_input, get_frame, public_filter, compact, chart_bands, read, save, digest
from candidate.engine import mirror_group_admission
from transfer_witnesses import discover_author_daily_levels
from returning_chop_retests import additions

DEFAULTS=['BTCUSDT_2025-11-25','BTCUSDT_2025-12-04','BTCUSDT_2025-12-17','BTCUSDT_2025-12-19',
          'BTCUSDT_2025-10-27','VIRTUALUSDT_2026-09-28','LDOUSDT_2026-06-04',
          'ADAUSDT_2026-02-19','1000PEPEUSDT_2026-05-14']


def run(key):
    raw,clock,item,refs=market_input(key)
    raw=raw[-365:]
    dest=HERE/'returning_chop_retest_trials'
    dest.mkdir(exist_ok=True)
    file=dest/(key+'.json')
    config=dict(day=key,input_days=len(raw),from_D1=raw[0]['open_time'][:10],sources=refs,
                code=digest(Path(__file__)),policy=digest(HERE/'returning_chop_foundation.py'),retests=digest(HERE/'returning_chop_retests.py'))
    if file.exists() and read(file)['configuration']==config:return key,'cached'
    history=HERE/'history_scope'/(key+'.json')
    frame=get_frame(key,[key] if item['shared'] else []) if item else None
    if frame:
        assert frame['closed_days']==len(raw) and frame['history_start']==config['from_D1']
        previous=set(frame['variants']['native']);published=set(public_filter(raw,previous))
    elif history.is_file():
        short=read(history)['short']
        previous=set(short['selector_kept']);published=set(short['public'])
    else:
        original=discover_author_daily_levels(raw,clock)
        previous={r['price'] for r in original['selection_audit'] if r['decision']=='kept'}
        published={r['price'] for r in original['levels']}
        del original
    native=mirror_group_admission.discover_mirror_groups
    observed=[]
    def enhanced(bars,params,atrs,*,existing_prices):
        established=native(bars,params,atrs,existing_prices=existing_prices)
        all_prices=[*existing_prices,*[p['price'] for p in established]]
        extra=additions(bars,params,atrs,all_prices)
        for profile,proof in extra:
            observed.append(dict(**proof,origin=raw[proof['index']]['open_time'][:10],
                                 known=raw[proof['departure_known_index']]['close_time']))
        return [*established,*[p for p,proof in extra]]
    with patch.object(mirror_group_admission,'discover_mirror_groups',enhanced):
        snap=discover_author_daily_levels(raw,clock)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    audit=snap['selection_audit']
    working={r['price'] for r in audit if r['decision']=='kept'}
    public={r['price'] for r in snap['levels']}
    prices={e['price'] for e in observed}
    named=compact(audit,prices|{85211.1} if key.startswith('BTC') else prices,public)
    if not observed:
        assert previous==working and published==public
    bands=[]
    if frame:
        for b in chart_bands(frame,item['labels']):
            lo,hi=b['pixel_band']
            bands.append(dict(**b,before=any(lo<=p<=hi for p in previous),after=any(lo<=p<=hi for p in working),
                              public_before=any(lo<=p<=hi for p in published),public_after=any(lo<=p<=hi for p in public)))
    save(file,dict(configuration=config,new_raw=observed,named=named,added=sorted(working-previous),
                   removed=sorted(previous-working),public_added=sorted(public-published),public_removed=sorted(published-public),bands=bands))
    return key,len(observed),sorted(working-previous),sorted(previous-working)

if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('keys',nargs='*')
    parser.add_argument('--workers',type=int,default=1)
    args=parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(run,args.keys or DEFAULTS):
            print(*result,flush=True)
