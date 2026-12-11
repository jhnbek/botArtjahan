"""Read-only history, source and case coverage audit; writes only this stage."""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / '.git').is_dir())
T = OUT.parent
C = T.parent
sys.path.insert(0, str(ROOT))


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', '-c', f'safe.directory={ROOT.as_posix()}', *args], cwd=ROOT).decode('utf-8')


def relevant(path):
    return (path.startswith(('knowledge_bot/', 'tests/', '_knowledge_base/', 'handoff_archive/'))
            or path.endswith(('.md', '.json', '.yaml', '.yml')) and '/' not in path)


def history():
    commits = [line.split()[0] for line in git('cat-file', '--batch-all-objects',
              '--batch-check=%(objectname) %(objecttype)').splitlines() if line.endswith(' commit')]
    reachable = set(git('rev-list', '--all').splitlines())
    reflog = set(git('rev-list', '--all', '--reflog').splitlines())
    rows, changes = [], []
    unique = {}
    for commit in commits:
        meta = git('show', '-s', '--format=%H%x00%P%x00%aI%x00%s', commit).strip().split('\0')
        paths = git('diff-tree', '--root', '-r', '--no-commit-id', '--name-status', '--no-renames', '-z', commit).split('\0')
        pairs = list(zip(paths[0::2], paths[1::2]))
        current_changes = [dict(commit=commit, status=s, path=p, methodology_related=relevant(p)) for s, p in pairs]
        changes.extend(current_changes)
        tree = git('ls-tree', '-r', '-z', commit).split('\0')
        rel_count = 0
        for item in tree:
            if not item:
                continue
            mode_kind_blob, path = item.split('\t', 1)
            mode, kind, blob = mode_kind_blob.split()
            if kind != 'blob' or not relevant(path):
                continue
            rel_count += 1
            key = (path, blob)
            unique.setdefault(key, dict(path=path, blob=blob, commits=[]))['commits'].append(commit)
        rows.append(dict(commit=commit, parents=meta[1].split(), author_date=meta[2], subject=meta[3],
                         reachable_from_refs=commit in reachable, reachable_from_reflog=commit in reflog,
                         changed_files=len(pairs), methodology_changed_files=sum(x['methodology_related'] for x in current_changes),
                         methodology_tree_files=rel_count))
    rows.sort(key=lambda x: x['author_date'])
    refs = git('for-each-ref', '--format=%(refname) %(objectname)').splitlines()
    remote = read(OUT / 'remote_refs.json')
    remote_missing = [row for row in remote['refs'] if row['object'] not in commits]
    assert not remote_missing, remote_missing
    write('git_history.json', dict(utc=datetime.now(timezone.utc).isoformat(), shallow=git('rev-parse','--is-shallow-repository').strip(),
          local_refs=refs, remote_verification='remote_refs.json', commits=rows,
          available_commit_count=len(commits), reachable_commit_count=len(reachable),
          unique_methodology_path_blob_versions=len(unique),
          scope_limit='Only objects available locally or in currently advertised origin refs. Deleted remote history not present here cannot be reconstructed.'))
    write('historical_source_versions.json', list(unique.values()))
    with (OUT / 'git_changes.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['commit', 'status', 'path', 'methodology_related'])
        writer.writeheader(); writer.writerows(changes)
    (OUT / 'working_tree_status.txt').write_text(git('status', '--short', '--untracked-files=all'), encoding='utf-8')
    return dict(commits=len(commits), reachable=len(reachable), file_changes=len(changes), unique_methodology_versions=len(unique))


def stages():
    manual = C.parent
    rows = []
    folders = [(p, 'levels_manual_review') for p in manual.iterdir() if p.is_dir() and p != C]
    folders += [(p, 'training_or_data_stage') for p in T.iterdir() if p.is_dir() and p != OUT]
    for folder, category in sorted(folders):
        files = sorted(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        documents = [p for p in files if p.suffix in {'.md', '.txt'} or ('author' in p.name or 'rule' in p.name or 'method' in p.name) and p.suffix in {'.json', '.jsonl'}]
        rows.append(dict(path=folder.relative_to(ROOT).as_posix(), category=category, files=len(files),
                         extensions=dict(Counter(p.suffix for p in files)),
                         rule_documents=[dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(p)) for p in documents],
                         review_status='Inventory; substantive findings in levels/, entries/ and direction/.'))
    write('stage_inventory.json', rows)
    return dict(level_stages=sum(x['category']=='levels_manual_review' for x in rows), training_and_data_stages=sum(x['category']=='training_or_data_stage' for x in rows), rule_documents=sum(len(x['rule_documents']) for x in rows))


def cases():
    from knowledge_bot.train_market_scenario_models import load_prepared_cases
    prepared, preparation, provenance = load_prepared_cases(C)
    mapping = {x['scenario_id']: x for x in prepared}
    annotations = {x['scenario_id']: x for x in [json.loads(line) for line in (C/'visual_analysis/scenario_analysis.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]}
    manifest = read(C/'manifest.json')
    rows = []
    errors = []
    for case in manifest['scenarios']:
        sid = case['scenario_id']
        images = []
        for tf, records in case['timeframes'].items():
            for record in records:
                p = C/record['relative_path']
                ok = p.is_file() and p.stat().st_size == record['bytes'] and sha(p) == record['sha256']
                if not ok:
                    errors.append(record['relative_path'])
                images.append(dict(timeframe=tf, path=p.relative_to(ROOT).as_posix(), sha256=record['sha256'], verified=ok))
        pc = mapping.get(sid)
        rows.append(dict(scenario_id=sid, images=images, pair_status=case['pair_status'],
                         annotation_present=sid in annotations, prepared=pc is not None,
                         partition=pc.get('split') if pc else None, group=pc.get('group') if pc else None,
                         prepared_direction=pc.get('direction') if pc else None,
                         prepared_entry_label_source=pc.get('entry_label_source') if pc else None,
                         excluded_by_saved_author_contract=sid in preparation['user_skipped'],
                         per_case_scope='Original bytes and prepared provenance verified; rule-family review is not a new manual visual reread of every bar.'))
    assert len(rows)==409 and len(mapping)==404 and not errors
    write('all_409_cases.json', rows)
    write('prepared_provenance_verification.json', dict(valid=True, cases=len(prepared), excluded=sorted(set(x['scenario_id'] for x in rows)-set(mapping)), images=sum(len(x['images']) for x in rows), image_errors=errors, provenance=provenance))
    return dict(original_cases=len(rows), prepared_cases=len(prepared), original_images_verified=sum(len(x['images']) for x in rows), exclusions=sorted(set(x['scenario_id'] for x in rows)-set(mapping)))


def knowledge():
    from knowledge_core.db import canonical_json
    from knowledge_bot.knowledge_base import KnowledgeBase
    kb = KnowledgeBase()
    active = kb.status()
    source = ROOT/'knowledge'
    manifest, packed = read(source/'manifest.json'), read(source/'packed-manifest.json')
    fingerprint = hashlib.sha256(canonical_json([manifest, packed]).encode('utf-8')).hexdigest()
    errors = []
    total = 0
    for path, item in manifest['files'].items():
        if path == 'knowledge.sqlite':
            continue  # Published bytes are compressed; SQLite backup can alter header counters.
        p = source/path
        total += item['byte_size']
        if not p.is_file() or p.stat().st_size != item['byte_size'] or sha(p)!=item['sha256']:
            errors.append(path)
    gz = packed['database']
    p = source/gz['path']
    packed_ok = p.stat().st_size==gz['byte_size'] and sha(p)==gz['sha256']
    db_expected = manifest['files']['knowledge.sqlite']
    snapshot = Path(active['dataset'])/'knowledge.sqlite'
    db_digest = hashlib.sha256()
    db_size = 0
    db_diff_positions = []
    with gzip.open(p, 'rb') as published, snapshot.open('rb') as cached:
        while block := published.read(1024*1024):
            db_digest.update(block)
            other = cached.read(len(block))
            if other != block:
                db_diff_positions.extend(db_size+i for i,(a,b) in enumerate(zip(block,other)) if a!=b)
            db_size += len(block)
    db_ok = db_digest.hexdigest()==db_expected['sha256'] and db_size==db_expected['byte_size']
    if not db_ok:
        errors.append('published knowledge.sqlite decompression')
    total += db_size
    snapshot_expected = read(snapshot.parent/'manifest.json')['files']['knowledge.sqlite']
    snapshot_ok = sha(snapshot)==snapshot_expected['sha256'] and snapshot.stat().st_size==snapshot_expected['byte_size']
    # export_core uses SQLite.backup. Record every difference, while requiring
    # all bytes beyond SQLite's 100-byte header to match the published database.
    # Validate schema/integrity independently; do not require identical backup bytes.
    snapshot_content_matches = snapshot.stat().st_size==db_size and all(pos < 100 for pos in db_diff_positions)
    lectures = sorted((source/'catalog/lectures').glob('*'))
    report = dict(active_source=active['source'], repository_source=str(source),
                  identical_manifest_fingerprint=active['fingerprint']==fingerprint,
                  repository_fingerprint=fingerprint, active_fingerprint=active['fingerprint'],
                  verified_files=len(manifest['files']), verified_bytes=total, errors=errors, packed_database_verified=packed_ok,
                  decompressed_published_database_verified=db_ok, active_database_own_manifest_verified=snapshot_ok,
                  active_database_byte_differences_from_published=db_diff_positions,
                  active_database_matches_after_100_byte_sqlite_header=snapshot_content_matches,
                  sqlite_backup_source='knowledge_core/transfer.py:150',
                  lecture_directories=len(lectures), primary_source_unit_files=len(list((source/'catalog/lectures').rglob('source_unit-*.md'))),
                  transcript_segment_files=len(list((source/'catalog/lectures').rglob('transcript_segment-*.md'))),
                  database_validation='active_knowledge_validation.json',
                  caveat='Matching bytes verify source identity, not correctness of every imported claim; existing unknown reviewer/date warnings remain.')
    write('knowledge_integrity.json', report)
    assert not errors and packed_ok and snapshot_ok and snapshot_content_matches and report['identical_manifest_fingerprint'], report
    return {k:report[k] for k in ['verified_files','lecture_directories','identical_manifest_fingerprint','errors']}


def main():
    summary = {}
    for name, fn in [('history',history),('stages',stages),('cases',cases),('knowledge',knowledge)]:
        summary[name] = fn()
        print(name, json.dumps(summary[name],ensure_ascii=True), flush=True)
    summary['script_sha256'] = sha(Path(__file__))
    write('inventory_verification.json', summary)


if __name__ == '__main__':
    main()
