"""Retrieve an author's correction with its checked KB context, never a signal.

Examples: --scenario 195; --search 107432; --build-index.
Only the explicit build operation writes this stage's navigation index.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'.git').is_dir())
FILES = ['entries/correction_groups.json','entries/all_409_cases_correction_alignment.json',
         'entries/primary_kb_context.json','direction/alignment.json',
         'levels/correction_registry.json','levels/primary_contexts.json']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def datasets():
    entry = read(OUT/FILES[0])
    direction = read(OUT/FILES[3])
    levels = read(OUT/FILES[4])
    if isinstance(levels,dict):
        levels = levels['corrections']
    records = [dict(domain='entries',record=row) for row in entry]
    records += [dict(domain='direction',record=row) for row in direction['corrections']]
    records += [dict(domain='levels',record=row) for row in levels]
    contexts = dict(entries={r['id']:r for r in read(OUT/FILES[2])},
                    direction=direction['primary_context'],levels=read(OUT/FILES[5]))
    return records,contexts,read(OUT/FILES[1])


def scenario_ids(row):
    return [sid for sid in row.get('scenario_ids',[]) if type(sid) is int]


def validate_source_bytes(node, checked=None):
    """Reject stale explicit source claims; free text is not parsed as authority."""
    checked = {} if checked is None else checked
    if isinstance(node,dict):
        path = node.get('path')
        digest = node.get('sha256')
        if isinstance(path,str) and isinstance(digest,str) and len(digest)==64:
            p=(ROOT/path).resolve()
            if not p.is_relative_to(ROOT.resolve()):
                raise ValueError('source_outside_repository: '+path)
            if path not in checked:
                checked[path]=sha(p)
            if checked[path]!=digest:
                raise ValueError('stale_correction_source: '+path)
        for value in node.values():
            validate_source_bytes(value,checked)
    elif isinstance(node,list):
        for value in node:
            validate_source_bytes(value,checked)
    return checked


def global_record(item):
    row=item['record']
    return (item['domain']=='entries' and row['id'].startswith('G') or
            item['domain']=='direction' and 'general' in row.get('cases',[]))


def context_ids(item):
    row=item['record']
    ids=row.get('kb_context_ids',row.get('primary_context_ids',[]))
    if item['domain']=='levels' and not ids:
        ids=row.get('themes',[])
    return ids


def focus_evidence(item,scenario):
    """Keep comparisons visible without calling another case's quote this case's instruction."""
    item=deepcopy(item)
    if scenario is None:
        return item
    item['requested_scenario']=scenario
    for source in item['record'].get('source_evidence',[]):
        for field in source.get('author_fields',[]):
            applies=field.get('scenario_ids',[])
            if applies and scenario not in applies:
                field['registry_evidence_role']=field.get('evidence_role')
                field['evidence_role']='related_case_context_not_instruction_for_requested_scenario'
    return item


def build_index():
    records,contexts,cases=datasets()
    assert sorted(r['scenario_id'] for r in cases)==list(range(1,410))
    keys=[(r['domain'],r['record']['id']) for r in records]
    assert len(set(keys))==len(keys)
    sources=validate_source_bytes([records,contexts])
    for item in records:
        for key in context_ids(item):
            if key not in contexts[item['domain']]:
                raise ValueError('unknown_primary_context: '+item['domain']+'/'+key)
    subjects=[]
    for case in cases:
        sid=case['scenario_id']
        refs=[dict(domain=r['domain'],id=r['record']['id']) for r in records if sid in scenario_ids(r['record'])]
        subjects.append(dict(scenario_id=sid,individual_correction_refs=refs,
            individual_author_correction_recorded=bool(refs),
            baseline_classification=case['author_correction_status']))
    value=dict(schema='author_correction_context_navigation_v1',
        scope='Navigate author correction -> KB explanation -> implementation; does not select or alter trades.',
        corpus_scenarios=len(subjects),subjects=subjects,
        global_refs=[dict(domain=r['domain'],id=r['record']['id']) for r in records if global_record(r)],
        input_sha256={p:sha(OUT/p) for p in FILES},source_sha256=sources,
        trading_input=False,automatic_order_execution_allowed=False)
    (OUT/'context_index.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return dict(scenarios=len(subjects),individually_corrected_scenarios=sum(r['individual_author_correction_recorded'] for r in subjects),
                records=len(records),source_files_verified=len(sources))


def query(*,scenario=None,search=None):
    index=read(OUT/'context_index.json')
    for path,digest in index['input_sha256'].items():
        if sha(OUT/path)!=digest:
            raise ValueError('correction_context_index_stale: '+path)
    records,contexts,cases=datasets()
    if scenario is not None:
        if type(scenario) is not int or not 1<=scenario<=409:
            raise ValueError('scenario_must_be_between_1_and_409')
        chosen=[focus_evidence(r,scenario) for r in records if scenario in scenario_ids(r['record'])]
        selected_keys={(r['domain'],r['record']['id']) for r in chosen}
        global_rows=[r for r in records if global_record(r) and (r['domain'],r['record']['id']) not in selected_keys]
        case=next(r for r in cases if r['scenario_id']==scenario)
        baseline=dict(scenario_id=scenario,classification=case['author_correction_status'],
                      original_annotation_is_not_new_author_correction=True)
    elif isinstance(search,str) and search.strip():
        needle=search.casefold().strip()
        chosen=[r for r in records if needle in json.dumps(r,ensure_ascii=False).casefold()]
        global_rows=[]
        baseline=None
    else:
        raise ValueError('scenario_or_nonempty_search_required')
    # Contexts are explanatory references, not mechanically executable conditions.
    used={'focused':{},'general':{}}
    for scope,items in [('focused',chosen),('general',global_rows)]:
        for item in items:
            row=item['record'];domain=item['domain']
            for key in context_ids(item):
                if key not in contexts[domain]:
                    raise ValueError('unknown_primary_context: '+domain+'/'+key)
                ref=domain+'/'+key
                entry=used[scope].setdefault(ref,dict(context=contexts[domain][key],referenced_by=[]))
                entry['referenced_by'].append(dict(domain=domain,id=row['id']))
    verified=validate_source_bytes([chosen,global_rows,used])
    return dict(scenario=scenario,search=search,baseline=baseline,corrections=chosen,
        general_author_context=global_rows,focused_primary_knowledge_context=used['focused'],
        general_primary_knowledge_context=used['general'],
        source_files_verified=len(verified),
        instruction='Read current interpretation, supersession and scope together; author instruction has priority.',
        trading_input=False,automatic_order_execution_allowed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--scenario',type=int)
    group.add_argument('--search')
    group.add_argument('--build-index',action='store_true')
    args=parser.parse_args()
    result=build_index() if args.build_index else query(scenario=args.scenario,search=args.search)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
