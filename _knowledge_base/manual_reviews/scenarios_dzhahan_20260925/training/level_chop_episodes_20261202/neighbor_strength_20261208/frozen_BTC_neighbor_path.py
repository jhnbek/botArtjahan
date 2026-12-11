"""Resolve each native rejection edge on the frozen BTC January history, including intermediate prices."""
from pathlib import Path
from btc_frozen_comparison import MARKET
from candidate_validation import HERE, read, digest
from combined_daily_validation import algorithm
from december_selection import publish_record
from snapshot_runtime_check import cached_geometry
from final_peer_replay import raw_identity

def main():
    before=HERE/'december_frozen'/'confirmed_returns'/'2026-01-14.json'; ref=read(before)
    cfg=ref['configuration'];fn,version,_=algorithm('confirmed_returns')
    assert cfg['version']==version and digest(MARKET)==cfg['market']
    raw=[b for b in read(MARKET)['bars'] if b['open_time_ms']+86_400_000<=cfg['cutoff']]
    assert len(raw)==cfg['bars'] and raw[-1]['open_time_ms']+86_400_000==cfg['cutoff']
    with cached_geometry(fn):snap=fn(raw,cfg['cutoff'])
    rows={r['price']:r for r in snap['selection_audit']}
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
    assert raw_identity(snap['selection_audit'])==ref['raw_sha256']
    working=sorted(p for p,r in rows.items() if r['decision']=='kept')
    public=sorted(r['price'] for r in snap['levels'])
    assert working==ref['working'] and public==ref['public']
    paths={};details={}
    for candidate in (85211.1,85007.7,86113.6,86148.4,117896.7,111968.0):
        chain=[];q=candidate
        while q in rows and q not in chain:
            chain.append(q);r=rows[q];own=r['independent_strength']
            peer=r.get('representative_price') or r.get('stronger_price')
            details[q]=dict(origin=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons'],next_price=peer,
                working=q in working,public=q in public,ordinary_days=len({e['index'] for e in own['touch_entry_evidence']['ordinary_contacts']}),
                independent_turn=own['confirmed_inflection'],own_score=own['score'],own_fast_departures=len(own['reaction_episodes']))
            if not peer or r['decision']=='kept':break
            q=peer
        paths[candidate]=chain
    publish_record(HERE/'BTC_449_Jan14_neighbor_path.json',dict(receipt=digest(before),market=digest(MARKET),
        study=digest(Path(__file__)),algorithm=version,cutoff=cfg['cutoff'],supplied_D1=len(raw),paths=paths,decisions=details,
        interpretation='Recorded rejection pointers only. A path through an excluded intermediate price is a sequence of separate decisions.'))
    print(paths,flush=True)

if __name__=='__main__':main()
