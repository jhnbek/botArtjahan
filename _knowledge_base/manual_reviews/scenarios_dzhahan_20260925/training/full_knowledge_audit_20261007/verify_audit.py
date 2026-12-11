"""Verify audit citations and preservation independently of the inventory writers."""
import ast
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'.git').is_dir())
T = OUT.parent


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    errors, refs, lines = [], {}, set()

    def check(path, expected):
        p = ROOT/path
        if not p.is_file():
            errors.append('missing_source: '+path)
        elif sha(p) != expected:
            errors.append('source_hash: '+path)
        refs[path] = expected

    def visit(node):
        if isinstance(node, dict):
            path = node.get('path')
            digest = node.get('sha256')
            if isinstance(path,str) and isinstance(digest,str) and len(digest)==64:
                check(path,digest)
                p = ROOT/path
                if p.is_file() and p.suffix in {'.md','.py','.json','.jsonl','.txt'}:
                    content = p.read_text(encoding='utf-8')
                    source_lines = content.splitlines()
                    entries = node.get('excerpts',[]) + node.get('hits',[])
                    if 'matched_text' in node:
                        entries = entries+[node]
                    for item in entries:
                        text = item.get('quote_exact_file_text',item.get('text',item.get('matched_text')))
                        line = item.get('line')
                        if isinstance(line,int) and isinstance(text,str):
                            if not 0 < line <= len(source_lines) or text.strip() not in source_lines[line-1].strip():
                                errors.append(f'citation_line: {path}:{line}')
                            lines.add((path,line))
                    excerpt = node.get('excerpt')
                    if isinstance(excerpt,str) and excerpt.strip() not in content:
                        errors.append('citation_excerpt: '+path)
            for item in node.values():
                visit(item)
        elif isinstance(node,list):
            for item in node:
                visit(item)

    for relative in ['levels/rule_registry.json','levels/primary_evidence.json','levels/findings.json',
                     'entries/primary_evidence.json','direction/rule_register.json','direction/primary_evidence.json']:
        visit(read(OUT/relative))
    for path, item in read(OUT/'entries/report.json')['source_hashes'].items():
        if item.get('exists'):
            check(path,item['sha256'])
    for path, digest in read(OUT/'direction/verification.json')['source_sha256'].items():
        check(path,digest)
    old = read(OUT/'source_checkpoint/TRAINING_STATE.json')
    for path,digest in old['artifacts_sha256'].items():
        actual = OUT/'source_checkpoint'/path if path=='NEXT_MODEL_TASKS.json' else T/path
        if not actual.is_file() or sha(actual)!=digest:
            errors.append('prior_artifact_changed: '+path)
    for path,digest in old['latest_continuation_code_sha256'].items():
        check(path,digest)
    cases = read(OUT/'all_409_cases.json')
    if sorted(x['scenario_id'] for x in cases)!=list(range(1,410)):
        errors.append('case_coverage')
    if sum(x['prepared'] for x in cases)!=404:
        errors.append('prepared_coverage')
    entry_cases = read(OUT/'entries/all_409_case_coverage.json')
    if isinstance(entry_cases,dict):
        entry_cases = entry_cases.get('cases',entry_cases.get('rows',[]))
    if sorted(x['scenario_id'] for x in entry_cases)!=list(range(1,410)):
        errors.append('entry_case_coverage')
    py_files = []
    for p in OUT.rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
        py_files.append(p.relative_to(OUT).as_posix())
    result = dict(utc=datetime.now(timezone.utc).isoformat(), valid=not errors, errors=errors,
                  checked_current_source_files=len(refs), checked_citation_lines=len(lines),
                  previous_artifacts_preserved=len(old['artifacts_sha256']),
                  previous_code_preserved=len(old['latest_continuation_code_sha256']),
                  source_cases=len(cases), prepared_cases=sum(x['prepared'] for x in cases),
                  audit_python_files_parsed=py_files, source_sha256=refs,
                  script_sha256=sha(Path(__file__)),
                  scope='Source integrity and exact citation verification; not a fresh simulation of every trading rule.')
    (OUT/'audit_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in {'source_sha256','audit_python_files_parsed'}},ensure_ascii=True))
    assert not errors,errors


if __name__=='__main__':
    main()
