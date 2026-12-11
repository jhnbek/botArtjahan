"""Read-only signal-D1 PN classification delta; no entry replay or relabeling."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('_PN_delta_source_helpers',OUT/'prepare_and_refit.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.detector_prototype import is_paranormal_range
from knowledge_bot.paranormal_scale import prior_author_atr_observation
from knowledge_bot.scenario_close_at_extreme import analyze_close_at_extreme
from knowledge_bot.scenario_training_rules import build_training_contract

sources={}
remember=lambda p,expected=None: helpers.remember(sources,p,expected)
old,package,folder=helpers.frozen_builder(sources)
old_loader=importlib.import_module(package+'.train_market_scenario_models')
old_detector=importlib.import_module(package+'.detector_prototype')
old_close=importlib.import_module(package+'.scenario_close_at_extreme')
cases={c['scenario_id']:c for c in old_loader.load_prepared_cases(COLLECTION)[0]}
checkpoint=json.loads(remember(OUT/'source_checkpoint/TRAINING_STATE.json').read_text(encoding='utf-8'))
accum_path=T/checkpoint['current_context_review_inputs']['intraday_accumulation_review']
accum=json.loads(remember(accum_path).read_text(encoding='utf-8'))
nr_path=T/checkpoint['current_context_review_inputs']['no_reaction_review']
nr=json.loads(remember(nr_path).read_text(encoding='utf-8'))
remember(T/'market_v2/cases.jsonl')
for name in ('detector_prototype.py','paranormal_scale.py','scenario_close_at_extreme.py',
             'scenario_no_reaction_review.py','scenario_training_rules.py','scenario_breakout_state.py',
             'scenario_author_atr.py','unified_setup_pipeline.py'):
    remember(ROOT/'knowledge_bot'/name)
remember(OUT/'author_instruction.json');remember(Path(__file__))


def read_ref(review):
    path=ROOT/review['source_ref']
    if not path.is_file():path=COLLECTION/review['source_ref']
    remember(path,review['source_sha256'])
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=review['source_sha256'])


def classify(history,index):
    bar=history[index]
    atr=prior_author_atr_observation(history,index,interval_ms=86400000)
    assert atr['status']=='known', (bar['open_time_ms'],atr)
    scale=atr['value']
    return dict(bar={k:bar[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')},
        UTC_open=datetime.fromtimestamp(bar['open_time_ms']/1000,timezone.utc).isoformat(),
        ATR=scale,ATR_known_at_ms=atr['known_at_ms'],subject_excluded=True,
        bodyATR=abs(bar['close']-bar['open'])/scale,rangeATR=(bar['high']-bar['low'])/scale,
        oldPN=old_detector.is_paranormal_body(bar['open'],bar['close'],scale),
        newPN=is_paranormal_range(bar['high'],bar['low'],scale))


rows=[];contexts={};histories={}
for sid,case in sorted(cases.items()):
    daily=load_case_history(COLLECTION,case,'daily')
    remember(COLLECTION/case['source_daily_cache'],case['source_daily_cache_sha256'])
    index=next(i for i,b in enumerate(daily) if b['open_time_ms']==case['signal_d1_open_time_ms'])
    observed=classify(daily,index)
    review=accum.get(str(sid))
    kwargs=dict(intraday_accumulation_review=review,market_symbol=case['market_symbol'],
                market_category=case['market_category'])
    previous=old_close.analyze_close_at_extreme(daily[index],observed['ATR'],**kwargs)
    current=analyze_close_at_extreme(daily[index],observed['ATR'],**kwargs)
    assert previous['paranormal']==observed['oldPN'] and current['paranormal']==observed['newPN']
    assert previous['body_wick_qualifies']==current['body_wick_qualifies']
    assert previous['wick_body_fraction']==current['wick_body_fraction']
    rows.append(dict(scenario_id=sid,market_symbol=case['market_symbol'],market_category=case['market_category'],
        **observed,classification_changed=observed['oldPN']!=observed['newPN'],
        supervision_excluded=sid in checkpoint['latest_training_label_view']['supervision_excluded_ids'],
        close_extreme=dict(wick_body_fraction=current['wick_body_fraction'],
            wick_body_qualifies=current['body_wick_qualifies'],old_confirmed=previous['confirmed'],
            new_confirmed=current['confirmed'],old_reason=previous['reason'],new_reason=current['reason'],
            bound_accumulation_review=review is not None,
            accumulation_present=review['accumulation_present'] if review else None)))
    if sid in (38,145,273,264):
        histories[sid]=(daily,index)
        context=dict(signal_D1=observed)
        if review:
            context.update(accumulation_author_source=read_ref(review),
                author_accumulation_present=review['accumulation_present'],
                accumulation_is_not_PN_class_override=True,
                independent_wick_body_qualifies=current['body_wick_qualifies'],
                close_extreme_confirmed=current['confirmed'],close_extreme_reason=current['reason'])
        contexts[str(sid)]=context
assert len(rows)==404
contexts['38'].update(
    author_original_caption_calls_PN=True,
    latest_author_PN_class_retracted=False,
    expected_PN_pullback_SHORT_premise_applicable=False,
    classification_conflict_with_original_caption=False,
    scope='NewrangePN matches the original PN caption. Accumulation removes the expected-pullback premise, not the class. Wick17.7% still prevents the close-at-high vote.')
contexts['145'].update(
    source_bound_direction_premise='D1.paranormal_approach SHORT',
    daily_direction_source=read_ref(accum['145']['daily_direction_review']),
    classification_conflict_with_bound_PN_premise=not contexts['145']['signal_D1']['newPN'],
    scope='Author confirmed absent intraday accumulation and a1:1 dailycontext; numeric PN class is checked independently of those source-bound statements.')
contexts['273'].update(
    PN_class_explicitly_retracted=False,
    classification_override_supplied=False,
    scope='Author confirms accumulation inside D1. That is an exception for the prerequisite, not an instruction to force the numeric PN class either way.')
daily,index=histories[264]
prior=classify(daily,index-1)
assert prior['bar']==nr['264']['prior_daily_bar']
contexts['264'].update(
    prior_approach_D1=prior,author_prior_PN_confirmed=nr['264']['prior_PN_confirmed'],
    source=read_ref(nr['264']),
    classification_conflict_with_explicit_prior_PN_removal=prior['newPN']!=nr['264']['prior_PN_confirmed'],
    scope='The removed PN premise refers to Apr20 priorapproachbar, not Apr21 signalD1. Both bars are reported separately; no dependent PN/no-pullback vote is restored.')
transitions=Counter(f"{r['oldPN']}->{r['newPN']}" for r in rows)
contract=build_training_contract(ROOT)
assert contract['atr']['paranormal_measure']=='high_minus_low_including_wicks'
assert contract['atr']['paranormal_min_range_atr']==1.8 and contract['atr']['paranormal_boundary_inclusive'] is True
assert contract['atr']['period']==5 and contract['atr']['signal_bar_included'] is False
for record in contract['sources']:
    remember(ROOT/record['path'],record['sha256'])
code=lambda name:(ROOT/'knowledge_bot'/name).read_text(encoding='utf-8')
assert 'threshold = .1 * body' in code('scenario_close_at_extreme.py')
assert 'pullback_measure=\'body\'' in code('unified_setup_pipeline.py')
assert 'magnitude >= .5*atr' in code('scenario_breakout_state.py')
assert '.5 * raw[i] <= ranges[i] <= 1.5 * raw[i]' in code('scenario_author_atr.py')
docs=[]
for name,interval in [('AGENTS.md',(155,164)),('TRAINING_HANDOFF.md',(1,17))]:
    path=remember(ROOT/name);lines=path.read_text(encoding='utf-8').splitlines()
    docs.append(dict(path=name,sha256=sources[name],lines=list(interval),
                     quote='\n'.join(lines[interval[0]-1:interval[1]])))
report=dict(schema='signal_D1_PN_classification_delta_with_manual_context_v1',
    all_checks_passed=True,diagnostic_only=True,current_fixed_D1_cases=404,
    entry_predictions_or_labels_changed=False,
    old_rule='real_body >=1.6 same_prior_author_ATR, frozen pre-migration helper',
    new_rule='Decimal price High-Low >=1.8 same_prior_author_ATR, current helper',
    denominator='Author Pine formula strictly before each assessed D1; no change to ATR script or origin.',
    counts=dict(transitions),changed_ids=[r['scenario_id'] for r in rows if r['classification_changed']],
    old_PN_count=sum(r['oldPN'] for r in rows),new_PN_count=sum(r['newPN'] for r in rows),
    numeric_classification_is_not_entry_permission=True,
    classification_does_not_establish_intraday_accumulation=True,
    rows=rows,manual_contexts=contexts,
    bound_manual_conflicts=[sid for sid,c in contexts.items() if any(
        value is True for name,value in c.items() if name.startswith('classification_conflict'))],
    contract_and_documentation_review=dict(all_checks_passed=True,
        current_contract_version=contract['version'],PN_definition=contract['atr'],
        separate_unchanged_rules=[
            'Directional wick<=10% of real body remains separate from PN high-low size.',
            'Qualifying opposite pullback remains a closed body>=0.5H1ATR; no switch to range.',
            'Pine0.5–1.5 range filtering/slot reuse computes ATR; it is not the1.8PN threshold.',
            'Continuous body descriptors/body-strength scores are measurements, not PN classifiers.',
            'Confirmed accumulation affects premise applicability, not the numeric PN label.'
        ],publication_note='Handoff currently labels W migration pending; update completion/current model pointer only after root public replay. Historical body1.6 text below the explicit history separator remains historical.',
        documentation=docs),source_sha256=sources,runtime_modified=False,
    automatic_order_execution_allowed=False)
helpers.verify(sources)
target=OUT/'PN_corpus_classification_delta.json'
with target.open('x',encoding='utf-8',newline='\n') as stream:
    json.dump(report,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
print(json.dumps(dict(all_checks_passed=True,counts=dict(transitions),changed_ids=report['changed_ids'],
    manual_contexts={sid:dict(oldPN=c['signal_D1']['oldPN'],newPN=c['signal_D1']['newPN'],
        bodyATR=c['signal_D1']['bodyATR'],rangeATR=c['signal_D1']['rangeATR']) for sid,c in contexts.items()},
    prior264=prior,bound_manual_conflicts=report['bound_manual_conflicts'],
    sha256=hashlib.sha256(target.read_bytes()).hexdigest()),ensure_ascii=False))
