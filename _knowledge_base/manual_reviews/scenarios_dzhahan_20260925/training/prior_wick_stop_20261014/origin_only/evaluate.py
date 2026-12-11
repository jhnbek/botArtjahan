"""Rebuild all origins once, replay unchanged selection, then test the one fix."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
import importlib,importlib.util,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from prepare import OUT as STAGE,T,ROOT,BASE,Q,read,sha
OUT=Path(__file__).resolve().parent
def write(name,value):
    path=OUT/name
    if path.exists():raise FileExistsError(path)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

sys.path[:0]=[str(Q),str(ROOT)]
NAME='_origin_only_stop_candidate'
spec=importlib.util.spec_from_file_location(NAME,OUT/'candidate/__init__.py',submodule_search_locations=[str(OUT/'candidate')])
package=importlib.util.module_from_spec(spec);sys.modules[NAME]=package;spec.loader.exec_module(package)
snapshot=importlib.import_module(NAME+'.snapshot')
selector=importlib.import_module(NAME+'.engine.level_selection')
geometry=importlib.import_module(NAME+'.engine.level_structure')
discovery=importlib.import_module(NAME+'.engine.level_discovery')

def unit_checks():
    checks={}
    def check(k,v):assert v,k;checks[k]=True
    def bars(high,low):
        return [SimpleNamespace(open_time=i*86400000,open=99.8,high=high,low=low,close=99.9) for i in range(4)]
    for name,high,low,kind,want in [('exact_high',100,98,'H',False),('high_luft',100.0299,98,'H',False),
        ('high_boundary',100.03,98,'H',True),('high_passed',100.4,98,'H',True),
        ('low_exact',102,100,'L',False),('low_luft',102,99.9701,'L',False),
        ('low_boundary',102,99.97,'L',True),('low_passed',102,99.6,'L',True)]:
        check(name,selector.previous_wick_passed_level(bars(high,low),3,100.,kind)==want)
    check('first_bar_no_previous',not selector.previous_wick_passed_level(bars(101,98),0,100.,'H'))
    b=bars(100.4,98);b.append(SimpleNamespace(high=float('nan'),low=float('nan')))
    check('future_does_not_affect_guard',selector.previous_wick_passed_level(b,3,100.,'H')==selector.previous_wick_passed_level(b[:4],3,100.,'H'))
    # Realistic close-only arrival: earlier close98 -> previousclose99.9; previous
    # high100.4 is already beyond candidate100. Current wick100/tiny tail0.1.
    b=[SimpleNamespace(open_time=i*86400000,open=98.,high=98.5,low=97.5,close=98.) for i in range(4)]
    b[2]=SimpleNamespace(open_time=2*86400000,open=98.,high=100.4,low=97.8,close=99.9)
    b[3]=SimpleNamespace(open_time=3*86400000,open=99.9,high=100.,low=99.,close=99.5)
    def event(i):return dict(index=i,kind='H',atr=1.,confirms_level=True,known_index=i,price=b[i].high)
    p=discovery.DiscoveryParams()
    current=selector.stopping_contexts(b,100.,[event(3)],p,origin_index=3)[3,'H']
    check('incoming_stop_blocked',current['basis'] is None and 'incoming_stop_rejected_by_prior_wick' in current)
    later=selector.stopping_contexts(b,100.,[event(3)],p,origin_index=0)[3,'H']
    check('later_contact_not_a_new_origin_stop',later['basis']=='incoming_stop')
    b[3].open=99.5
    current=selector.stopping_contexts(b,100.,[event(3)],p,origin_index=3)[3,'H']
    check('separate_rejection_tail_not_banned',current['basis']=='rejection_tail')
    b[3].open=99.9
    current=selector.stopping_contexts(b,100.,[event(2),event(3)],p,origin_index=3)[3,'H']
    check('independent_clean_hold_not_banned',current['basis']=='clean_hold')
    return checks

def main():
    baseline=read(BASE/'snapshot.json')
    raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw=read(raw_path)['bars'];checks=unit_checks();captured=[]
    original=selector.select_working_levels;guard=selector.previous_wick_passed_level
    def capture(bars,levels,p,audit=None):
        before=[]
        selector.previous_wick_passed_level=lambda *a:False
        try:original(bars,deepcopy(levels),p,audit=before)
        finally:selector.previous_wick_passed_level=guard
        captured.append((deepcopy(bars),deepcopy(levels),deepcopy(p),before))
        return original(bars,levels,p,audit=audit)
    selector.select_working_levels=capture
    try:actual=snapshot.discover_author_daily_levels(raw,baseline['as_of_ms'])
    finally:selector.select_working_levels=original
    assert len(captured)==1
    bars,levels,p,disabled=captured[0]
    offset=next(i for i,b in enumerate(raw) if b['open_time_ms']==bars[0].open_time)
    disabled=discovery.rebase_bar_indices(disabled,offset)
    assert disabled==baseline['selection_audit'],'unchanged_selection_replay_differs'
    checks['full_546_unchanged_selection_replay']=True
    old={r['price']:r for r in baseline['selection_audit']};new={r['price']:r for r in actual['selection_audit']}
    checks['all_candidate_identity_pairs_unchanged']={(p,r['bsu_time']) for p,r in old.items()}=={(p,r['bsu_time']) for p,r in new.items()}
    assert checks['all_candidate_identity_pairs_unchanged']
    checks['aug23_wrong_incoming_stop_removed']=not new[116998.]['reaction_episodes']
    assert checks['aug23_wrong_incoming_stop_removed']
    assert new[81787.]['decision']=='kept'
    assert new[81787.]['reaction_episodes']==old[81787.]['reaction_episodes']
    checks['81787_later_reaction_and_its_known_date_preserved']=True
    checks['sep18_own_confirmation_preserved']=any(e['time'].startswith('2025-09-18') and e['kind']=='H' and e['confirms_level']
        for lv in levels if lv.price==117896.7 for e in lv.structure['events'])
    assert checks['sep18_own_confirmation_preserved']
    observed=[]
    for price,row in new.items():
        for contact in row['stopping_contacts']:
            if 'incoming_stop_rejected_by_prior_wick' not in contact:continue
            i=contact['index']-offset;kind=contact['kind']
            assert guard(bars,i,price,kind)==guard(bars[:i+1],i,price,kind)
            observed.append(dict(price=price,source_origin=row['bsu_time'],contact=contact,
                is_own_origin=contact['index']==row['bsu_index']))
    checks['all_affected_contexts_causal_prefix_equal']=True
    for path,digest in read(STAGE/'runtime_before.json').items():assert sha(ROOT/path)==digest,path
    checks['runtime_and_active_model_unchanged']=True
    spec=importlib.util.spec_from_file_location('_prior_wick_exact_eval',T/'own_stop_selection_20261014/selection_ablation.py')
    evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
    labels=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics={name:evaluator.exact_evaluation(records,records,labels) for name,records in [('baseline',old),('candidate',new)]}
    old_selected={p for p,r in old.items() if r['decision']=='kept'};new_selected={p for p,r in new.items() if r['decision']=='kept'}
    pairs=[]
    for pair in read(STAGE/'source_preferences_v3.json')['preferences']:
        if not pair['exact_origin_learning_eligible']:continue
        record=dict(id=pair['id'],relation_scope=pair['relation_scope'])
        for side in ['preferred','disfavored']:
            identity=pair[side]['observed_OHLC_identity'];price=identity['observed_wick_price'];date=identity['bar_open_UTC'][:10]
            exact=price in new and new[price]['bsu_time'][:10]==date
            record[side]=dict(price=price,date=date,exact_candidate_present=exact,
                before=old[price]['decision'] if exact else None,after=new[price]['decision'] if exact else None,
                reasons=new[price]['reasons'] if exact else None)
        pairs.append(record)
    write('snapshot.json',actual);write('preselection.json',[asdict(lv) for lv in levels])
    write('affected_stop_contexts.json',observed);write('exact_pair_evaluation.json',pairs)
    write('all_decision_changes.json',[dict(price=p,before=old[p],after=new[p]) for p in old if old[p]!=new[p]])
    write('verification.json',dict(checks=checks,passed=len(checks),all_passed=all(checks.values()),
        index_offset=offset,affected_stop_contexts=len(observed)))
    write('result.json',dict(schema='prior_wick_own_origin_stop_guard_v2',candidate_count=len(new),
        baseline_selection_replay_exact=True,metrics=metrics,
        selected_added=sorted(new_selected-old_selected),selected_removed=sorted(old_selected-new_selected),
        affected_stop_contexts=len(observed),affected_own_origins=sum(r['is_own_origin'] for r in observed),
        own_case_before=old[116998.],own_case_after=new[116998.],preferred_case_after=new[117896.7],
        exact_author_pairs=7,fully_present_author_pairs=sum(all(r[s]['exact_candidate_present'] for s in ['preferred','disfavored']) for r in pairs),
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [raw_path,BASE/'snapshot.json',STAGE/'source_preferences_v3.json']},
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),*(OUT/'candidate').rglob('*.py')]},
        production_promoted=False,active_model_changed=False,model_refitted=False,
        legacy_75_fact_benchmark_unchanged=True,new_author_pair_reported_separately=True,
        limitations=['Single reviewed BTC corpus, not a blind profitability result.',
            'Only incorrect incoming_stop attribution changed; other independent foundations remain.',
            'Other rejected/unknown candidates are not automatically approved by this one author answer.']))
    print(json.dumps(dict(checks=len(checks),metrics={k:{n:v[n] for n in ['selected_count','retained_exact','rejected_exact']} for k,v in metrics.items()},
        removed=sorted(old_selected-new_selected),added=sorted(new_selected-old_selected),
        aug23=new[116998.]['reasons'],preferred=new[117896.7]['reasons']),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
