"""Bound two more archived groups by physical wicks; do not extend rejection by price."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from datetime import datetime
HERE=Path(__file__).resolve().parent
def stamp(s):return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()*1000)
def main():
    journal_path=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    review_path=ROOT/'_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json'
    archive_path=ROOT/'_knowledge_base/manual_reviews/working_31_review_20260925/chart_snapshot.json'
    source=read(review_path);archive=read(archive_path)
    journal=[json.loads(x) for x in journal_path.read_text(encoding='utf-8-sig').splitlines()]
    market=read(MARKET);bars=market['bars'];bytime={b['open_time_ms']:i for i,b in enumerate(bars)}
    snap=read(BASE/'public_result/snapshot.json')
    validate(read(BASE/'manifest.json'))
    validate(read(COVERAGE/'manifest.json'))
    checks={};groups=[]
    checks['archived_review_snapshot_bound']=source['source_snapshot_sha256']==sha(archive_path)
    checks['market_identity_matches_source']=all(archive[k]==market['scope'][k] for k in ('symbol','interval','exchange'))
    def physical(e,source_bars=None):
        ms=stamp(e['time']);kind=e['kind'];price=e['price'];index=bytime[ms];field='high' if kind=='H' else 'low'
        require=bars[index][field]==price
        if source_bars is not None:
            old=source_bars[e['index']]
            require=require and old[field]==price
        assert require,(e,index)
        return dict(index=index,time=bars[index]['open_time'],kind=kind,price=price,role=e['role'],
            confirms_level=e.get('confirms_level',False),known_index=bytime[stamp(e.get('known_time') or e['time'])])
    for rownum in (234,235):
        record=journal[rownum-1];structured=next(r for r in source['changes'] if r['journal_row']==rownum)
        profile=record['structure'];events=profile['events']
        checks[f'J{rownum}_journal_matches_review']=record['price']==structured['price'] and record['note']==structured['note']
        old_events=[physical(e,archive['bars']) for e in events]
        core=[next(x for x in old_events if x['index']==bytime[stamp(next(e['time'] for e in events if e['index']==i))])
            for i in profile['mirror_pair']]
        core_id={(e['index'],e['kind'],e['price']) for e in core}
        matches=[]
        for r in snap['selection_audit']:
            own=r.get('independent_strength',{});p=own.get('profile',{})
            ordinary={(e['index'],e['kind'],e['price']) for e in p.get('events',[]) if e.get('confirms_level')}
            if not core_id<=ordinary or p.get('mirror_pair')!=[e['index'] for e in core]:continue
            row=dict(price=r['price'],origin_date=r['bsu_time'],origin_index=r['bsu_index'],
                decision=r['decision'],reasons=r['reasons'],mirror_pair=p['mirror_pair'],
                own_score=r['strength_score'],own_episode_count=len(own.get('reaction_episodes',[])),
                native_episode_count=len(r.get('reaction_episodes',[])),
                core_identity_matches=True,negative_label_automatically_extended=False,
                contacts=[{k:e.get(k) for k in ('index','time','kind','price','role','confirms_level','known_index')}
                    for e in p.get('events',[]) if e.get('confirms_level') or e.get('index')==415],
                separated_stopping_group=r.get('origin_evidence',{}).get('separated_stopping_group'),
                representative_price=r.get('representative_price'),spacing_neighbor=r.get('stronger_price'),
                spacing_gap_percent=r.get('gap_percent'))
            matches.append(row)
        checks[f'J{rownum}_core_physically_valid']=all(e['confirms_level'] for e in core)
        checks[f'J{rownum}_current_core_representatives_found']=bool(matches)
        checks[f'J{rownum}_no_current_core_representative_selected']=all(r['decision']!='kept' for r in matches)
        groups.append(dict(source_id=f'LEVEL-J{rownum:04d}',journal_row=rownum,
            source_price=record['price'],source_note=record['note'],source_origin=structured['bsu'],
            core=core,mirror_pair_available_after_close_ms=max(bars[e['known_index']]['open_time_ms']+86400000 for e in core),
            source_events=old_events,current_core_matches=matches,
            scope='Dated core inventory only; new ordinary confirmations require separate role review, not a price blacklist.'))
    a,b=groups
    old11=next(e for e in a['source_events'] if e['index']==415)
    new11=next(e for r in a['current_core_matches'] if r['price']==89198.9 for e in r['contacts'] if e['index']==415)
    current_same=next(e for r in a['current_core_matches'] if r['price']==89243.1 for e in r['contacts'] if e['index']==415)
    origin=next(r for r in a['current_core_matches'] if r['price']==89198.9)
    checks['J234_same_line_Dec11_remains_LP']=old11['role']==current_same['role']=='false_breakout'
    checks['J234_lower_line_exact_touch_is_distinct_geometry']=new11['role']=='touch' and bars[415]['low']==89198.9
    checks['J234_lower_origin_has_separated_context']=origin['separated_stopping_group']['indices']==[392,415]
    checks['J234_lower_origin_current_rejection_is_spacing']=origin['reasons']==['too_close_to_stronger_level']
    checks['J234_spacing_neighbor_is_accepted88560']=origin['spacing_neighbor']==88560.1 and any(
        r['price']==88560.1 and r['decision']=='kept' for r in snap['selection_audit'])
    pair235=[e['index'] for e in b['core']]
    checks['J235_pair_known_only_after_Jan2_close']=pair235==[407,437] and b['mirror_pair_available_after_close_ms']==stamp('2026-01-03T00:00:00Z')
    primary=next(r for r in b['current_core_matches'] if r['price']==90945.)
    checks['J235_original_has_no_own_reaction']=primary['own_episode_count']==0 and primary['reasons']==['no_fast_strong_reaction']
    historical=[]
    paths=[journal_path,review_path,archive_path,MARKET,BASE/'public_result/snapshot.json',BASE/'manifest.json',Path(__file__)]
    for date in ('2025-12-17','2025-12-25'):
        p=COVERAGE/'historical_availability'/date/'snapshot.json';h=read(p);paths.append(p)
        r=next(x for x in h['selection_audit'] if x['price']==89198.9)
        historical.append(dict(as_of_UTC=date,price=r['price'],origin_date=r['bsu_time'],
            decision=r['decision'],reasons=r['reasons'],
            mirror_pair=r.get('independent_strength',{}).get('profile',{}).get('mirror_pair'),
            January_J0235_pair_available=False))
        checks[date+'_Dec11_not_selected']=r['decision']=='rejected' and 'no_fast_strong_reaction' in r['reasons']
        checks[date+'_J235_Jan2_pair_unavailable']=h['as_of_ms']<b['mirror_pair_available_after_close_ms']
    report=dict(schema='next_two_archived_level_groups_dated_inventory_v1',groups=groups,historical_saved_prefixes=historical,
        checks=checks,all_checks_passed=all(checks.values()),
        diagnosis=dict(J0234_Dec11='Not a role regression on the same line:89243.1 still has LP, while89198.9 is the exact low. Do not transfer that LP classification to every nearby existing line.',
            J0234_remaining='Current absence of89198.9 depends on spacing to88560.1. Both saved December prefixes reject it for missing basis/reaction. This does not prove independent weak-quality rejection or absence at every other date.',
            J0235='Original weak-reaction refusal is reproduced; mirror core cannot be backdated before Jan3UTC.',
            no_new_author_question_needed=True,other_assets_in_this_inventory=False),
        engine_runs=0,candidate_changed=False,all385_semantically_complete=False,
        source_hashes={rel(p):sha(p) for p in paths})
    save(HERE/'report.json',report)
    print(json.dumps(dict(pass_=report['all_checks_passed'],checks=len(checks),groups=[
        dict(id=g['source_id'],core_matches=len(g['current_core_matches'])) for g in groups])))
    assert report['all_checks_passed']
if __name__=='__main__':main()
