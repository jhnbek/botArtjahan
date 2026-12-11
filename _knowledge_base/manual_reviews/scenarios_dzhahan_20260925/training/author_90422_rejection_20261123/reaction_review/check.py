"""Saved-profile check only: no PN/discovery/selector replay, no candidate edits."""
from copy import deepcopy
import hashlib, importlib, importlib.util, json, sys
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent; T=HERE.parent.parent
PREV=T/'author_91227_rejection_20261123'
spec=importlib.util.spec_from_file_location('_side_common',PREV/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
read,save,sha,rel=c.read,c.save,c.sha,c.rel


def main():
    name='_side_quality';mods=c.package(PREV/'candidate',name)
    d=mods['engine.level_discovery']
    hm=importlib.import_module(name+'.engine.historical_second_crossing')
    spec=importlib.util.spec_from_file_location(name+'.engine.side_channel_quality',HERE/'side_channel_quality.py')
    h=importlib.util.module_from_spec(spec);sys.modules[spec.name]=h;spec.loader.exec_module(h)
    snap_path=PREV/'public_result/snapshot.json';raw_path=PREV/'public_result/preselection.json'
    snapshot=read(snap_path);raw=read(raw_path);offset=152
    rows=[r for r in read(c.MARKET)['bars'] if r['open_time_ms']+c.DAY<=snapshot['as_of_ms']]
    bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    records={r['price']:r for r in snapshot['selection_audit']}
    profiles={r['price']:hm._rebase(r.get('structure') or {},offset) for r in raw}
    first_stage={'no_confirmed_structural_basis','explicit_user_rejection','no_fast_strong_reaction',
        'weak_price_origin','insufficient_clean_confirmations','unresolved_chop'}
    eligible={p for p,r in records.items() if not first_stage.intersection(r['reasons'])}
    base={p:r.get('channel_standalone_stop_quality',{}).get('native_admission_score',
            r.get('ordinary_strength_before_current_leg',r.get('ordinary_strength_before_channel_role',
            r['native_admission_strength_score']))) for p,r in records.items()}
    channels=[];seen=set()
    for profile in profiles.values():
        for channel in profile.get('channels',[]):
            key=json.dumps(channel,sort_keys=True)
            if key not in seen:seen.add(key);channels.append(channel)
    # Same quality view as the existing channel consumer. Neither this view nor
    # the helper changes the serialized native/own evidence.
    def quality_view(r):
        view=r.get('channel_standalone_stop_quality')
        if view:
            return dict(r,reaction_episodes=view['reaction_episodes'],
                origin_evidence=view['filtered_origin_evidence'],stopping_contacts=view['stopping_contacts'])
        return r
    before=sha(snap_path),sha(raw_path)
    data_hash=hashlib.sha256(json.dumps([records,profiles],sort_keys=True).encode()).hexdigest()
    reviews=[]
    def run(price, *, pd=None,rd=None,ch=None,rs=None,ps=None,bs=None,es=None, bb=None):
        profile=profiles[price] if pd is None else pd
        record=quality_view(records[price]) if rd is None else rd
        lv=SimpleNamespace(price=price,bsu_index=profile.get('bsu_index'))
        return h.review_side_channel_quality(bars if bb is None else bb,lv,profile,record,
            channels=channels if ch is None else ch,records=records if rs is None else rs,
            profiles=profiles if ps is None else ps,base_scores=base if bs is None else bs,
            eligible_prices=eligible if es is None else es)
    for price,r in records.items():
        review=run(price)
        if review:reviews.append(dict(price=price,current_decision=r['decision'],review=review))
    primary=next(x['review'] for x in reviews if x['price']==90422.)
    checks={
        'all_687_saved_profiles_scanned':len(records)==687 and len(profiles)==687,
        'actual_target_has_review':primary is not None,
        'only_target_changes_kept_set':[x['price'] for x in reviews if x['current_decision']=='kept']==[90422.],
        'same_group_90440_has_equivalent_quality_failure':records[90440.7]['reasons']==['weak_channel_interior'],
        'same_side_boundary_different_episode':primary['same_side_native_witness']['reaction']['best']['index']==456,
        'boundary_witness_known_before_90597_origin':primary['same_side_native_witness']['known_index']==460<463,
        'current_geometry_not_backdated':primary['context_known_at_ms']>bars[433].open_time+c.DAY,
        'no_causal_credit_transfer':primary['reaction_causally_allocated_to_boundary'] is False,
    }
    controls={}
    for price in (81787.,74900.,88560.1,97963.2,117896.7):
        controls[str(price)]={'review':run(price),'original_decision':records[price]['decision'],
            'episodes':records[price]['reaction_episodes']}
    checks['five_accepted_controls_unchanged']=all(v['review'] is None and v['original_decision']=='kept' for v in controls.values())
    actual_exceptions={'mirror':[],'limit':[],'prior_PN':[]}
    mg=importlib.import_module(name+'.engine.mirror_group_admission')
    lg=importlib.import_module(name+'.engine.limit_group_admission')
    sel=mods['engine.level_selection']
    for price,record in records.items():
        pd=profiles[price];rd=quality_view(record)
        if not pd:continue
        for key,fn in [('mirror',mg.mirror_group_reinforcement),('limit',lg.limit_group_reinforcement)]:
            proof=fn(bars,pd,rd)
            if proof is not None:
                actual_exceptions[key].append(dict(price=price,proof=proof,
                    unchanged_by_new_review=run(price) is None))
        lv=SimpleNamespace(price=price,bsu_index=pd['bsu_index'])
        for ch in channels:
            if sel.prior_confirmed_PN_foundation(lv,rd,ch):
                actual_exceptions['prior_PN'].append(dict(price=price,channel=ch,
                    PN_route_known_index=rd['origin_evidence']['PN_route_known_index'],
                    unchanged_by_new_review=run(price) is None))
                break
    checks['actual_existing_exceptions_preserved']=all(
        v['unchanged_by_new_review'] for seq in actual_exceptions.values() for v in seq)
    negatives={}
    def test(label,**kw):negatives[label]=run(90422.,**kw) is None
    test('no_recorded_channel',ch=[])
    ch=deepcopy(channels)
    for v in ch:v['known_time']='2030-01-01T00:00:00+00:00'
    test('future_channel_unavailable',ch=ch)
    rd=deepcopy(records[90422.]);rd['confirmed_inflection']=True;test('inflection_preserved',rd=rd)
    rd=deepcopy(records[90422.]);rd['independent_held_limit_basis']={'verified':True};test('held_foundation_preserved',rd=rd)
    rd=deepcopy(records[90422.]);rd['reaction_episodes'][0]['end_index']+=1;test('later_departure_not_samebar',rd=rd)
    rd=deepcopy(records[90422.]);rd['reaction_episodes'][0]['best']['known_index']+=1;test('delayed_admission_not_samebar',rd=rd)
    rd=deepcopy(records[90422.]);rd['reaction_episodes'][0]['best']['stopping_context']['basis']='incoming_stop';test('incoming_stop_preserved',rd=rd)
    rd=deepcopy(records[90422.]);rd['reaction_episodes'][0]['best']['stopping_context']['basis']='clean_hold';test('clean_hold_preserved',rd=rd)
    pd=deepcopy(profiles[90422.]);next(e for e in pd['events'] if e['index']==433).update(role='false_breakout',confirms_level=False,entry_context_only=True);test('own_LP_not_ordinary',pd=pd)
    pd=deepcopy(profiles[90422.]);next(e for e in pd['events'] if e['index']==433)['price']+=1;test('wrong_contact_wick',pd=pd)
    pd=deepcopy(profiles[90422.]);pd['channels'][0]['visits'].append({'index':433,'side':'H'});test('recorded_own_boundary_visit_preserved',pd=pd)
    bs=dict(base);bs[90542.2]=base[90422.];test('same_side_not_stronger',bs=bs)
    bs=dict(base);bs[86542.2]=base[90542.2];bs[90542.2]=0;test('strong_opposite_is_not_same_side',bs=bs)
    test('edge_not_initially_eligible',es=eligible-{90542.2})
    rs=deepcopy(records);rs[90542.2]['origin_evidence']['own_reactions']=[];test('no_independent_edge_witness',rs=rs)
    rs=deepcopy(records);rs[90542.2]['origin_evidence']['own_reactions']=[deepcopy(records[90422.]['reaction_episodes'][0])];test('shared_subject_reaction_not_edge_proof',rs=rs)
    rs=deepcopy(records);rs[90542.2]['origin_evidence']['own_reactions'][0]['best']['known_index']=len(bars);test('future_edge_witness',rs=rs)
    ps=deepcopy(profiles);ps[90542.2]['price']+=1;test('substituted_edge_identity',ps=ps)
    # Verify existing exception hooks are honored independently of fixture price.
    for module,func,label in [('mirror_group_admission','mirror_group_reinforcement','existing_mirror_exception'),
            ('limit_group_admission','limit_group_reinforcement','existing_limit_exception'),
            ('level_selection','prior_confirmed_PN_foundation','existing_PN_exception')]:
        m=importlib.import_module(name+'.engine.'+module);old=getattr(m,func)
        setattr(m,func,lambda *a,**k:{'verified_existing_route':True})
        try:test(label)
        finally:setattr(m,func,old)
    checks['all_negative_contracts_pass']=all(negatives.values())
    # Geometric reflection: H -> L, with exactly the same chronology/weights.
    center=200000.
    def flip(value):
        if isinstance(value,list):return [flip(x) for x in value]
        if not isinstance(value,dict):return 'L' if value=='H' else 'H' if value=='L' else value
        out={}
        for key,v in value.items():
            if key=='lower':out['upper']=center-v
            elif key=='upper':out['lower']=center-v
            elif key in ('price','selected_price','origin_price','displaced_price','representative_price') and isinstance(v,(int,float)):out[key]=center-v
            else:out[key]=flip(v)
        return out
    fb=[d.Bar(b.open_time,center-b.open,center-b.low,center-b.high,center-b.close,0.) for b in bars]
    fprice=center-90422.;fps={center-p:flip(v) for p,v in profiles.items()};frs={center-p:flip(v) for p,v in records.items()}
    reflection=h.review_side_channel_quality(fb,SimpleNamespace(price=fprice,bsu_index=433),fps[fprice],frs[fprice],
        channels=flip(channels),records=frs,profiles=fps,base_scores={center-p:s for p,s in base.items()},
        eligible_prices={center-p for p in eligible})
    checks['reflection_long_short_equivalent']=bool(reflection and reflection['kind']=='L'
        and reflection['same_side_boundary_price']==center-primary['same_side_boundary_price']
        and reflection['contact_index']==433 and reflection['same_side_native_witness']['known_index']==460)
    checks['input_evidence_unchanged']=data_hash==hashlib.sha256(json.dumps([records,profiles],sort_keys=True).encode()).hexdigest()
    checks['frozen_source_files_unchanged']=before==(sha(snap_path),sha(raw_path))
    result=dict(schema='bounded_same_side_channel_quality_saved_profiles_v1',checks=checks,
        negatives=negatives,controls=controls,reviews=reviews,reflection=reflection,
        actual_existing_exception_proofs=actual_exceptions,
        source_bindings={rel(p):sha(p) for p in (snap_path,raw_path,c.MARKET,HERE/'side_channel_quality.py',HERE/'check.py')},
        PN_discovery_reruns=0,selector_replays=0,runtime_or_candidate_modified=False,
        existing_eligible_set_reconstruction='Saved initial rejection reasons; full integrated run must use actual pre-channel eligible set and views.',
        proposal_scope='Post-selection monotone current-quality gate using recorded channel geometry and same-side native evidence. No trade-time claim.',
        all385_semantically_reviewed=False)
    save(HERE/'result.json',result)
    print(json.dumps(dict(checks=checks,negatives=negatives,reviewed=[(x['price'],x['current_decision']) for x in reviews],
        actual_exception_counts={k:len(v) for k,v in actual_exceptions.items()},
        helper_sha256=sha(HERE/'side_channel_quality.py')),ensure_ascii=False),flush=True)
    assert all(checks.values()) and all(negatives.values())


if __name__=='__main__':main()
