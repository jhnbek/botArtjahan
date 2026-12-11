"""Build an evaluation-only author registry from the current BTC journal.

No detector is imported. Price neighborhoods never resolve author identity.
"""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
PREVIOUS=T/'btc_levels_resume_20261009'
JOURNAL=ROOT/'_knowledge_base/user_level_feedback.jsonl'
SCOPE=('bybit','BTCUSDT','1d')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def source(p,**locator):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),**locator)
def day(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).date().isoformat()


def replay_manual_lines(events):
    """Exact saved chart coordinates; update changes metadata, not its identity."""
    active={};history=[]
    for line,event in enumerate(events,1):
        if tuple(event.get(k) for k in ('exchange','symbol','interval'))!=SCOPE:continue
        action=event.get('action');price=event.get('price')
        if action=='clear_manual_levels':
            active.clear();history.append(dict(line=line,action=action));continue
        if action=='add_manual_level':
            active[price]=dict(first_add_line=line,last_line=line,event=event,source_lines=[line])
        elif action=='update_manual_level' and price in active:
            active[price]['event']=event;active[price]['last_line']=line;active[price]['source_lines'].append(line)
        elif action=='remove_manual_level':
            active.pop(price,None)
        if action in ('add_manual_level','update_manual_level','remove_manual_level','invalidate_manual_level'):
            history.append(dict(line=line,action=action,price=price))
    return active,history


def build():
    target=OUT/'author_registry.json'
    if target.exists():raise FileExistsError('Do not overwrite a frozen author registry')
    recovery_path=PREVIOUS/'source_recovery.json';worklist_path=PREVIOUS/'BTC_worklist.json'
    recovery=read(recovery_path);worklist=read(worklist_path)
    raw=JOURNAL.read_text('utf-8').splitlines();events=[json.loads(x) for x in raw]
    assert sha(JOURNAL)==recovery['last_actual_author_BTC_review']['source']['sha256']
    active,manual_history=replay_manual_lines(events)
    references=recovery['historical_chart']['final_references']
    assert set(active)=={r['user_price'] for r in references},'current_manual_lines_differ_from_recovery'
    spacing_path=ROOT/'_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json'
    spacing=read(spacing_path)
    anchor_path=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    anchor=read(anchor_path)
    # Explicit source pointers, not nearest-price attribution or inferred bar dates.
    positive_context={
        'M01':(0,['2026-06-25'],True),'M02':(1,['2026-06-05'],False),
        'M03':(2,[],False),'M04':(3,[],False),'M05':(4,[],False),
        'M06':(17,[],False),'M07':(5,['2026-03-16'],False),
        'M08':(6,[],False),'M09':(7,['2026-05-05'],True),
        'M10':(8,[],False),'M11':(9,[],False),'M12':(10,['2025-04-22'],True),
        'M13':(11,['2026-01-14'],False),'M14':(None,['2025-08-29'],True),
        'M15':(13,[],False),'M16':(None,[],False),'M17':(14,[],False),
        'M18':(15,['2025-08-13'],True),'M19':(16,['2025-10-05'],False)}
    records=[]
    for ref in references:
        price=ref['user_price'];state=active[price];event=state['event'];rid=ref['id']
        position,origin_dates,strict=positive_context[rid]
        evidence=[source(JOURNAL,line_start=i,line_end=i) for i in state['source_lines']]
        contexts=[]
        if position is not None:
            item=spacing['levels'][position]
            contexts.append(dict(source=source(spacing_path,json_pointer=f'/levels/{position}'),record=item))
        if rid=='M14':
            assert state['last_line']==246 and '29 августа 2025' in event['note']
            contexts.append(dict(source=source(anchor_path,json_pointer='/examples/6'),record=anchor['examples'][6]))
        if rid=='M18':contexts.append(dict(source=source(anchor_path,json_pointer='/examples/8'),record=anchor['examples'][8]))
        records.append(dict(id=rid,kind='positive_manual_line',status='active',
            source_event_id=f"LEVEL-J{state['last_line']:04d}",price=price,
            market=dict(exchange=SCOPE[0],symbol=SCOPE[1],interval=SCOPE[2]),
            expected_origin_dates=origin_dates,required_origin_dates=origin_dates if strict else [],
            origin_dates_scope=('explicit_chosen_BSU' if strict else 'stated_historical_origin_not_exclusive' if origin_dates else 'not_specified'),
            saved_author_wording={k:event.get(k) for k in ('note','reason_labels','reason_label')},
            source_evidence=evidence,source_context=contexts,
            all_unmentioned_origins_or_types_are_not_negative=True,
            PN_label_is_not_numeric_PN_truth=True,
            supersedes=['LEVEL-J0097','LEVEL-J0036'] if rid=='M14' else []))
    for row in recovery['last_robot_line_deletions']:
        line=row['source']['line_start'];event=events[line-1]
        assert event['action']=='hide_robot_level' and event['price']==row['price']
        records.append(dict(id=f'LEVEL-J{line:04d}',source_event_id=f'LEVEL-J{line:04d}',
            kind='negative_robot_origin',status='active',price=event['price'],
            origin_date=event['bsu']['time'][:10],origin_time=event['bsu']['time'],
            market=dict(exchange=SCOPE[0],symbol=SCOPE[1],interval=SCOPE[2]),
            review_mode=event.get('review_mode'),saved_author_wording={k:event.get(k) for k in ('note','reason_labels','reason_label')},
            source_evidence=[source(JOURNAL,line_start=line,line_end=line)],
            identity_scope='exact_robot_price_and_BSU_date_not_entire_price_neighborhood'))
    for line,event in enumerate(events,1):
        if tuple(event.get(k) for k in ('exchange','symbol','interval'))!=SCOPE or event.get('action')!='reject_robot_bsu':continue
        assert event['scope']=='bar_marker_only'
        records.append(dict(id=f'LEVEL-J{line:04d}',source_event_id=f'LEVEL-J{line:04d}',
            kind='negative_confirmation_link',status='active',price=event['price'],
            market=dict(exchange=SCOPE[0],symbol=SCOPE[1],interval=SCOPE[2]),
            rejected_bar_open_time_ms=event['bar_open_time_ms'],rejected_bar_date=day(event['bar_open_time_ms']),
            rejected_marker_kind=event['marker'].get('kind'),rejected_marker_price=event['marker'].get('price'),
            original_level_BSU_context=event.get('bsu'),
            saved_author_wording=dict(comment=event.get('comment'),scope=event['scope']),
            source_evidence=[source(JOURNAL,line_start=line,line_end=line)],
            identity_scope='specific_level_to_bar_marker_link; not deletion of level or all uses of bar'))
    for line,kind,reason in [(97,'negative_robot_origin','explicitly_replaced_by_J246_Aug29_positive'),
                             (36,'positive_manual_line','manual_line_removed_by_J245_and_replaced_by_J246')]:
        event=events[line-1]
        records.append(dict(id=f'LEVEL-J{line:04d}',source_event_id=f'LEVEL-J{line:04d}',kind=kind,status='superseded',
            price=event['price'],origin_date=(event.get('bsu') or {}).get('time','')[:10] or None,
            superseded_by='LEVEL-J0246',supersession_reason=reason,
            saved_author_wording={k:event.get(k) for k in ('note','reason_labels')},
            source_evidence=[source(JOURNAL,line_start=line,line_end=line),source(JOURNAL,line_start=245,line_end=246)]))
    bars_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market_rows=read(bars_path)['bars'];asof=recovery['historical_chart']['as_of']
    cutoff=int(datetime.fromisoformat(asof.replace('Z','+00:00')).timestamp()*1000)
    times=[r['open_time_ms'] for r in market_rows if r['open_time_ms']+86400000<=cutoff]
    ids=[x['id'] for x in records];assert len(ids)==len(set(ids))
    counts=Counter(x['kind'] for x in records if x['status']=='active')
    assert counts=={'positive_manual_line':19,'negative_robot_origin':20,'negative_confirmation_link':20},counts
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in (JOURNAL,recovery_path,worklist_path,spacing_path,anchor_path,bars_path)}
    registry=dict(schema='BTC_author_origin_evaluation_registry_v1',evaluation_only=True,
        instrument=dict(exchange='bybit',category='linear',symbol='BTCUSDT',interval='1d'),
        as_of_ms=cutoff,as_of=asof,diagnostic_neighborhood_fraction=.002,
        exact_identity_rule='Price and UTC BSU date are independent fields; never infer origin identity from distance.',
        supersession_rule='Only explicit source edges deactivate records; similar price never cancels an author instruction.',
        counts=dict(counts),historical_inactive_count=2,records=records,
        supersession_edges=[dict(older='LEVEL-J0097',newer='LEVEL-J0246',scope='same_Aug29_origin_reconsidered'),
            dict(older='LEVEL-J0036',newer='LEVEL-J0246',via='LEVEL-J0245',scope='manual_line_replacement')],
        protected_distinction=dict(active_negative='LEVEL-J0240',negative_price=107421.7,negative_origin='2025-05-27',
            active_positive='M14',positive_origin='2025-08-29',same_neighborhood_is_not_same_level=True),
        source_sha256=sources,manual_line_journal_replay=manual_history,
        snapshot_history_binding=dict(source=source(bars_path),global_bar_open_times_ms=times,
            note='Only usable for global/rebased indices of this exact frozen history. Other histories require explicit evidence timestamps.'),
        limitations=['This is supervised diagnostic coverage, not a blind quality score or target19 optimization.',
            'Recorded chart/review summaries retain source kind; they are not claimed verbatim chat transcripts.',
            'The20 rejected marker links remain separate from20 rejected level origins.',
            'Old PN textual labels do not override current numeric PN definition.',
            'Unspecified origin dates remain unknown; confirmation dates are not silently converted into chosen BSU dates.'])
    write(target,registry)
    print(json.dumps(dict(counts=dict(counts),historical_inactive=2,sha256=sha(target))))


if __name__=='__main__':build()
