"""Validate evaluator integrity; passing tests do not approve an experiment."""
from pathlib import Path
import ast
import hashlib
import json
import subprocess
import sys
from snapshot_evaluator import evaluate,load_registry

OUT=Path(__file__).resolve().parent;T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')

def main():
    if (OUT/'verification.json').exists():raise FileExistsError('Frozen verification exists')
    command=[sys.executable,'-B',str(OUT/'test_snapshot_evaluator.py')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'tests.log').write_text(completed.stdout+completed.stderr,'utf-8')
    if completed.returncode:raise ValueError('evaluation_tests_failed')
    assert 'Ran 20 tests' in completed.stderr
    registry=load_registry()
    baseline=T/'btc_levels_resume_20261009/candidate/PN_snapshot.json'
    equal=evaluate(read(baseline),read(baseline),registry=registry)
    assert equal['all_candidate_changes']==[] and equal['critical_review_findings']==[]
    write(OUT/'baseline_identity_check.json',dict(schema='evaluation_identity_control_v1',all_checks_passed=True,
        source_sha256={baseline.relative_to(ROOT).as_posix():sha(baseline)},
        same_snapshot_no_changes=True,same_snapshot_no_new_critical_findings=True,summary=equal['before']['summary']))
    # Evaluation must remain a consumer of completed snapshots.
    detector_imports=[]
    for name in ('build_registry.py','snapshot_evaluator.py','run_evaluation.py'):
        for node in ast.walk(ast.parse((OUT/name).read_text('utf-8'))):
            if isinstance(node,ast.ImportFrom) and (node.module or '').startswith(('knowledge_bot','candidate')):detector_imports.append(name)
            if isinstance(node,ast.Import) and any(n.name.startswith(('knowledge_bot','candidate')) for n in node.names):detector_imports.append(name)
    assert not detector_imports
    # Resolve the initial A report's evaluator bytes by its preserved code copy.
    initial=read(OUT/'comparisonA.json')
    old_evaluator=OUT/'source_archive/snapshot_evaluator_A.py'
    expected=initial['code_sha256'][(OUT/'snapshot_evaluator.py').relative_to(ROOT).as_posix()]
    assert sha(old_evaluator)==expected
    reports=[]
    for name in ('comparisonA_final.json','comparisonB.json'):
        path=OUT/name
        if not path.exists():continue
        report=read(path)
        for source,digest in report['source_sha256'].items():assert sha(ROOT/source)==digest,source
        for source,digest in report['code_sha256'].items():assert sha(ROOT/source)==digest,source
        reports.append(dict(path=name,sha256=sha(path),critical_review_count=report['critical_review_count'],
            critical_ids=[r['id'] for r in report['critical_review_findings']],
            type_scope_findings=report['supplemental_type_scoped_findings_count'],
            experiment_approved=False))
    write(OUT/'verification.json',dict(schema='BTC_origin_evaluator_verification_v1',all_checks_passed=True,
        verification_scope='Registry/evaluator correctness and provenance, not approval of algorithm changes',
        tests=dict(command=command,passed=20,exit_code=completed.returncode,log='tests.log',log_sha256=sha(OUT/'tests.log')),
        registry_counts=registry['counts'],registry_inactive_count=registry['historical_inactive_count'],
        before_equals_after_control=True,detector_imports=[],labels_passed_to_detector=False,
        numerical_match_band_is_diagnostic_only=True,review_reports=reports,
        historical_A_code_resolution=dict(original_path=(OUT/'snapshot_evaluator.py').relative_to(ROOT).as_posix(),
            archived_path=old_evaluator.relative_to(ROOT).as_posix(),sha256=expected,
            revision_reason='Raw selection changes now exclude supplementary contact coverage fields; no detector/data modification.'),
        source_sha256=registry['source_sha256'],
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*.py')},
        artifacts_sha256={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.suffix!='.py' and p.name!='verification.json'},
        active_runtime_or_state_modified=False))
    print(json.dumps(dict(all_checks_passed=True,tests_passed=20,verification_sha256=sha(OUT/'verification.json'),reports=[r['path'] for r in reports])))

if __name__=='__main__':main()
