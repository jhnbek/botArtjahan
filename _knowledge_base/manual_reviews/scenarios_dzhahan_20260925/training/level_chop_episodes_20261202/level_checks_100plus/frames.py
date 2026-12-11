"""Read frozen native selection audits and reproduce the two specially dated markets."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
STAGE=HERE.parent
TRAINING=STAGE.parent
ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
ENGINE=TRAINING/'author_Aug29_neighbor_20261127'
sys.path[:0]=[str(p) for p in (ENGINE,ROOT,TRAINING/'level_chop_context_20261014',
                                 TRAINING/'level_causal_lineage_20261014')]
from candidate.snapshot import DAY, discover_author_daily_levels
from candidate.engine.level_discovery import DiscoveryParams, structure_params
from candidate.engine.level_structure import same_price_zone

MARKET=TRAINING/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PARAMS=structure_params(DiscoveryParams())


def read(path):
    return json.loads(path.read_bytes())


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def date_of(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).date().isoformat()


def compact(row,bars):
    own=row['independent_strength']
    prof=own['profile']
    at=own['as_of_ms']
    assert at==own['observed_closed_at_ms'] and row['price']==own['price']==prof['price']
    origin=row['bsu_time'][:10]
    assert origin==bars[row['bsu_index']]['open_time'][:10]
    touches=[]
    for event in own['touch_entry_evidence']['ordinary_contacts']:
        i=event['index']
        assert bars[event['known_index']]['open_time_ms']+DAY==event['known_at_ms']<=at
        touches.append((bars[i]['open_time'][:10],event['kind'],event['role']))
    rebounds=[]
    for episode in own['reaction_episodes']:
        best=episode['best']
        assert bars[best['known_index']]['open_time_ms']+DAY<=at
        rebounds.append((bars[best['index']]['open_time'][:10],best['kind'],best['distance_atr']))
    events=[(e['time'][:10],e['kind'],e['role'],e.get('confirms_level') is True)
            for e in prof['events'] if bars[e['known_index']]['open_time_ms']+DAY<=at]
    exact=[]
    for day,kind,role in touches:
        # Geometric exact contacts are distinct from confirmed level events.
        i=(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000-bars[0]['open_time_ms'])/DAY
        assert i==int(i)
        if bars[int(i)]['low' if kind=='L' else 'high']==row['price']:
            exact.append((day,kind))
    proof=row.get('own_current_leg_evidence') or {}
    ctx=proof.get('context') or {}
    selected_proof=dict(type=proof.get('status'),kind=proof.get('kind'),context=ctx.get('new_leg_close_extreme'),
        next_close_extends=ctx.get('next_close_extends_leg'),known_day=(
            bars[proof['confirmation_index']]['open_time'][:10] if 'confirmation_index' in proof else None))
    types=set(row['type_confluence']['types'])
    return dict(price=row['price'],origin=origin,decision=row['decision'],reasons=row['reasons'],
        representative=row.get('representative_price'),stronger=row.get('stronger_price'),
        native_types=sorted(types),native_turn=row['confirmed_inflection'],own_turn=own['confirmed_inflection'],
        own_leg=selected_proof,events=events,touches=touches,exact=exact,rebounds=rebounds,
        tags=prof['basis_tags'],mirror_pair=bool(prof['mirror_pair']),
        zone=dict(price=row['price'],atr_at_bsu=prof['atr_at_bsu'],precise_mirror=(
            {'formation_atr':prof['precise_mirror']['formation_atr']} if prof.get('precise_mirror') else None)))


def prepare(tag,source,bars,rows):
    by_price={r['price']:compact(r,bars) for r in rows}
    assert len(by_price)==len(rows) and len({r['independent_strength']['as_of_ms'] for r in rows})==1
    return dict(tag=tag,cutoff=rows[0]['independent_strength']['as_of_ms'],
        source=source.relative_to(ROOT).as_posix(),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        rows=list(by_price.values()))


def dated(tag):
    if tag=='WLD':
        previous=read(next((STAGE/'remaining_levels').glob('WLDUSDT*_from_2024*')))
        source=TRAINING/previous['source']
        start,end='2024-01-01',previous['cutoff']
    elif tag=='BTC_august':
        source=MARKET
        start,end='2024-10-22','2025-08-22'
    else:
        raise ValueError(tag)
    bars=[r for r in read(source)['bars'] if start<=r['open_time'][:10]<end]
    at=bars[-1]['open_time_ms']+DAY
    assert date_of(at)==end
    snap=discover_author_daily_levels(bars,at)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars)
    data=prepare(tag,source,bars,snap['selection_audit'])
    save(HERE/(tag+'.json'),data)
    print(tag,len(data['rows']))


def load_frames():
    bars=read(MARKET)['bars']
    data=[read(HERE/(key+'.json')) for key in ('WLD','BTC_august')]
    for tag in ('final_2025-12-17','final_2026-01-14','final_current'):
        path=ENGINE/'validation_plan'/tag/'selection_audit.json'
        data.append(prepare(tag,path,bars,read(path)))
    return data


if __name__=='__main__':
    dated(sys.argv[1])
