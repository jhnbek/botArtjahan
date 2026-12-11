"""Read-only all-reachable-history inventory and source-linked direction audit.

Only this audit directory is written. Historical bytes are read from Git blobs;
no checkout, reset, training, labels, trades, thresholds or old reports change.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
GIT=['git','-c','safe.directory='+ROOT.as_posix()]
CODE_NAMES=(
    'situation_analyzer.py','analyze_breakout_by_trend.py','analyze_chart_native.py',
    'detector_prototype.py','scn003_bsu_bpu_m5_backtest.py',
    'trend_direction.py','scenario_prerequisites.py','scenario_author_compression.py',
    'scenario_prerequisite_majority.py','scenario_daily_prerequisite_ledger.py',
    'scenario_close_at_extreme.py','scenario_daily_body_breakout.py','scenario_author_direction_review.py',
    'scenario_intraday_accumulation_features.py','scenario_reviewed_approach.py',
    'scenario_no_reaction_review.py','scenario_no_reaction_breakout.py','scenario_daily_tie_confirmation.py',
    'scenario_reviewed_reverse_lp_atr.py','scenario_full_h1_zone_tie.py','scenario_reviewed_h1_lp_veto.py',
    'scenario_adhesion_features.py','scenario_adhesion_retrieval.py','scenario_adhesion_full_range.py',
    'scenario_adhesion_boundary.py','scenario_adhesion_boundary_context.py',
    'scenario_direction_model.py','scenario_model.py','scenario_training_rules.py',
    'train_market_scenario_models.py','train_market_direction.py','train_market_context_direction.py',
    'market_context_direction.py','scenario_image_features.py','train_unified_setup_candidate.py',
    'unified_setup_pipeline.py','train_corrected_action_candidate.py','corrected_action_training.py',
    'train_scenario_entry_model.py')
RELEVANT_STAGE=re.compile(r'(direction|adhesion|accumulation|market_v2|main_action_refit|no_reaction|full_h1|false_breakout_retest307|early_entry260|review_145|unified_setup|revisions|corrected_action)',re.I)
HIST_PATH=re.compile(r'(direction|prerequisite|compression|accumulation|adhesion|no_reaction|scenario_model|scenario_training|train_.*scenario|knowledge_(contract|rules))',re.I)
CLAUSE=re.compile(r'(research|unknown|unverified|convention|threshold|prior|minimum|maximum|not.*valid|not.*promot|test|held.out|fitted|validation|leak|source|def |MODEL_|SCHEMA|return.*long|PARANORMAL)',re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')


def git(*args):
    return subprocess.run(GIT+list(args),cwd=ROOT,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout


def relative(path):
    return path.relative_to(ROOT).as_posix()


def summary_json(raw):
    try:
        data=json.loads(raw)
    except (ValueError,UnicodeDecodeError):
        return None
    if not isinstance(data,dict):
        return dict(root_type=type(data).__name__,row_count=len(data) if hasattr(data,'__len__') else None)
    result=dict(keys=list(data),scalar_metadata={k:v for k,v in data.items() if isinstance(v,(str,int,float,bool)) or v is None})
    for key in ('limitations','warnings','splits','split_counts','split_scenario_counts','fit_partitions',
                'fitted_scenario_ids','H1_dependent_scenario_ids','generalization','checks','regression_checks'):
        if key in data and len(json.dumps(data[key]))<20000:
            result[key]=data[key]
    return result


def selected_clauses(raw):
    try:
        text=raw.decode('utf8')
    except UnicodeDecodeError:
        return []
    return [dict(line=i,quote=line) for i,line in enumerate(text.splitlines(),1) if CLAUSE.search(line)]


def source_excerpt(path,lines,kind='primary_imported_lecture_transcript'):
    p=ROOT/path
    raw=p.read_bytes()
    text=raw.decode('utf8').splitlines()
    return dict(path=path,sha256=sha(raw),source_kind=kind,
        imported_transcript_status='imported_unverified' if kind.startswith('primary') else None,
        excerpts=[dict(line=i,quote_exact_file_text=text[i-1]) for i in lines])


def ref(path,needle,kind='current_code'):
    p=ROOT/path
    raw=p.read_bytes()
    lines=raw.decode('utf8').splitlines()
    found=[i for i,line in enumerate(lines,1) if needle in line]
    if not found:
        raise AssertionError((path,needle))
    return dict(path=path,line=found[0],sha256=sha(raw),kind=kind,matched_text=lines[found[0]-1])


def main():
    reachable=git('rev-list','--all').decode().splitlines()
    # Parent inventory found one pre-rebase commit in reflog/object storage.
    # Include its complete ancestry explicitly, even without a reachable ref.
    additional='4d6a2d9e151d64d75a7f4c2645faa56b9fe5bd64'
    commits=list(dict.fromkeys(reachable+git('rev-list',additional).decode().splitlines()))
    # Traverse every reachable commit, not only files at HEAD. A file which
    # disappears in an intermediate replacement commit is still inventoried.
    histories={}
    commit_rows=[]
    for commit in commits:
        info=git('show','-s','--format=%H%x00%aI%x00%s',commit).decode('utf8').strip().split('\0')
        selected=[]
        for rawline in git('ls-tree','-r','-z',commit).split(b'\0'):
            if not rawline:
                continue
            head,rawpath=rawline.split(b'\t',1)
            path=rawpath.decode('utf8')
            mode,kind,oid=head.decode().split()
            if kind!='blob' or Path(path).suffix not in ('.py','.md','.json','.jsonl'):
                continue
            in_scope=(path.startswith('knowledge_bot/') and (Path(path).name in CODE_NAMES or HIST_PATH.search(path)))
            in_scope=in_scope or (path.startswith('_knowledge_base/') and
                ('/training/' in path or '/rulebook/' in path or '/detector_specs/' in path) and HIST_PATH.search(path)
                and ('/bybit_history/' not in path and '/market_cache/' not in path))
            if not in_scope:
                continue
            selected.append(dict(path=path,git_blob=oid))
            record=histories.setdefault((path,oid),dict(path=path,git_blob=oid,commits=[]))
            record['commits'].append(commit)
        commit_rows.append(dict(commit=info[0],author_date=info[1],subject=info[2],in_scope_file_count=len(selected),files=selected,
            coverage='all_in_scope_paths_in_this_commit_tree'))
    for (path,oid),record in histories.items():
        raw=git('cat-file','blob',oid)
        record.update(sha256=sha(raw),bytes=len(raw))
        if path.endswith('.py'):
            record['clause_audit']=selected_clauses(raw)
        elif path.endswith('.json'):
            record['metadata_audit']=summary_json(raw)
        elif path.endswith('.md'):
            record['clause_audit']=selected_clauses(raw)
        else:
            rows=raw.splitlines()
            record['record_count']=len(rows)
    write('git_history.json',dict(reachable_commit_count=len(reachable),all_locally_available_commit_count=len(commits),
        additional_reflog_pre_rebase_commit=additional,commits=commit_rows,
        distinct_path_versions=list(histories.values()),scope='Direction/prerequisites/model/training in all locally reachable refs; global repository inventory is maintained by the parent audit.',
        other_unknown_remote_or_missing_objects_not_claimed=True))

    # Inventory all top-level training stages, then every file in direction-
    # related stages including nested archived revisions and checkpoints.
    files,stages=[],[]
    for stage in sorted(p for p in T.iterdir() if p.is_dir() and p!=OUT.parent):
        owned=bool(RELEVANT_STAGE.search(stage.name))
        found=[]
        for p in sorted(stage.rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:
                continue
            rel=relative(p)
            if owned:
                raw=p.read_bytes()
                row=dict(path=rel,sha256=sha(raw),bytes=len(raw),stage=stage.name,
                    archived=any(x in p.parts for x in ('revisions','previous_checkpoint','source_checkpoint','before_ETH_two_bar_correction','before_chop_tie_coverage')))
                if p.name in ('README.md','report.json','training_report.json','verification_report.json','author_instruction.json',
                              'author_rule.json','author_labels.json','model.json','direction_model.json','scenario_model.json',
                              'independent_review.json','source_inventory.json'):
                    row['evidence_audit']=summary_json(raw) if p.suffix=='.json' else dict(text=raw.decode('utf8'))
                files.append(row)
                found.append(rel)
        stages.append(dict(stage=stage.name,scope='direction_and_model_rule_audit' if owned else 'other_audit_owner_or_history_data',
            inventoried_file_count=len(found),files=found,
            semantic_scope='source/implementation/provenance/limitations, not re-execution of every historical experiment' if owned else None))
    for p in sorted(T.iterdir()):
        if p.is_file() and (HIST_PATH.search(p.name) or p.name.startswith('author_145') or p.name.startswith('author_273')
                            or p.name in ('training_report.json','training_ledger.jsonl')):
            raw=p.read_bytes()
            row=dict(path=relative(p),sha256=sha(raw),bytes=len(raw),stage='training_root',archived=False)
            if p.suffix=='.json':
                row['evidence_audit']=summary_json(raw)
            files.append(row)
    current_code=[]
    for name in CODE_NAMES:
        p=ROOT/'knowledge_bot'/name
        if p.exists():
            raw=p.read_bytes()
            current_code.append(dict(path=relative(p),sha256=sha(raw),bytes=len(raw),clause_audit=selected_clauses(raw)))
    write('stage_coverage.json',dict(all_training_stages=stages,all_relevant_artifacts=files,
        current_code=current_code,current_artifact_count=len(files),current_code_count=len(current_code),
        never_truncated_to_latest_stages=True,old_reports_not_rewritten=True,
        all_artifacts_semantically_recomputed=False,
        review_depth='Every relevant stage and archived metadata inventoried; manual rule traceability and known conflicts below. Large raw predictions and market histories are hashed, not rejudged as new author labels.'))

    primary={
        'majority_context':('knowledge/catalog/lectures/68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0002.md',[231,259,615]),
        'compression_historical':('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/transcript_segment-0001.md',[239,249]),
        'near_level_prior_day':('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md',[781,787,795]),
        'extreme_full_range_historical':('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0002.md',[147,155,163,171,185,193,201,217]),
        'close_beyond_not_unconditional':('knowledge/catalog/lectures/677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/transcript_segment-0001.md',[115]),
        'no_reaction_and_near_retest':('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md',[401,575,585,617]),
        'near_retest_geometry':('knowledge/catalog/lectures/68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0001.md',[99,163,221,275,357,369]),
        'yesterday_LP_nextday_retest':('knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',[539,549,701]),
        'adhesion_original':('knowledge/catalog/lectures/677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/transcript_segment-0001.md',[487,495,503,511,519]),
        'adhesion_day_direction':('knowledge/catalog/lectures/447cf6363ddcb5e6642240e3c2ff9f204df51021764b617b2ed9b1698d8f6ed9/transcript_segment-0002.md',[327]),
        'context_with_many_prerequisites':('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md',[201,215,321,363]),
    }
    evidence={key:source_excerpt(path,lines) for key,(path,lines) in primary.items()}
    # Read actual cited primary files again; older generated evidence lists are
    # cross-references only and do not upgrade imported-source confidence.
    for source in (T/'direction_entry_260_307_20261007/knowledge_evidence.json',T/'false_breakout_retest307_20261007/knowledge_evidence.json'):
        value=json.loads(source.read_text(encoding='utf8'))
        for entry in value.get('entries',[]):
            path=entry.get('path')
            if not path or not path.startswith('knowledge/catalog/lectures/'):
                continue
            p=ROOT/path
            assert sha(p.read_bytes())==entry['sha256']
            for excerpt in entry.get('excerpts',[]):
                assert p.read_text(encoding='utf8').splitlines()[excerpt['line']-1]==excerpt['quote_exact_file_text']
            evidence['prior_verified_'+entry['id']]=entry
    write('primary_evidence.json',dict(primary_source_count=len({x['path'] for x in evidence.values()}),entries=evidence,
        primary_source_bytes_checked=True,original_audio_newly_verified=False,
        latest_author_instructions_override_historical_lecture_wording=True,
        generated_reports_are_not_independent_primary_evidence=True))
    spec=json.loads((OUT/'rule_spec.json').read_text(encoding='utf8'))
    rules=[]
    for r in spec['rules']:
        r=dict(r)
        r['code_evidence']=[ref('knowledge_bot/'+name,needle) for name,needle in r.pop('code')]
        r['author_or_report_evidence']=[ref(relative(T/path),needle,'author_or_preserved_research_record') for path,needle in r.pop('sources')]
        r['primary_evidence_ids']=[key for key in r['primary_evidence_ids'] if key in evidence]
        rules.append(r)
    findings=spec['findings']
    write('rule_register.json',dict(rules=rules,findings=findings,
        classifications=['confirmed_author_rule','historical_superseded_rule','research_proxy','source_bound_supervision','generalization_not_validated','model_not_promoted'],
        model_profit_probability_claimed=False,rule_count=len(rules),all_history_context=relative(OUT/'git_history.json')))
    summary=dict(reachable_commits=len(reachable),all_locally_available_commits=len(commits),historical_path_versions=len(histories),current_training_stages=len(stages),
        relevant_training_stages=sum(s['scope']=='direction_and_model_rule_audit' for s in stages),
        artifact_count=len(files),current_code_count=len(current_code),rules=len(rules),findings=len(findings),
        primary_source_count=len({x['path'] for x in evidence.values()}),
        status='all_available_history_inventory_and_source_rule_audit_complete',
        trading_rules_changed=False,models_retrained=False,old_reports_changed=False,
        all_historical_experiments_reexecuted=False,new_scenario_visual_labels_created=False,
        scope_limit='All 11 locally available commits, including the reflog/pre-rebase commit, and all direction-related training stages/revisions are inventoried. This source/code audit does not assert a fresh candle-by-candle validation of 409 scenarios or every old test result.')
    write('report.json',summary)
    write('verification.json',dict(source_sha256={
        relative(OUT/'rule_spec.json'):sha((OUT/'rule_spec.json').read_bytes()),
        **{x['path']:x['sha256'] for x in current_code},
        **{x['path']:x['sha256'] for x in evidence.values()}},
        script_sha256=sha(Path(__file__).read_bytes()),
        artifacts_sha256={name:sha((OUT/name).read_bytes()) for name in ('git_history.json','stage_coverage.json','primary_evidence.json','rule_register.json','report.json','README.md')},
        no_prior_files_modified=True,automatic_orders_allowed=False))
    print(json.dumps(summary))


if __name__=='__main__':
    main()
