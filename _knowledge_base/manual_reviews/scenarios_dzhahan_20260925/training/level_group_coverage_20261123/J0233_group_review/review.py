"""J0233 dated-author-anchor identity review. Audit only, no required gate."""
from pathlib import Path
from datetime import datetime,timezone
from copy import deepcopy
import hashlib,json

OUT=Path(__file__).resolve().parent;T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
DAY=86400000;ROLES={'touch','near_touch'}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ts(v):return int(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)
def identity(e):return (ts(e['time']),e['kind'],e['price'])
def save(name,x):(OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def classify(row,contract,bars,as_of_ms,market):
    """A source-specific identity bridge; it returns no permission or blacklist."""
    result={'price':row.get('price'),'bsu_index':row.get('bsu_index'),'selected':row.get('decision')=='kept',
        'same_reviewed_anchor_core':False,'unchanged_support_claimed':False,
        'required_gate_authorized':False,'runtime_exclusion_authorized':False}
    if market!=contract['market_identity']:return {**result,'status':'different_market_not_linked'}
    try:
        p=row['independent_strength']['profile'];ordinary=[e for e in p['events'] if e['role'] in ROLES and e.get('confirms_level') is True and e.get('entry_context_only') is False]
        by_id={identity(e):e for e in ordinary}
        wanted={tuple(x) for x in contract['current_core_identity']}
        origin=row['bsu_index'];kind=p['kind']
        if (type(origin)is not int or not 0<=origin<len(bars) or kind not in ('H','L')
            or row['price']!=p['price'] or origin!=p['bsu_index']
            or ts(row['bsu_time'])!=bars[origin]['open_time_ms']
            or row['price']!=bars[origin]['high' if kind=='H' else 'low']):
            return {**result,'status':'invalid_candidate_endpoint'}
        if not wanted<=set(by_id):return {**result,'status':'missing_reviewed_author_anchor_core'}
        pair=p.get('mirror_pair')
        if not isinstance(pair,list) or len(pair)!=2:return {**result,'status':'core_contacts_but_current_mirror_unresolved'}
        actual_pair={identity(e) for e in ordinary if e['index'] in pair}
        if actual_pair!=wanted:return {**result,'status':'different_active_mirror_formation_not_transferred'}
        needed=[by_id[x] for x in wanted]
        for e in needed:
            i=e['index'];k=e['known_index']
            if (type(i)is not int or type(k)is not int or not 0<=i<=k<len(bars)
                or ts(e['time'])!=bars[i]['open_time_ms'] or ts(e['known_time'])!=bars[k]['open_time_ms']
                or e['price']!=bars[i]['high' if e['kind']=='H' else 'low']
                or bars[k]['open_time_ms']+DAY>as_of_ms):
                return {**result,'status':'invalid_or_unavailable_core_evidence'}
        old={tuple(x) for x in contract['source_ordinary_identities']}
        endpoint=(ts(row['bsu_time']),kind,row['price'])
        added=sorted(set(by_id)-old)
        source_member=endpoint in old
        # Recognize the historical core, but do not silently reject a new
        # endpoint, newly supported context or a genuinely changed formation.
        independent_groups=[]
        origin_evidence=row.get('origin_evidence') or {}
        for field in ['dense_group','separated_stopping_group']:
            group=origin_evidence.get(field)
            if group:independent_groups.append({'field':field,'indices':group.get('indices'),'known_index':group.get('known_index')})
        if origin_evidence.get('independent_mirror_group_admission'):
            group=origin_evidence['independent_mirror_group_admission'].get('formation_group',{})
            ids={identity(e) for e in group.get('contacts',[]) if 'time'in e}
            if ids!=wanted:independent_groups.append({'field':'independent_mirror_group_admission','different_contact_identity':True})
        if origin_evidence.get('confirmed_PN_research_route') or row.get('independent_held_limit_basis'):
            independent_groups.append({'field':'PN_or_held_independent_basis','separate_scope_review_required':True})
        has_reaction=bool(row.get('reaction_episodes') or row['independent_strength'].get('reaction_episodes'))
        changed=bool(added or not source_member or independent_groups or has_reaction or as_of_ms!=contract['reviewed_market_as_of_ms'])
        return {**result,'same_reviewed_anchor_core':True,
            'status':'linked_core_material_support_or_scope_unresolved' if changed else 'linked_reviewed_core_no_new_ordinary_or_reaction_support',
            'unchanged_support_claimed':False,
            'unchanged_selected_return_requires_reconciliation':result['selected'] and not changed,
            'selected_changed_support_requires_scope_review':result['selected'] and changed,
            'technical_origin_was_original_ordinary_participant':source_member,
            'additional_current_ordinary_identities':added,'independent_group_evidence':independent_groups,
            'current_native_or_own_reaction_present':has_reaction,
            'same_reviewed_market_cutoff':as_of_ms==contract['reviewed_market_as_of_ms'],
            'current_core_known_after_close_ms':max(bars[e['known_index']]['open_time_ms']+DAY for e in needed),
            'earliest_working_admission_claimed':False,
            'role_reclassification_not_ignored':'Original ordinary touch/near-touch class is preserved; old ATR, old automatic mirror choice and LP counts are not reused as current quality.'}
    except (KeyError,TypeError,ValueError,IndexError,OverflowError) as exc:
        return {**result,'status':'malformed_or_missing_evidence','error':str(exc)}

def main():
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    feedback=ROOT/'_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json'
    feedback_data=read(feedback);archive_path=ROOT/feedback_data['source_snapshot'];archive=read(archive_path)
    source=json.loads(journal.read_text(encoding='utf-8-sig').splitlines()[232])
    old=next(r for r in archive['inflection_levels'] if r['bsu']['time']==source['bsu']['time'] and r['price']==source['price'])
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json';bars=read(market_path)['bars']
    ordinary=[e for e in old['structure']['events'] if e.get('confirms_level') is True and e['role'] in ROLES]
    anchor=next(e for e in ordinary if e['time']==source['bsu']['time'] and e['price']==source['price'])
    opposite=[e for e in ordinary if e['kind']!=anchor['kind']]
    assert len(opposite)==1,'ambiguous_source_opposite_anchor'
    by_time={b['open_time_ms']:i for i,b in enumerate(bars)}
    bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [journal,feedback,archive_path,market_path,Path(__file__),
        T/'author_91227_rejection_20261123/next_source_review.json',
        T/'author_90597_rejection_20261120/group_review/group_identity.py']}
    checks={
        'archive_hash_bound_to_original_feedback':sha(archive_path)==feedback_data['source_snapshot_sha256'],
        'journal_and_feedback_same_target':feedback_data['changes'][9]['journal_row']==233 and feedback_data['changes'][9]['price']==source['price'] and feedback_data['changes'][9]['bsu']==source['bsu'],
        'source_action_working_rejection':source['action']=='hide_robot_level' and source['label']=='human_rejected',
        'source_support_all_real_OHLC':all(e['price']==bars[by_time[ts(e['time'])]]['high' if e['kind']=='H' else 'low'] for e in ordinary),
        'reviewed_dec14_anchor_is_actual_ordinary_contact':anchor['role']=='touch' and anchor['entry_context_only'] is False,
        'original_automatic_pair_different_from_anchor_pair':old['structure']['mirror_pair']!=[opposite[0]['index'],anchor['index']],
    }
    contract={'schema':'J0233_reviewed_author_anchor_bridge_audit_v1','status':'audit_only_not_a_required_gate',
        'source_id':'LEVEL-J0233','source_action':source['action'],'source_note':source['note'],
        'source_verbatim_chat_claimed':False,'reviewed_market_as_of_ms':archive['analysis_as_of_ms'],
        'market_identity':{k:archive[k] for k in ['exchange','market','symbol','interval']},
        'author_selected_technical_anchor':{'time':anchor['time'],'kind':anchor['kind'],'price':anchor['price']},
        'source_ordinary_identities':[identity(e) for e in ordinary],
        'original_automatic_mirror_pair':old['structure']['mirror_pair'],
        'original_automatic_pair_identities':[identity(next(e for e in ordinary if e['index']==i)) for i in old['structure']['mirror_pair']],
        'current_core_identity':[identity(opposite[0]),identity(anchor)],
        'bridge_reason':'The rejection names the Dec14 technical anchor of the whole archived object, whose ordinary evidence already includes the Nov21 opposite-side contact and Dec21/Jan1 endpoints. The former automatic pair is historical implementation metadata, not a unique author-assigned formation.',
        'generic_mirror_matcher_modified':False,'price_radius_used':False,'required_gate_authorized':False,
        'lifetime_price_blacklist_authorized':False,'independent_new_formations_rejected':False,
        'remaining_semantic_boundary':'A dated core link is proved. Equivalence of all current support/entry quality to the reviewed context and a general rule clearing new independent evidence are not yet proved; this output is a review obligation, not a trading exclusion.'}
    save('contract.json',contract)
    snapshot_path=T/'author_90422_rejection_20261123/public_result/snapshot.json';s=read(snapshot_path)
    verification_path=snapshot_path.parent/'verification.json';verification=read(verification_path)
    checks['producer_binds_same_market']=verification['source_hashes'].get(market_path.relative_to(ROOT).as_posix())==sha(market_path)
    rows=[classify(r,contract,bars,s['as_of_ms'],contract['market_identity']) for r in s['selection_audit']]
    linked=[r for r in rows if r['same_reviewed_anchor_core']]
    checks['four_expected_source_participants_linked']=sorted(r['price'] for r in linked)==[87460.,87515.,87521.9,87533.7]
    checks['all_current_linked_rows_already_rejected']=not any(r['selected'] for r in linked)
    neighbor=next(r for r in rows if r['price']==87680.)
    checks['old_mirror_neighbor87680_not_transferred']=neighbor['same_reviewed_anchor_core'] is False
    checks['September21_extra_contact_is_explicit']=any(r['price']==87460. and r['additional_current_ordinary_identities'] for r in linked)
    sample=next(r for r in s['selection_audit'] if r['price']==source['price'])
    controls=[]
    def test(name,change,predicate,as_of=None,identity_market=None):
        trial=deepcopy(sample);change(trial)
        result=classify(trial,contract,bars,s['as_of_ms'] if as_of is None else as_of,contract['market_identity'] if identity_market is None else identity_market)
        ok=predicate(result);checks[name]=ok;controls.append({'name':name,'pass':ok,'result':result})
    prof=lambda r:r['independent_strength']['profile']
    core_index=by_time[ts(anchor['time'])]
    event=lambda r:next(e for e in prof(r)['events'] if e['index']==core_index and e['kind']==anchor['kind'])
    test('selected_unchanged_core_cannot_silently_clear',lambda r:r.update(decision='kept'),lambda r:r.get('unchanged_selected_return_requires_reconciliation') is True)
    test('missing_anchor_not_group_match',lambda r:prof(r)['events'].remove(event(r)),lambda r:not r['same_reviewed_anchor_core'])
    test('LP_is_not_source_ordinary_anchor',lambda r:event(r).update(role='false_breakout',confirms_level=False,entry_context_only=True),lambda r:not r['same_reviewed_anchor_core'])
    test('forged_anchor_date_rejected',lambda r:event(r).update(time='2025-12-13T00:00:00Z'),lambda r:not r['same_reviewed_anchor_core'])
    test('forged_anchor_wick_rejected',lambda r:event(r).update(price=1),lambda r:not r['same_reviewed_anchor_core'])
    test('future_core_clock_rejected',lambda r:event(r).update(known_index=701,known_time=bars[701]['open_time']),lambda r:not r['same_reviewed_anchor_core'])
    test('old_other_pair_not_globally_equated',lambda r:prof(r).update(mirror_pair=[395,411]),lambda r:not r['same_reviewed_anchor_core'])
    test('missing_mirror_not_assumed',lambda r:prof(r).update(mirror_pair=None),lambda r:not r['same_reviewed_anchor_core'])
    test('new_independent_group_not_unchanged_rejection',lambda r:(r.update(decision='kept'),r['origin_evidence'].update(dense_group={'indices':[600,620],'known_index':620})),lambda r:r.get('selected_changed_support_requires_scope_review') and not r.get('unchanged_selected_return_requires_reconciliation'))
    test('new_reaction_not_ignored',lambda r:(r.update(decision='kept'),r.update(reaction_episodes=[{'index':600,'end_index':602}])),lambda r:r.get('selected_changed_support_requires_scope_review') and not r.get('unchanged_selected_return_requires_reconciliation'))
    test('later_cutoff_not_lifetime_rejection',lambda r:r.update(decision='kept'),lambda r:r.get('selected_changed_support_requires_scope_review'),as_of=s['as_of_ms']+DAY)
    test('different_market_not_transferred',lambda r:None,lambda r:not r['same_reviewed_anchor_core'],identity_market={**contract['market_identity'],'symbol':'ETHUSDT'})
    checks['original_sources_and_generic_matcher_unchanged']=all(sha(ROOT/p)==h for p,h in bindings.items())
    for p in [snapshot_path,verification_path]:bindings[p.relative_to(ROOT).as_posix()]=sha(p)
    report={'schema':'J0233_author_anchor_group_scope_review_v1','created_UTC':datetime.now(timezone.utc).isoformat(),
        'all_checks_passed':all(checks.values()),'checks':checks,'source_hashes':bindings,'candidate_count':len(rows),
        'matched_core_rows':linked,'adjacent_not_transferred':neighbor,'negative_controls':controls,
        'selected_linked_rows':[r for r in linked if r['selected']],
        'candidate_results':rows,'required_gate_authorized':False,'status':'source_identity_proved_audit_only_scope_reconciliation_pending',
        'conclusions':['The source archive itself contains the current core and all four technical endpoints; this is a dated author-anchor bridge, not a price-nearness inference.',
            'The old 395H/411L automatic mirror does not justify rejecting 87680 as a member of the new 395H/418L formation. It is explicitly not linked by this bridge.',
            'Selecting an unchanged linked core is flagged as an unresolved return of a reviewed object. New ordinary support, reactions, independent formation or later cutoff receives a separate scope-review status rather than a permanent rejection.',
            'The first-two-entry replay found conditional current-policy signals, not executed/profitable trades. It cannot prove either equivalence or improvement of whole-level entry quality.',
            'No required gate is registered because the precise semantic boundary for materially changed support is not fully resolved. No need to repeat the author question about why the original object was weak.'],
        'next_action':'Read the two source-bound historical prefix availability checks separately; then review support delta for 87460/699H and whether any actually selected future representative is a new formation before promoting an obligation gate.',
        'engine_runs':0,'PN_runs':0,'runtime_modified':False,'old_generic_matcher_modified':False,'all385_reviewed':False}
    save('report.json',report)
    print(json.dumps({'pass':report['all_checks_passed'],'checks':len(checks),'linked':[r['price'] for r in linked],'report_sha256':sha(OUT/'report.json')},ensure_ascii=False))
    assert all(checks.values())
if __name__=='__main__':main()
