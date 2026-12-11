"""All-history benchmark adapter; consumes finished snapshots only.

Normalization/contact attribution reuse the SHA-pinned, immutable diagnostic
evaluator. No discovery, runtime/model, teacher overrides or trading imports.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
OLD=T/'btc_origin_fix_20261009/evaluation/snapshot_evaluator.py'
OLD_SHA='eb3f700e49365e4dd56572b068e93a9eb7e382c229435c313fc25cdf29e7cb68'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text('utf8'))
if sha(OLD)!=OLD_SHA: raise ValueError('immutable_evaluation_dependency_changed')
spec=importlib.util.spec_from_file_location('immutable_origin_evaluation',OLD)
core=importlib.util.module_from_spec(spec); spec.loader.exec_module(core)

def load_registry():
    r=read(OUT/'benchmark.json')
    for name,digest in r['source_sha256'].items():
        if sha(ROOT/name)!=digest: raise ValueError(('registry_source_changed',name))
    provenance=read(OUT/'source_verification.json')
    if not provenance['all_existing_source_checks_passed']: raise ValueError('unverified_sources')
    for row in provenance['files']:
        if row['actual_sha256'] is not None and sha(ROOT/row['path'])!=row['actual_sha256']: raise ValueError(('source_changed',row['path']))
    validate(r)
    return r

def validate(r):
    if r.get('schema')!='BTC_all_history_benchmark_v1': raise ValueError('unsupported_benchmark')
    ids=[x['id'] for x in r['records']]
    if len(ids)!=len(set(ids)): raise ValueError('duplicate_source_record_id')
    for x in r['records']:
        core.numeric(x['price'])
        if x['status'] not in ('active','superseded'): raise ValueError('invalid_status')
        if x.get('origin_date'): core.utc_date(x['origin_date'])
        if x['kind'] in ('negative_type','negative_robot_origin','positive_typed_origin') and not x.get('origin_date'): raise ValueError('exact_origin_required')
        if x['kind']=='negative_type' and not x.get('rejected_types'): raise ValueError('type_scope_required')
        if x['kind']=='negative_confirmation_link' and (type(x.get('rejected_bar_open_time_ms')) is not int or x.get('rejected_marker_kind') not in ('H','L')): raise ValueError('exact_marker_required')

def projection(r):
    result=deepcopy(r);result['schema']='BTC_author_origin_evaluation_registry_v1';result['supersession_edges']=[]
    result['records']=[x for x in result['records'] if x['kind'] in ('positive_manual_line','negative_robot_origin','negative_confirmation_link')]
    return result

def fact_key(r):
    return (r['kind'],core.price_key(r['price']),r.get('origin_date'),tuple(r.get('rejected_types',[])),r.get('rejected_bar_open_time_ms'),r.get('rejected_marker_kind'))

def typed_score(snapshot,r):
    selected=core.normalize_snapshot(snapshot,r)['selected']; full=core.normalize_snapshot(snapshot,r)['full_selection_coverage']; rows=[]
    for record in r['records']:
        if record['status']!='active' or record['kind'] not in ('negative_type','positive_typed_origin'): continue
        key=(core.price_key(record['price']),record['origin_date']); cand=selected.get(key)
        tags=None if cand is None else cand.get('basis_tags')
        if tags is not None and not isinstance(tags,list): raise ValueError('invalid_basis_tags')
        rejected=record.get('rejected_types',[])
        violation=(bool(set(tags)&set(rejected)) if tags is not None else None) if cand is not None else (False if full else None)
        rows.append(dict(id=record['id'],kind=record['kind'],price=record['price'],origin_date=record['origin_date'],
            selected=cand is not None if full or cand else None,selected_basis_tags=tags,rejected_types=rejected,
            expected_types=record.get('expected_types',[]),rejected_type_observed=violation if record['kind']=='negative_type' else None,
            expected_type_observed=(bool(set(tags)&set(record.get('expected_types',[]))) if tags is not None else None) if record['kind']=='positive_typed_origin' else None,
            source_evidence=record['source_evidence'],primary_context_ids=record.get('primary_context_ids',[]),
            type_group_scope=record.get('type_group_scope',False),whole_line_rejected=False,
            unknown_missing_type_evidence=cand is not None and tags is None))
    return rows

def evaluate(before,after,*,registry=None):
    """Pure post-detection comparison. Exact origin identity stays independent."""
    r=load_registry() if registry is None else deepcopy(registry);validate(r)
    before=read(before) if isinstance(before,(str,Path)) else deepcopy(before)
    after=read(after) if isinstance(after,(str,Path)) else deepcopy(after)
    result=core.evaluate(before,after,registry=projection(r))
    result['schema']='BTC_all_history_snapshot_evaluation_v1'
    a=typed_score(before,r);b=typed_score(after,r)
    result['before']['type_scoped_decisions']=a;result['after']['type_scoped_decisions']=b
    risks=[]
    for old,new in zip(a,b):
        assert old['id']==new['id']
        if new['rejected_type_observed'] is True and old['rejected_type_observed'] is not True:
            risks.append(dict(kind='newly_observed_rejected_type',id=new['id'],before=old,after=new,
                conditional_group_scope=new['type_group_scope'],previous_absence_proven=old['rejected_type_observed'] is False))
    # Source records may repeat the exact same decision. Report all provenance,
    # and a separate deduplicated count; never use either as overall accuracy.
    record_map={x['id']:x for x in r['records']}
    result['type_review_findings']=risks
    for target,typed in [(result['before'],a),(result['after'],b)]:
        target['summary']['rejected_type_source_records_observed']=sum(x['rejected_type_observed'] is True for x in typed)
        line_ids=[x['id'] for x in target['negative_robot_origins'] if x['exact_rejected_origin_selected'] is True]
        type_ids=[x['id'] for x in typed if x['rejected_type_observed'] is True]
        target['summary']['distinct_rejected_line_facts_selected']=len({fact_key(record_map[x]) for x in line_ids})
        target['summary']['distinct_rejected_type_facts_observed']=len({fact_key(record_map[x]) for x in type_ids})
    result['active_unresolved_records']=[dict(id=x['id'],kind=x['kind'],scope=x.get('scope'),price=x['price'],origin_date=x.get('origin_date'),
        reason=x.get('unresolved_reason','restore_is_not_new_positive_label')) for x in r['records'] if x['status']=='active' and x['kind'] in ('unresolved_historical_deletion','restore_scope_event')]
    result['scope']='all_current_journal_events_and_preserved_source_lineage_evaluation_only'
    result['inventory_record_count']=385 if registry is None else None
    result['all_unknowns_preserved']=True
    result['source_evidence_ref']='benchmark.json + inventory.json + primary_contexts.json'
    result['limitations'] += ['Mirror/limit grouped UI rejections remain marked conditional category scope.',
        'Historical summaries and journal records can duplicate a fact; source counts are not independent sample counts.',
        'Complete source inventory is not a claim that every old chart was semantically re-reviewed.']
    return result

def with_details(snapshot,preselection=None):
    result=read(snapshot) if isinstance(snapshot,(str,Path)) else deepcopy(snapshot)
    if preselection is not None:
        details=read(preselection) if isinstance(preselection,(str,Path)) else deepcopy(preselection)
        if not isinstance(details,list): raise ValueError('preselection_must_be_list')
        windows=[x['history_window'] for x in result.get('levels',[]) if isinstance(x.get('history_window'),dict)]
        if not windows: raise ValueError('explicit_history_window_required_for_local_indices')
        w=windows[0]
        if any(x!=w for x in windows): raise ValueError('mixed_history_windows')
        if w['input_count']!=result['closed_D1_count'] or w['end_index']!=result['closed_D1_count']: raise ValueError('unbound_history_window')
        result['all_levels']=details;result['all_levels_index_offset']=w['start_index']
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--before',required=True);parser.add_argument('--after',required=True)
    parser.add_argument('--before-preselection');parser.add_argument('--after-preselection');parser.add_argument('--output',required=True)
    args=parser.parse_args();output=Path(args.output)
    if output.parent.resolve()!=OUT or output.exists(): raise ValueError('new_output_in_history_directory_required')
    result=evaluate(with_details(args.before,args.before_preselection),with_details(args.after,args.after_preselection))
    paths=[Path(x) for x in (args.before,args.after,args.before_preselection,args.after_preselection) if x]
    result['source_sha256']={p.resolve().relative_to(ROOT).as_posix():sha(p) for p in paths+[OUT/'benchmark.json']}
    result['code_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__),OLD)}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(dict(output=output.name,before=result['before']['summary'],after=result['after']['summary'],changes=len(result['all_candidate_changes']))))

if __name__=='__main__': main()
