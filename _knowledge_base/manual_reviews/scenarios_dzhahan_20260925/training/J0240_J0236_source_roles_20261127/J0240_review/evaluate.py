"""Audit J0240 dated source roles on frozen results, without importing an engine.

CLI validates the producer hashes before assessment. ``assess(frame)`` accepts
an in-memory copy for negative controls; it never selects or suppresses levels.
"""
from pathlib import Path
from copy import deepcopy
from datetime import datetime, timezone
import argparse, hashlib, json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'J0242_quality_20261125'
SOURCE=STAGE/'source_review'
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY=86400000
CASES={
    'current':BASE/'replays/current',
    '2026-01-14':BASE/'replays/2026-01-14',
    '2025-12-17':BASE/'december_selection/2025-12-17/trial'}

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def ms(value): return int(datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()*1000)
def date_of(bar): return datetime.fromtimestamp(bar['open_time_ms']/1000,timezone.utc).date().isoformat()
def row_id(row): return (row['price'],row['bsu_index'],row['bsu_time'])

def load_inputs(case):
    """Fail before assessment if frozen producer or source provenance is invalid."""
    folder=CASES[case]
    source_report=read(SOURCE/'report.json')
    source_contract=read(SOURCE/'guard_contract.json')['contract']
    manifest=read(BASE/'manifest.json')
    verification=read(folder/'verification.json')
    binders=[('BASE manifest',manifest),('producer verification',verification['source_hashes']),
        ('source review',source_report['source_hashes'])]
    binder_paths=[BASE/'manifest.json',folder/'verification.json',SOURCE/'report.json',SOURCE/'guard_contract.json']
    if (folder/'manifest.json').exists():
        local_manifest=read(folder/'manifest.json')
        binders.append(('replay manifest',local_manifest));binder_paths.append(folder/'manifest.json')
        assert rel(folder/'snapshot.json') in local_manifest
        assert rel(folder/'selected_levels.json') in local_manifest
    else:
        aggregate=read(BASE/'december_selection/report.json')
        assert aggregate['all_checks_passed']
        binders.append(('Dec17 aggregate',aggregate['source_hashes']))
        binder_paths.append(BASE/'december_selection/report.json')
        assert rel(folder/'snapshot.json') in aggregate['source_hashes']
        assert rel(folder/'selected_levels.json') in aggregate['source_hashes']
    assert source_report['all_checks_passed'] and verification['all_checks_passed']
    assert rel(MARKET) in verification['source_hashes']
    for p in (folder/'snapshot.json',folder/'verification.json',folder/'selected_levels.json'):
        assert rel(p) in manifest, ('BASE manifest lacks producer artifact',rel(p))
    hashes={};failures=[];cache={}
    for title,binding in binders:
        for name,expected in binding.items():
            path=ROOT/name
            if name not in cache: cache[name]=sha(path) if path.is_file() else None
            if cache[name]!=expected: failures.append(dict(binder=title,path=name,expected=expected,actual=cache[name]))
            if name in hashes and hashes[name]!=expected: failures.append(dict(path=name,error='conflicting_bindings'))
            hashes[name]=expected
    assert not failures, failures
    for p in binder_paths+[Path(__file__),MARKET]:hashes[rel(p)]=sha(p)
    params_names=[name for name in verification['source_hashes'] if name.endswith('/selection_params.json')]
    assert len(params_names)==1,params_names
    params=read(ROOT/params_names[0]);offset=params['working_offset']
    snapshot=read(folder/'snapshot.json');audit=read(folder/'selection_audit.json')
    assert snapshot['selection_audit']==audit
    selected=read(folder/'selected_levels.json')
    assert {row_id(r) for r in selected}=={row_id(r) for r in audit if r['decision']=='kept'}
    market=read(MARKET)['bars']
    closed=[b for b in market if b['open_time_ms']+DAY<=snapshot['as_of_ms']]
    assert len(closed)==snapshot['closed_D1_count']
    prefs_path=T/'author_88560_group_20261124/source_preferences_v46.json';prefs=read(prefs_path)
    benchmark_path=T/'level_revision_20261013/history/benchmark.json';benchmark=read(benchmark_path)
    close_path=T/'close_based_inflection_20261015/author_rule.json';close_rule=read(close_path)
    for p in (prefs_path,benchmark_path,close_path,folder/'selection_audit.json'):
        hashes[rel(p)]=sha(p)
    accepted=source_contract['accepted_object'];rejected=source_contract['rejected_object']
    source_dates={accepted['date'],rejected['date']}
    # Load the exact reviewed scope, not all same-price-area aliases. Unreviewed
    # candidates receive no positive or negative source label from this guard.
    rows=[deepcopy(r) for r in audit if r['bsu_time'][:10] in source_dates and r['price'] in (accepted['price'],rejected['price'])]
    proof=[deepcopy(x) for x in params['params']['own_current_leg_evidence'] if x['price']==accepted['price']]
    assert len(proof)==1
    frame=dict(case=case,as_of_ms=snapshot['as_of_ms'],closed_D1_count=len(closed),rows=rows,
        selected_identities=[list(row_id(r)) for r in selected],market=market,
        market_identity={k:prefs['preferences'][3]['preferred'][k] for k in ('exchange','market','symbol','interval')},
        proof=proof[0],params_offset=offset,accepted=deepcopy(accepted),rejected=deepcopy(rejected),
        source_bound_proof_clock=dict(origin_index=proof[0]['index']+offset,
            confirmation_index=proof[0]['confirmation_index']+offset,
            confirmation_time=proof[0]['confirmation_time']),
        source_scopes=dict(j240=deepcopy(benchmark['records'][186]),j97=deepcopy(benchmark['records'][78]),
            pair=deepcopy(prefs['preferences'][3]),july7=deepcopy(prefs['preferences'][1])),
        close_rule=deepcopy(close_rule))
    binding=dict(all_input_checks_passed=True,case=case,snapshot=rel(folder/'snapshot.json'),
        producer_verification=rel(folder/'verification.json'),params=params_names[0],params_local_offset=offset,
        output_audit_indices='full original supplied history; no rebase applied to output rows',
        raw_candidate_count=len(audit),closed_D1_count=len(closed),source_hashes=hashes,
        frozen_bindings_checked=[x[0] for x in binders],engine_runs=0,PN_runs=0)
    return frame,binding

def assess(frame):
    """Pure bounded source audit. Prices below come from source-bound identities."""
    failures=[];checks={};bars=frame['market'];cutoff=frame['as_of_ms'];offset=frame['params_offset']
    def check(name,value):
        checks[name]=bool(value)
        if not value: failures.append(name)
        return bool(value)
    def closed(index):
        return type(index) is int and 0<=index<len(bars) and bars[index]['open_time_ms']+DAY<=cutoff
    def find_spec(spec):
        found=[r for r in frame['rows'] if r.get('bsu_time','')[:10]==spec['date'] and r.get('price')==spec['price']]
        return found[0] if len(found)==1 else None
    def identity(row,spec):
        if not row:return False
        i=row.get('bsu_index');own=row.get('independent_strength',{});p=own.get('profile',{})
        if not closed(i):return False
        b=bars[i]
        try:
            return (date_of(b)==spec['date'] and ms(row['bsu_time'])==b['open_time_ms'] and
                b['low' if spec['wick']=='L' else 'high']==spec['price'] and
                p.get('kind')==spec['wick'] and p.get('price')==row['price'] and
                p.get('bsu_index')==i==own.get('origin_index') and own.get('price')==row['price'] and
                ms(p['bsu_time'])==b['open_time_ms'] and own.get('exact_origin_wick') is True)
        except (ValueError,TypeError,KeyError):return False
    def event_valid(e):
        if not isinstance(e,dict):return False
        i=e.get('index');k=e.get('kind');known=e.get('known_index')
        if not closed(i) or not closed(known) or known<i or k not in ('H','L'):return False
        try:return e.get('price')==bars[i]['high' if k=='H' else 'low'] and ms(e['time'])==bars[i]['open_time_ms']
        except (ValueError,TypeError,KeyError):return False
    def ordinary(e):
        return event_valid(e) and e.get('role') in ('touch','near_touch') and e.get('confirms_level') is True and not e.get('entry_context_only')
    scopes=frame['source_scopes'];j240=scopes['j240'];j97=scopes['j97'];pair=scopes['pair']
    check('market_identity',frame['market_identity']==dict(exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d'))
    check('J0240_whole_reviewed_origin_not_pair_veto',j240.get('id')=='LEVEL-J0240' and j240.get('scope')=='line_origin' and
        j240.get('scope_reason')=='whole_candidate_review_mode' and j240.get('status')=='active' and not j240.get('superseded_by'))
    check('J0097_superseded_type_only',j97.get('scope')=='type' and j97.get('status')=='superseded' and j97.get('superseded_by')==['LEVEL-J0246'])
    check('May27_Aug29_pair_remains_inferred',pair.get('status')=='inferred' and pair.get('relation_scope')=='separate_negative_plus_later_positive' and
        pair.get('pairwise_label') is None and pair.get('strict_pairwise_training_eligible') is False)
    check('July7_not_new_negative_label',scopes['july7'].get('status')=='unknown' and scopes['july7'].get('pairwise_label') is None)
    check('source_J0240_is_May27_not_May19',j240.get('origin_date')==frame['rejected']['date'] and j240.get('price')==frame['rejected']['price'])
    rejected=find_spec(frame['rejected']);accepted=find_spec(frame['accepted'])
    check('reviewed_May27_origin_present',rejected is not None)
    check('accepted_Aug29_origin_present',accepted is not None)
    check('May27_exact_OHLC_identity',identity(rejected,frame['rejected']))
    check('Aug29_exact_OHLC_identity',identity(accepted,frame['accepted']))
    selected={tuple(x) for x in frame['selected_identities']}
    check('May27_working_rejection_preserved',rejected is not None and rejected.get('decision')=='rejected' and row_id(rejected) not in selected)
    representative=bool(rejected and accepted and rejected.get('representative_price')==accepted['price'] and
        rejected.get('representative_bsu_time')==accepted['bsu_time'])
    check('Aug29_representative_preserved',representative)
    own=accepted.get('independent_strength',{}) if accepted else {};profile=own.get('profile',{});events=profile.get('events',[])
    check('Aug29_independent_inflection_role',accepted is not None and accepted.get('confirmed_inflection') is True and
        own.get('confirmed_inflection') is True and 'inflection' in own.get('type_confluence',{}).get('types',[]))
    proof=frame['proof'];origin=proof.get('index',-100000)+offset;known=proof.get('confirmation_index',-100000)+offset
    validation=proof.get('closed_ordinary_departure_validation',{});context=proof.get('context',{})
    accepted_index=accepted.get('bsu_index') if accepted else None
    check('own_leg_proof_origin_bound',accepted is not None and origin==accepted_index and proof.get('price')==accepted['price'] and
        proof.get('kind')==frame['accepted']['wick'] and proof.get('status')=='confirmed' and context.get('eligible') is True)
    clock_ok=closed(origin) and closed(known) and known>=origin
    if clock_ok:
        try:clock_ok=(ms(proof['confirmation_time'])==bars[known]['open_time_ms'] and
            validation.get('known_index',-100000)+offset==known and validation.get('context_known_index',-100000)+offset==known and
            validation.get('ordinary_contact_known_index',-100000)+offset==origin and
            validation.get('known_at_ms')==bars[known]['open_time_ms']+DAY and validation.get('origin_is_ordinary_contact') is True)
        except (ValueError,TypeError,KeyError):clock_ok=False
    check('late_own_leg_proof_closed_clock',clock_ok)
    bound=frame['source_bound_proof_clock']
    check('late_proof_not_backdated_from_bound_producer',origin==bound['origin_index'] and
        known==bound['confirmation_index'] and proof.get('confirmation_time')==bound['confirmation_time'])
    evidence=own.get('origin_strength_evidence',{}).get('body_strength_evidence',[])
    own_evidence=[x for x in evidence if 'price_origin' in x.get('sources',[])]
    check('audit_own_origin_proof_matches_producer',len(own_evidence)==1 and own_evidence[0].get('index')==origin and own_evidence[0].get('known_index')==known and closed(known))
    rule=frame['close_rule']
    check('author_close_rule_unchanged',rule.get('definition')=='Close[current] < Close[previous]' and
        rule.get('comparison')=='strict' and rule.get('equal_closes_update_lows') is False and rule.get('wick_low_is_not_the_criterion') is True)
    close_ok=closed(origin) and closed(origin+1)
    if close_ok:
        close_ok=(context.get('known_index',-100000)+offset==origin+1 and
            context.get('origin_close')==bars[origin]['close'] and context.get('next_close')==bars[origin+1]['close'] and
            context.get('next_close_extends_leg')==(bars[origin+1]['close']<bars[origin]['close']) and
            context.get('author_low_comparison')==rule.get('definition') and
            bars[origin+1]['low']<bars[origin]['low'] and bars[origin+1]['close']>bars[origin]['close'])
    check('Aug30_lower_wick_higher_close_is_valid',close_ok)
    support=[]
    for name,date,kind in [('May20','2025-05-20','H'),('July7','2025-07-07','L')]:
        found=[e for e in events if e.get('time','')[:10]==date and e.get('kind')==kind]
        support.append(check(name+'_dated_confirmation_preserved',len(found)==1 and ordinary(found[0])))
    lp=[e for e in events if e.get('time','')[:10]=='2025-09-01' and e.get('kind')=='L']
    check('September1_LP_not_ordinary_or_new_origin',len(lp)==1 and event_valid(lp[0]) and lp[0].get('role')=='false_breakout' and
        lp[0].get('confirms_level') is False and lp[0].get('entry_context_only') is True and
        rule.get('case_resolution',{}).get('September1',{}).get('new_origin_from_LP_wick') is False)
    mirror=profile.get('mirror_pair');mirror_rows=[]
    if isinstance(mirror,list) and len(mirror)==2:
        for i in mirror:
            found=[e for e in events if e.get('index')==i and ordinary(e)]
            if len(found)==1:mirror_rows.append(found[0])
    # Validate an observed pair's roles, never require the current pair at an
    # earlier cutoff or use its identity to issue a group-wide negative label.
    check('observed_mirror_context_is_dated_ordinary',len(mirror_rows)==2 and {x['kind'] for x in mirror_rows}=={'H','L'})
    source_roles_passed=all(checks.values())
    final=dict(decision=accepted.get('decision') if accepted else 'missing',reasons=accepted.get('reasons') if accepted else [],
        selected=bool(accepted and row_id(accepted) in selected),author_positive_origin_preserved=checks['Aug29_independent_inflection_role'],
        source_role_is_not_working_admission=True)
    consistency=bool(accepted and ((accepted['decision']=='kept')==(row_id(accepted) in selected)))
    final['audit_selected_objects_consistent']=consistency
    if frame['case']=='current':
        final['status']='selected' if final['selected'] else 'missing_current_working_origin'
        final_check=bool(final['selected'] and accepted and accepted['decision']=='kept' and consistency)
    else:
        final['status']='historical_spacing_unresolved' if not final['selected'] else 'historical_selected'
        final['historical_positive_selection_passed']=None
        # This is a truthful output contract for these frozen inputs, not an
        # author rule demanding perpetual rejection at historical dates.
        final_check=bool(accepted and accepted['decision']=='rejected' and
            accepted.get('reasons')==['too_close_to_stronger_level'] and not final['selected'] and consistency)
    return dict(schema='J0240_source_roles_audit_v1',case=frame['case'],source_roles_passed=source_roles_passed,
        source_role_status='PASS' if source_roles_passed else 'FAIL',checks=checks,failed_checks=failures,
        representative_choice_preserved=representative,final_working_status=final,
        frozen_final_status_accurately_preserved=final_check,passes_bounded_audit=source_roles_passed and final_check,
        own_origin_proof=dict(full_origin_index=origin,full_confirmation_index=known,
            known_after_close_ms=bars[known]['open_time_ms']+DAY if closed(known) else None,params_local_offset=offset),
        mirror_context=[{k:e.get(k) for k in ('index','time','kind','price','role','known_index')} for e in mirror_rows],
        context_pair_is_not_a_veto=True,no_new_training_label=True,engine_runs=0,PN_runs=0,
        limitation='Bounded source/representative audit. Historical spacing is unresolved; source-role PASS does not assert historical positive working selection.')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case',choices=list(CASES),required=True);parser.add_argument('--output',type=Path)
    args=parser.parse_args();frame,binding=load_inputs(args.case);result=assess(frame)
    result['input_validation']=binding;result['all_input_checks_passed']=True
    output=args.output or OUT/'evaluations'/(args.case+'.json');save(output,result)
    print(json.dumps({k:result[k] for k in ('case','source_role_status','passes_bounded_audit','final_working_status')},ensure_ascii=False))
    return 0 if result['passes_bounded_audit'] else 1

if __name__=='__main__':raise SystemExit(main())
