"""Validate the completed audit/proof work without activating its prototype."""
from common import OUT, BASE, ROOT, read, save, sha, rel, assert_bindings


def main():
    reports = ['source_review/report.json', 'mechanism_review/report.json',
               'independent_review/report.json', 'coverage_verification.json', 'chop_trace.json']
    checks = {}
    bindings = {}
    for name in reports:
        path = OUT/name
        report = read(path)
        checks[name+'_passes'] = report['all_checks_passed']
        assert_bindings(report['source_hashes'])
        bindings[rel(path)] = sha(path)
    for name in ['historical_coverage.json', 'knowledge_alignment.json',
                 'combined_author_evaluation.json', 'author_reviewed_working_targets.json',
                 'task_reconciliation.json']:
        path = OUT/name
        assert_bindings(read(path)['source_hashes'])
        bindings[rel(path)] = sha(path)
    base_sources = {p.relative_to(BASE/'candidate').as_posix():sha(p)
                    for p in (BASE/'candidate').rglob('*.py')}
    trial_sources = {p.relative_to(OUT/'candidate').as_posix():sha(p)
                     for p in (OUT/'candidate').rglob('*.py')}
    additions = set(trial_sources)-set(base_sources)
    checks['only_one_unwired_module_added'] = additions == {'engine/delayed_limit_group.py'}
    checks['all_existing_candidate_files_exact'] = all(trial_sources.get(p)==s for p,s in base_sources.items())
    checks['no_prototype_import_hook'] = all('delayed_limit_group' not in (OUT/'candidate'/p).read_text(encoding='utf-8')
        for p in base_sources)
    proof = read(OUT/'mechanism_review/report.json')
    checks['prototype_not_wired_or_selected'] = not proof['wired'] and not proof['selector_replayed']
    checks['source_area_not_unique_author_BSU'] = not proof['actual']['author_fixed_BSU_claimed']
    coverage = read(OUT/'historical_coverage.json')
    combined = read(OUT/'combined_author_evaluation.json')
    checks['missing_area_prevents_all_source_success'] = (coverage['missing_area_ids']==['M08']
        and combined['v38_passes_all_author_constraints'] is True
        and combined['passes_all_author_constraints'] is False)
    view = read(OUT/'author_reviewed_working_targets.json')
    checks['manual_context_and_pending_area_distinct'] = (len(view['targets'])==18
        and [r['id'] for r in view['pending_author_areas']]==['M08']
        and not view['pending_author_areas'][0]['native_selected'])
    checks['no_repeated_author_questions'] = read(OUT/'questions.json')['pending']==[]
    for name in ['protected_inputs.json', 'runtime_before.json']:
        assert_bindings(read(OUT/name))
        checks[name+'_unchanged'] = True
    for p in [OUT/'verify_stage.py', OUT/'common.py', OUT/'questions.json']:
        bindings[rel(p)] = sha(p)
    for p in (OUT/'candidate').rglob('*.py'):
        bindings[rel(p)] = sha(p)
    save(OUT/'verification.json', dict(all_checks_passed=all(checks.values()), checks=checks,
        source_hashes=bindings, active_candidate_changed=False,
        coverage_failure_expected=True, missing_area_ids=['M08'], prototype_only=True,
        implementation_goal_complete=False, runtime_unchanged_file_count=len(read(OUT/'runtime_before.json'))))
    print({'all_checks_passed':all(checks.values()), 'failed':[k for k,v in checks.items() if not v],
           'coverage_failure_expected':'M08', 'active_candidate_changed':False})


if __name__ == '__main__':
    main()
