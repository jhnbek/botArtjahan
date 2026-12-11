"""Reproduce bounded J0236 source/chronology audit from frozen JSON; no engine imports."""
from pathlib import Path
from copy import deepcopy
import hashlib,json
from evaluate import evaluate, author_role, iso, DAY

OUT=Path(__file__).resolve().parent;T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
ACTIVE=T/'J0242_quality_20261125';SOURCES={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def bind(p):SOURCES[rel(p)]=sha(p);return p
def read(p):return json.loads(bind(p).read_text('utf-8-sig'))
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf-8')
def one(rows,price):return next((r for r in rows if r['price']==price),None)
def event(e,offset):
    keys=('index','time','kind','price','role','known_index','known_time','confirms_level','entry_context_only','atr','reaction_atr','reaction_confirmed_index','contact_rule')
    v={k:deepcopy(e[k]) for k in keys if k in e}
    for k in ('index','known_index','reaction_confirmed_index'):
        if type(v.get(k)) is int:v[k]+=offset
    return v

def main():
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market=read(market_path)['bars']
    journal_path=ROOT/'_knowledge_base/user_level_feedback.jsonl';bind(journal_path)
    journal=[json.loads(s) for s in journal_path.read_text('utf-8-sig').splitlines()]
    source=journal[235]
    primary=read(ROOT/'_knowledge_base/manual_reviews/user_corrections_20260924/review.json')['levels'][11]
    kb=ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md';bind(kb)
    # Read the actual primary paragraphs; these justify separate existence and reinforcement.
    kb_excerpt='\n'.join(kb.read_text('utf-8-sig').splitlines()[35:88])
    contract=dict(negative_identity=[source['price'],source['bsu']['time'],source['structure']['kind']],
        positive_identity=[94000.,iso(market[182]['open_time_ms']),'H'],
        mirror_exact_quotes=[93538.4,93544.9],January_contact_index=453,
        unknown_aliases_are_negative=False,scope='source_consistency_only_not_new_required_engine_gate')
    configs=[
      ('current',ACTIVE/'replays/current',T/'author_88560_group_20261124/prefixes/current',152),
      ('Jan14',ACTIVE/'replays/2026-01-14',T/'author_88560_group_20261124/prefixes/2026-01-14',0),
      ('Dec17_trial',ACTIVE/'december_selection/2025-12-17/trial',T/'level_group_coverage_20261123/historical_availability/2025-12-17',0),
    ]
    frames=[]
    for name,folder,rawfolder,offset in configs:
        snap=read(folder/'snapshot.json');raw=read(rawfolder/'preselection.json')
        if name=='Dec17_trial':
            inputs=read(folder/'input_bindings.json');read(ROOT/inputs['exact_params'])
            assert inputs['raw']==rel(rawfolder/'preselection.json') and inputs['working_offset']==offset
        else:
            read(rawfolder/'selection_params.json')
            report=read(folder/'report.json')
            declared=report['source_hashes'];assert declared[rel(rawfolder/'preselection.json')]==sha(rawfolder/'preselection.json')
        frame=dict(name=name,snapshot=rel(folder/'snapshot.json'),raw=rel(rawfolder/'preselection.json'),raw_offset=offset,
            as_of_ms=snap['as_of_ms'],closed_count=snap['closed_D1_count'],rows=[])
        for price in (93538.4,93544.9,93545.,94000.):
            a=one(snap['selection_audit'],price);r=one(raw,price)
            row=dict(price=price,audit_present=a is not None,raw_present=r is not None)
            if a:
                own=a['independent_strength']['profile'];st=r['structure'] if r else {}
                row.update(bsu_index=a['bsu_index'],bsu_time=a['bsu_time'],kind=own['kind'],
                    raw_bsu_index=st.get('bsu_index'),raw_bsu_time=st.get('bsu_time'),raw_kind=st.get('kind'),
                    decision=a['decision'],reasons=a['reasons'],native_score=a.get('native_admission_strength_score'),own_score=a['independent_strength']['score'],
                    own_events=[event(e,0) for e in own['events']],native_events=[event(e,offset) for e in st.get('events',[])],
                    own_pair=own.get('mirror_pair'),certificate=a['origin_evidence'].get('independent_mirror_group_admission'),
                    native_reaction_episodes=a['reaction_episodes'],own_reaction_episodes=a['independent_strength']['reaction_episodes'],
                    native_stopping_contexts=a['stopping_contacts'],own_stopping_contexts=a['independent_strength']['stopping_contexts'],
                    native_later_contact_refusals=st.get('later_ordinary_scoping_refusals',[]),
                    native_existence_known_local=st.get('existence_known_index'),
                    native_existence_known_global=(st['existence_known_index']+offset if type(st.get('existence_known_index')) is int else None))
            row['author_role']=author_role(row,contract);frame['rows'].append(row)
        frames.append(frame)
    current=frames[0];subject=one(current['rows'],93538.4);january=next(e for e in subject['own_events'] if e['index']==453 and e['kind']=='L')
    chronology=dict(
        earlier_pair_observed_in_saved_prefixes=True,
        historical_saved_native_pair=[{'index':22,'time':iso(market[22]['open_time_ms']),'kind':'H','price':market[22]['high']},{'index':187,'time':iso(market[187]['open_time_ms']),'kind':'L','price':market[187]['low']}],
        historical_pair_closed_geometry_known_index=187,historical_pair_closed_geometry_known_UTC=iso(market[187]['open_time_ms']+DAY),
        evidence_actually_observed_in_prefixes=['Dec17_trial','Jan14'],
        earliest_full_engine_admission_at_Apr28_proved=False,
        current_pair=[{'index':187,'time':iso(market[187]['open_time_ms']),'kind':'L','price':market[187]['low']},{'index':415,'time':iso(market[415]['open_time_ms']),'kind':'H','price':market[415]['high']}],
        current_pair_known_index=415,current_pair_known_UTC=iso(market[415]['open_time_ms']+DAY),
        current_pair_is_first_historical_admission=False,
        window_explanation='Current input starts global152/2025-03-23, so2024-11-13 is outside its window. Jan14/Dec17 input offset0 contains the earlier pair. This is a history-window difference, not a claim that the old pair was never admitted.',
        Dec11_own_native_split='Own geometry treats Dec11 as touch in all three frames. Native Jan14/Dec17 keeps foreign chop and records foreign_chop_not_nonreturning_cross. Current pair certificate scopes Dec11 independently as an ordinary pair endpoint; original source contexts remain attached in its certificate.')
    observation=dict(index=453,date='2026-01-18',wick='L',wick_price=93545.,known_after_close_UTC=iso(market[453]['open_time_ms']+DAY),
        role='touch',ordinary_own_and_native=True,ATR_from_saved_author_scale=january['atr'],
        close=market[453]['close'],next_close=market[454]['close'],
        positive_close_displacement=market[453]['close']-93538.4,positive_close_displacement_ATR=january['reaction_atr'],
        next_close_below_level=market[454]['close']<93538.4,
        native_basis=next(s for s in subject['native_stopping_contexts'] if s['index']==453),
        strong_postformation_reaction_proved=False,new_author_negative_label=False,
        explanation='A retained ordinary touch supplies confirmation, not a demonstrated fast rebound. The maximum recorded close displacement before the next-day close below this line is86.2/2604.16=0.0331008847ATR. Neither own nor native reaction_episodes contains a Jan18 reaction. This does not author-label a separate Jan18-derived future formation as rejected.')
    for p in (ACTIVE/'candidate/engine/level_selection.py',ACTIVE/'candidate/engine/level_discovery.py',ACTIVE/'candidate/engine/mirror_group_admission.py',Path(__file__),OUT/'evaluate.py'):bind(p)
    bundle=dict(schema='J0236_saved_source_chronology_v1',contract=contract,market=market,frames=frames,chronology=chronology,January_observation=observation)
    result=evaluate(bundle)
    controls=[]
    def control(name,mutate):
        changed=deepcopy(bundle);mutate(changed);out=evaluate(changed)
        controls.append(dict(name=name,mutation_detected=out['failed']>0,failed_checks=[c['name'] for c in out['checks'] if not c['passed']]))
    def r(b,name,price):return one(next(f for f in b['frames'] if f['name']==name)['rows'],price)
    control('Apr27_chosen_despite_known_working_refusal',lambda b:r(b,'current',93538.4).update(decision='kept'))
    control('delete_existence_to_satisfy_working_refusal',lambda b:r(b,'current',93538.4).update(certificate=None,raw_present=False))
    control('lose_current_author94000',lambda b:r(b,'current',94000.).update(decision='rejected'))
    control('same_price_wrong_origin_date',lambda b:r(b,'current',93538.4).update(bsu_time=iso(market[453]['open_time_ms'])))
    control('same_price_wrong_wick_role',lambda b:r(b,'current',93538.4).update(kind='H'))
    control('wrong_global_bar_index',lambda b:r(b,'current',93538.4).update(bsu_index=188))
    control('Jan18_backdated_availability',lambda b:next(e for e in r(b,'current',93538.4)['native_events'] if e['index']==453 and e['kind']=='L').update(known_index=452))
    control('Jan18_injected_into_Jan14',lambda b:r(b,'Jan14',93538.4)['native_events'].append(deepcopy(january)))
    control('current_pair_false_first_admission',lambda b:b['chronology'].update(current_pair_is_first_historical_admission=True))
    control('formation_clock_before_Dec11_endpoint',lambda b:r(b,'current',93538.4)['certificate']['formation_group'].update(known_index=187,known_at_ms=market[187]['open_time_ms']+DAY))
    control('new_Jan18_author_ban_invented',lambda b:b['January_observation'].update(new_author_negative_label=True))
    control('absent_alias_automatically_negative',lambda b:r(b,'Jan14',93545.).update(author_role='known_rejected_working_object'))
    control('94000_existence_deleted_in_historical_reject',lambda b:r(b,'Dec17_trial',94000.).update(raw_present=False))
    control('foreign_source_provenance_deleted',lambda b:r(b,'current',93538.4)['certificate'].update(foreign_context_evidence=[]))
    control('legacy_normalized_clock_deleted',lambda b:r(b,'Jan14',93538.4)['certificate'].update(normalized_foreign_clocks=[]))
    control('legacy_normalized_clock_wrong',lambda b:r(b,'Jan14',93538.4)['certificate']['normalized_foreign_clocks'][0].update(known_at_ms=0))
    # Unknown dated identities and a changed representative cannot acquire source labels by price alone.
    label_controls=[dict(name='same_price_other_date_unlabelled',passed=author_role(dict(price=93538.4,bsu_time=iso(market[453]['open_time_ms']),kind='L'),contract)=='not_labelled_by_this_contract'),
                    dict(name='Dec11_alias_unlabelled_separately',passed=author_role(dict(price=93544.9,bsu_time=iso(market[415]['open_time_ms']),kind='H'),contract)=='not_labelled_by_this_contract'),
                    dict(name='historical94000_rejection_not_author_negative',passed=all(r(bundle,n,94000.)['decision']=='rejected' and r(bundle,n,94000.)['author_role']=='author_supported_foundation' for n in ('Jan14','Dec17_trial')))]
    for path,digest in SOURCES.items():assert sha(ROOT/path)==digest,path
    report=dict(schema='J0236_dated_source_own_native_review_v1',scope='Bounded saved-output audit. No engine/PN/discovery/selection replay or code changes.',
        reproduce=rel(Path(__file__)),source_hashes=SOURCES,
        original_author_source=dict(path=rel(journal_path),line=236,price=source['price'],origin=source['bsu'],kind=source['structure']['kind'],note=source['note'],reasons=source['reason_labels'],scope='working preference against this exact Apr27 object; not denial that its later mirror can exist'),
        preferred_author94000=dict(path='_knowledge_base/manual_reviews/user_corrections_20260924/review.json',json_pointer='/levels/11',record=primary),
        primary_KB=dict(path=rel(kb),line_scope=[39,87],excerpt=kb_excerpt,application='Own mirror proximity and later contacts strengthen an existing level. A reinforcement observation is separate from a proved strong reaction or working selection.'),
        chronology=chronology,January_observation=observation,
        frames=frames,market_evidence={str(i):market[i] for i in (22,42,82,182,184,187,189,191,194,198,413,414,415,416,417,418,419,420,421,451,452,453,454,455)},
        evaluation=result,negative_controls=controls,label_controls=label_controls,
        all_checks_passed=(result['failed']==0 and all(c['mutation_detected'] for c in controls) and all(c['passed'] for c in label_controls)),
        all_checks_passed_scope='Only the executed source-consistency checks and mutation controls; not universal historical selection or full semantic completeness.',
        final_selection_by_frame=[dict(name=f['name'],rows=[{k:r.get(k) for k in ('price','bsu_time','kind','audit_present','raw_present','decision','reasons','author_role')} for r in f['rows']]) for f in frames],
        legacy_clock_schema='Historical Nov13 source lacks timestamp fields; certificate normalized_foreign_clocks explicitly binds them to verified OHLC. The evaluator requires this bound normalization, not a fabricated source timestamp.',
        conclusions=['Current93538.4 and93544.9 exist as admitted mirror profiles but both reject no_fast_strong_reaction; their native/own reaction episode lists are empty.',
        'Current94000 is kept and its recorded ordinary held reaction reaches3.9200047515ATR. The historical Jan14/Dec17 selectors reject94000 for spacing; this is not an author rejection and not caused by the subject93538 being preferred.',
        'The negativeworking author object is Apr27 Low93538.4. No new author label is invented for Dec11/Jan18 or unknown independently formed aliases.',
        'Jan18 contact is not lost and no strong postformation rebound is present. No defect requiring an algorithm change is demonstrated by this event.',
        'More detailed historical94000 spacing/neighbor priority is outside this bounded group audit; do not infer the winning neighbor from proximity alone.'],
        existing_policy_explanation=dict(stop_context='Jan18 tail0.030566ATR, arrival0.175450ATR, no clean-hold partner; basis remainsNone. Dec11 has prior own chop and no clean-hold. Apr27 has prior chop. Existing reaction consumer requires a permitted stopping basis and existing fast-reaction conditions.',policy='Existing parameters/code are source-bound only; no new numeric rule is proposed.'),
        limitations=['Earliest full-engine April28 admission is not proved by late frozen prefixes.','Unknown historical dates and all other aliases are not completed.','No causal attribution of a move to another line follows merely from geometry.'],
        author_question_needed_now=False,question=None,engine_change_recommended=False)
    save('bundle.json',bundle);save('report.json',report)
    print(json.dumps({'checks':result['passed'],'failures':result['failed'],'negative_controls_detected':sum(c['mutation_detected'] for c in controls),'negative_controls_total':len(controls),'label_controls_passed':sum(c['passed'] for c in label_controls),'failed_checks':[c for c in result['checks'] if not c['passed']]},ensure_ascii=False))
    return result['failed'] or not all(c['mutation_detected'] for c in controls) or not all(c['passed'] for c in label_controls)
if __name__=='__main__':raise SystemExit(main())
