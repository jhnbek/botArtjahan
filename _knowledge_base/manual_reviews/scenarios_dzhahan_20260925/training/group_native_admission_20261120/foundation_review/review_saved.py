"""Independent review of an explicitly selector-only saved candidate."""
from pathlib import Path
import argparse
import importlib
import importlib.util
import json
import sys

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
import common as c


def load_module(path,name):
    sys.path.insert(0,str(path.parent))
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return m


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--result',required=True)
    args=parser.parse_args();result=c.OUT/args.result
    oldpath=c.BASE/'public_result/snapshot.json';newpath=result/'snapshot.json';producer=result/'report.json'
    old=c.read(oldpath);new=c.read(newpath)
    oldrows={(r['price'],r['bsu_index']):r for r in old['selection_audit']}
    rows={(r['price'],r['bsu_index']):r for r in new['selection_audit']}
    before={k[0] for k,r in oldrows.items() if r['decision']=='kept'}
    after={k[0] for k,r in rows.items() if r['decision']=='kept'}
    producer_record=c.read(producer)
    checks={
        'producer_source_bindings_still_valid':all(c.sha(c.ROOT/k)==v for k,v in producer_record['source_hashes'].items()),
        'all687_same_exact_identities':len(rows)==687 and rows.keys()==oldrows.keys(),
        'all_own_strength_exact':all(r['independent_strength']==oldrows[k]['independent_strength'] for k,r in rows.items()),
        'all_native_physical_episodes_exact':all(r['reaction_episodes']==oldrows[k]['reaction_episodes'] for k,r in rows.items()),
        'all_native_stopping_contexts_exact':all(r['stopping_contacts']==oldrows[k]['stopping_contacts'] for k,r in rows.items()),
        'all_native_origin_evidence_exact':all(r['origin_evidence']==oldrows[k]['origin_evidence'] for k,r in rows.items()),
        'all_native_scores_exact':all(r['native_admission_strength_score']==oldrows[k]['native_admission_strength_score'] for k,r in rows.items()),
        'same_market_asof':old['as_of_ms']==new['as_of_ms'],
    }
    physical_observations={name:checks[name] for name in ('all_native_physical_episodes_exact','all_native_origin_evidence_exact','all_native_scores_exact')}
    attribution_path=result/'attribution.json'
    historical_reviews=[]
    if attribution_path.is_file():
        exported=c.read(attribution_path)
        historical=exported.get('historical_mirror_second_crossing',[])
        if any(x.get('applied') for x in historical):
            c.package(c.OUT/'candidate_final','_saved_final_ticket_review')
            helper=importlib.import_module('_saved_final_ticket_review.engine.historical_second_crossing')
            market=[b for b in c.read(c.MARKET)['bars'] if b['open_time_ms']+c.DAY<=new['as_of_ms']]
            for subject in historical:
                if not subject.get('applied'):continue
                contracts=[x['contract'] for x in subject['prepared'] if x.get('accepted')]
                validated=[]
                for ticket in contracts:
                    fresh=helper.transition_contract(market,*[ticket[k] for k in ('event','context','current_group','historical_mirror','first_boundary','first_priority','second_boundary','second_priority')],
                        evaluation_closed_count=ticket['evaluation_closed_count'],reaction_last_index=ticket['reaction_last_index'],close_near_atr=ticket['existing_close_near_atr'])
                    validated.append(fresh==ticket and fresh.get('accepted') is True and ticket['current_identity']==dict(
                        origin_index=subject['origin_index'],kind=subject['kind'],price=subject['price']))
                arithmetic=[]
                for applied in subject['applied']:
                    if applied.get('terminate_old_episode'):
                        arithmetic.append(any(t['sequence']['second_cross']<applied['reclaim_index']<=t['reaction_last_index'] for t in contracts))
                        continue
                    start=applied['positive_partition_starts_index'];steps=applied['steps'];gain=applied['breakout_excluded_positive_gain']
                    arithmetic.append(all(x['breakout_excluded_positive_gain']==0 for x in steps if x['index']<start)
                        and all(-1e-9<=x['breakout_excluded_positive_gain']<=max(0.,x['directional_step'])-x['already_excluded_positive_gain']+1e-9 for x in steps)
                        and abs(sum(x['breakout_excluded_positive_gain'] for x in steps)-gain)<1e-8
                        and abs(applied['adjusted_displacement']-max(0.,applied['base_displacement']-gain))<1e-8
                        and abs(applied['adjusted_path']-max(0.,applied['base_path']-gain))<1e-8)
                historical_reviews.append(dict(price=subject['price'],origin=subject['origin_index'],accepted_contracts=len(contracts),
                    applied_count=len(subject['applied']),all_contracts_revalidated=bool(validated) and all(validated),all_partitions_conserve_existing_path_and_LP=all(arithmetic)))
            proven={(x['price'],x['origin']) for x in historical_reviews if x['all_contracts_revalidated'] and x['all_partitions_conserve_existing_path_and_LP']}
            for field,name in [('reaction_episodes','all_native_physical_episodes_exact'),('origin_evidence','all_native_origin_evidence_exact'),('native_admission_strength_score','all_native_scores_exact')]:
                changed={k for k,r in rows.items() if r[field]!=oldrows[k][field]}
                del checks[name]
                checks[name+'_or_exact_historical_ticket']=changed.issubset(proven)
            checks['all_exported_historical_tickets_and_path_partitions_valid']=all(x['all_contracts_revalidated'] and x['all_partitions_conserve_existing_path_and_LP'] for x in historical_reviews)
    quality_checks=[]
    for key,r in rows.items():
        q=r.get('channel_standalone_stop_quality')
        if not q:continue
        native={(s['index'],s['kind']):s for s in r['stopping_contacts']}
        excluded={(s['index'],s['kind']):s for s in q['excluded_stop_contacts']}
        original=r.get('ordinary_strength_before_current_leg',r.get('ordinary_strength_before_channel_role',r['native_admission_strength_score']))
        item=dict(price=key[0],origin=key[1],excluded_contacts=len(excluded),physical_episodes=len(r['reaction_episodes']),qualified_episodes=len(q['reaction_episodes']))
        item['refusal_never_precedes_original_context']=all(s['known_index']>=max(s['index'],native[k]['known_index']) for k,s in excluded.items())
        item['only_incoming_stop_excluded']=all(native[k]['basis']=='incoming_stop' for k in excluded)
        item['base_score_is_pre_role_native']=q['original_native_admission_score']==original
        item['qualified_score_adds_no_credit']=0<=q['native_admission_score']<=original+1e-9
        item['qualified_episodes_do_not_reuse_excluded_stop']=all((e['best']['index'],e['best']['kind']) not in excluded for e in q['reaction_episodes'])
        item['qualified_episode_clock_not_backdated']=all(e['best']['known_index']>=max(e['best']['index'],e['best']['stopping_context']['known_index']) for e in q['reaction_episodes'])
        if 'stopping_contacts' in q:
            revised={(s['index'],s['kind']):s for s in q['stopping_contacts']}
            item['qualified_contexts_keep_all_physical_fields_except_refused_basis']=native.keys()==revised.keys() and all(
                revised[k]==({**v,'basis':None} if k in excluded else v) for k,v in native.items())
        quality_checks.append(item)
    for name in ('refusal_never_precedes_original_context','only_incoming_stop_excluded','base_score_is_pre_role_native',
                 'qualified_score_adds_no_credit','qualified_episodes_do_not_reuse_excluded_stop','qualified_episode_clock_not_backdated'):
        checks['all_'+name]=all(x[name] for x in quality_checks)
    checks['all_available_qualified_contexts_preserve_physical_fields']=all(x.get('qualified_contexts_keep_all_physical_fields_except_refused_basis',True) for x in quality_checks)
    adapted=OUT/(args.result+'_evaluation_input');adapted.mkdir(exist_ok=True)
    (adapted/'snapshot.json').write_bytes(newpath.read_bytes())
    (adapted/'verification.json').write_bytes(producer.read_bytes())
    c.save(adapted/'manifest.json',dict(scope='selector_only_no_discovery_PN_or_public_catalog_rerun',snapshot_source=c.rel(newpath),
        source_hashes={c.rel(newpath):c.sha(newpath),c.rel(producer):c.sha(producer)},exact_audit_adapter=True))
    gate=load_module(c.FEEDBACK/'group_review/evaluate.py','_foundation_group_gate')
    group=gate.evaluate(adapted/'snapshot.json')
    c.save(OUT/(args.result+'_group_gate.json'),group)
    accepted=load_module(c.PREV/'native_stop_review/evaluate_81787.py','_foundation_81787_gate')
    identity=accepted.evaluate(adapted/'snapshot.json')
    c.save(OUT/(args.result+'_81787_gate.json'),identity)
    selected_groups=[r['price'] for r in group['selected_historical_group_conflicts']]
    controls=[]
    for price in sorted({81787.0,115750.,115666.3,71805.2,104203.9,62216.4,67300.1,74900.,117896.7,88560.1,85211.1,114710.} | (before^after)):
        k=next(k for k in rows if k[0]==price);r=rows[k];q=r.get('channel_standalone_stop_quality',{})
        controls.append(dict(price=price,index=k[1],previous_decision=oldrows[k]['decision'],decision=r['decision'],reasons=r['reasons'],
            native_episodes=[(e['best']['index'],e['best']['kind'],e['best']['stopping_context']['basis']) for e in r['reaction_episodes']],
            qualified_episodes=[(e['best']['index'],e['best']['kind'],e['best']['stopping_context']['basis']) for e in q.get('reaction_episodes',[])],
            qualification_present=bool(q),channel_context=r.get('channel_context'),native_score=r['native_admission_strength_score'],
            qualified_score=q.get('native_admission_score'),selected_reviewed_group=price in selected_groups,
            confirmed_inflection=r['confirmed_inflection']))
    controls_kept=all(any(r['price']==p and r['decision']=='kept' for r in rows.values()) for p in (81787.0,71805.2,104203.9,62216.4,67300.1,74900.,117896.7,88560.1,85211.1))
    report=dict(schema='independent_channel_only_saved_replay_review_v1',technical_checks=checks,all_technical_checks_passed=all(checks.values()),
        named_accepted_controls_retained=controls_kept,group_input_checks=group['all_input_checks_passed'],
        group_gate_pass=group['passes_current_review_gate'],selected_historical_group_conflicts=selected_groups,
        accepted81787_identity_gate_pass=identity['passes_current_review_gate'],added=sorted(after-before),removed=sorted(before-after),
        semantic_quality_pass=all(checks.values()) and controls_kept and group['passes_current_review_gate'] and identity['passes_current_review_gate'],
        controls=controls,all_qualified_views=quality_checks,physical_equality_observations=physical_observations,historical_ticket_reviews=historical_reviews,
        source_hashes={c.rel(p):c.sha(p) for p in (oldpath,newpath,producer,Path(__file__))},
        scope='No full pipeline, raw discovery, PN or catalogue rerun. This checks saved selector output and two existing identity contracts; it is not the complete required gate suite.',
        runtime_changed=False,PN_runs=0,selector_runs=0,active_promotion_authorized=False)
    c.save(OUT/(args.result+'_review.json'),report)
    print(json.dumps({k:report[k] for k in ('all_technical_checks_passed','named_accepted_controls_retained','group_gate_pass','selected_historical_group_conflicts','accepted81787_identity_gate_pass','added','removed','semantic_quality_pass')}))


if __name__=='__main__':main()
