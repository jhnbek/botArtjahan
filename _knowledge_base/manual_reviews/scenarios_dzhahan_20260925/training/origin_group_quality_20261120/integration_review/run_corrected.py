"""Bounded integration checks from exact frozen frames; no PN replay."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
STAGE=HERE.parent;T=STAGE.parent;PRIOR=T/'native_start_priority_20261120';ORIGIN=STAGE/'origin_review'
spec=importlib.util.spec_from_file_location('_origin_integration_common',PRIOR/'common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
read,save,sha,rel=common.read,common.save,common.sha,common.rel


def params_from(d,values):
    values=deepcopy(values)
    for k in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[k]=tuple(tuple(x) if isinstance(x,list) else x for x in values[k])
    for k in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[k]=tuple(values[k])
    return d.DiscoveryParams(**values)


def rebase(value,offset,key=''):
    if isinstance(value,dict):return {k:rebase(v,offset,k) for k,v in value.items()}
    if isinstance(value,list):return [rebase(v,offset,'index' if key.endswith('indices') else key) for v in value]
    if type(value) is int and (key=='index' or key.endswith('_index')):return value+offset
    return value


def main():
    assert not (HERE/'report_corrected.json').exists()
    candidate=common.package(STAGE/'candidate','_origin_integration_new')
    baseline=common.package(PRIOR/'candidate_scope','_origin_integration_old')
    d=candidate['engine.level_discovery'];s=candidate['engine.level_selection']
    g=importlib.import_module('_origin_integration_new.engine.level_structure')
    lm=importlib.import_module('_origin_integration_new.engine.late_contact_attribution')
    oldlm=importlib.import_module('_origin_integration_old.engine.late_contact_attribution')
    bm=importlib.import_module('_origin_integration_new.engine.breakout_attribution')
    oldbm=importlib.import_module('_origin_integration_old.engine.breakout_attribution')
    mm=importlib.import_module('_origin_integration_new.engine.reaction_minimum_clock')
    rows=read(common.MARKET)['bars'];bars=[d.Bar(r['open_time_ms'],*(r[k] for k in ('open','high','low','close')),0.) for r in rows]
    snap=read(PRIOR/'public_result/snapshot.json');raw=read(PRIOR/'public_result/preselection.json')
    offset=snap['breakout_attribution']['working_offset']
    params_path=T/'own_strength_selection_20261120/selector_input.json'
    p=params_from(d,read(params_path)['params'])
    frames=[]
    for name in ('precontact_463_guarded_frame.json','closed_464_guarded_frame.json'):
        frame=read(ORIGIN/name);assert frame['source_market_sha256']==sha(common.MARKET);frames.append(frame)
    for source in (T/'qualified_boundary_20261120/mechanism_review/guarded_frames.json',PRIOR/'dependency_result/guarded_frames.json'):
        saved=read(source);assert saved['source_market_sha256']==sha(common.MARKET);frames+=saved['frames']
    def owner_late(module):
        module_d=importlib.import_module(module.__package__+'.level_discovery')
        module_g=importlib.import_module(module.__package__+'.level_structure')
        module_p=params_from(module_d,read(params_path)['params'])
        owner=SimpleNamespace(full=bars,rows=rows,offset=offset,lookup={},refused={})
        late=module.LateContactAttribution(owner,module_p)
        for frame in frames:
            count=frame['closed_count'];gp=params_from(module_d,frame['params'])
            assert asdict(lm.clean_params(gp))==asdict(lm.clean_params(p)),count
            late.guarded_discovery_params[count]=gp
            late.prefixes[count]=(module_d.structure_params(gp),module_g.atr_series(bars[:count],gp.atr_period))
        def only_saved(count):
            if count not in late.prefixes:raise RuntimeError('Unexpected PN frame requested '+str(count))
            return late.prefixes[count]
        late.guarded_prefix=only_saved;owner.for_subject=late.for_subject
        return owner,late
    def event_context(price,global_index,event_kind=None):
        level=next(x for x in raw if x['price']==price)
        audit=next(x for x in snap['selection_audit'] if x['price']==price)
        kind=event_kind or level['structure']['kind']
        event=next(e for e in level['structure']['events'] if e['index']==global_index-offset and e['kind']==kind)
        stop=next(e for e in audit['stopping_contacts'] if e['index']==global_index and e['kind']==kind)
        context={k:rebase(v,-offset,k) for k,v in stop.items() if k not in ('index','kind')}
        return level,audit,event,context
    checks={};details={}
    owner,late=owner_late(lm)
    level,audit,event,context=event_context(90597.,463)
    subject=late.for_subject(level['bsu_index'],90597.,'H')
    adjusted=subject.adjust(event,context,90597.,466-offset,event['atr'],{})
    expected=read(ORIGIN/'precontact_result.json')['conditional_path_partitions'][-1]['partition']
    checks['actual_origin_adjust_matches_bounded_proof']=adjusted==expected
    boundary=subject.prepared[(463,90597.,'H')][0]['boundary']
    checks['actual_origin_uses_precontact_certificate']=boundary['source_closed_count']==463 and boundary['verification_known_index']==462
    checks['actual_origin_keeps_contact_out_of_formation_proof']=463 not in boundary['proof_indices'] and boundary['known_index']<463
    checks['actual_origin_compares_after_close']=boundary['comparison_known_index']==463 and boundary['comparison_known_at_ms']==bars[463].open_time+common.DAY
    original_boundary=deepcopy(boundary)
    for name,mutation in (
        ('tampered_comparison_index_refused',lambda b:b.update(comparison_known_index=464)),
        ('tampered_comparison_timestamp_refused',lambda b:b.update(comparison_known_at_ms=b['comparison_known_at_ms']+common.DAY)),
        ('tampered_boundary_verification_refused',lambda b:b.update(verification_known_index=463))):
        bad=deepcopy(original_boundary);mutation(bad)
        subject.prepared[(463,90597.,'H')][0]['boundary']=bad
        checks[name]=subject.adjust(event,context,90597.,466-offset,event['atr'],{}) is None
    subject.prepared[(463,90597.,'H')][0]['boundary']=original_boundary
    checks['before_following_close_no_adjustment']=subject.adjust(event,context,90597.,463-offset,event['atr'],{}) is None
    contexts={(r['index']-offset,r['kind']):{k:rebase(v,-offset,k) for k,v in r.items() if k not in ('index','kind')} for r in audit['stopping_contacts']}
    minimum,minimum_evidence=mm.reaction_minimum(bars[offset:],level['structure'],p)
    before=s.ordinary_departures(bars[offset:],90597.,level['structure']['events'],p,minimum,
        contexts=contexts,minimum_evidence=minimum_evidence)
    after=s.ordinary_departures(bars[offset:],90597.,level['structure']['events'],p,minimum,
        contexts=contexts,minimum_evidence=minimum_evidence,attribution=owner,
        subject_origin_index=level['bsu_index'],subject_origin_kind='H')
    checks['baseline_native_90597_reaction_reproduced']=rebase(before,offset)==audit['reaction_episodes']
    checks['origin_best_reaction_removed']=not any(r['best']['index']==463-offset for r in after)
    details['native_90597']=dict(before=rebase(before,offset),after=rebase(after,offset),direct_adjust=adjusted)
    current_view=candidate['engine.independent_strength'].IndependentStrengthComparator().calculate(
        bars[offset:],d.Level(**deepcopy(level)),p,as_of_ms=bars[-1].open_time+common.DAY)
    previous_view=baseline['engine.independent_strength'].IndependentStrengthComparator().calculate(
        bars[offset:],d.Level(**deepcopy(level)),p,as_of_ms=bars[-1].open_time+common.DAY)
    checks['entire_90597_own_strength_unchanged']=current_view==previous_view

    # Actual pre-existing late route at Apr20, independent of the new origin route.
    lo,_,ev,cx=event_context(83774.3,180,'L')
    old_owner,old_late=owner_late(oldlm)
    new_owner,new_late=owner_late(lm)
    old_subject=old_late.for_subject(lo['bsu_index'],83774.3,lo['structure']['kind'])
    new_subject=new_late.for_subject(lo['bsu_index'],83774.3,lo['structure']['kind'])
    old_adjust=old_subject.adjust(ev,cx,83774.3,184-offset,ev['atr'],{})
    new_adjust=new_subject.adjust(ev,cx,83774.3,184-offset,ev['atr'],{})
    checks['old_late_actual_adjust_preserved']=old_adjust==new_adjust and old_adjust is not None
    checks['old_late_route_preserved']=all(r['route']==lm.ROUTE for r in new_late.applied.values())
    details['old_late_83774']=dict(old=old_adjust,new=new_adjust)

    # Real existing adjacent PN/LP certificate at origin698. Inject the stored
    # exact causal certificate, exercising unchanged adjust and wrapper priority.
    al,_,ae,ac=event_context(80092.3,698)
    observation=snap['breakout_attribution']['observations'][0]
    def legacy_owner(module):
        obj=module.BreakoutAttribution.__new__(module.BreakoutAttribution)
        obj.full=bars;obj.rows=rows;obj.offset=offset;obj.refused={};obj.applied={}
        obj.lookup={(698,80092.3,'L'):[deepcopy(observation)]}
        return obj
    legacy=legacy_owner(oldbm);current=legacy_owner(bm)
    current_late=lm.LateContactAttribution(current,p)
    def forbid_pn(count):raise RuntimeError('Adjacent route unexpectedly asked PN '+str(count))
    current_late.guarded_prefix=forbid_pn
    wrapper=current_late.for_subject(al['bsu_index'],80092.3,'L')
    old_value=legacy.adjust(ae,ac,80092.3,700-offset,ae['atr'],{})
    delegated=wrapper.adjust(ae,ac,80092.3,700-offset,ae['atr'],{})
    checks['actual_adjacent_adjust_identical']=delegated==old_value and old_value is not None
    checks['adjacent_precedence_no_origin_screen']=current_late.stats['screened_contacts']==0 and not wrapper.prepared
    details['adjacent_80092']=dict(old=old_value,new=delegated)
    checks['no_PN_replay']=all(x.stats['PN_prefix_count']==0 for x in (late,old_late,new_late,current_late))
    sources=[Path(__file__),HERE/'run_initial_harness.py',HERE/'run.py',HERE/'report.json',PRIOR/'common.py',common.MARKET,params_path,
        PRIOR/'public_result/snapshot.json',PRIOR/'public_result/preselection.json',
        ORIGIN/'precontact_result.json',ORIGIN/'precontact_463_guarded_frame.json',ORIGIN/'closed_464_guarded_frame.json',
        T/'qualified_boundary_20261120/mechanism_review/guarded_frames.json',PRIOR/'dependency_result/guarded_frames.json',
        *(STAGE/'candidate').rglob('*.py')]
    report=dict(schema='origin_route_bounded_integration_v1',all_checks_passed=all(checks.values()),checks=checks,
        initial_harness_failure=dict(exception='StopIteration in event_context(83774.3,180)',
            cause='The original BSU is H, but the later mirror touch is L. Initial harness incorrectly used the BSU side for the later event.',
            engine_failure=False,corrected='Keep original H identity; independently select the actual L contact.'),
        preserved_first_report_failure=dict(path=rel(HERE/'report.json'),
            check='old_late_actual_adjust_preserved',engine_failure=False,
            cause='Old dynamic package received a DiscoveryParams instance from the new package; provider correctly rejected invalid_parameters.',
            corrected='Construct each frozen frame and its initial params with the matching package dataclass.'),
        remaining_behavior=dict(native_contact_456_still_gets_late_reaction_through_466=True,
            origin_463_direct_reaction_removed=True,complete_author_exclusion_90597_not_proved=True),
        details=details,full_selector_recomputed=False,PN_replayed=False,
        active_runtime_changed=False,source_hashes={rel(p):sha(p) for p in sources})
    save(HERE/'report_corrected.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=checks,
        native90597=details['native_90597']['after'],sha256=sha(HERE/'report_corrected.json')),ensure_ascii=False))


if __name__=='__main__':main()
