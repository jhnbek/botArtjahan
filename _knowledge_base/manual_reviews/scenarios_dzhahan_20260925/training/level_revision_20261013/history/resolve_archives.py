"""Read-only Git/source recovery; writes only archive_resolution.json.

Exact source event identity is (recorded_at, action, price), not a nearby price.
Later automatically calculated examples are retained as possible context only.
"""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import subprocess

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
MISSING=('bsu_deletions_reset_20260923','levels_rebuild_20260924','tail_boundary_20260922')
def sha(data): return hashlib.sha256(data).hexdigest()
def read(p): return json.loads(Path(p).read_text('utf8'))
def git(*args): return subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}',*args],cwd=ROOT)
def number(value):
    return str(Decimal(str(value)).normalize()) if type(value) in (int,float) else None
def eligible(path):
    return (path.startswith('_knowledge_base/manual_reviews/') and '/training/' not in path and path.endswith(('.json','.jsonl','.md'))
        or path in ('_knowledge_base/user_level_feedback.jsonl','_knowledge_base/level_feedback_statistics.json'))
def walk(value,path=''):
    if isinstance(value,dict):
        yield path,value
        for k,v in value.items(): yield from walk(v,path+'/'+k.replace('~','~0').replace('/','~1'))
    elif isinstance(value,list):
        for i,v in enumerate(value): yield from walk(v,path+'/'+str(i))
def safe_fields(value):
    return {k:v for k,v in value.items() if k in ('recorded_at','action','price','side','review_mode','scope','bsu','bsu_time',
        'origin_date','origin_time','source_line','basis_tags','decision','note','comment','label','training_signal','reason_codes','reason_labels','source')}

def main():
    frozen={p.name:sha(p.read_bytes()) for p in OUT.glob('*') if p.is_file() and p.name not in ('archive_resolution.json','archive_resolution.md','resolve_archives.py')}
    gap=read(OUT/'gap_report.json'); benchmark=read(OUT/'benchmark.json'); history=read(OUT/'git_history.json')
    events=[json.loads(x) for x in (ROOT/'_knowledge_base/user_level_feedback.jsonl').read_text('utf8').splitlines()]
    ids=gap['unresolved_historical_deletions']; target={rid:events[int(rid[-4:])-1] for rid in ids}
    byprice=defaultdict(list)
    for rid,e in target.items(): byprice[number(e['price'])].append(rid)
    commits=[x['commit'] for x in history['commits']]; objects=defaultdict(lambda:dict(paths=set(),commits=set()))
    stage_paths={s:set() for s in MISSING}
    for c in commits:
        for raw in git('ls-tree','-r','-z',c).split(b'\0'):
            if not raw: continue
            header,path=raw.split(b'\t',1);path=path.decode('utf8');blob=header.decode().split()[2]
            for stage in MISSING:
                if path.startswith('_knowledge_base/manual_reviews/'+stage+'/'):stage_paths[stage].add(path)
            if eligible(path):objects[blob]['paths'].add(path);objects[blob]['commits'].add(c)
    # Also check existing untracked documents in the historical archive roots.
    working=[p for p in (ROOT/'_knowledge_base/manual_reviews').rglob('*') if p.is_file() and eligible(p.relative_to(ROOT).as_posix())]
    data_objects=[]; blob_bytes={}
    for blob,where in objects.items():
        data=git('cat-file','blob',blob);blob_bytes[blob]=data
        data_objects.append(dict(git_blob=blob,paths=sorted(where['paths']),commits=sorted(where['commits']),data=data))
    known={(path,sha(item['data'])) for item in data_objects for path in item['paths']}
    for p in working:
        path=p.relative_to(ROOT).as_posix();data=p.read_bytes()
        if (path,sha(data)) not in known:data_objects.append(dict(git_blob=None,paths=[path],commits=[],data=data))
    source_rows=[]; matches={rid:[] for rid in ids}; technical={rid:[] for rid in ids}; stage_documents=defaultdict(list)
    for item in data_objects:
        data=item.pop('data');digest=sha(data);info=dict(**item,sha256=digest,bytes=len(data));source_rows.append(info)
        text=data.decode('utf-8-sig');path=item['paths'][0]
        for stage in MISSING:
            if any(p.startswith('_knowledge_base/manual_reviews/'+stage+'/') for p in item['paths']):
                stage_documents[stage].append(info)
        parsed=[]
        if path.endswith('.jsonl'):
            parsed=[(f'line:{i}',json.loads(line)) for i,line in enumerate(text.splitlines(),1) if line.strip()]
        elif path.endswith('.json'):
            parsed=list(walk(json.loads(text)))
        else:continue
        for locator,value in parsed:
            if not isinstance(value,dict):continue
            price=number(value.get('price'))
            if price not in byprice:continue
            for rid in byprice[price]:
                original=target[rid]
                evidence=dict(source={k:v for k,v in info.items() if k!='bytes'},locator=locator,record=safe_fields(value))
                same=(value.get('recorded_at')==original['recorded_at'] and value.get('action')==original['action'])
                if same:
                    added={k:value[k] for k in ('review_mode','scope','bsu','bsu_time','origin_date','origin_time') if value.get(k) is not None and value.get(k)!=original.get(k)}
                    evidence.update(exact_event_identity=True,whole_record_equals_current=value==original,recoverable_extra_fields=added)
                    matches[rid].append(evidence)
                elif any(k in value for k in ('bsu','bsu_time','origin_date','origin_time','basis_tags','inflection_check')):
                    evidence.update(exact_event_identity=False,price_match_only_not_author_origin=True)
                    technical[rid].append(evidence)
    decisions=[]
    for rid in ids:
        recovery=[m for m in matches[rid] if m['recoverable_extra_fields']]
        decisions.append(dict(id=rid,price=target[rid]['price'],recorded_at=target[rid]['recorded_at'],
            original_saved_reason_labels=target[rid].get('reason_labels',[]),original_saved_side=target[rid].get('side'),
            event_copies=matches[rid],later_price_only_diagnostic_context=technical[rid],
            recovered_source_bound_origin_or_scope=bool(recovery),recovery_candidates=recovery,
            resolution='source_fields_recovered_requires_review' if recovery else 'unresolved_no_added_origin_or_scope_in_exact_event_copies',
            benchmark_changed=False,reason='A later computed level at the same price does not identify the bar or review category clicked on September 10/11.'))
    stages=[]
    for stage in MISSING:
        docs=stage_documents[stage]
        stages.append(dict(stage=stage,all_git_paths=sorted(stage_paths[stage]),available_documents=docs,
            artifact_recovery=('no_files_in_any_available_commit_or_working_archive' if not docs else 'technical_archive_contents_available'),
            standalone_author_instruction_recovered=False,
            interpretation=('Reset contents cannot be reconstructed; do not invent which markers were cleared.' if not docs else
                'Recalculation results and copied feedback are available. Their presence does not create a standalone new author instruction or resolve missing early origin metadata.'),
            prior_inventory_status_was_no_direct_author_source_not_necessarily_no_files=True))
    untouched=all(sha((OUT/name).read_bytes())==digest for name,digest in frozen.items())
    result=dict(schema='level_history_archive_resolution_v1',scope='independent_read_only_recovery_no_benchmark_changes',
        available_commits=commits,source_document_versions_examined=len(source_rows),source_document_versions=source_rows,
        old_deletions=decisions,stage_resolution=stages,
        summary=dict(old_deletions_examined=len(decisions),source_bound_origin_or_scope_recovered=sum(x['recovered_source_bound_origin_or_scope'] for x in decisions),
            technical_archive_stages_present=sum(bool(x['available_documents']) for x in stages),standalone_author_instructions_recovered=0),
        immutable_history_files_before_sha256=frozen,immutable_history_files_unchanged=untouched,
        code_sha256={Path(__file__).relative_to(ROOT).as_posix():sha(Path(__file__).read_bytes())},
        limits=['All 11 locally available commits/reflog objects were searched; absent unreachable or remote history is not claimed covered.',
            'Exact price associations in later robot recalculations are diagnostic only.',
            'No data, benchmark labels, runtime or state were modified.'])
    assert untouched
    output=OUT/'archive_resolution.json'
    if output.exists():raise FileExistsError('do_not_overwrite_previous_recovery')
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(result['summary']))

if __name__=='__main__':main()
