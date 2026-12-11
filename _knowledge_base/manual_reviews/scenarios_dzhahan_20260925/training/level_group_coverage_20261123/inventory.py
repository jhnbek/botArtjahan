"""Inventory distinct source units; exact identities are observations, not labels."""
from common import *
from collections import Counter,defaultdict
import re

registry_path=T/'author_correction_kb_alignment_20261007/levels/correction_registry.json'
benchmark_path=T/'level_revision_20261013/history/benchmark.json'
preferences_path=BASE/'source_preferences_v44.json'
snapshot_path=BASE/'public_result/snapshot.json'
registry=read(registry_path);benchmark=read(benchmark_path);prefs=read(preferences_path);snapshot=read(snapshot_path)
references=defaultdict(list)

def walk(value,pointer=''):
    if isinstance(value,dict):
        for k,v in value.items():walk(v,pointer+'/'+k.replace('~','~0').replace('/','~1'))
    elif isinstance(value,list):
        for i,v in enumerate(value):walk(v,pointer+'/'+str(i))
    elif isinstance(value,str):
        for sid in set(re.findall(r'LEVEL-(?:J\d{4}|S\d{4}|STAGE-[A-Za-z0-9_]+)',value)):
            references[sid].append(pointer)
walk(prefs)
benchmark_refs=defaultdict(list)
for row in benchmark['records']:
    for sid in set([row.get('source_event_id'),*row.get('history_record_ids',[])]):
        if sid:benchmark_refs[sid].append(row['id'])
rows=[]
for row in registry:
    rows.append(dict(id=row['id'],source_kind=row['source_kind'],target=row['target'],
        archived_status=row['status'],source_status=row.get('source_status'),
        author_source=row['author_source'],latest_resolution_at_registry_creation=row.get('latest_resolution'),
        mentioned_in_current_preferences=references[row['id']],
        historical_benchmark_record_ids=benchmark_refs[row['id']],
        semantic_review_complete=None,
        caveat='Reference presence and exact selection are not proof that the original rationale is implemented.'))

exact=[]
audits=snapshot['selection_audit']
for row in benchmark['records']:
    date=row.get('origin_date')
    matches=[a for a in audits if date and a.get('price')==row['price'] and a.get('bsu_time','')[:10]==date]
    exact.append(dict(id=row['id'],kind=row['kind'],archived_status=row['status'],price=row['price'],
        origin_date=date,exact_identity_declared=bool(date),
        exact_identity_in_current_raw=bool(matches) if date else None,
        exact_identity_currently_selected=any(a.get('decision')=='kept' for a in matches) if date else None,
        matches=[{k:a.get(k) for k in ('price','bsu_index','bsu_time','decision','reasons')} for a in matches],
        source_event_id=row.get('source_event_id'),author_wording=row.get('saved_author_wording'),
        source_evidence=row.get('source_evidence'),
        current_author_verdict_inferred=False,
        scope='Archived source observation only; latest amendments and group identity need separate review.'))

summary=dict(registry_records=len(registry),source_kind_counts=dict(Counter(r['source_kind'] for r in registry)),
    target_symbols=dict(Counter(str(r.get('target',{}).get('symbol')) for r in registry)),
    benchmark_records=len(exact),benchmark_kinds=dict(Counter(r['kind'] for r in exact)),
    current_raw_candidates=len(audits),current_selected=sum(a['decision']=='kept' for a in audits),
    archived_negative_origins_currently_selected=[r['id'] for r in exact if r['kind']=='negative_robot_origin' and r['exact_identity_currently_selected']],
    known_semantic_group_gates=['LEVEL-J0242','A20261123_REMOVE91227_NOV17_NO_GOOD_REACTION','A20261123_REMOVE90422_DEC29_NO_STRONG_REACTION'],
    overall_completion_percentage=None,independent_levels_count=None,
    explanation='385 source units include journal events, structured corrections and stage summaries, often about the same level; neither 385 nor 687 is a count of remaining distinct levels.')
sources={rel(p):sha(p) for p in (Path(__file__),registry_path,benchmark_path,preferences_path,snapshot_path)}
save(OUT/'source_inventory.json',dict(summary=summary,source_hashes=sources,records=rows))
save(OUT/'historical_exact_observations.json',dict(source_hashes=sources,records=exact,
    warning='Not a pass/fail score: old negative records may be superseded or concern a particular role; absent exact origins may have same-group representatives.'))
print(json.dumps(summary,ensure_ascii=False))
print(json.dumps([r for r in exact if r['kind']=='negative_robot_origin' and r['exact_identity_currently_selected']],ensure_ascii=False))
