"""Quarantine ambiguous case260 supervision and refit two research models.

No runtime case filter, synthetic WAIT/SHORT target or historical overwrite.
The complete case is retained for diagnostics; only known supervision is masked.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
BASE = T/'compression215_resume_20261008'
S = T/'direction_readiness_resume_20261008'
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('verified_refit_helpers', BASE/'train_author_ATR_model.py')
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)


def save(name, value):
    with (OUT/name).open('xb') as stream:
        stream.write(h.dump(value))


def label_sha(rows):
    return hashlib.sha256(json.dumps([(r['scenario_id'],r['cutoff_ms'],r['group'],r['split'],r['label'])
        for r in sorted(rows,key=h.key)],separators=(',',':')).encode()).hexdigest()


def main():
    if (OUT/'model.json').exists() or (OUT/'training_states.jsonl').exists():
        raise ValueError('revision_already_prepared_do_not_overwrite')
    checkpoint = h.read(S/'source_checkpoint/TRAINING_STATE.json')
    archive = OUT/'source_checkpoint'; archive.mkdir(exist_ok=True)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json','TRAINING_HANDOFF.md','AGENTS.md'):
        path = T/name if name.endswith('.json') else ROOT/name
        assert h.sha(path) == h.sha(S/'source_checkpoint'/name), name
        (archive/name).write_bytes(path.read_bytes())
    for name, expected in checkpoint['artifacts_sha256'].items():
        path = archive/name if name == 'NEXT_MODEL_TASKS.json' else T/name
        assert h.sha(path) == expected, name
    for name, expected in checkpoint['latest_continuation_code_sha256'].items():
        assert h.sha(ROOT/name) == expected, name
    source = dict(schema='author260_D1_tie_no_reaction_and_conditional_exclusion_v1',
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),
        author_quotes=[
            'если на дневке у нас равенство шорт и лонг, то здесь уже опираемся на часовик, а не на дневку, т.к на дневке у нас равенство',
            'сделаю пояснение: в 260 после закрытия дневки мы должны смотреть в какую сторону идет движение, а не заходить в сделку сразу. После закрытия дневки мы видим что первые три бара показывают отсутствие реакции на ложный пробой',
            'на самом деле ситуация там довольно таки сложная т.к. потом идет распил уровня и точка входа может очень часто закрываться по стопам, причем как в сторону шорта, так и в сторону лонга. МОжно будет убрать этот пример из сценария, если обработка является очень сложной'],
        author_permission_is_conditional=True,
        engineering_decision='Use the permitted exclusion because later two-sided chop has no unambiguous actionable target. Quarantine all case260 action/direction-entry supervision as a unit, retaining source data and diagnostic predictions.',
        reason_not_based_on_trade_PnL='Original LONG14 target is explicitly a pre-hour proxy; author describes ambiguous later chop. Do not choose SHORT or delete only the adverse prediction to improve a score.',
        confirmed_context_retained=['D1 positive prerequisite tie uses H1',
            'Wait after D1 close; first three H1 show no reaction to daily false breakout in this example',
            'Previously permitted early LONG remains a historical approved observation, not a whole-day direction lock',
            'Four closed D1 compression bars remain a prerequisite annotation'],
        no_universal_three_bar_wait_or_no_reaction_threshold_inferred=True,
        no_runtime_id_or_symbol_exclusion=True, no_runtime_long_lock=True,
        no_new_short_or_wait_training_label=True,
        original_images_histories_and_models_preserved=True,
        pending_specific_1400_entry_question='superseded_by_author_context_and_permitted_quarantine; do not repeat to force an entry',
        KB_sources=[dict(path=f'knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-{n:04d}.md',
            sha256=h.sha(ROOT/f'knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-{n:04d}.md'),
            context_lines=lines) for n,lines in [(1,[[385,415],[565,625]]),(3,[[413,469],[585,622]])]])
    save('author_instruction.json',source)
    source_ref=(OUT/'author_instruction.json').relative_to(ROOT).as_posix()
    # The helper verifies original frozen features and reapplies the accepted215 correction.
    author, legacy, sources, previous_corrections, binding = h.load_inputs(BASE/'label_corrections.json')
    current_path=T/checkpoint['latest_training_label_view']['path']
    current=[json.loads(line) for line in current_path.read_bytes().splitlines()]
    assert sorted(legacy,key=h.key)==sorted(current,key=h.key)
    sources[current_path.relative_to(ROOT).as_posix()]=h.sha(current_path)
    sources[(archive/'TRAINING_STATE.json').relative_to(ROOT).as_posix()]=h.sha(archive/'TRAINING_STATE.json')
    records=[dict(scenario_id=r['scenario_id'],cutoff_ms=r['cutoff_ms'],old_label=r['label'],
        new_label='unlabelled',source_ref=source_ref,source_sha256=h.sha(OUT/'author_instruction.json'),
        reason='whole_case260_action_supervision_quarantined_by_latest_author_context')
        for r in legacy if r['scenario_id']==260 and r['label']!='unlabelled']
    assert len(records)==1 and records[0]['old_label']=='long' and records[0]['cutoff_ms']==1745157600000
    save('label_corrections.json',dict(schema='explicit_record_key_label_corrections_v1',
        records=records,excluded_scenario_ids=[260],scope='joint_action_supervision_and_annotation_scores',
        preserved_diagnostic_rows=15,exclusion_is_not_a_negative_label=True))
    original=deepcopy(legacy)
    author,legacy,corrections=h.apply_labels(author,legacy,OUT/'label_corrections.json',sources)
    assert len(legacy)==2433 and len({r['scenario_id'] for r in legacy})==404
    assert sum(r['scenario_id']==260 for r in legacy)==15
    assert all(r['label']=='unlabelled' for r in legacy if r['scenario_id']==260)
    for old,new in zip(original,legacy):
        assert {k:v for k,v in old.items() if k!='label'}=={k:v for k,v in new.items() if k!='label'}
        if old['scenario_id']!=260:assert old==new
        if old['split']!='train':assert old==new
    for rows in (author,legacy):
        h.validate_rows(rows,h.schema_feature_names(rows[0].get('feature_schema',h.SCHEMA)))
    with (OUT/'training_states.jsonl').open('xb') as stream:
        stream.write(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in legacy).encode('utf8'))
    sources[(OUT/'training_states.jsonl').relative_to(ROOT).as_posix()]=h.sha(OUT/'training_states.jsonl')
    save('label_verification.json',dict(all_checks_passed=True,source_view=current_path.relative_to(T).as_posix(),
        source_sha256=h.sha(current_path),output_sha256=h.sha(OUT/'training_states.jsonl'),
        whole_case_excluded_ids=[260],changed_states=records,states=2433,diagnostic_cases=404,
        positive_targets=393,label_counts=dict(Counter(r['label'] for r in legacy)),
        remaining_nonexcluded_cases=403,validation_and_test_exactly_unchanged=True,
        all_other_rows_features_metadata_and_splits_unchanged=True,
        historical_models_still_contain260=True,historical_models_not_rewritten=True))
    sources[(BASE/'train_author_ATR_model.py').relative_to(ROOT).as_posix()]=h.sha(BASE/'train_author_ATR_model.py')
    code={p.relative_to(ROOT).as_posix():h.sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    code[Path(__file__).relative_to(ROOT).as_posix()]=h.sha(__file__)
    originals={p.relative_to(ROOT).as_posix():h.sha(p) for p in T.rglob('*model.json') if not p.is_relative_to(OUT)}
    new_model,new_fit,new_checks=h.fit_verified(author,h.AUTHOR_ATR_SCHEMA)
    old_model,old_fit,old_checks=h.fit_verified(legacy,h.SCHEMA)
    for model in (new_model,old_model):
        assert 260 not in model['fitted_scenario_ids'] and model['fitting_states']==427
        assert len(model['fitted_scenario_ids'])==328
    for name,expected in {**sources,**code,**originals}.items():assert h.sha(ROOT/name)==expected,name
    provenance=dict(source_sha256=sources,code_sha256=code,effective_label_keymap_sha256=label_sha(legacy),
        label_corrections=previous_corrections+corrections,excluded_scenario_ids=[260],
        source_feature_binding=binding,original_models_or_labels_overwritten=False)
    for model,kind in ((new_model,'author_ATR_case260_quarantined'),(old_model,'same_labels_legacy_control_case260_quarantined')):
        model.update(provenance=provenance,refit_kind=kind,candidate_promoted=False,no_automatic_model_replacement=True)
    for report,checks in ((new_fit,new_checks),(old_fit,old_checks)):
        report.update(provenance=provenance,fit_independence_checks=checks,
            current_historical_test_is_not_fresh_independent_test=True,profitability_evaluated=False)
    for name,value in {'model.json':new_model,'model_legacy_refit.json':old_model,
        'fitting.json':new_fit,'fitting_legacy_control.json':old_fit}.items():save(name,value)
    save('fitting_verification.json',dict(all_checks_passed=True,feature_count=185,states=2433,
        source_sha256=sources,code_sha256=code,original_models_sha256=originals,
        artifacts_sha256={n:h.sha(OUT/n) for n in ('model.json','model_legacy_refit.json','fitting.json','fitting_legacy_control.json')},
        effective_label_keymap_sha256=label_sha(legacy),label_corrections=previous_corrections+corrections,
        candidate=new_checks,legacy_control=old_checks,excluded_scenario_ids=[260],
        case260_used_for_normalization_fit_or_validation=False,
        test_used_for_normalization_fitting_or_model_selection=False,
        unlabelled_used_as_negative_or_fitted=False,automatic_model_promotion=False))
    print(json.dumps(dict(completed=True,fitted_states=427,fitted_scenarios=328,
        author_regularization=new_model['regularization'],legacy_regularization=old_model['regularization'])),flush=True)


if __name__=='__main__':main()
