"""Version LP-prebar features and refit without changing author labels or splits."""
from pathlib import Path
from collections import Counter
import argparse
import gzip
import hashlib
import importlib
import json
import math
import sys

D = Path(__file__).resolve().parent
T = D.parent
R = next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path[:0] = [str(R), str(D)]
sys.dont_write_bytecode = True

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text('utf8'))
def key(r): return r['scenario_id'], r['cutoff_ms']
def save(name, value):
    with (D/name).open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
def gzip_rows(name, rows):
    with (D/name).open('xb') as f:
        with gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0) as z:
            for row in rows:
                z.write((json.dumps(row, ensure_ascii=False, separators=(',', ':'), allow_nan=False)+'\n').encode())
def load_rows(p):
    with gzip.open(p, 'rt', encoding='utf8') as f:
        return [json.loads(line) for line in f]
def remember(sources, p, expected=None):
    actual = sha(p)
    assert expected is None or actual == expected, ('source_mismatch', str(p))
    sources[p.relative_to(R).as_posix()] = actual
def verify(sources):
    for p, digest in sources.items():
        assert sha(R/p) == digest, ('source_changed', p)
def keymap(rows):
    return sha_json([(r['scenario_id'],r['cutoff_ms'],r['group'],r['split'],r['label']) for r in rows])
def sha_json(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()
def metadata(rows):
    return [{k:v for k,v in r.items() if k not in ('features','snapshot','feature_schema')} for r in rows]

def prepare():
    from knowledge_bot.align_scenario_market import COLLECTION
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.train_market_scenario_models import load_prepared_cases
    from candidate_runtime import unified_setup_pipeline as new
    from frozen_runtime import unified_setup_pipeline as old
    manifest = read(D/'origin_manifest.json')
    sources = dict(manifest['original_runtime_sha256'])
    for folder in ('candidate_runtime','frozen_runtime'):
        for p in (D/folder).rglob('*.py'): remember(sources,p)
    for name in ('origin_manifest.json','author_instruction.json','author_followup.json',
                 'source_chop_context.json','source_checkpoint/TRAINING_STATE.json',
                 'source_checkpoint/ACTIVE_SCENARIO_MODEL.json','refit_prebar.py'):
        remember(sources,D/name)
    checkpoint = read(D/'source_checkpoint/TRAINING_STATE.json')
    path = T/checkpoint['latest_training_label_view']['path']
    remember(sources,path,checkpoint['artifacts_sha256'][checkpoint['latest_training_label_view']['path']])
    remember(sources,T/checkpoint['current_model'])
    rows = sorted((json.loads(line) for line in path.read_bytes().splitlines()),key=key)
    assert len(rows)==2433 and len({r['scenario_id'] for r in rows})==404
    assert all(r['label']=='unlabelled' for r in rows if r['scenario_id']==260)
    assert sum(r['scenario_id']==260 for r in rows)==15
    historical_path=T/'paranormal_range18_20261008/author_PN_policy_feature_states.jsonl.gz'
    remember(sources,historical_path)
    historical={key(r):r for r in load_rows(historical_path)}
    assert set(historical)=={key(r) for r in rows}
    producer=T/'paranormal_range18_20261008/source_code/knowledge_bot'
    cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION,feature_code_root=producer)[0]}
    for p in producer.glob('*.py'): remember(sources,p)
    remember(sources,T/'market_v2/cases.jsonl')
    names=new.schema_feature_names(new.AUTHOR_ATR_SCHEMA)
    assert len(names)==185 and names==old.schema_feature_names(old.AUTHOR_ATR_SCHEMA)
    histories={}; changes=[]; output=[]; baseline=[]; historical_features_equal=0; future=0
    for i,row in enumerate(rows):
        sid=row['scenario_id']; case=cases[sid]; first=sid not in histories
        if first:
            histories[sid]={tf:load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')}
            for tf in ('daily','hourly'):
                remember(sources,COLLECTION/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
        h=histories[sid]; cutoff=row['cutoff_ms']
        args=(h['daily'],h['hourly'],case['level'],cutoff,case['signal_d1_open_time_ms'])
        bounds=row['snapshot']['sides']['long']['confirmation']['level_bounds']
        previous=old.build_inputs(*args,level_bounds=bounds,feature_schema=old.AUTHOR_ATR_SCHEMA)
        current=new.build_inputs(*args,level_bounds=bounds,feature_schema=new.AUTHOR_ATR_SCHEMA)
        features,snapshot=current
        assert tuple(features)==names and all(type(v) in (int,float) and math.isfinite(v) for v in features.values())
        assert (row['group'],row['split'])==(case['group'],case['split'])
        changed=[n for n in names if features[n]!=previous[0][n]]
        if changed:
            changes.append(dict(scenario_id=sid,cutoff_ms=cutoff,label=row['label'],
                features={n:dict(before=previous[0][n],after=features[n]) for n in changed}))
        historical_features_equal+=previous[0]==historical[key(row)]['features']
        output.append({**row,'features':features,'snapshot':snapshot,'feature_schema':new.AUTHOR_ATR_SCHEMA})
        baseline.append({**row,'features':previous[0],'snapshot':previous[1],'feature_schema':old.AUTHOR_ATR_SCHEMA})
        if first:
            future_args=(h['daily']+[dict(close_time_ms=(cutoff//86_400_000+2)*86_400_000)],
                         h['hourly']+[dict(close_time_ms=cutoff+3_600_000)],*args[2:])
            assert new.build_inputs(*future_args,level_bounds=bounds,feature_schema=new.AUTHOR_ATR_SCHEMA)==current
            future+=1
        if (i+1)%300==0: print(f'LP features {i+1}/{len(rows)}, changed={len(changes)}',flush=True)
    assert metadata(output)==metadata(rows)
    verify(sources)
    gzip_rows('feature_states.jsonl.gz',output)
    gzip_rows('baseline_feature_states.jsonl.gz',baseline)
    save('feature_migration.json',dict(all_checks_passed=True,feature_schema=new.AUTHOR_ATR_SCHEMA,
        previous_feature_schema=old.AUTHOR_ATR_SCHEMA,feature_count=len(names),states=len(rows),cases=len(histories),
        changed_states=len(changes),changed_case_ids=sorted({c['scenario_id'] for c in changes}),
        changed_feature_counts=dict(Counter(n for c in changes for n in c['features'])),changes=changes,
        previous_features_equal_to_historical_archive=historical_features_equal,future_poison_checks=future,
        labels_groups_splits_and_other_metadata_preserved=True,effective_label_keymap_sha256=keymap(rows),
        excluded_ids=[260],source_sha256=sources,
        artifacts_sha256={n:sha(D/n) for n in ('feature_states.jsonl.gz','baseline_feature_states.jsonl.gz')},
        production_edited=False,automatic_order_execution_allowed=False))
    print(json.dumps(dict(states=len(rows),changed_states=len(changes),changed_cases=len({c['scenario_id'] for c in changes}),
        previous_features_equal_to_archive=historical_features_equal,future_checks=future)),flush=True)

def poison(rows,names,scope,classes):
    result=[]; count=0
    for i,row in enumerate(rows):
        selected=row['split']=='test' if scope=='test' else row['label']=='unlabelled'
        if not selected: result.append(row); continue
        label=row['label']
        if scope=='test' and label!='unlabelled':label=classes[(classes.index(label)+1)%len(classes)]
        result.append({**row,'features':{n:float((-1 if j%2 else 1)*(10000+i+j)) for j,n in enumerate(names)},
            'label':label,'snapshot':{'poisoned_unused_payload':scope}})
        count+=1
    assert count
    return result,count

def fit():
    import numpy as np
    from candidate_runtime import train_unified_setup_candidate as new
    from candidate_runtime.unified_setup_pipeline import AUTHOR_ATR_SCHEMA,CLASSES,schema_feature_names
    from frozen_runtime import train_unified_setup_candidate as old
    verification=read(D/'feature_migration.json');assert verification['all_checks_passed']
    sources=verification['source_sha256'].copy()
    remember(sources,D/'feature_migration.json')
    for name,digest in verification['artifacts_sha256'].items(): remember(sources,D/name,digest)
    verify(sources)
    rows=load_rows(D/'feature_states.jsonl.gz');baseline=load_rows(D/'baseline_feature_states.jsonl.gz')
    assert keymap(rows)==verification['effective_label_keymap_sha256']
    names=schema_feature_names(AUTHOR_ATR_SCHEMA)
    fitting=[r for split in ('train','validation') for r in rows if r['split']==split and r['label']!='unlabelled']
    ids=sorted({r['scenario_id'] for r in fitting})
    assert len(fitting)==427 and len(ids)==328 and 260 not in ids
    model,report=new.train(rows,feature_schema=AUTHOR_ATR_SCHEMA)
    assert model['fitted_scenario_ids']==ids
    x=np.asarray([[r['features'][n] for n in names] for r in fitting],dtype=float)
    scale=x.std(axis=0);scale[scale<1e-8]=1.
    assert model['mean']==x.mean(axis=0).tolist() and model['scale']==scale.tolist()
    parameters=('mean','scale','weights','bias','regularization','fitted_scenario_ids','fitting_states','fitting_class_counts')
    checks=[]
    for scope in ('test','unlabelled'):
        modified,count=poison(rows,names,scope,CLASSES)
        replay,search=new.train(modified,feature_schema=AUTHOR_ATR_SCHEMA)
        assert all(replay[k]==model[k] for k in parameters) and search==report
        checks.append(dict(scope=scope,changed_rows=count,parameters_equal=True,validation_search_equal=True))
        print('LP refit poison passed: '+scope,flush=True)
    checkpoint=read(D/'source_checkpoint/TRAINING_STATE.json')
    previous_path=T/checkpoint['current_model']; previous=read(previous_path)
    old_metrics={}; new_metrics={}; changes=[]
    for split in ('train','validation','test'):
        old_metrics[split],before=old.evaluate([r for r in baseline if r['split']==split],previous)
        new_metrics[split],after=new.evaluate([r for r in rows if r['split']==split],model)
        assert [key(r) for r in before]==[key(r) for r in after]
        for a,b in zip(before,after):
            if a['predicted_action']!=b['predicted_action']:
                changes.append(dict(scenario_id=b['scenario_id'],cutoff_ms=b['cutoff_ms'],split=split,label=b['label'],
                    before=a['predicted_action'],after=b['predicted_action']))
    policy=dict(rule='LP1_LP2_require_preceding_non_crossing_closed_bar_v1',
        source_ref=(D/'author_followup.json').relative_to(R).as_posix(),source_sha256=sha(D/'author_followup.json'),
        author_piercing_price_percent=.03,missing_prebar_is_not_evidence=True)
    model.update(provenance=dict(source_sha256=sources,effective_label_keymap_sha256=keymap(rows),
        false_breakout_policy=policy,paranormal_policy=previous.get('provenance',{}).get('paranormal_policy'),
        source_control_model=previous_path.relative_to(R).as_posix(),source_control_model_sha256=sha(previous_path),
        excluded_scenario_ids=[260],original_models_or_labels_overwritten=False),
        refit_kind='versioned_author_ATR_inputs_after_LP_prebar_rule_migration',
        candidate_promoted=False,no_automatic_model_replacement=True)
    report.update(previous_summary=old_metrics,summary=new_metrics,action_changes=changes,
        fitting_independence_checks=checks,current_historical_test_is_not_fresh_independent_test=True,
        profitability_evaluated=False,metrics_are_author_label_agreement=True)
    verify(sources)
    save('model.json',model);save('fitting.json',report)
    save('fitting_verification.json',dict(all_checks_passed=True,feature_schema=AUTHOR_ATR_SCHEMA,
        feature_count=len(names),states=len(rows),fitted_states=len(fitting),fitted_cases=len(ids),excluded_ids=[260],
        normalization_independently_reconstructed=True,test_or_unknown_used_for_fit_or_normalization=False,
        test_used_for_selection=False,poison_checks=checks,source_sha256=sources,
        artifacts_sha256={n:sha(D/n) for n in ('model.json','fitting.json')},
        active_manifest_or_state_updated=False,automatic_order_execution_allowed=False))
    print(json.dumps(dict(model_sha256=sha(D/'model.json'),before=old_metrics,after=new_metrics)),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','fit']);args=parser.parse_args()
    prepare() if args.action=='prepare' else fit()
