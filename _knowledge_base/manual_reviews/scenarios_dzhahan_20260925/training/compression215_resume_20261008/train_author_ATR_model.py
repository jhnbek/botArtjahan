"""Separate same-label refits; no training occurs without explicit --run.

Author-ATR and historical-feature models receive identical effective labels.
Held-out test and unlabelled payloads are independently poisoned through full
train() repetitions, proving they do not affect normalization, fitting or
validation selection. No historical model or label view is overwritten.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True

import numpy as np
from knowledge_bot.train_unified_setup_candidate import train
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA, SCHEMA, CLASSES, schema_feature_names


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def key(row):return row['scenario_id'],row['cutoff_ms']
def dump(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')


def repository_path(name):
    path=(ROOT/name).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('missing_or_external_source:'+str(name))
    return path


def validate_rows(rows,names):
    seen=set();groups={};identities={}
    for row in rows:
        ident=key(row)
        if ident in seen or type(ident[0]) is not int or type(ident[1]) is not int:
            raise ValueError('duplicate_or_invalid_state_identity')
        seen.add(ident)
        if row['label'] not in (*CLASSES,'unlabelled') or row['split'] not in ('train','validation','test'):
            raise ValueError('unknown_label_or_split')
        if identities.setdefault(ident[0],(row['group'],row['split']))!=(row['group'],row['split']):
            raise ValueError('scenario_crosses_partition')
        if groups.setdefault(row['group'],row['split'])!=row['split']:
            raise ValueError('instrument_group_crosses_partition')
        values=row['features']
        if set(values)!=set(names) or len(values)!=185:
            raise ValueError('requires_exact_185_feature_schema')
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in values.values()):
            raise ValueError('nonfinite_feature')
        if row['snapshot']['cutoff_ms']!=row['cutoff_ms']:
            raise ValueError('snapshot_cutoff_mismatch')
        for past in row['snapshot'].get('confirmation_feature_snapshots',{}).values():
            if set(past)!=set(names) or any(type(v) not in (int,float) or not math.isfinite(v) for v in past.values()):
                raise ValueError('historical_confirmation_schema_mismatch')
    return seen


def apply_labels(author,legacy,manifest_path,sources):
    if manifest_path is None:return author,legacy,[]
    path=Path(manifest_path).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('label_manifest_outside_repository')
    manifest=read(path);sources[path.relative_to(ROOT).as_posix()]=sha(path)
    if manifest.get('schema')!='explicit_record_key_label_corrections_v1':
        raise ValueError('unsupported_label_correction_manifest')
    lookup={key(row):row for row in legacy};changes={}
    for correction in manifest['records']:
        ident=key(correction)
        if ident not in lookup or ident in changes:
            raise ValueError('unknown_or_duplicate_label_correction_key')
        if correction['old_label']!=lookup[ident]['label'] or correction['new_label'] not in (*CLASSES,'unlabelled'):
            raise ValueError('label_correction_old_value_or_new_class_mismatch')
        source=repository_path(correction['source_ref'])
        if sha(source)!=correction['source_sha256']:
            raise ValueError('label_correction_source_SHA_mismatch')
        sources[source.relative_to(ROOT).as_posix()]=sha(source)
        changes[ident]=correction
    def overlay(rows):
        return [{**row,'label':changes[key(row)]['new_label']} if key(row) in changes else row for row in rows]
    return overlay(author),overlay(legacy),list(changes.values())


def load_inputs(manifest_path=None):
    checkpoint_path=OUT/'source_checkpoint/TRAINING_STATE.json'
    checkpoint=read(checkpoint_path)
    binding_path=OUT/'model_features_verification.json'
    binding=read(binding_path)
    source={checkpoint_path.relative_to(ROOT).as_posix():sha(checkpoint_path),
            binding_path.relative_to(ROOT).as_posix():sha(binding_path)}
    names=schema_feature_names(AUTHOR_ATR_SCHEMA)
    legacy_names=schema_feature_names(SCHEMA)
    if (binding.get('all_checks_passed') is not True or binding.get('feature_schema')!=AUTHOR_ATR_SCHEMA
            or binding.get('feature_count')!=185 or len(names)!=185 or len(legacy_names)!=185
            or binding.get('labels_groups_splits_preserved') is not True):
        raise ValueError('author_feature_preparation_not_verified')
    feature_path=repository_path(binding['feature_states_path'])
    if feature_path!=OUT/'author_ATR_feature_states.jsonl.gz' or sha(feature_path)!=binding['feature_states_sha256']:
        raise ValueError('author_feature_gzip_SHA_mismatch')
    source[feature_path.relative_to(ROOT).as_posix()]=sha(feature_path)
    for group in ('source_sha256','code_sha256'):
        for name,expected in binding[group].items():
            if sha(repository_path(name))!=expected:
                raise ValueError('stale_preparation_'+group+':'+name)
            source[name]=expected
    producer=OUT/'prepare_author_model_states.py'
    if sha(producer)!=binding['script_sha256']:
        raise ValueError('feature_producer_changed')
    source[producer.relative_to(ROOT).as_posix()]=sha(producer)
    legacy_path=T/checkpoint['latest_training_label_view']['path']
    expected=checkpoint['artifacts_sha256'][checkpoint['latest_training_label_view']['path']]
    if sha(legacy_path)!=expected:raise ValueError('legacy_label_view_SHA_mismatch')
    source[legacy_path.relative_to(ROOT).as_posix()]=expected
    legacy=[json.loads(line) for line in legacy_path.read_bytes().splitlines()]
    with gzip.open(feature_path,'rt',encoding='utf-8') as stream:
        author=[json.loads(line) for line in stream]
    if (len(author)!=binding['states'] or len(author)!=len(legacy)
            or len({r['scenario_id'] for r in author})!=binding['cases']):
        raise ValueError('prepared_state_count_mismatch')
    if validate_rows(author,names)!=validate_rows(legacy,legacy_names):
        raise ValueError('old_and_new_state_keys_disagree')
    old={key(r):r for r in legacy}
    for row in author:
        original=old[key(row)]
        if row.get('feature_schema')!=AUTHOR_ATR_SCHEMA:
            raise ValueError('row_feature_schema_missing_or_wrong')
        # Preserve all annotation/provenance fields, not just the action label.
        exempt={'features','snapshot','feature_schema'}
        if {k:v for k,v in row.items() if k not in exempt}!={k:v for k,v in original.items() if k not in exempt}:
            raise ValueError('prepared_labels_or_metadata_changed')
    author,legacy,corrections=apply_labels(author,legacy,manifest_path,source)
    if {key(r):r['label'] for r in author}!={key(r):r['label'] for r in legacy}:
        raise ValueError('control_and_candidate_effective_labels_disagree')
    # Use identical deterministic state order on both numerical schemas.
    return sorted(author,key=key),sorted(legacy,key=key),source,corrections,binding


def poison(rows,names,scope):
    result=[];changed=0
    for index,row in enumerate(rows):
        selected=row['split']=='test' if scope=='test' else row['label']=='unlabelled'
        if not selected:result.append(row);continue
        values={n:float((-1 if j%2 else 1)*(10000+index+j)) for j,n in enumerate(names)}
        label=row['label']
        if scope=='test' and label!='unlabelled':label=CLASSES[(CLASSES.index(label)+1)%len(CLASSES)]
        result.append({**row,'features':values,'snapshot':{'poisoned_unused_payload':scope},'label':label})
        changed+=1
    if not changed:raise ValueError('poison_scope_is_empty:'+scope)
    return result,changed


def fit_verified(rows,schema):
    names=schema_feature_names(schema)
    print('Fitting '+schema,flush=True)
    model,report=train(rows,feature_schema=schema)
    fit_rows=[r for split in ('train','validation') for r in rows
              if r['split']==split and r['label']!='unlabelled']
    expected_ids=sorted({r['scenario_id'] for r in fit_rows})
    test_ids={r['scenario_id'] for r in rows if r['split']=='test'}
    assert model['fitted_scenario_ids']==expected_ids
    assert not test_ids.intersection(expected_ids)
    # Independent reconstruction uses precisely the fit partition and order.
    x=np.asarray([[r['features'][n] for n in names] for r in fit_rows],dtype=float)
    mean,scale=x.mean(axis=0),x.std(axis=0);scale[scale<1e-8]=1.
    assert model['mean']==mean.tolist() and model['scale']==scale.tolist()
    assert model['fitting_states']==len(fit_rows)
    parameters=('mean','scale','weights','bias','regularization','fitted_scenario_ids','fitting_states','fitting_class_counts')
    checks=[]
    for scope in ('test','unlabelled'):
        altered,count=poison(rows,names,scope)
        print('Poison replay '+schema+' / '+scope+' ('+str(count)+' states)',flush=True)
        replay,selection=train(altered,feature_schema=schema)
        assert all(replay[k]==model[k] for k in parameters),(schema,scope,'numeric fitting changed')
        assert selection==report,(schema,scope,'validation selection changed')
        checks.append(dict(scope=scope,states_poisoned=count,full_train_repeated=True,
            normalization_exactly_unchanged=True,numeric_parameters_exactly_unchanged=True,
            complete_validation_search_exactly_unchanged=True,selected_regularization_exactly_unchanged=True,
            test_labels_rotated=scope=='test',feature_and_snapshot_payloads_replaced=True))
    return model,report,dict(fitted_rows=len(fit_rows),fitted_scenario_ids=expected_ids,
        excluded_test_scenario_ids=sorted(test_ids),normalization_independently_reconstructed=True,poison_checks=checks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--run',action='store_true',help='Run only after root confirms effective labels.')
    modes.add_argument('--verify-only',action='store_true',help='Verify available input bindings without fitting.')
    parser.add_argument('--label-corrections',type=Path)
    args=parser.parse_args()
    author,legacy,sources,corrections,binding=load_inputs(args.label_corrections)
    if args.verify_only:
        print(json.dumps(dict(inputs_verified=True,states=len(author),feature_count=185,
                              label_corrections=len(corrections),training_started=False)),flush=True)
        return
    targets=('model.json','fitting.json','model_legacy_refit.json','fitting_legacy_control.json','fitting_verification.json')
    if any((OUT/name).exists() for name in targets):
        raise ValueError('separate_refit_outputs_already_exist_archive_before_new_run')
    # Explicitly bind every existing trained model outside this new stage.
    originals={p.relative_to(ROOT).as_posix():sha(p) for p in T.rglob('*model.json') if not p.is_relative_to(OUT)}
    accepted=T/'unified_setup_candidate/model.json'
    if sha(accepted)!='519fe364caf607d4803540511b3f7afced20e41d925aeeb10cc3e16dc32013bd':
        raise ValueError('historical_accepted_model_changed')
    code={Path(m.__file__).resolve().relative_to(ROOT).as_posix():sha(m.__file__)
          for m in tuple(sys.modules.values()) if getattr(m,'__file__',None)
          and Path(m.__file__).suffix=='.py'
          and Path(m.__file__).resolve().is_relative_to(ROOT/'knowledge_bot')}
    code[Path(__file__).relative_to(ROOT).as_posix()]=sha(__file__)
    new_model,new_fit,new_checks=fit_verified(author,AUTHOR_ATR_SCHEMA)
    old_model,old_fit,old_checks=fit_verified(legacy,SCHEMA)
    for name,expected in {**sources,**code,**originals}.items():
        if sha(ROOT/name)!=expected:raise ValueError('source_changed_during_fit:'+name)
    label_digest=hashlib.sha256(json.dumps([(r['scenario_id'],r['cutoff_ms'],r['group'],r['split'],r['label'])
                                          for r in author],separators=(',',':')).encode()).hexdigest()
    provenance=dict(source_sha256=sources,code_sha256=code,effective_label_keymap_sha256=label_digest,
        label_corrections=corrections,original_label_view_unchanged=True,
        historical_accepted_model_sha256=sha(accepted),feature_preparation_sha256=sha(OUT/'model_features_verification.json'))
    for model,kind in ((new_model,'author_ATR_refit'),(old_model,'same_label_legacy_feature_control')):
        model.update(provenance=provenance,refit_kind=kind,candidate_promoted=False,
            no_automatic_model_replacement=True)
    for fitting,checks,kind in ((new_fit,new_checks,'author_ATR_refit'),(old_fit,old_checks,'same_label_legacy_feature_control')):
        fitting.update(kind=kind,provenance=provenance,fit_independence_checks=checks,
            states=len(author),scenarios=len({r['scenario_id'] for r in author}),
            split_label_counts={split:dict(Counter(r['label'] for r in author if r['split']==split))
                                for split in ('train','validation','test')},
            execution_evaluation_not_in_this_script=True,profitability_evaluated=False,
            current_historical_test_is_not_fresh_independent_test=True,candidate_promoted=False)
    outputs={'model.json':new_model,'fitting.json':new_fit,
             'model_legacy_refit.json':old_model,'fitting_legacy_control.json':old_fit}
    artifact_hashes={name:hashlib.sha256(dump(value)).hexdigest() for name,value in outputs.items()}
    outputs['fitting_verification.json']=dict(schema='same_label_author_ATR_refit_verification_v1',
        recorded_at_utc=datetime.now(timezone.utc).isoformat(),all_checks_passed=True,
        source_sha256=sources,code_sha256=code,original_models_sha256=originals,
        artifacts_sha256=artifact_hashes,feature_count=185,states=len(author),
        effective_label_keymap_sha256=label_digest,label_corrections=corrections,
        legacy_control_uses_identical_effective_labels=True,
        candidate=new_checks,legacy_control=old_checks,
        test_used_for_normalization_fitting_or_model_selection=False,
        unlabelled_used_as_negative_or_fitted=False,training_started_by_explicit_run_flag=True,
        original_models_or_labels_overwritten=False,automatic_model_promotion=False)
    for name,value in outputs.items():
        with (OUT/name).open('xb') as stream:stream.write(dump(value))
    print(json.dumps(dict(author_regularization=new_model['regularization'],legacy_regularization=old_model['regularization'],
                          models_preserved=len(originals),outputs=list(outputs))),flush=True)


if __name__=='__main__':main()
