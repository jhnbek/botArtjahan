"""Compare both D1 changes together with their two independent single-change selectors."""
from argparse import ArgumentParser
from pathlib import Path

from candidate_validation import HERE, digest, market_input, read
from combined_daily_validation import algorithm
from dated_turn_transfer import engine, rule, sources
from december_selection import publish_record
from final_peer_replay import raw_identity
from post_chop_reaction_probe import observe_separate_contact
from snapshot_runtime_check import cached_geometry


def replay(key):
    full, at, _, refs=market_input(key)
    bars=full[-365:]
    fn, version, _=algorithm('confirmed_returns')
    baseline=HERE/'confirmed_returns_panel'/(key+'.json')
    if not baseline.exists():
        baseline=HERE/'BTC_pair_origins'/(key+'.json')
    arms={'original':baseline,'turn':HERE/'dated_turn_transfer'/(key+'.json'),
          'contact':HERE/'post_chop_new_contact'/(key+'.json')}
    original,turn,contact=(read(arms[k]) for k in ('original','turn','contact'))
    assert original['configuration']['algorithm']==turn['configuration']['algorithm']==contact['configuration']['version']==version
    assert original['configuration']['sources']==turn['configuration']['sources']==contact['configuration']['sources']==refs
    assert contact['configuration']['clock']==at==turn['configuration']['at']==bars[-1]['close_time_ms']
    folder=HERE/'joint_chop_turn'
    folder.mkdir(exist_ok=True)
    file=folder/(key+'.json')
    config=dict(key=key,clock=at,days=len(bars),version=version,sources=refs,study=digest(Path(__file__)),
                turn_method=sources(),contact_method=digest(HERE/'post_chop_reaction_probe.py'),
                controls={k:digest(f) for k,f in arms.items()})
    if file.exists() and read(file)['configuration']==config:
        return read(file)
    contacts=set()
    turns=[]
    with cached_geometry(fn), rule(fn,turns), observe_separate_contact(engine(fn,'level_selection'),contacts):
        snapshot=fn(bars,at)
    audit=snapshot['selection_audit']
    assert snapshot['no_teacher_inputs'] and snapshot['closed_D1_count']==len(bars) and snapshot['as_of_ms']==at
    fingerprint=raw_identity(audit)
    assert fingerprint==original['raw_sha256']==contact['raw_sha256']==turn['raw_sha256']
    by_price={r['price']:r for r in audit}
    results=dict(original=original,turn=turn,contact=contact,combined=dict(
        working=sorted(q for q,r in by_price.items() if r['decision']=='kept'),public=sorted(r['price'] for r in snapshot['levels'])))
    assert set(results['combined']['public'])<=set(results['combined']['working'])
    measured=[]
    for band in read(HERE/'december_panel'/'trial'/(key+'.json'))['chart_lines']:
        if band['timeframe']!='1D':
            continue
        lo,hi=band['pixel_band']
        matches={name:{field:[q for q in rows[field] if lo<=q<=hi] for field in ('working','public')} for name,rows in results.items()}
        paths={}
        for q in by_price:
            if not lo<=q<=hi:
                continue
            chain=[]
            visited=set()
            price=q
            while price in by_price and price not in visited:
                visited.add(price)
                row=by_price[price]
                peer=row.get('representative_price') or row.get('stronger_price')
                chain.append(dict(price=price,origin=row['bsu_time'],decision=row['decision'],reasons=row['reasons'],peer=peer))
                if not peer:
                    break
                price=peer
            paths[str(q)]=chain
        measured.append(dict(scenario=band['scenario'],split=band['case_split'],band=[lo,hi],matches=matches,combined_paths=paths))
    deltas={field:{name:dict(added=sorted(set(rows[field])-set(original[field])),removed=sorted(set(original[field])-set(rows[field])))
                   for name,rows in results.items() if name!='original'} for field in ('working','public')}
    result=dict(configuration=config,raw_sha256=fingerprint,quotes=results['combined'],deltas=deltas,bands=measured,
                independent_contact_recoveries=len(contacts),filtered_turns=turns)
    publish_record(file,result)
    print(key,deltas['working']['combined'],[(r['scenario'],r['matches']['combined']) for r in measured],flush=True)
    return result


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('keys',nargs='+')
    for key in parser.parse_args().keys:
        replay(key)
