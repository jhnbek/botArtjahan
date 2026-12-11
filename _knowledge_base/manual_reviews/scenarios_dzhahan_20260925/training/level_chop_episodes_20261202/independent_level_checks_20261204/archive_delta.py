"""Inspect only Git revisions and working archive versions absent from the earlier deletion audit."""
import json
import os
import sys
from pathlib import Path
from entry_cases import HERE,TRAINING,read,save,digest
from frames import ROOT
OLD=TRAINING/'level_revision_20261013/history'
sys.path.insert(0,str(OLD))
from resolve_archives import eligible,git,number,sha,walk


def main():
    original=read(OLD/'archive_resolution.json')
    seen={r['sha256'] for r in original['source_document_versions']}
    ids={(r['recorded_at'],number(r['price'])):r['id'] for r in original['old_deletions']}
    current=set(git('rev-list','--all','--reflog').decode().splitlines())
    commits=sorted(current-set(original['available_commits']))
    blobs={}
    for rev in commits:
        for line in git('ls-tree','-r','-z',rev).split(b'\0'):
            if not line:continue
            header,filename=line.split(b'\t',1);path=filename.decode()
            if eligible(path):blobs.setdefault(header.decode().split()[2],(path,rev))
    unseen={};total=0
    def include(path,data,commit=None):
        nonlocal total
        total+=1
        checksum=sha(data)
        if checksum in seen:return
        if checksum not in unseen:unseen[checksum]=dict(text=data.decode('utf-8-sig'),sources=[])
        unseen[checksum]['sources'].append(dict(path=path,commit=commit))
    for blob,(path,rev) in blobs.items():include(path,git('cat-file','blob',blob),rev)
    root=ROOT/'_knowledge_base/manual_reviews'
    for parent,dirs,files in os.walk(root):
        dirs[:]=[d for d in dirs if d!='training']
        for filename in files:
            p=Path(parent)/filename;rel=p.relative_to(ROOT).as_posix()
            if eligible(rel):include(rel,p.read_bytes())
    for p in (ROOT/'_knowledge_base/user_level_feedback.jsonl',ROOT/'_knowledge_base/level_feedback_statistics.json'):
        if p.is_file():include(p.relative_to(ROOT).as_posix(),p.read_bytes())
    matches=[]
    for checksum,item in unseen.items():
        path=item['sources'][0]['path']
        if path.endswith('.jsonl'):
            objects=[(f'line:{i}',json.loads(line)) for i,line in enumerate(item['text'].splitlines(),1) if line.strip()]
        elif path.endswith('.json'):objects=walk(json.loads(item['text']))
        else:
            # Named exact dates in newly recovered prose are pointers for review only.
            for (at,price),record_id in ids.items():
                if at in item['text']:matches.append(dict(id=record_id,sha256=checksum,source=path,locator='text timestamp'))
            continue
        for loc,row in objects:
            if not isinstance(row,dict):continue
            key=row.get('recorded_at'),number(row.get('price'))
            if key in ids:
                matches.append(dict(id=ids[key],sha256=checksum,source=path,locator=loc,action=row.get('action'),
                    metadata={k:v for k,v in row.items() if k in ('bsu','bsu_time','origin_date','origin_time','basis_tags','review_scope')}))
    save(HERE/'archive_delta.json',dict(earlier_report_sha256=digest(OLD/'archive_resolution.json'),earlier_commits=len(original['available_commits']),
         reachable_revisions=len(current),new_revisions=commits,files_considered=total,new_content_versions=len(unseen),
         sources={k:v['sources'] for k,v in unseen.items()},target_events=len(ids),new_exact_event_candidates=matches))
    print(len(current),len(commits),total,len(unseen),len(matches))


if __name__=='__main__':main()
