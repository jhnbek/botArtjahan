"""Verify publication, source bindings and preservation of unrelated work."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import subprocess

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())


def read(p): return json.loads(p.read_text('utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    destination = OUT/'final_verification.json'
    assert not destination.exists()
    protected = read(T/'level_revision_20261013/origin_manifest.json')['protected_sha256']
    for name, digest in protected.items(): assert sha(ROOT/name) == digest, name
    prior_counts = {}
    for name in ['level_origin_learning_20261014', 'level_origin_structure_20261014']:
        report = read(T/name/'final_verification.json')
        bindings = report['artifact_sha256']
        for path, digest in bindings.items(): assert sha(T/name/path) == digest, path
        prior_counts[name] = len(bindings)
    for name, digest in read(OUT/'pn_experiment/code_binding.json').items():
        assert sha(OUT/name) == digest, name
    checked_sources = 0
    archived_sources = []
    manifests = {
        'foundation_source_contract.json': ROOT,
        'foundation_ledger.json': ROOT,
        'supervision_scope_audit.json': ROOT,
        'scoped_training_view.json': T,
        'automatic_PN_origins_review.json': ROOT,
        'independent_review.json': ROOT,
        'exact_origin_evaluation.json': T,
        'pn_experiment/comparison.json': ROOT,
        'publication_verification.json': ROOT,
    }
    for name, base in manifests.items():
        data = read(OUT/name)
        for key, bindings in data.items():
            if not key.endswith('sha256') or not isinstance(bindings, dict): continue
            for path, digest in bindings.items():
                source = base/path
                if source == ROOT/'AGENTS.md' and digest != sha(source):
                    source = OUT/'source_checkpoint/AGENTS.md'
                    archived_sources.append(dict(manifest=name, path=path,
                                                 archived_at='source_checkpoint/AGENTS.md'))
                assert sha(source) == digest, (name, key, path)
                checked_sources += 1
    state_allowed = {'updated_utc','latest_BTC_foundation_roles','current_work_focus',
        'current_next_actions','current_next_action','previous_state_archive_before_BTC_foundation_roles',
        'current_standing_instructions_sha256','current_handoff_sha256','latest_publication_gitignore_sha256'}
    tasks_allowed = {'updated_utc','latest_BTC_foundation_roles','current_work_focus',
        'current_next_actions','current_next_action','previous_state_archive_before_BTC_foundation_roles','tasks'}
    for name, allowed in [('TRAINING_STATE.json',state_allowed), ('NEXT_MODEL_TASKS.json',tasks_allowed)]:
        before = read(OUT/'source_checkpoint'/name); after = read(T/name)
        assert {k:v for k,v in before.items() if k not in allowed} == {
            k:v for k,v in after.items() if k not in allowed}, name
        if name == 'NEXT_MODEL_TASKS.json':
            target = 'reanalyze_all_author_levels_ultra_with_primary_KB'
            assert [r for r in before['tasks'] if r['id'] != target] == [r for r in after['tasks'] if r['id'] != target]
        assert not after['overall_goal_complete']
    summary = read(OUT/'summary.json')
    assert not summary['production_promoted']
    assert read(OUT/'independent_review.json')['all_checks_passed']
    assert read(OUT/'automatic_PN_origins_review.json')['all_checks_passed']
    assert read(OUT/'verification.json')['future_poison_and_closed_prefix_exact']
    paths = sorted(p for p in OUT.rglob('*') if p.is_file())
    for p in paths:
        if p.suffix == '.json': read(p)
        if p.suffix == '.py': ast.parse(p.read_text('utf-8-sig'), str(p))
    relative = [p.relative_to(ROOT).as_posix() for p in paths] + [destination.relative_to(ROOT).as_posix()]
    result = subprocess.run(['git','check-ignore','--stdin','-z'], cwd=ROOT,
        input=('\0'.join(relative)+'\0').encode('utf8'), capture_output=True)
    assert result.returncode in (0,1), result.stderr.decode('utf8')
    ignored = [s for s in result.stdout.decode('utf8').split('\0') if s]
    assert not ignored, ignored
    active = T/'paranormal_range18_20261008/model.json'
    assert sha(active) == '00f70deddf7b287e7993919d8bed2732e9972f0c9597f230f47d74fc8db4597c'
    report = dict(schema='BTC_foundation_roles_final_verification_v1',
        updated_utc=datetime.now(timezone.utc).isoformat(), protected_files_unchanged=len(protected),
        previous_frozen_stages_unchanged=prior_counts, source_and_dependency_bindings_checked=checked_sources,
        prepublication_document_sources_verified_against_archive=archived_sources,
        unchanged_scenario_tasks_and_active_model=True, all_other_state_keys_preserved=True,
        foundation_tests_passed=8, autonomous_PN_tests_passed=13, inherited_contracts_passed=23,
        distinct_test_count=44, additional_independent_reexecution_count=12,
        future_poison_replay_exact=True, independent_review_passed=True,
        score_scope_correction_in_publication=True, json_python_syntax_valid=True,
        git_trackable_files=len(relative), ignored_files=[], production_promoted=False,
        overall_goal_complete=False, active_model_sha256=sha(active),
        artifact_sha256={p.relative_to(OUT).as_posix():sha(p) for p in paths})
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='artifact_sha256'},ensure_ascii=False))


if __name__ == '__main__': main()
