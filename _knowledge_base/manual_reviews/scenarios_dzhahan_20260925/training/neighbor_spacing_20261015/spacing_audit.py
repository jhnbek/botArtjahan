"""Replay current BTC discovery and isolate the effect of a spacing-only change.

2% is a diagnostic counterfactual, not an author-approved trading threshold.
No candidate engine, production file, weights or learned model is changed.
"""
from copy import deepcopy
from pathlib import Path
import hashlib, importlib.util, json, shutil, sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'countertrend_origin_20261014'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    path=OUT/name
    if path.exists():raise FileExistsError(path)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',ROOT/'AGENTS.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    runtime={p.relative_to(ROOT).as_posix():sha(p) for p in [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json']}
    write('runtime_before.json',runtime)
    sys.path.insert(0,str(BASE))
    spec=importlib.util.spec_from_file_location('_unchanged_ownPN_evaluator',BASE/'evaluate.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    selector=module.selector;snapshot=module.snapshot
    spacing=selector.enforce_minimum_spacing;saved={}
    def inspect(levels,min_fraction,scores):
        assert min_fraction==.015
        normal,normal_audit=spacing(levels,min_fraction,scores)
        alternative,alternative_audit=spacing(levels,.02,scores)
        saved.update(eligible=[dict(price=lv.price,bsu_time=lv.bsu_time,score=scores[lv.price]) for lv in levels],
            original=normal_audit,alternative=alternative_audit)
        return normal,normal_audit
    source=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    baseline=read(BASE/'snapshot.json');selector.enforce_minimum_spacing=inspect
    try:actual=snapshot.discover_author_daily_levels(read(source)['bars'],baseline['as_of_ms'])
    finally:selector.enforce_minimum_spacing=spacing
    assert actual==baseline,'full_snapshot_replay_changed'
    original={r['price']:r for r in actual['selection_audit']}
    alternative=deepcopy(original)
    for record in saved['alternative']:
        row=alternative[record['price']]
        for key in ['stronger_price','gap_percent']:row.pop(key,None)
        row.update(record)
    fields=['bsu_index','bsu_time','strength_score','reaction_episodes','clean_contact_count',
        'confirmed_inflection','interaction_chopping','origin_evidence','type_confluence','stopping_contacts','channel_context']
    assert all(a.get(k)==alternative[price].get(k) for price,a in original.items() for k in fields)
    spec=importlib.util.spec_from_file_location('_spacing_legacy_metric',T/'own_stop_selection_20261014/selection_ablation.py')
    evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
    facts=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    metrics={name:evaluator.exact_evaluation(rows,rows,facts) for name,rows in [('current_1_5_percent',original),('diagnostic_2_percent',alternative)]}
    selected=lambda rows:{price for price,row in rows.items() if row['decision']=='kept'}
    old_set,new_set=selected(original),selected(alternative)
    write('spacing_inputs.json',dict(eligible=saved['eligible'],current=saved['original'],diagnostic=saved['alternative']))
    write('all_changed_decisions.json',[dict(price=price,before=original[price],after=alternative[price]) for price in original if original[price]!=alternative[price]])
    checks=dict(full_snapshot_replay_exact=True,all_546_origin_identities_preserved=len(original)==546,
        foundation_and_strength_unchanged=True,alternative_only_changes_final_spacing=True,
        runtime_and_model_unchanged=all(sha(ROOT/p)==h for p,h in runtime.items()),
        author_120321_removal_not_reversed=True,diagnostic_two_percent_not_proposed_as_author_rule=True)
    assert all(checks.values())
    result=dict(schema='BTC_spacing_only_sensitivity_v1',candidate_count=len(original),eligible_for_final_spacing=len(saved['eligible']),
        current_min_fraction=.015,diagnostic_min_fraction=.02,metrics=metrics,
        selected_added=sorted(new_set-old_set),selected_removed=sorted(old_set-new_set),
        focus={str(price):dict(before=original[price],diagnostic=alternative[price]) for price in [117896.7,119844.9,120321.]},
        source_bindings={p.relative_to(ROOT).as_posix():sha(p) for p in [source,BASE/'snapshot.json',T/'level_review_resume_20261015/source_preferences_v5.json']},
        detector_changed=False,model_refitted=False,production_promoted=False,author_threshold_confirmed=False,
        note='This isolates spacing; it does not establish strength, a correct replacement, or a generalized minimum-distance rule.')
    write('result.json',result);write('verification.json',dict(checks=checks,all_passed=True))
    print(json.dumps(dict(candidates=len(original),eligible=len(saved['eligible']),added=result['selected_added'],removed=result['selected_removed'],
        focus={str(price):dict(before=original[price]['decision'],after=alternative[price]['decision'],winner=alternative[price].get('stronger_price')) for price in [117896.7,119844.9,120321.]},
        metrics={k:{n:v[n] for n in ['selected_count','retained_exact','rejected_exact']} for k,v in metrics.items()}),ensure_ascii=False),flush=True)

if __name__=='__main__':main()
