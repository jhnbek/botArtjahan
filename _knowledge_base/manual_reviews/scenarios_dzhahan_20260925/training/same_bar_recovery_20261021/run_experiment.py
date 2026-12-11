"""Bounded three-prefix experiment; every native candidate is reselected.

Prefix dates are review coverage, not a production trigger. No active code edits.
This cannot authorize general promotion, even if all reviewed labels improve.
"""
from copy import deepcopy
from dataclasses import asdict
import importlib.util
import inspect
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
PREFS=T/'sept20_breakout_attribution_20261021/source_preferences_v28.json'
RESULT=OUT/'experiment'

def main():
    spec=importlib.util.spec_from_file_location('_recovery_utils',T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
    u.OUT=RESULT;u.PREFS=PREFS;u.bind(Path(__file__))
    for p in (BASE/'candidate').rglob('*.py'):u.bind(p)
    prefix_report=u.read(OUT/'prefix_boundaries/report.json')
    assert prefix_report['all_checks_passed']
    for p,h in prefix_report['source_hashes'].items():u.bind(ROOT/p,h)
    inventory=u.read(OUT/'prefix_boundaries/certificates.json')
    catalogs={k:v for k,v in inventory.items() if k.isdigit()}
    fixture=u.module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py','_recovery_fixture')
    text=inspect.getsource(fixture.fixture)
    needle="T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    namespace=dict(fixture.__dict__,BASE=BASE,PREFS_PATH=PREFS)
    assert text.count(needle)==1
    exec(compile(text.replace(needle,'PREFS_PATH'),'<current_fixture>','exec'),namespace)
    c=namespace['fixture'](BASE/'candidate');u.HASHES.update(c['bindings'])
    market=u.read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full=[b for b in market['bars'] if b['open_time_ms']+86400000<=c['snap']['as_of_ms']]
    full_objects=[c['d'].Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.) for b in full]
    subjects={r['price']:(r['bsu_index']+c['offset'],
        'H' if abs(full[r['bsu_index']+c['offset']]['high']-r['price'])<=
               abs(full[r['bsu_index']+c['offset']]['low']-r['price']) else 'L') for r in c['rows']}
    helper=u.module(BASE/'candidate/engine/breakout_path.py','_recovery_prior_path')
    recovery=u.module(OUT/'proposal/recovery_observer.py','_recovery_observer')
    detector=importlib.import_module(c['d'].__package__+'.detector_prototype')
    proximity=detector.BREAKOUT_CLOSE_NEAR_LEVEL_ATR
    original=c['selection'].ordinary_departures
    outcomes={}
    for mode,enabled in [('control',False),('qualified_recovery',True)]:
        diagnostics={};refusals={};native_report={}
        class ScopedAttribution:
            def __init__(self,native):self.native=native
            def adjust(self,event,context,price,last,atr,excluded):
                existing=self.native.adjust(event,context,price,last,atr,excluded) if self.native else None
                contact=event['index']+c['offset'];end=last+c['offset']
                catalog=catalogs.get(str(contact)) if enabled else None
                if catalog is None:return existing
                key=(price,contact,event['kind'],end)
                if (not event.get('confirms_level') or event.get('entry_context_only')
                    or event.get('known_index',contact)>event['index']
                    or not context or context.get('basis')!='rejection_tail'
                    or context.get('known_index',contact)>event['index']):return existing
                certs=catalog
                own=[x for x in certs if (x['price'],x['origin_index'],x['kind'])==(price,*subjects[price])]
                if own:
                    refusals[price,contact,'own_foundation']=dict(price=price,contact_index=contact,
                        reason='independent_own_foundation_already_proved',own_certificates=own)
                    return existing
                if existing:
                    refusals[price,contact,'existing_partition']=dict(price=price,contact_index=contact,
                        reason='another_native_partition_already_applied')
                    return existing
                supplied={i+c['offset']:v for i,v in excluded.items()}
                same=recovery.observe_recovery(full[:end+1],contact,event['kind'],price,atr,certs,proximity)
                options=[('same_bar_LP_recovery',r) for r in same if r['eligible_for_attribution_review']]
                if end>contact:
                    next_rows=helper.observe_next_close_cross(full[:end+1],contact,event['kind'],price,atr,certs,proximity)
                    options.extend(('next_close_breakout',r) for r in next_rows if r['eligible_for_attribution_review'])
                if not options:return existing
                method,row=min(options,key=lambda item:(
                    item[1].get('distance_close_to_boundary_ATR',item[1].get('distance_close_to_boundary_atr')),
                    item[1]['boundary']['price']))
                if method=='same_bar_LP_recovery':
                    result=recovery.partition_after_recovery(full,contact,end,event['kind'],price,atr,row,supplied)
                else:
                    result=helper.breakout_path_partition(full,contact,end,event['kind'],price,atr,row,supplied)
                if not result['applied']:return existing
                diagnostics[key]=dict(price=price,contact_index=contact,kind=event['kind'],last_index=end,
                    method=method,observation=row,partition=result,native_context=context,
                    independent_own_foundation_not_established=True)
                return result
        def departures(bars,price,events,params,minimum=None,*,contexts=None,attribution=None):
            return original(bars,price,events,params,minimum,contexts=contexts,
                attribution=ScopedAttribution(attribution))
        def select(bars,levels,params,audit=None):
            return c['selection'].select_working_levels(bars,levels,params,audit=audit,
                full_bars=full_objects,working_offset=c['offset'],attribution_audit=native_report)
        c['selection'].ordinary_departures=departures
        started=time.perf_counter()
        try:levels,selected,audit=fixture.replay(c,select)
        finally:c['selection'].ordinary_departures=original
        outcomes[mode]=dict(levels=levels,selected=selected,
            audit=c['h'].rebase_bar_indices(audit,c['offset']),diagnostics=list(diagnostics.values()),
            refusals=list(refusals.values()),seconds=time.perf_counter()-started)
        print(dict(mode=mode,selected=len(selected),partitions=len(diagnostics),
                   seconds=outcomes[mode]['seconds']),flush=True)
    control,trial=outcomes['control'],outcomes['qualified_recovery']
    assert control['audit']==c['snap']['selection_audit'],'control598 mismatch'
    before={a['price']:a for a in control['audit']};after={a['price']:a for a in trial['audit']}
    old={x.price for x in control['selected']};new={x.price for x in trial['selected']}
    display=u.module(T/'directional_reaction_resume_20261020/causal_replay/run_replay.py','_recovery_native_display')
    display.BASE=BASE
    shown=display.native_display(c,trial['selected'])
    snap=deepcopy(c['snap']);snap['selection_audit']=trial['audit']
    snap['levels']=c['h'].rebase_bar_indices([asdict(x) for x in shown],c['offset'])
    keep={(r['bsu_index'],r['price']) for r in trial['audit'] if r['decision']=='kept'}
    shown_ids={(r['bsu_index'],r['price']) for r in snap['levels']}
    observation=snap['historical_mirror_observation']
    for group in (observation['eligibility'],observation['relation_refusals'],snap['historical_mirror_relations']):
        for row in group:
            identity=row.get('origin_index',row.get('index')),row.get('quoted_price',row.get('price'))
            row['selected_in_working_snapshot']=identity in keep;row['returned_in_snapshot']=identity in shown_ids
    snap['bounded_reselection']=dict(only_reviewed_closed_prefixes=True,
        full_discovery_rerun=False,general_promotion_allowed=False,production_promoted=False)
    u.write(RESULT/'snapshot.json',snap)
    u.write(RESULT/'working_selection.json',dict(as_of_ms=snap['as_of_ms'],
        selection=sorted([r for r in trial['audit'] if r['decision']=='kept'],key=lambda r:r['price']),
        selection_count=len(new),production_promoted=False))
    (RESULT/'preselection.json').write_bytes((BASE/'result/preselection.json').read_bytes())
    u.write(RESULT/'partitions.json',trial['diagnostics']);u.write(RESULT/'protected_subjects.json',trial['refusals'])
    u.write(RESULT/'audit_global.json',trial['audit'])
    evaluated=u.evaluate(RESULT/'snapshot.json',RESULT/'working_selection.json',RESULT/'author_evaluation.json')
    runtime=u.read(OUT/'runtime_before.json');active=u.read(OUT/'active_inputs_before.json')
    checks=dict(baseline598_exact=control['audit']==c['snap']['selection_audit'],
        all598_present=len(after)==598 and set(before)==set(after),
        native_geometry_unchanged=all(a.structure==b.structure for a,b in zip(control['levels'],trial['levels'])),
        Sep18_accepted_line_entire_audit_preserved=before[117896.7]==after[117896.7],
        prior_80092_fix_preserved=before[80092.3]==after[80092.3],
        no_production_or_active_changes=all(u.sha(ROOT/p)==h for p,h in {**runtime,**active}.items()),
        all_bound_sources_match=all(u.sha(ROOT/p)==h for p,h in u.HASHES.items()),
        evaluator_integrity=all(evaluated['legacy_evaluation']['integrity'].values())
            and all(evaluated['selection_overrides_evaluation']['integrity'].values()))
    for name in ('snapshot.json','working_selection.json','preselection.json','partitions.json',
                 'protected_subjects.json','audit_global.json','author_evaluation.json'):u.bind(RESULT/name)
    report=dict(schema='bounded_qualified_recovery_experiment_v1',checks=checks,
        all_checks_passed=all(checks.values()),source_hashes=u.HASHES,
        counts=dict(raw=598,before=len(old),after=len(new),changed_audits=sum(before[p]!=after[p] for p in before)),
        removed=sorted(old-new),added=sorted(new-old),failed_author_constraints=u.failed_constraints(evaluated),
        subject_case=dict(before=before[83774.3],after=after[83774.3]),
        changed_prices=[p for p in before if before[p]!=after[p]],
        scope=dict(verified_prefixes=sorted(map(int,catalogs)),all598_reselected=True,
            all598_reaction_dates_covered=False,full_discovery_rerun=False,
            causal_prefixes_precomputed_not_integrated=True),
        general_promotion_allowed=False,active_candidate_switch_allowed=False,
        production_promoted=False,complete_fix_claimed=False)
    u.write(RESULT/'report.json',report)
    print({k:report[k] for k in ('all_checks_passed','counts','removed','added','failed_author_constraints')},flush=True)
    assert report['all_checks_passed']

if __name__=='__main__':main()
