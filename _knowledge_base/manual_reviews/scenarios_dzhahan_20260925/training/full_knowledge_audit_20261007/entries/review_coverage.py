"""Independent read-only check of the aggregate audit and omitted legacy semantics."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'.git').is_dir())
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','safe.directory='+ROOT.as_posix(),*args],cwd=ROOT)

def excerpts(path,patterns):
    lines=(ROOT/path).read_text(encoding='utf-8').splitlines()
    return [dict(line=i,text=line) for i,line in enumerate(lines,1) if any(re.search(p,line) for p in patterns)]

def main():
    history=read(AUDIT/'git_history.json')
    versions=read(AUDIT/'historical_source_versions.json')
    cases=read(AUDIT/'all_409_cases.json')
    entry=read(OUT/'current_entry_code_inventory.json')
    levels=read(AUDIT/'levels/current_code_inventory.json')
    direction_tree=ast.parse((AUDIT/'direction/run_audit.py').read_text(encoding='utf-8'))
    names=next(ast.literal_eval(n.value) for n in direction_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CODE_NAMES' for t in n.targets))
    domain_paths={r['path']for r in entry}|{r['path']for r in levels}|{'knowledge_bot/'+p for p in names}
    commit_objects={l.split()[0] for l in git('cat-file','--batch-all-objects','--batch-check=%(objectname) %(objecttype)').decode().splitlines() if l.endswith(' commit')}
    indexed_commits={r['commit']for r in history['commits']}
    assert commit_objects==indexed_commits
    assert {r['scenario_id']for r in cases}==set(range(1,410)) and len(cases)==409
    assert sum(r['prepared']for r in cases)==404
    assert {r['scenario_id']for r in cases if not r['prepared']}=={23,54,59,85,109}
    assert all(r['annotation_present']for r in cases)
    assert all(img['verified'] for row in cases for img in row['images'])
    # Verify every inventoried path/blob is present in all claimed Git trees.
    trees={}
    for commit in sorted(indexed_commits):
        trees[commit]={}
        for item in git('ls-tree','-rz',commit).decode().split('\0'):
            if not item:continue
            meta,path=item.split('\t',1);mode,kind,blob=meta.split()
            if kind=='blob':trees[commit][path]=blob
    mismatches=[]
    for row in versions:
        for commit in row['commits']:
            if trees[commit].get(row['path'])!=row['blob']:mismatches.append([commit,row['path'],row['blob']])
    assert not mismatches
    desired=['approach_context.py','permission_context.py','build_scenario_calibration_report.py',
        'shadow_breakout_tracker.py','ohlc_situation_adapter.py','outcome_descriptor.py',
        'scenario_checklist.py','analyze_breakout_by_trend.py','analyze_chart_native.py']
    additional=[]
    for name in desired:
        path='knowledge_bot/'+name
        related=[r for r in versions if r['path']==path]
        additional.append(dict(path=path,already_in_domain_code_inventory=path in domain_paths,
            current_sha256=sha(ROOT/path),historical_versions=related,
            evidence=excerpts(path,[r'is_paranormal_body',r'daily_signal_not_confirmed',r'0\.1 \* atr',r'0\.25 \* atr',r'beyond_closes >= 2',r'HORIZON =',r'541d2e7',r'from analyze_breakout',r'p = spec.SpecParams',r'SHADOW_START_ENTRY =',r'ambiguous_same_bar',r'0\.25 ATR',r'0\.5 ATR',r'LEVEL_MATCH_ATR =',r'фикс|3R|4R'])[:20]))
    findings=[
        dict(id='COV-E01',severity='coverage_addendum',path='knowledge_bot/approach_context.py',
            finding='Not in the initial domain module lists. b73b40d7 replaces range/mean-range PN proxy with is_paranormal_body(open,close,ATR), inheriting author body>=1.6ATR.',
            disposition='Covered here as propagation of already audited PN override, not a new author rule.',
            related_rules=['entries/E34_legacy_detectors','levels/paranormal body override']),
        dict(id='COV-E02',severity='coverage_addendum',path='knowledge_bot/permission_context.py',
            finding='Not in the initial domain module lists.923d9663 adds daily_signal_not_confirmed hard veto if entry_report waits for D1 or explicitly lacks confirmedD1.',
            disposition='Covered here as necessary propagation of author closedD1 requirement to legacy final permission layer.',related_rules=['entries/E01_daily_permission']),
        dict(id='COV-E03',severity='historical_research_scope',path='knowledge_bot/build_scenario_calibration_report.py',
            finding='20-day descriptive outcome classifier uses0.1ATR sweep and two closes beyond0.25ATR. These are outcome/proxy conventions, not current authored H1entry, close-confirmation or30h expiry rules.',
            disposition='Historical calibration only; do not import its classification as verified trade profits or source rules.'),
        dict(id='COV-E04',severity='historical_provenance_gap',path='knowledge_bot/shadow_breakout_tracker.py',
            finding='Docstring cites frozen commit541d2e7, absent from all11available commitobjects. Code imports mutable study_symbol and SpecParams without hash pinning; a startdate alone does not prove frozen forward methodology.',
            disposition='Do not describe this historical shadow run as independently verified immutable forward. No change to currenttrainingwrapper or portfolio.'),
        dict(id='COV-E05',severity='historical_descriptive_scope',paths=['knowledge_bot/ohlc_situation_adapter.py','knowledge_bot/outcome_descriptor.py'],
            finding='These accept supplied direction/entry/stop/target and describe oneOHLCwindow; outcome_descriptor reports same-bar stop/target asambiguous. They do not select new methodology or replace portfolio stopfirst convention.',
            disposition='Covered as descriptive legacy adapters; no newlychanged tradingrule found in availablehistory.'),
        dict(id='COV-E06',severity='historical_advisory_scope',path='knowledge_bot/scenario_checklist.py',
            finding='Static checklist asks for minimum3R/better4R, consistent with old knowledge workflow. User separately requested experimental2Rcomparison; checklist text is not proof2Rwas forbidden by latest user.',
            disposition='Keep currentexperiment authority separate from historical advice. Named missingrulebook cards remain secondary references.'),
        dict(id='COV-E07',severity='already_covered',paths=['knowledge_bot/analyze_breakout_by_trend.py','knowledge_bot/analyze_chart_native.py'],
            finding='Both are already in direction audit CODE_NAMES/rule_register. First uses synthetic0.25ATRentry/0.5ATRstop/3R/20barstudy, second pseudoOHLC and0.30ATR pixel-level matching.',
            disposition='No duplicate gap: numerical hypotheses were already labelled historical research; neither is latest author entry model.'),
    ]
    source=(AUDIT/'build_inventory.py').read_text(encoding='utf-8')
    if 'original_direction=pc.get' in source or 'original_entry_label_source=pc.get' in source:
        findings.append(dict(id='COV-E08',severity='metadata_naming',path='build_inventory.py',
            finding='original_direction/original_entry_label_source are populated from prepared cases with author corrections, not untouched original annotations.',
            disposition='Rename to prepared_direction/prepared_entry_label_source, or clarify meaning. No lostcase or hasherror; no tradingbehavior impact.'))
    merges=[r['commit']for r in history['commits']if len(r['parents'])>1]
    report=dict(schema='independent_aggregate_audit_coverage_review_v1',
        checks=dict(all_commit_objects_in_inventory=True,commit_count=len(commit_objects),all409_ids_exactly_once=True,
            prepared404_and_exact5exclusions=True,all_annotations_present=True,all_recorded_images_verified=True,
            all1951_path_blob_records_consistent=not mismatches,path_blob_version_count=len(versions),merge_commits=merges,
            no_missing_merge_diff_in_current_history=not merges,
            method='Independent cat-file inventory and ls-tree for everycommit; domaininventory union and actuallegacydiff inspection.'),
        additional_module_coverage=additional,findings=findings,
        primary_secondary_separation=dict(entries_primary_sources_now_only_read_transcripts=True,entries_catalog_items_moved_to_secondary_catalog_sources=True,
            E01_primary_authority='Saved explicit author closedD1 requirement in user_scope; catalog summary is navigation only.'),
        scope='Concrete omitted methodology changes and historical research semantics only; UI/network/storage implementations not audited here.',
        script_sha256=sha(Path(__file__)),reviewed_root_script_sha256=sha(AUDIT/'build_inventory.py'))
    (OUT/'independent_coverage_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'checks':report['checks'],'findings':len(findings)},ensure_ascii=True))

if __name__=='__main__':main()
