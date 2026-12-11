"""Audit both the requested WLD mirror and the two neighbors displaced by ordinary native selection."""
from contextlib import nullcontext
from pathlib import Path
from candidate_validation import HERE, market_input, read, digest
from combined_daily_validation import algorithm
from confirmed_mirror_own_reaction import alternative
from later_wick_availability import older_repository_history
from snapshot_runtime_check import cached_geometry
from december_selection import publish_record

def main():
    key='WLDUSDT_2024-10-30'
    raw,at,_,sources=market_input(key)
    extra,ref=older_repository_history('WLDUSDT',raw[0]['open_time_ms'])
    assert extra[-1]['close_time_ms']==raw[0]['open_time_ms']
    raw=extra+raw; sources=[ref,*sources]
    fn,version,_=algorithm('confirmed_returns')
    files={'stock':HERE/'WLD_from_listing_native.json','trial':HERE/'confirmed_mirror_own_reactions'/'from_listing_WLDUSDT_2024-10-30_2024-10-29.json'}
    report={}
    for arm,file in files.items():
        expected=read(file)
        with cached_geometry(fn), alternative(fn,raw,{}) if arm=='trial' else nullcontext():
            snap=fn(raw,at)
        rows={r['price']:r for r in snap['selection_audit']}
        working=sorted(q for q,r in rows.items() if r['decision']=='kept')
        shown=sorted(r['price'] for r in snap['levels'])
        assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(raw)
        assert working==expected['working'] and shown==expected['public']
        details={}
        front=[2.145,2.457,2.46,2.532,2.675]
        while front:
            q=front.pop()
            if q in details:continue
            if q not in rows:
                details[q]=dict(raw=False)
                continue
            r=rows[q];strength=r['independent_strength']
            peer=r.get('representative_price') or r.get('stronger_price')
            details[q]=dict(raw=True,origin=r['bsu_time'][:10],decision=r['decision'],reasons=r['reasons'],next_price=peer,
                displayed=q in shown,own_score=strength['score'],own_fast_departures=len(strength['reaction_episodes']),
                stock_scope_departures=len(r['reaction_episodes']),own_contact_days=len({e['index'] for e in strength['touch_entry_evidence']['ordinary_contacts']}))
            if peer:front.append(peer)
        report[arm]=dict(reference=digest(file),details=details,working=working,public=shown)
    publish_record(HERE/'WLD_neighbor_changes_20241030.json',dict(clock=at,sources=sources,algorithm=version,
        study=digest(Path(__file__)),probes=report,scope='Prices are extracted from two complete normal snapshots with the same bars. They are never supplied to discovery.'))
    print({k:{q:(r.get('decision'),r.get('next_price')) for q,r in arm['details'].items()} for k,arm in report.items()},flush=True)

if __name__=='__main__':main()
