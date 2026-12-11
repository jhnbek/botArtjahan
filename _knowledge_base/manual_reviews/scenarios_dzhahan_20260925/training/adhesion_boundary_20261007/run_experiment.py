"""Learn a conditional full-bar group boundary, with explicit abstention.

This does not recognize the start of adhesion or authorize an entry. All
numeric limits come from training boundary labels and remain experimental.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_adhesion_boundary import (
    describe_boundary_extension,fit_boundary_limit,score_boundary_extension)

ROOT=Path.cwd()
OUT=Path(__file__).resolve().parent
T=OUT.parent
HOUR=3_600_000


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def run():
    before=read(OUT/'previous_checkpoint/TRAINING_STATE.json')
    for name,checksum in before['artifacts_sha256'].items():
        path=OUT/'previous_checkpoint/NEXT_MODEL_TASKS.json' if name=='NEXT_MODEL_TASKS.json' else T/name
        assert sha(path)==checksum,name
    for name,checksum in before['latest_continuation_code_sha256'].items():assert sha(ROOT/name)==checksum,name
    sources={}
    def track(path):
        sources[path.relative_to(ROOT).as_posix()]=sha(path)
        return read(path)
    raw=track(T/'adhesion_candidate_20261007/reference_features.json')
    groups=[]
    for reference in raw:
        d=reference['description']
        groups.append(dict(id=reference['id'],level=reference['level'],start_ms=d['start_ms'],end_ms=d['known_at_ms'],
            bars=d['prior24_bars']+d['selected_bars'],bar_count=len(d['selected_bars']),
            source='adhesion_candidate_20261007/reference_features.json',source_kind='previous_author_confirmed_window'))
    recovered=track(T/'adhesion_full_range_scan_20261007/source37_review.json')
    cases,preparation,provenance=load_prepared_cases(COLLECTION)
    cases={c['scenario_id']:c for c in cases}
    c37=cases[37]
    assert c37['split']=='train'
    hist37=load_case_history(COLLECTION,c37,'hourly')
    sources[(COLLECTION/c37['source_hourly_cache']).relative_to(ROOT).as_posix()]=c37['source_hourly_cache_sha256']
    groups.append(dict(id='scenario37',level=c37['level'],start_ms=recovered['start_ms'],end_ms=recovered['known_at_ms'],
        bars=hist37,bar_count=4,source='adhesion_full_range_scan_20261007/source37_review.json',
        source_kind='source_caption_and_existing_market_alignment'))
    samples=[]
    for group in groups:
        for count in range(1,group['bar_count']):
            prefix_end=group['start_ms']+count*HOUR
            d=describe_boundary_extension(group['bars'],group['level'],group['start_ms'],prefix_end,cutoff=prefix_end+HOUR)
            samples.append(dict(id=f"{group['id']}_append_{count+1}",group_id=group['id'],split='train',label='continue',
                source=group['source'],source_kind=group['source_kind'],features=d['features'],description=d,
                label_scope='membership_of_next_bar_in_explicit_positive_group_not_entry_permission'))
    variants=track(T/'adhesion_candidate_20261007/ETH_boundary_comparison.json')
    withdrawn=next(v for v in variants if v['id']=='withdrawn_three_bar_window')['description']
    correction=track(T/'adhesion_examples_20261006/author_correction_ETH.json')
    d=describe_boundary_extension(withdrawn['prior24_bars']+withdrawn['selected_bars'],withdrawn['level'],
        withdrawn['start_ms'],withdrawn['start_ms']+2*HOUR,cutoff=withdrawn['known_at_ms'])
    samples.append(dict(id='ETH_20260725_excluded_third_bar',group_id='ETH_20260725',split='train',label='stop',
        source='adhesion_examples_20261006/author_correction_ETH.json',features=d['features'],description=d,
        label_scope='third_bar_excluded_from_this_group_not_all_windows_containing_it_negative'))
    assert Counter(s['label'] for s in samples)=={'continue':12,'stop':1}
    write(OUT/'boundary_training_samples.json',samples)
    model=fit_boundary_limit(samples)
    model.update(provenance=dict(source_sha256=sources.copy(),groups=[g['id'] for g in groups],
        labelled_transition_count=len(samples),selected_feature_before_fold_evaluation=True),
        runtime_promoted=False,overall_goal_complete=False)
    write(OUT/'model.json',model)
    fitted_predictions=[dict(sample_id=s['id'],group_id=s['group_id'],label=s['label'],
        **score_boundary_extension(s['description'],model)) for s in samples]
    assert all(s['boundary_decision']==s['label'] for s in fitted_predictions)
    write(OUT/'training_predictions.json',fitted_predictions)
    # Whole source groups are held out, so ETH continue and stop never split.
    folds=[]
    for group in groups:
        train=[s for s in samples if s['group_id']!=group['id']]
        held=[s for s in samples if s['group_id']==group['id']]
        fitted=fit_boundary_limit(train)
        predictions=[dict(sample_id=s['id'],label=s['label'],**score_boundary_extension(s['description'],fitted)) for s in held]
        folds.append(dict(held_out_source_group=group['id'],train_group_ids=sorted({s['group_id'] for s in train}),
            train_sample_count=len(train),model=fitted,predictions=predictions))
    fold_summary=Counter()
    for fold in folds:
        for prediction in fold['predictions']:
            fold_summary['samples']+=1
            if prediction['boundary_decision']=='unknown':fold_summary['unknown']+=1
            elif prediction['boundary_decision']==prediction['label']:fold_summary['correct_decided']+=1
            else:fold_summary['incorrect_decided']+=1
    write(OUT/'development_group_folds.json',dict(folds=folds,summary=fold_summary,
        independent_validation=False,grouped_development_check_only=True,
        sole_stop_source_group='ETH_20260725',stop_generalization_not_proven=True))
    # Verify every training transition's feature cutoff; later known group bars
    # must not inform an earlier extension. Also check market history after №37.
    checks=[]
    for group in groups:
        for s in (s for s in samples if s['group_id']==group['id'] and s['label']=='continue'):
            d=s['description'];end=d['known_at_ms']
            poisoned=deepcopy(group['bars'])
            for b in poisoned:
                if b['close_time_ms']>end:
                    b.update(open=float('nan'),high=float('nan'),low=float('nan'),close=float('nan'))
            actual=describe_boundary_extension(poisoned,group['level'],group['start_ms'],d['prefix_end_ms'],cutoff=end)
            prefix=[b for b in group['bars'] if b['close_time_ms']<=end]
            truncated=describe_boundary_extension(prefix,group['level'],group['start_ms'],d['prefix_end_ms'],cutoff=end)
            assert actual==truncated==d
            checks.append(dict(sample_id=s['id'],prefix_and_future_invariance=True))
    # Replay all fixed train windows conditionally; no positive adhesion or
    # negative-window label is assigned from a boundary result.
    old_file=T/'adhesion_full_range_scan_20261007/ranked_windows.jsonl.gz'
    sources[old_file.relative_to(ROOT).as_posix()]=sha(old_file)
    with gzip.open(old_file,'rt',encoding='utf-8') as stream:windows=[json.loads(line) for line in stream]
    rows=[];counts=Counter();current=None;history=None
    for index,window in enumerate(sorted(windows,key=lambda w:(w['scenario_id'],w['start_ms'],w['known_at_ms']))):
        sid=window['scenario_id'];case=cases[sid]
        assert case['split']=='train' and window['label'] is None
        origin=case['signal_d1_open_time_ms']+24*HOUR
        assert origin<=window['start_ms']<window['known_at_ms']<origin+30*HOUR
        if current!=sid:
            history=load_case_history(COLLECTION,case,'hourly');current=sid
            sources[(COLLECTION/case['source_hourly_cache']).relative_to(ROOT).as_posix()]=case['source_hourly_cache_sha256']
        # Exact relevant slice reduces work but keeps all pre-group references.
        evidence=[b for b in history if window['start_ms']-24*HOUR<=b['open_time_ms']<window['known_at_ms']]
        extensions=[]
        for count in range(1,window['bar_count']):
            prefix_end=window['start_ms']+count*HOUR
            desc=describe_boundary_extension(evidence,window['level'],window['start_ms'],prefix_end,cutoff=prefix_end+HOUR)
            score=score_boundary_extension(desc,model)
            extensions.append({k:score[k] for k in ('boundary_decision','reason','feature_value','known_at_ms')})
        decisions=[s['boundary_decision'] for s in extensions]
        status='contains_stop_boundary' if 'stop' in decisions else 'unresolved_boundary' if 'unknown' in decisions else 'within_observed_continuation_support'
        counts[status]+=1
        rows.append(dict(scenario_id=sid,split='train',start_ms=window['start_ms'],known_at_ms=window['known_at_ms'],
            symbol=window['symbol'],level=window['level'],bar_count=window['bar_count'],boundary_status=status,
            extensions=extensions,adhesion_confirmed=None,label=None,entry=None))
        if index and index%5000==0:print(json.dumps(dict(boundary_windows=index,total=len(windows))),flush=True)
    assert len(rows)==28294
    with (OUT/'window_boundary_diagnostics.jsonl.gz').open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as stream:
        for row in rows:stream.write((json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8'))
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__).resolve(),
        ROOT/'knowledge_bot/scenario_adhesion_boundary.py')}
    for name,checksum in sources.items():assert sha(ROOT/name)==checksum,name
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),model_file='model.json',
        training_groups=6,training_samples=13,continuation_labels=12,stop_boundary_labels=1,
        train_matching_boundary_labels=sum(s['boundary_decision']==s['label'] for s in fitted_predictions),
        observed_continue_max=model['positive_max'],observed_stop_min=model['negative_min'],
        between_support_bounds='unknown',limits_are_learned_from_examples_not_author_universal_thresholds=True,
        development_group_fold_summary=fold_summary,folds_are_not_independent_validation=True,
        train_windows=len(rows),train_cases=len({r['scenario_id'] for r in rows}),window_boundary_counts=counts,
        window_statuses_are_not_adhesion_labels_or_trade_decisions=True,validation_or_test_windows_used=0,
        remaining_train_source_windows_need_exact_bounds=10,automatic_adhesion_start_detector=False,
        trading_runtime_changed=False,entry_or_direction_model_changed=False,profit_replayed=False,
        automatic_order_execution_allowed=False,overall_goal_complete=False,
        causality_checks=checks,source_sha256=sources,code_sha256=code,corpus_provenance=provenance)
    write(OUT/'report.json',report)
    print(json.dumps({k:report[k] for k in ('observed_continue_max','observed_stop_min',
        'development_group_fold_summary','window_boundary_counts')},indent=2),flush=True)


if __name__=='__main__':run()
