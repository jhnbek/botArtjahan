"""Evaluation-only source inventory. Never imports or configures a detector."""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T = OUT.parent.parent
ALIGN = T/'author_correction_kb_alignment_20261007/levels'
JOURNAL = ROOT/'_knowledge_base/user_level_feedback.jsonl'
OLD = T/'btc_origin_fix_20261009/evaluation'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text('utf-8'))
def write(name, obj):
    p = OUT/name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf-8')
def rel(p): return Path(p).relative_to(ROOT).as_posix()
def source(p, **loc): return dict(path=rel(p), sha256=sha(p), **loc)
def key_price(p): return str(Decimal(str(p)).normalize())
def day(s):
    if s is None: return None
    if isinstance(s, int): return datetime.fromtimestamp(s/1000, timezone.utc).date().isoformat()
    return str(s)[:10]
def pointer(obj, text):
    for token in text.strip('/').split('/') if text else []:
        token=token.replace('~1','/').replace('~0','~')
        obj=obj[int(token)] if isinstance(obj,list) else obj[token]
    return obj
def compact_event(e):
    return {k:deepcopy(v) for k,v in e.items() if k not in
            ('markers','structure','report','bars','level','manual_neighbors','image','chart')}

def journal_scope(e):
    """Recorded UI scope plus explicit text; no unknown origin is invented."""
    action=e.get('action'); mode=e.get('review_mode'); note=e.get('note','').lower()
    if action=='reject_robot_bsu': return 'marker_link', 'explicit_bar_marker_only'
    if action in ('add_manual_level','update_manual_level'): return 'manual_line', 'exact_chart_coordinate_metadata'
    if action in ('remove_manual_level','invalidate_manual_level'): return 'manual_line_removal', 'not_a_robot_price_neighborhood_ban'
    if action=='restore_robot_level': return 'restore', 'explicit_supersession_only'
    if action!='hide_robot_level': return 'unknown', 'unsupported_action'
    # The explicit type wording narrows even the manual-candidates UI deletion.
    if 'не уровень излома' in note or 'не является уровнем излома' in note or 'другой уровень' in note:
        return 'type', 'explicit_type_only_wording'
    if mode=='inflection': return 'type', 'inflection_review_mode_not_all_types'
    if mode in ('manual_candidates','working_31_review'): return 'line_origin', 'whole_candidate_review_mode'
    if mode=='mirror_limit':
        # This exact family of author explanations rejects usefulness of the
        # daily line, rather than merely renaming its type (including J193).
        if any(t in note for t in ('слабый','не годится','принято было убрать','принято решение убрать','нету сильной','нет сильной','слабее','нету сильной рекции')):
            return 'line_origin', 'explicit_daily_line_weakness_or_preference'
        return 'type_group', 'mirror_limit_mode_without_explicit_whole_line_wording'
    return 'historical_hidden_line_unknown_origin_or_scope', 'missing_recorded_mode_requires_interpretation'

def historical_inventory(paths, current_events):
    def git(*args):
        return subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}',*args],cwd=ROOT)
    commits=git('rev-list','--all','--reflog').decode().splitlines()
    extra='4d6a2d9e151d64d75a7f4c2645faa56b9fe5bd64'
    if extra not in commits:
        try: git('cat-file','-e',extra+'^{commit}'); commits.append(extra)
        except subprocess.CalledProcessError: pass
    commits=list(dict.fromkeys(commits)); versions=defaultdict(lambda:defaultdict(list)); commit_rows=[]
    for c in commits:
        commit_rows.append(dict(commit=c,metadata=git('show','-s','--format=%H%n%aI%n%s',c).decode('utf8').strip().splitlines()))
        for raw in git('ls-tree','-r','-z',c).split(b'\0'):
            if not raw: continue
            meta,name=raw.split(b'\t',1); name=name.decode('utf8')
            if name in paths: versions[name][meta.decode().split()[2]].append(c)
    current_hashes={hashlib.sha256(json.dumps(e,sort_keys=True,ensure_ascii=False).encode()).hexdigest():i for i,e in enumerate(current_events,1)}
    rows=[]; recovered=[]
    for path,objects in sorted(versions.items()):
        for blob,cs in sorted(objects.items()):
            data=git('cat-file','blob',blob); text=data.decode('utf-8-sig'); row=dict(path=path,git_blob=blob,
                sha256=hashlib.sha256(data).hexdigest(),commits=cs,bytes=len(data),line_count=len(text.splitlines()))
            if path.endswith('user_level_feedback.jsonl'):
                es=[json.loads(x) for x in text.splitlines() if x.strip()]; matches=[]; extras=[]
                for i,e in enumerate(es,1):
                    h=hashlib.sha256(json.dumps(e,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                    if h in current_hashes: matches.append(dict(historical_line=i,current_line=current_hashes[h]))
                    else: extras.append(dict(historical_line=i,event=compact_event(e),record_sha256=h))
                row.update(journal_count=len(es),exact_current_record_matches=matches,additional_or_changed_records=extras)
            else:
                # Historical source documents are retained as evidence, not as
                # new independent labels. Git blob is sufficient to recover it.
                try: obj=json.loads(text); row['json_top_level']=list(obj) if isinstance(obj,dict) else type(obj).__name__
                except json.JSONDecodeError: pass
            rows.append(row)
    return dict(schema='author_level_available_git_history_v1',commits=commit_rows,commit_count=len(commits),
        requested_source_paths=sorted(paths),versions=rows,
        working_tree_only_paths=sorted(paths-set(versions)),
        note='All locally reachable/reflog commits plus known pre-rebase commit; no remote branches invented. Git blobs are provenance, not fresh author decisions.')

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    registry=read(ALIGN/'correction_registry.json'); contexts=read(ALIGN/'primary_contexts.json')
    amendments=read(ALIGN/'author_amendment_links.json'); events=[json.loads(x) for x in JOURNAL.read_text('utf8').splitlines()]
    old=read(OLD/'author_registry.json'); index={r['id']:r for r in registry}
    assert len(events)==246 and Counter(r['source_kind'] for r in registry)=={
        'journal_event':246,'preserved_review_summary':108,'preserved_stage_summary_not_original_user_quote':31}
    paths={rel(JOURNAL)}; checked={}; failures=[]; locators=[]; inventory=[]
    def verify(s, owner, role):
        if not s: return None
        path=s.get('path'); expected=s.get('sha256')
        if not path: return None
        p=ROOT/path; paths.add(path) if role=='author' else None
        if path not in checked:
            checked[path]=dict(path=path,expected_sha256=expected,actual_sha256=sha(p) if p.is_file() else None)
        actual=checked[path]['actual_sha256']; ok=actual==expected and actual is not None
        row=dict(owner=owner,role=role,path=path,hash_matches=ok,locator_valid=None)
        if ok:
            text=p.read_text('utf8'); lines=text.splitlines()
            if s.get('json_pointer') is not None:
                try: pointer(json.loads(text),s['json_pointer']); row['locator_valid']=True
                except (KeyError,ValueError,IndexError,TypeError): row['locator_valid']=False
            elif s.get('line') or s.get('line_start'):
                start=s.get('line_start',s.get('line')); end=s.get('line_end',start)
                row['locator_valid']=1<=start<=end<=len(lines)
            if s.get('excerpt'):
                start=s.get('line_start',s.get('line')); end=s.get('line_end',start)
                row['excerpt_matches_exact_source_range']='\n'.join(lines[start-1:end]).rstrip()==s['excerpt'].rstrip() if start else s['excerpt'] in text
            if s.get('anchor'): row['anchor_present']=s['anchor'] in text
        locators.append(row)
        if not ok or row.get('locator_valid') is False or row.get('excerpt_matches_exact_source_range') is False or row.get('anchor_present') is False: failures.append(row)
        return row
    for r in registry:
        allsources=r.get('author_sources') or ([r['author_source']] if r.get('author_source') else [])
        for s in allsources: verify(s,r['id'],'author')
        for s in r.get('primary_sources',[]): verify(s,r['id'],'primary')
        if r['source_kind']=='journal_event':
            e=events[int(r['id'][-4:])-1]; scope,reason=journal_scope(e)
            data=compact_event(e)
            assert r['target'].get('price')==e.get('price')
        else:
            target=r['target']; a=target.get('action','')
            scope=('type' if a in ('accept_inflection','reject_inflection') else 'positive_origin' if a=='keep_as_weaker_confirmed_level'
                else 'historical_channel_context' if 'lower' in target and 'upper' in target
                else 'level_context_not_new_line_label' if target.get('price') is not None
                else 'unspecified_set_not_enumerable' if a=='accept_remaining_reviewed_robot_levels'
                else 'methodology_or_stage_context')
            reason='preserved_source_scope_no_inferred_negative'; data=None
            if r['source_kind']=='preserved_stage_summary_not_original_user_quote': scope='stage_context_not_author_label'
        inventory.append(dict(id=r['id'],source_kind=r['source_kind'],target=r['target'],decision_scope=scope,
            scope_reason=reason,saved_wording=r['author_text'],original_source=allsources,
            primary_context_ids=r.get('primary_context_ids',[]),primary_evidence=r.get('primary_sources',[]),
            registry_status=r['status'],source_status=r.get('source_status'),supersedes=r.get('supersedes',[]),
            superseded_by=r.get('superseded_by',[]),interpretation=r.get('interpretation'),
            interpretation_boundaries=r.get('interpretation_boundaries'),source_event=data,
            semantic_reassessment='scope_and_lineage_audit_not_new_chart_review'))
    # Preserve all manual lineage. A deletion removes only that saved coordinate;
    # neither nearby coordinates nor all independent BSUs become negatives.
    manual={}; transitions=[]; manual_event_status={}
    for i,e in enumerate(events,1):
        k=key_price(e['price']); a=e['action']; eid=f'LEVEL-J{i:04d}'
        if a in ('add_manual_level','update_manual_level'):
            if a=='update_manual_level' and k not in manual: continue
            if k in manual: manual_event_status[manual[k]]='metadata_superseded_same_coordinate'
            manual[k]=eid; manual_event_status[eid]='active_manual_metadata'
        elif a in ('remove_manual_level','invalidate_manual_level'):
            if k in manual: manual_event_status[manual.pop(k)]='removed_manual_line'
            manual_event_status[eid]='removal_event_not_negative_robot_origin'
        else: continue
        transitions.append(dict(id=eid,action=a,price=e['price']))
    active=set(manual.values()); positives=[deepcopy(x) for x in old['records'] if x['status']=='active' and x['kind']=='positive_manual_line']
    assert {x['source_event_id'] for x in positives}==active
    records=[]
    for p in positives:
        p['history_record_ids']=[f"LEVEL-J{s['line_start']:04d}" for s in p['source_evidence'] if s['path']==rel(JOURNAL)]
        p['primary_context_ids']=index[p['source_event_id']].get('primary_context_ids',[])
        records.append(p)
    for i,e in enumerate(events,1):
        eid=f'LEVEL-J{i:04d}'; r=index[eid]; scope,reason=journal_scope(e); a=e['action']
        if a not in ('hide_robot_level','reject_robot_bsu','restore_robot_level'): continue
        d=day((e.get('bsu') or {}).get('time')); status='superseded' if r.get('superseded_by') else 'active'
        item=dict(id=eid,source_event_id=eid,status=status,price=e['price'],origin_date=d,review_mode=e.get('review_mode'),
            source_evidence=[source(JOURNAL,line=i)],saved_author_wording={k:e.get(k) for k in ('note','comment','reason_labels')},
            primary_context_ids=r.get('primary_context_ids',[]),scope=scope,scope_reason=reason,
            superseded_by=r.get('superseded_by',[]),history_record_ids=[eid],automatic_label=None)
        if a=='reject_robot_bsu':
            item.update(kind='negative_confirmation_link',rejected_bar_open_time_ms=e['bar_open_time_ms'],
                rejected_marker_kind=e['marker']['kind'],original_level_BSU_context=e.get('bsu'))
        elif a=='restore_robot_level': item.update(kind='restore_scope_event',automatic_label=None)
        elif scope=='line_origin' and d: item.update(kind='negative_robot_origin')
        elif scope in ('type','type_group') and d:
            item.update(kind='negative_type',rejected_types=['inflection'] if scope=='type' else ['limit_level','mirror_level'],
                type_group_scope=scope=='type_group',type_group_means_reviewed_combined_category=True)
        else: item.update(kind='unresolved_historical_deletion',unresolved_reason='missing_origin_or_review_scope')
        records.append(item)
    # Structured reviews add exact type/origin evidence, not 108 new examples.
    for r in registry:
        if r['source_kind']!='preserved_review_summary': continue
        target=r['target']; action=target.get('action'); d=target.get('bsu_date')
        d=d or target.get('origin_date')
        if action in ('weak_origin','weaker_neighbor') and d:
            records.append(dict(id=r['id'],source_event_id=r['id'],status='superseded' if r.get('superseded_by') else 'active',
                price=target['price'],origin_date=d,kind='negative_robot_origin',scope='explicit_structured_origin_objection',
                source_evidence=[r['author_source']],saved_author_wording=r['author_text'],
                primary_context_ids=r.get('primary_context_ids',[]),superseded_by=r.get('superseded_by',[]),history_record_ids=[r['id']]))
            continue
        if action=='retain_inflection' and d:
            records.append(dict(id=r['id'],source_event_id=r['id'],status='active',price=target.get('observed_origin_high',target['price']),
                origin_date=d,kind='positive_typed_origin',expected_types=['inflection'],source_evidence=[r['author_source']],
                saved_author_wording=r['author_text'],primary_context_ids=r.get('primary_context_ids',[]),history_record_ids=[r['id']]))
            continue
        if action not in ('accept_inflection','reject_inflection','keep_as_weaker_confirmed_level') or not d: continue
        records.append(dict(id=r['id'],source_event_id=r['id'],status='superseded' if r.get('superseded_by') else 'active',
            price=target['price'],origin_date=d,kind='negative_type' if action=='reject_inflection' else 'positive_typed_origin',
            rejected_types=['inflection'] if action=='reject_inflection' else [],
            expected_types=target.get('expected_types',['inflection'] if action=='accept_inflection' else []),
            source_evidence=[r['author_source']],saved_author_wording=r['author_text'],
            primary_context_ids=r.get('primary_context_ids',[]),superseded_by=r.get('superseded_by',[]),history_record_ids=[r['id']]))
    # Exact duplicate facts are reported with their multiple sources, not scored
    # twice as independent examples. Different scopes remain different facts.
    groups=defaultdict(list)
    for rec in records:
        if rec['status']!='active': continue
        identity=(rec['kind'],key_price(rec['price']),rec.get('origin_date'),tuple(rec.get('rejected_types',[])),rec.get('rejected_bar_open_time_ms'),rec.get('rejected_marker_kind'))
        groups[identity].append(rec['id'])
    extras=[]
    for path in [T/'btc_historical_confirmations_20261013/author_instruction.json',T/'btc_historical_confirmations_20261013/source_review.json',T/'paranormal_range18_20261008/author_instruction.json']:
        if path.exists():
            extras.append(dict(source=source(path),contents=read(path),scope='later_clarification_not_relabel_of_all_history'))
            verify(source(path),rel(path),'author')
    method_overrides=[dict(record_ids=['LEVEL-S0103','LEVEL-S0105','LEVEL-STAGE-paranormal_body_1_6_20260925'],
        scope='PN_numeric_definition_only',current='High-Low >= 1.8 prior closed author ATR',
        source_ref=rel(T/'paranormal_range18_20261008/author_instruction.json'),
        preserves='Non-PN context, source BSU decisions and ordinary-bar size evidence are not deleted.')]
    inv=dict(schema='all_author_level_source_inventory_v1',counts=dict(Counter(r['source_kind'] for r in inventory)),records=inventory,
        manual_line_transitions=transitions,manual_event_status=manual_event_status,
        explicit_amendments=amendments,later_clarifications=extras,partial_method_overrides=method_overrides,
        inventory_is_not_full_semantic_chart_reassessment=True)
    contexts['body_strength']['current_scope_warning']='Historical context wording retains the former body/1.6 definition. That numeric PN clause is superseded, not a current instruction.'
    contexts['body_strength']['current_PN_definition']='High-Low >= 1.8 prior closed author ATR; ordinary body/range strength is a separate observation.'
    contexts['body_strength']['current_PN_source']=source(T/'paranormal_range18_20261008/author_instruction.json')
    write('inventory.json',inv); write('primary_contexts.json',contexts)
    provenance=dict(schema='all_author_level_provenance_v1',files=list(checked.values()),locator_checks=locators,
        failures=failures,all_existing_source_checks_passed=not failures,
        missing_original_stage_sources=[x['id'] for x in registry if not x.get('author_source')],
        source_sha256={rel(p):sha(p) for p in [JOURNAL,ALIGN/'correction_registry.json',ALIGN/'primary_contexts.json',ALIGN/'author_amendment_links.json',OLD/'author_registry.json']})
    write('source_verification.json',provenance)
    benchmark=dict(schema='BTC_all_history_benchmark_v1',evaluation_only=True,records=records,
        inventory_ref=rel(OUT/'inventory.json'),primary_contexts_ref=rel(OUT/'primary_contexts.json'),
        instrument=old['instrument'],as_of_ms=old['as_of_ms'],as_of=old['as_of'],
        diagnostic_neighborhood_fraction=.002,snapshot_history_binding=old['snapshot_history_binding'],
        counts=dict(Counter(x['kind'] for x in records if x['status']=='active')),
        duplicate_fact_groups=[v for v in groups.values() if len(v)>1],
        source_sha256={rel(OUT/n):sha(OUT/n) for n in ('inventory.json','primary_contexts.json','source_verification.json')},
        restrictions=['No targets or prices are supplied to discovery.','Unknown scope/date is not a negative.',
            'Type rejection does not reject every type of the line.','Marker rejection binds the level-to-bar link.',
            'No precision/recall: the author did not annotate every possible level.',
            'Scope interpretation is recorded separately from the exact saved source; manual re-review remains possible.'])
    write('benchmark.json',benchmark)
    git=historical_inventory(paths,events); write('git_history.json',git)
    gap=dict(schema='all_author_level_gap_report_v1',source_count=len(inventory),active_benchmark_counts=benchmark['counts'],
        unresolved_historical_deletions=[r['id'] for r in records if r['kind']=='unresolved_historical_deletion' and r['status']=='active'],
        type_group_requires_combined_category_interpretation=[r['id'] for r in records if r.get('type_group_scope') and r['status']=='active'],
        unspecified_remaining_set=['LEVEL-S0010'],missing_archive_stages=provenance['missing_original_stage_sources'],
        source_failures=failures,working_tree_only_source_paths=git['working_tree_only_paths'],
        inventory_records_without_separate_machine_condition=[dict(id=x['id'],scope=x['decision_scope'],reason='Context, stage, older metadata, channel or non-exact claim; retained in inventory, not converted into a new binary target.')
            for x in inventory if x['id'] not in {z for r in records for z in r.get('history_record_ids',[])}],
        next_work=['Preserve J193 and all earlier exact-origin decisions in candidate contrasts.',
            'Do not infer full origin bans from rejected inflection types.',
            'Some old deletes lack origin dates; resolve original charts before using them as exact negatives.',
            'Current source inventory is exhaustive; numeric geometry and meaning were not newly re-reviewed on all charts.'],
        automatic_acceptance=False)
    write('gap_report.json',gap)
    print(json.dumps(dict(inventory=len(inventory),benchmark=benchmark['counts'],source_failures=len(failures),commits=len(git['commits'])),ensure_ascii=False))

if __name__=='__main__': build()
