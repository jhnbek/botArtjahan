"""Apply archived negative marker decisions to exactly the reviewed bar, side and line."""
from frames import HERE, MARKET, load_frames, read, save


def run(frames):
    labels = read(HERE/'author_cases.json')['cases']
    markers = [r for r in labels if r['kind']=='negative_confirmation_link']
    excluded = {(r['price'], r['origin'], r['marker_day'], r['marker_side']):r for r in markers}
    bars = {r['open_time'][:10]:r for r in read(MARKET)['bars']}
    changed = []
    frames_checked = []
    for frame in frames:
        if frame['tag']=='WLD':
            continue
        checked = retained = 0
        for r in frame['rows']:
            for day, side, role in r['touches']:
                checked += 1
                label = excluded.get((r['price'], r['origin'], day, side))
                if label is None:
                    retained += 1
                    continue
                changed.append(dict(frame=frame['tag'], price=r['price'], origin=r['origin'],
                    marker_day=day, side=side, role=role, author_ids=[a['id'] for a in label['records']],
                    previous_reviewed_ordinary_count=len(r['touches']), reviewed_ordinary_count=len(r['touches'])-1))
        frames_checked.append(dict(frame=frame['tag'], checked=checked, retained=retained))
    rows = {r['price']:r for r in next(f['rows'] for f in frames if f['tag']=='final_current')}
    root = rows[67287.8]
    peer = rows[root['representative']]
    assert root['origin']=='2026-03-28' and peer['price']==67300.1 and peer['decision']=='kept'
    assert all(('2026-03-22','L') in {(d,s) for d,s,_ in r['touches']} for r in (root,peer))
    assert ('2026-03-23','L') in {(d,s) for d,s,_ in peer['touches']}
    assert (peer['price'],peer['origin'],'2026-03-23','L') not in excluded
    assert len(changed)==1 and changed[0]['author_ids']==['LEVEL-J0136']
    result = dict(scope='Reviewed credit overlay only; native scores, roles, reactions and working selection were not recomputed.',
        frames=frames_checked, changes=changed,
        ohlc=[{k:bars[d][k] for k in ('open_time','low','high','open','close')}
              for d in ('2026-03-22','2026-03-23','2026-03-28')],
        independent_peer=dict(price=peer['price'],origin=peer['origin'],decision=peer['decision'],
                              march23_native_credit_kept=True,author_label_for_this_peer=False))
    save(HERE/'reviewed_marker_credit.json', result)
    print(frames_checked, changed)


if __name__=='__main__':
    run(load_frames())
