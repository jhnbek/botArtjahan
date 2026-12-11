"""Bounded new-adapter controls; no selector, discovery, or PN computation."""
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
OLD=T/'same_bar_recovery_20261021'
HASHES,CHECKS={},{}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):HASHES[p.relative_to(ROOT).as_posix()]=sha(p);return p
def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))
def check(n,v):CHECKS[n]=bool(v)
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,bind(path));m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


def main():
    bind(Path(__file__));sys.path.insert(0,str(ROOT))
    adapter=module(OUT/'general_attribution.py','_verify_general_adapter')
    recovery=module(OLD/'proposal/recovery_observer.py','_verify_general_recovery')
    breakout=module(BASE/'candidate/engine/breakout_path.py','_verify_general_path')
    inventory=read(STAGE/'inventory.json')
    snap=read(BASE/'result/snapshot.json')
    market=read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    bars=[b for b in market['bars'] if b['open_time_ms']+86400000<=snap['as_of_ms']]
    subject_rows={r['price']:r for r in snap['selection_audit']}
    subjects={q:(r['bsu_index'],'H' if bars[r['bsu_index']]['high']==q else 'L') for q,r in subject_rows.items()}
    parameters=read(OLD/'prefix_boundaries/prefix_405/preselection.json')['params']
    params=SimpleNamespace(**parameters);offset=152
    detector=ast.parse(bind(BASE/'candidate/engine/detector_prototype.py').read_text(encoding='utf8'))
    proximity=next(ast.literal_eval(n.value) for n in detector.body if isinstance(n,ast.Assign)
        and any(isinstance(k,ast.Name) and k.id=='BREAKOUT_CLOSE_NEAR_LEVEL_ATR' for k in n.targets))
    catalogs={}
    def catalog(i):
        key=str(i)
        if key not in catalogs:
            p=STAGE/f'prefixes/prefix_{i}/certificates.json'
            if not p.exists():return None
            catalogs[key]=read(p)
        return catalogs[key]
    def run(context,end,policy='nearest',*,sources=None,native=None,actual_bars=bars,actual_subjects=subjects,minimum=None):
        i,q,kind=context['contact_index'],context['price'],context['kind']
        report=adapter.diagnostics()
        instance=adapter.GeneralAttribution(native,bars=actual_bars,offset=offset,
            subjects=actual_subjects,catalogs={str(i):catalog(i)} if sources is None else sources,
            baseline_ids={(i,q,kind)},params=params,minimum=minimum,proximity=proximity,
            recovery=recovery,breakout=breakout,report=report,policy=policy)
        event=dict(index=i-offset,kind=kind,confirms_level=True,entry_context_only=False,known_index=i-offset)
        result=instance.adjust(event,context['native_context'],q,end-offset,context['atr'],{})
        return result,report
    subject=next(x for x in inventory['contexts'] if x['contact_index']==405 and x['price']==83774.3 and x['kind']=='L')
    initial=deepcopy((subject,bars,subjects,catalog(405)))
    result,report=run(subject,406)
    check('actual_December_adapter_applies_same_bar_recovery',result is not None
          and any(x['method']=='same_bar_LP_recovery' for x in report['partitions'].values()))
    missing,miss=run(subject,406,sources={})
    check('missing_qualifying_date_reports_without_deduction',missing is None and bool(miss['missing'])
          and all(not x['covered'] for x in miss['coverage'].values()))
    _,new_min=run(subject,406,sources={},minimum=1.5)
    check('coverage_records_actual_per_call_minimum',all(x['minimum']==1.5 for x in new_min['missing'].values())
          and bool(new_min['missing']))
    class Existing:
        def __init__(self):self.calls=0
        def adjust(self,*args):self.calls+=1;return {'applied':True,'existing_native_marker':1}
    existing=Existing();retained,diag=run(subject,406,native=existing,sources={})
    check('existing_native_partition_retained_before_coverage_or_new_policy',existing.calls==1
          and retained=={'applied':True,'existing_native_marker':1}
          and not any(diag[k] for k in ('missing','partitions','protected','coverage')))
    # Counterfactual own-certificate records test identity protection only;
    # they do not assert a new real foundation or author label for this subject.
    own=dict(price=subject['price'],origin_index=subjects[subject['price']][0],kind=subjects[subject['price']][1])
    protected,diag=run(subject,406,sources={'405':catalog(405)+[own]})
    check('exact_subject_origin_price_kind_certificate_protects',protected is None and bool(diag['protected']))
    wrong=dict(own,origin_index=own['origin_index']-1)
    unprotected,diag=run(subject,406,sources={'405':catalog(405)+[wrong]})
    check('same_quote_wrong_origin_does_not_protect_subject',unprotected==result and not diag['protected'])
    opposite=dict(own,kind='L' if own['kind']=='H' else 'H')
    unprotected,diag=run(subject,406,sources={'405':catalog(405)+[opposite]})
    check('same_quote_wrong_kind_does_not_protect_subject',unprotected==result and not diag['protected'])
    # Execute the exact preflight loop from the harness, without its main/run.
    tree=ast.parse(bind(STAGE/'run_experiment.py').read_text(encoding='utf8'))
    main_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    loop=next(n for n in main_node.body if isinstance(n,ast.For) and isinstance(n.iter,ast.Call)
              and isinstance(n.iter.func,ast.Attribute) and isinstance(n.iter.func.value,ast.Name)
              and n.iter.func.value.id=='catalogs')
    guard=compile(ast.Module(body=[loop],type_ignores=[]),'<exact_harness_catalog_preflight>','exec')
    def preflight_ok(sources):
        try:exec(guard,{'catalogs':sources,'bars':bars})
        except (AssertionError,IndexError,KeyError,TypeError):return False
        return True
    check('actual_catalog_passes_exact_harness_preflight',preflight_ok({'405':catalog(405)}))
    for label,change in [('future_verification',dict(verification_known_index=405)),
                         ('future_known',dict(known_index=405)),
                         ('future_proof',dict(proof_indices=[405])),
                         ('wrong_origin_price',dict(price=1.))]:
        corrupt=deepcopy(catalog(405));corrupt[0].update(change)
        check(label+'_catalog_refused_by_exact_harness_preflight',not preflight_ok({'405':corrupt}))
    # Symmetry of the adapter on mirrored actual OHLC. No reflected PN claim.
    axis=300000.
    mirrored=[dict(b,open=axis-b['open'],high=axis-b['low'],low=axis-b['high'],close=axis-b['close']) for b in bars]
    reflected=deepcopy(subject);reflected['kind']='H';reflected['price']=axis-subject['price']
    reflected_catalog=deepcopy(catalog(405))
    for c in reflected_catalog:c['price']=axis-c['price'];c['kind']='L' if c['kind']=='H' else 'H'
    reflected_subjects={axis-q:(i,'L' if kind=='H' else 'H') for q,(i,kind) in subjects.items()}
    mirror,diag=run(reflected,406,sources={'405':reflected_catalog},actual_bars=mirrored,actual_subjects=reflected_subjects)
    check('H_L_mirrored_actual_path_accounting_symmetric',mirror is not None
          and abs(mirror['adjusted_displacement']-result['adjusted_displacement'])<1e-8
          and abs(mirror['adjusted_path']-result['adjusted_path'])<1e-8)
    # Find one actual alternative-sensitive path in already completed catalogs.
    # This invokes only the pure adapter, never the native selector/PN graph.
    sensitive=None;examined=0
    for context in inventory['contexts']:
        if not context['baseline_qualifying_contribution'] or not context['historical_extrema_geometry_count']:continue
        i=context['contact_index']
        if catalog(i) is None:continue
        for end in range(i+1,min(len(bars),i+4)):
            nearest,diag=run(context,end);examined+=1
            paths=list(diag['partitions'].values())
            if not paths or not paths[0]['baseline_qualifying'] or paths[0]['numerically_distinct_parent_outcomes']<2:continue
            conservative,other=run(context,end,'least_subtraction')
            record=paths[0]
            maximum=max(x['adjusted_displacement'] for x in record['alternatives'])
            check('least_subtraction_matches_actual_alternative_maximum',
                  abs(conservative['adjusted_displacement']-maximum)<1e-8)
            check('both_policies_preserve_actual_alternative_inventory',record['alternatives']==next(iter(other['partitions'].values()))['alternatives'])
            sensitive=dict(contact_index=i,price=context['price'],kind=context['kind'],last_index=end,
                nearest_displacement=nearest['adjusted_displacement'],least_subtraction_displacement=conservative['adjusted_displacement'],
                distinct_outcomes=record['numerically_distinct_parent_outcomes'],alternatives=record['alternatives'])
            break
        if sensitive:break
    check('actual_parent_sensitive_path_found_without_fabricating_alternatives',sensitive is not None)
    check('actual_fixture_inputs_immutable',(subject,bars,subjects,catalog(405))==initial)
    check('all_bound_sources_unchanged',all(sha(ROOT/p)==h for p,h in HASHES.items()))
    report=dict(schema='general_attribution_adapter_controls_v1',checks=CHECKS,all_checks_passed=all(CHECKS.values()),
        source_hashes=HASHES,actual_parent_sensitive_case=sensitive,pure_paths_examined=examined,
        full_selector_or_discovery_or_PN_rerun=False,
        scope_notes=['Future catalog protection belongs to run_experiment preflight; GeneralAttribution consumes an already validated catalog.',
            'Counterfactual own-proof records test exact identity protection only, not a new real or author-approved foundation.',
            'H/L reflection checks adapter/path geometry only, not a reconstructed PN graph over reflected history.',
            'Different valid parents can yield different remaining strength. Nearest and least-subtraction are experimental policies; neither is an author-confirmed owner rule.'],
        research_promotion_allowed=False,production_promotion_allowed=False)
    (OUT/'general_attribution_controls.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=all(CHECKS.values()),checks=len(CHECKS),failed=[k for k,v in CHECKS.items() if not v],
        pure_paths_examined=examined,sensitive_case=None if sensitive is None else {k:v for k,v in sensitive.items() if k!='alternatives'})))
    assert all(CHECKS.values())


if __name__=='__main__':main()
