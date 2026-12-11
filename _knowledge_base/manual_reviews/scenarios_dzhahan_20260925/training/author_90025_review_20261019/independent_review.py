"""Independent bounded review; writes only independent_review.json.

No discovery enumeration or PN graph is run. Parameters are captured before
native candidate enumeration, using the previously frozen historical context.
"""
from copy import deepcopy
from dataclasses import fields, replace
from hashlib import sha256
import ast
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = HERE.parent
BASE = T / 'mirror_availability_20261016'
bindings, checks = {}, []

def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()

def read(path):
    bind(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))

def check(name, value):
    checks.append(dict(name=name, passed=bool(value)))

def main():
    report = read(HERE / 'integrated_retest_report.json')
    experiment = read(HERE / 'bounded_retest_experiment.json')
    for artifact in (report, experiment):
        check('bound_report_sources_match_' + artifact['schema'], all(
            sha256((ROOT / p).read_bytes()).hexdigest() == h
            for p, h in artifact['source_hashes'].items()))
    rows = read(HERE / 'result/preselection.json')
    snapshot = read(HERE / 'result/snapshot.json')
    working = read(HERE / 'result/working_selection.json')
    lineage = read(HERE / 'result/historical_PN_context.json')
    previous = read(BASE / 'result/snapshot.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    for filename in ('preselection.json', 'historical_PN_context.json'):
        check(filename + '_byte_identical_to_baseline',
              (HERE / 'result' / filename).read_bytes() == (BASE / 'result' / filename).read_bytes())
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    name = '_independent_retest_review'
    spec = importlib.util.spec_from_file_location(name, HERE / 'candidate/__init__.py',
        submodule_search_locations=[str(HERE / 'candidate')])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name + '.engine.level_discovery')
    s = importlib.import_module(name + '.engine.level_structure')
    h = importlib.import_module(name + '.engine.level_history')
    selection = importlib.import_module(name + '.engine.level_selection')
    helper = importlib.import_module(name + '.engine.fresh_retest_context')
    full = [d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.) for x in market
            if x['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=snapshot['as_of_ms'])
    offset = history['start_index']
    capture = {}
    class StopBeforeDiscovery(Exception): pass
    def stop(*args, **kwargs):
        capture['params'] = sys._getframe(1).f_locals['p']
        raise StopBeforeDiscovery()
    native_discovery = d.discover_strong_levels
    d.discover_strong_levels = stop
    try:
        d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except StopBeforeDiscovery:
        pass
    finally:
        d.discover_strong_levels = native_discovery
    p = capture['params']
    names = {f.name for f in fields(d.Level)}
    def level(row):
        return d.Level(**{k:deepcopy(v) for k,v in row.items() if k in names})
    audit = []
    selected = selection.select_working_levels(bars,[level(r) for r in rows],p,audit=audit)
    check('independent_598_native_reselection_exact_saved_audit',
          len(audit) == 598 and h.rebase_bar_indices(audit,offset) == snapshot['selection_audit'])
    old_kept = {a['price'] for a in previous['selection_audit'] if a['decision']=='kept'}
    new_kept = {a['price'] for a in audit if a['decision']=='kept'}
    check('only_working_change_90599_9_to_90025', old_kept-new_kept == {90599.9} and new_kept-old_kept == {90025.})
    check('25_working_distinct_from_3_displayed', len(selected)==25 and len(snapshot['levels'])==3
          and new_kept == {a['price'] for a in working['selection']})
    target = level(next(r for r in rows if r['price']==90025.))
    profile = target.structure
    atrs = s.atr_series(bars,p.atr_period)
    chop = selection.interaction_chopping(bars,target.price,profile['events'],atrs,p)
    original = selection.stopping_contexts(bars,target.price,profile['events'],p,chop['runs'],origin_index=target.bsu_index)
    i = next(x['contact_index'] for x in report['context_changes'] if x['price']==90025.)
    before = deepcopy((bars,target,profile,original,chop))
    restored, changes = helper.recover_fresh_retests(bars,target,profile,original,p,chop['runs'])
    check('all_helper_inputs_immutable', (bars,target,profile,original,chop)==before)
    check('existing_ordinary_contact_restored_without_chop_reclassification', original[i,'L']['basis'] is None
          and restored[i,'L']['basis']=='rejection_tail'
          and restored[i,'L']['formation_chop']==original[i,'L']['formation_chop']
          and restored[i,'L']['hold_indices']==original[i,'L']['hold_indices'])
    proof = restored[i,'L']['fresh_retest_after_chop']
    check('actual_prior_foundation_and_separators_strictly_precede_contact',
          all(x['known_index']<i for x in proof['prior_own_foundations'])
          and all(proof['last_chop_index']<j<i for j in proof['full_separation_indices']))
    # Metamorphic reflection: every OHLC price and ordinary event price is
    # reflected about the same level; H/L and chop sides are exchanged.
    flip = lambda kind: {'H':'L','L':'H'}.get(kind,kind)
    mirrored_bars = [replace(b,open=2*target.price-b.open,high=2*target.price-b.low,
        low=2*target.price-b.high,close=2*target.price-b.close) for b in bars]
    mirrored_profile = deepcopy(profile)
    for event in mirrored_profile['events']:
        event['kind'] = flip(event['kind'])
        if event.get('price') is not None: event['price'] = 2*target.price-event['price']
    mirrored_chop = deepcopy(chop['runs'])
    for run in mirrored_chop: run['kind']=flip(run['kind'])
    mirrored_contexts = {(j,flip(kind)):deepcopy(context) for (j,kind),context in original.items()}
    for context in mirrored_contexts.values():
        for run in context.get('formation_chop',[]): run['kind']=flip(run['kind'])
    mirrored_target = replace(target,structure=mirrored_profile)
    mirrored,_ = helper.recover_fresh_retests(mirrored_bars,mirrored_target,mirrored_profile,mirrored_contexts,p,mirrored_chop)
    check('actual_OHLC_H_L_reflection_same_recovery_and_proof', mirrored[i,'H']['basis']=='rejection_tail'
          and mirrored[i,'H']['fresh_retest_after_chop']==proof)
    for side, bb, ll, pp, cc, rr in (
        ('L',bars,target,profile,original,chop['runs']),
        ('H',mirrored_bars,mirrored_target,mirrored_profile,mirrored_contexts,mirrored_chop)):
        delayed=deepcopy(cc)
        for (j,k), context in delayed.items():
            if j<=i: context['known_index']=max(i,context['known_index'])
        result,_=helper.recover_fresh_retests(bb,ll,pp,delayed,p,rr)
        check(side+'_future_or_same_bar_foundation_refused', result[i,side]['basis'] is None)
        absent=deepcopy(pp)
        for event in absent['events']:
            if event['index']==ll.bsu_index: event['confirms_level']=False
        result,_=helper.recover_fresh_retests(bb,ll,absent,cc,p,rr)
        check(side+'_missing_own_origin_cannot_bootstrap_itself', result[i,side]['basis'] is None)
        for tag, mutate in (
            ('entry_context_contact',lambda e:e.update(entry_context_only=True,confirms_level=False)),
            ('future_contact',lambda e:e.update(known_index=len(bb))),
            ('missing_ordinary_contact',lambda e:e.update(confirms_level=False))):
            modified=deepcopy(pp)
            for event in modified['events']:
                if event['index']==i and event['kind']==side: mutate(event)
            result,_=helper.recover_fresh_retests(bb,ll,modified,cc,p,rr)
            check(side+'_'+tag+'_refused',result[i,side]['basis'] is None)
        for case in ('no_separator','separator_touch_equal','intervening_close_cross','weak_tail'):
            mb=list(bb); mc=deepcopy(cc)
            if case in ('no_separator','separator_touch_equal'):
                for j in proof['full_separation_indices']:
                    val=ll.price if case=='separator_touch_equal' else ll.price+(-1 if side=='L' else 1)
                    mb[j]=replace(mb[j],**({'low':val} if side=='L' else {'high':val}))
            elif case=='intervening_close_cross':
                mb[i-1]=replace(mb[i-1],close=ll.price+(-1 if side=='L' else 1))
            else:
                mc[i,side]['tail_atr']=p.working_rejection_tail_atr/2
            result,_=helper.recover_fresh_retests(mb,ll,pp,mc,p,rr)
            check(side+'_'+case+'_refused',result[i,side]['basis'] is None)
    prefix_profile=deepcopy(profile)
    prefix_profile['events']=[e for e in profile['events'] if e.get('known_index',e['index'])<=i
        and all(j<=i for j in e.get('indices',[e['index']]))]
    prefix_context={k:v for k,v in original.items() if k[0]<=i and v['known_index']<=i}
    prefix_runs=[r for r in chop['runs'] if max(r['indices'])<=i]
    recovered,_=helper.recover_fresh_retests(bars[:i+1],target,prefix_profile,prefix_context,p,prefix_runs)
    departures=selection.ordinary_departures(bars[:i+1],target.price,prefix_profile['events'],p,contexts=recovered)
    check('contact_only_prefix_has_no_future_reaction_strength',not any(e['best']['index']==i for e in departures))
    modified=[]; extra=[]
    for path in (HERE/'candidate').rglob('*.py'):
        bind(path)
        old=BASE/'candidate'/path.relative_to(HERE/'candidate')
        if not old.exists(): extra.append(path.relative_to(HERE/'candidate').as_posix())
        elif old.read_bytes()!=path.read_bytes(): modified.append(path.relative_to(HERE/'candidate').as_posix())
    check('only_helper_plus_selection_hook_changes',modified==['engine/level_selection.py'] and extra==['engine/fresh_retest_context.py'])
    hook='    contexts, _ = recover_fresh_retests(bars,level,profile,contexts,p,chop[\'runs\'])\n'
    source=(HERE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    oldsource=(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf8')
    stripped='\n'.join(line for line in source.splitlines() if 'recover_fresh_retests' not in line)+'\n'
    check('selection_difference_only_import_and_one_helper_call',stripped==oldsource)
    tree=ast.parse((HERE/'candidate/engine/fresh_retest_context.py').read_text(encoding='utf8'))
    literals=[node.value for node in ast.walk(tree) if isinstance(node,ast.Constant)]
    check('helper_has_no_target_prices_dates_or_author_label_inputs',not any(
        x in literals for x in (90025,90599.9,83774.3,'2026-01-12','author_price','working_selection')))
    evaluator_spec=importlib.util.spec_from_file_location('_independent_90025_labels',HERE/'evaluate_working_targets.py')
    evaluator=importlib.util.module_from_spec(evaluator_spec); evaluator_spec.loader.exec_module(evaluator)
    sources=evaluator.Sources(ROOT)
    prefs=read(HERE/'source_preferences_v15.json')
    evaluation=evaluator.evaluate(prefs,rows,snapshot,working,sources,offset=offset)
    negative=evaluator.raw_only_manual_negative_control(prefs,rows,snapshot,working,sources,offset)
    bindings.update(sources.bindings)
    check('all_old10_exact_pairs_still_pass',evaluation['exact_pairs_pass'] and len(experiment['v13_exact_constraints'])==10)
    check('manual90025_exact_working_target_passes',evaluation['manual_working_targets_pass'])
    check('Apr6_working_failure_and_overall_incomplete_remain_explicit',not evaluation['unary_passes']
          and not evaluation['passes_all_author_constraints'] and not report['Apr6_negative_satisfied'])
    check('raw_only_manual_presence_does_not_count_as_working',negative['negative_control_passed'])
    runtime=read(HERE/'runtime_before.json')
    check('all_runtime_before_files_unchanged',all(sha256((ROOT/path).read_bytes()).hexdigest()==digest for path,digest in runtime.items()))
    for relative in ('83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37/source_unit-0003.md',
                     '1650b5e63e59bd818a8ce3e8d83297c4ad6d5685f8a143cd8008aaa9823d399e/source_unit-0001.md'):
        bind(ROOT/'knowledge/catalog/lectures'/relative)
    for path in (Path(__file__),HERE/'evaluate_working_targets.py',HERE/'proposal/fresh_retest_context.py',HERE/'author_alignment.json',HERE/'author_reply.json'):
        bind(path)
    # Bind a persisted author evaluation if root has completed it by this run.
    for filename in ('candidate_author_evaluation.json','research_author_evaluation.json'):
        if (HERE/filename).exists(): bind(HERE/filename)
    check('all_reviewed_bound_files_unchanged_during_review',all(sha256((ROOT/path).read_bytes()).hexdigest()==digest for path,digest in bindings.items()))
    result=dict(schema='independent_bounded_fresh_retest_review_v1',all_checks_passed=all(c['passed'] for c in checks),
        checks=checks,source_hashes=bindings,required_corrections=[],
        scope='Independent 598 saved-profile native reselection plus reflected actual OHLC and targeted causal controls. No full PN, whole discovery, earliest availability, or profitability claim.',
        assessment='Suitable as bounded research candidate if checks pass. Runtime promotion and completion of all author constraints are not supported.',
        counts=dict(raw=len(rows),working=len(selected),displayed=len(snapshot['levels']),changed_contexts=len(report['context_changes'])),
        findings=[
            '90025 had an independently valid original dense group known at local251/global403, strictly before local295/global447 retest. Jan10/11 full bars separate prior Jan8/9 chop.',
            'The old chop and LP roles are preserved. Only the existing ordinary contact stopping basis is reconsidered; the unchanged departure calculation must still provide later strength.',
            'Only working90599.9 is replaced by90025 among25. The other two restored contexts do not change working membership. The displayed3 are a separate projection.',
            'All ten old exact-origin constraints and manual90025 working target pass. Apr6 still exists and remains wrongly working under its author negative; the total objective remains incomplete.',
            'Primary83a8/unit3:245 and1650/unit1:79-91 support renewed return after nonpiercing separation. D1 stopping-basis use, own-foundation requirement, and existing numerical thresholds are a bounded engineering interpretation, not a new literal author score formula.',
            'Saved final-cutoff profiles condition the replay. Known-index checks prevent later foundation witnesses from authorizing earlier retests; they do not prove earliest real discovery availability.'
        ],evaluation={k:evaluation[k] for k in ('exact_pairs_pass','unary_passes','manual_working_targets_pass','passes_all_author_constraints','failed_unary_ids')})
    (HERE/'independent_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'],checks=len(checks),failed=[c['name'] for c in checks if not c['passed']],source_hashes=len(bindings)),ensure_ascii=False))
    return 0 if result['all_checks_passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
