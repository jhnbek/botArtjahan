"""Publish the reviewed research outcome, preserving production and prior evidence."""
import argparse
from datetime import datetime, timezone
import json
from prepare_context import OUT, ROOT, T, BASE, read, write, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        bindings = read(OUT / 'artifact_manifest.json')
        runtime = read(OUT / 'runtime_before.json')
        assert all(sha(ROOT / p) == h for p, h in {**bindings, **runtime}.items())
        print({'artifacts': len(bindings), 'runtime': len(runtime), 'verified': True})
        return

    plan = read(OUT / 'publication_plan.json')
    checks = {}

    def check(name, condition):
        checks[name] = bool(condition)
        assert condition, name

    def source_report(filename, passed_field, bindings_field):
        report = read(OUT / filename)
        if passed_field:
            check(filename + ':passed', report[passed_field])
        bindings = report[bindings_field]
        check(filename + ':sources', bool(bindings) and all(sha(ROOT / p) == h for p, h in bindings.items()))
        return report

    source_report('author_alignment.json', 'all_checks_passed', 'source_bindings')
    source_report('full_history_context.json', 'all_checks_passed', 'source_hashes')
    source_report('limit_priority_review.json', 'all_checks_passed', 'source_hashes')
    for specification in plan['verified_reports']:
        source_report(**specification)
    runtime = read(OUT / 'runtime_before.json')
    check('runtime_191_unchanged', len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items()))
    old_bindings = read(BASE / 'artifact_manifest.json')
    prefix = BASE.relative_to(ROOT).as_posix()
    old_active = {p:h for p,h in old_bindings.items()
                  if p.startswith(prefix + '/candidate/') or p.startswith(prefix + '/result/')}
    check('previous_candidate_and_results_preserved', bool(old_active) and
          all(sha(ROOT / p) == h for p,h in old_active.items()))
    questions = read(OUT / 'questions.json')
    check('only_previous_Apr13_question_pending', [q['id'] for q in questions['pending']] ==
          ['BTC_86099_April13_origin_quality'])
    new_ids = {'BTC_84244_April5_origin_quality', 'BTC_Dec1_late_reaction_attribution'}
    answers = [q for q in questions['resolved'] if q['id'] in new_ids]
    check('two_new_answers_saved', len(answers) == 2 and all(q['status'] == 'answered' and
          q['answer'] == read(OUT / 'author_reply.json')['exact_user_answer'] for q in answers))
    check('no_repeated_questions', questions['new_questions_sent'] == 0)

    promoted = plan['research_candidate_promoted']
    check('production_not_promoted', plan['production_promoted'] is False)
    if promoted:
        independent = read(OUT / plan['independent_review'])
        check('independent_research_approval', independent['approved_for_research_candidate'] is True)
        evaluation = source_report('candidate_author_evaluation.json',
                                   'passes_all_author_constraints', 'source_bindings')
        for key in ['preselection', 'working_selection', 'snapshot']:
            target = T / plan[key]
            check('evaluated_path:' + key,
                  evaluation['source_bindings'].get(target.relative_to(ROOT).as_posix()) == sha(target))
        candidate_code = T / plan['candidate'] / 'engine/level_selection.py'
        check('reviewed_candidate_code', independent['source_hashes'].get(
              candidate_code.relative_to(ROOT).as_posix()) == sha(candidate_code))
        check('author_negative_controls_pass', all(v['negative_control_passed']
              for v in evaluation['negative_controls'].values()))
        check('role_annotations_not_mislabeled_as_evaluated',
              not evaluation['role_strength_annotations_evaluated'] and
              not evaluation['manual_limit_reaffirmation_evaluated_as_new_exact_BSU'])
        check('same_raw598_candidate_records', sha(T / plan['preselection']) ==
              sha(BASE / 'result/preselection.json'))
        check('separate_research_candidate_exists', (T / plan['candidate'] / 'engine/level_selection.py').is_file())
    states = {}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        check(name + ':preflight', sha(T / name) == sha(OUT / 'source_checkpoint' / name))
        state = read(T / name)
        check(name + ':production_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        check(name + ':prior_candidate', state['current_level_research_candidate'] == BASE.name + '/candidate')
        states[name] = state
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(name + ':preflight', sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name))

    now = datetime.now(timezone.utc).isoformat()
    next_action = plan['next_action']
    marker = 'Актуальное продолжение BTC, 19 октября 2026: confirmed_limit_strength_20261019.'
    agents = ROOT / 'AGENTS.md'
    title, body = agents.read_text(encoding='utf-8-sig').split('\n', 1)
    agents.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' + body.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(marker + '\n' + next_action + '\n\n' + handoff.read_text(encoding='utf-8-sig'), encoding='utf-8')
    progress = dict(id='BTC_confirmed_limit_strength_20261019', updated_utc=now,
        status=plan['status'], report=OUT.name + '/README.md',
        source_alignment=OUT.name + '/author_alignment.json',
        mechanism_report=OUT.name + '/' + plan['mechanism_report'],
        independent_review=OUT.name + '/' + plan['independent_review'],
        questions=OUT.name + '/questions.json', preferences_changed=True,
        research_candidate_changed=promoted, model_retrained=False,
        production_promoted=False, overall_goal_complete=False,
        candidate=plan['candidate'], working_selection=plan['working_selection'],
        selected_added=plan['selected_added'], selected_removed=plan['selected_removed'])
    for name, state in states.items():
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_preference_source=OUT.name + '/source_preferences_v16.json',
            current_level_author_bar_review=OUT.name + '/README.md',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            current_level_pending_author_question=OUT.name + '/questions.json',
            latest_BTC_confirmed_limit_progress=progress,
            current_pending_author_level_review=dict(status='previous_Apr13_question_pending',
                questions=OUT.name + '/questions.json', pending_ids=[q['id'] for q in questions['pending']],
                resolved_ids=[q['id'] for q in questions['resolved']], independent_work_can_continue=True),
            previous_state_archive_before_confirmed_limit=OUT.name + '/source_checkpoint/' + name,
            current_standing_instructions_sha256=sha(agents), current_handoff_sha256=sha(handoff))
        state['current_level_required_evaluators'] = [
            value for value in state.get('current_level_required_evaluators', [])
            if not value.endswith('/evaluate_working_targets.py')
        ] + [OUT.name + '/evaluate_working_targets.py']
        if promoted:
            state.update(current_level_research_candidate=plan['candidate'],
                current_level_experimental_candidate=plan['candidate'],
                current_level_working_selection=plan['working_selection'],
                current_level_origin_diagnostics=OUT.name + '/' + plan['mechanism_report'],
                current_level_author_evaluation=OUT.name + '/candidate_author_evaluation.json')
        else:
            state['current_level_author_evaluation'] = OUT.name + '/baseline_author_evaluation.json'
            state['current_level_unaccepted_candidate'] = plan['candidate']
            state['current_level_unaccepted_working_selection'] = plan['working_selection']
            state['current_level_unaccepted_evaluation'] = OUT.name + '/candidate_author_evaluation.json'
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions', [])
                                                    if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    write('verification.json', dict(saved_utc=now, checks=checks, publication_integrity_passed=all(checks.values()),
        research_candidate_promoted=promoted, production_promoted=False, model_retrained=False,
        overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json'
             and '__pycache__' not in p.parts]
    paths += [agents, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json', {p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print({'publication_checks': len(checks), 'artifacts': len(paths),
           'research_candidate_promoted': promoted, 'production_promoted': False, 'pending_questions': 1})


if __name__ == '__main__':
    main()
