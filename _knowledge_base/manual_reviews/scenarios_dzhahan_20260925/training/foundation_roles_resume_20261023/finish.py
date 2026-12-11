"""Save only an independently verified research continuation; preserve runtime."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'mirror_native_integration_20261023'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    required = [
        'current_role_evaluation/report.json', 'proposed_role_evaluation/report.json',
        'role_source_review/review.json', 'limit_inventory/report.json',
        'limit_source_review/review.json', 'limit_source_review/59081.json',
        'historical_reaction_trace.json', 'clock_experiment/report.json',
        'clock_review/review.json', 'public_full_clock/verification.json',
    ]
    checked = {}
    for name in required:
        report = read(OUT/name)
        assert report.get('all_checks_passed') is True, name
        for source, digest in report.get('source_hashes', {}).items():
            assert sha(ROOT/source) == digest, (name, source)
        checked[name] = sha(OUT/name)
    guards = {n: read(OUT/n) for n in ('runtime_before.json', 'active_inputs_before.json')}
    for name, bindings in guards.items():
        assert all(sha(ROOT/p) == h for p, h in bindings.items()), name
    assert len(guards['runtime_before.json']) == 191
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        current = ROOT/name if name.endswith('.md') else T/name
        assert sha(current) == sha(OUT/'source_checkpoint'/name), name
    public = read(OUT/'public_full_clock/verification.json')
    assert public['raw'] == 687 and public['working'] == 20
    evaluation = read(OUT/'clock_experiment/result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints'] is True
    write(OUT/'clock_experiment/result/legacy_author_evaluation.json', evaluation['legacy_evaluation'])
    progress = dict(
        id=OUT.name, updated_utc=datetime.now(timezone.utc).isoformat(),
        status='verified_historical_limit_reaction_clock_research_active',
        report=OUT.name+'/README.md', candidate=OUT.name+'/candidate_clock',
        result=OUT.name+'/clock_experiment/result', raw_count=687, working_count=20,
        current_role_evaluation=OUT.name+'/proposed_role_evaluation/report.json',
        inventory=OUT.name+'/limit_inventory/report.json',
        source_review=OUT.name+'/limit_source_review/review.json',
        verification=OUT.name+'/verification.json',
        role97963_current_native_gap_resolved=True,
        changed_raw_profile_prices=[59081.4],
        current59081_rejection='weak_channel_interior',
        all_other686_profiles_and_scores_unchanged=True,
        general_limit_group_integration_complete=False,
        earliest_historical_full_engine_availability_proved=False,
        production_promoted=False, model_retrained=False, profit_recomputed=False,
        pending_questions=0, overall_goal_complete=False)
    next_action = (
        'Продолжить с foundation_roles_resume_20261023/README.md. Исследовательский кандидат '
        'candidate_clock, результат clock_experiment/result; 687 кандидатов и прежние20 рабочих '
        'уровней. Полный публичный расчёт701 закрытого D1 заново проверяет PN-контекст. '
        'Исправлено разделение фактического окончания реакции и позднего разрешения учёта '
        'подтверждённой лимитной группы; движение5–15июня по59081,4 не теряется, но доступность '
        'не раньше закрытия24июня. Балл1,6293→3,8094, текущий отказ weak_channel_interior, '
        'а не spacing; остальные686 профилей/баллов неизменны. СобственныйЛП/распил, все текущие чужие ограничения и '
        'сравнение соседей сохранены. 97963,2 уже корректно имеет зеркало и излом: '
        '13ноября — историческая связь, не обычное касание. Этот вопрос закрыт для текущего '
        'среза; самый ранний полный исторический допуск не доказан. Группа71805 проверена '
        'повторно. Общий поиск новых лимитных групп ещё не подключён: сверить оставшийся '
        'отказ59081 с его сохранённой ролью слабого лимитного уровня, проверить поздний '
        'контакт62810, затем качество самостоятельных групп и остальных уровней/монет. '
        '94722,9/94749,9 сверять с точной областью старого отказаJ45, не переносить метку '
        'автоматически. Сильная одиночнаяБСУ не обязательна; PN/strong-arrival/held-side '
        'ограничения узкого foreign-limit helper не являются общим авторским определением. '
        'Численных правил близости/силы не добавляли. Вопросов к автору нет; прежние ответы '
        'не спрашивать повторно. Торговая модель/191runtime-файл прежние, доходность не '
        'пересчитана, общее обучение не завершено.'
    )
    marker = 'BTC, 23 октября 2026: foundation_roles_resume_20261023 — роли уровней и время учёта лимитной реакции.'
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
        path = ROOT/name
        text = path.read_text(encoding='utf-8-sig')
        assert marker not in text
        if name == 'AGENTS.md':
            title, body = text.split('\n', 1)
            text = title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:
            text = marker+'\n'+next_action+'\n\n'+text
        path.write_text(text, encoding='utf-8')
    ignore = ROOT/'.gitignore'
    rule = '!/'+OUT.relative_to(ROOT).as_posix()+'/**/*.py'
    text = ignore.read_text(encoding='utf-8')
    if rule not in text:
        ignore.write_text(text.rstrip()+'\n\n# Source-bound level roles and historical reaction clocks.\n'+rule+'\n', encoding='utf-8')
    write(OUT/'questions.json', dict(pending_count=0, pending=[], clarification_needed=False))
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        state = read(T/name)
        assert state['current_level_research_candidate'] == BASE.name+'/candidate'
        state.update(
            updated_utc=progress['updated_utc'], current_next_action=next_action,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=progress['result']+'/snapshot.json',
            current_level_working_selection=progress['result']+'/working_selection.json',
            current_level_author_evaluation=progress['result']+'/legacy_author_evaluation.json',
            current_level_combined_author_evaluation=progress['result']+'/author_evaluation.json',
            current_level_group_evaluation=OUT.name+'/proposed_role_evaluation/71805_source_group.json',
            current_level_source_typed_role_evaluation=progress['current_role_evaluation'],
            current_level_role_evaluator_arguments={
                '--snapshot': progress['result']+'/snapshot.json',
                '--preselection': progress['result']+'/preselection.json',
                '--working-evaluation': progress['result']+'/author_evaluation.json',
                '--output-dir': OUT.name+'/proposed_role_evaluation'},
            current_level_historical_mirror_research=OUT.name+'/proposed_role_evaluation/97963_source_typed_roles.json',
            current_level_foundation_routes_review=progress['inventory'],
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status=progress['status'],
            latest_level_foundation_roles_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions'] = [progress]+state.get('current_next_actions', [])
        diagnostic = 'author_97963_roles_20261015/evaluate_roles.py'
        evaluators = state.get('current_level_required_evaluators', [])
        state['current_level_required_evaluators'] = [e for e in evaluators if e != diagnostic]
        state['current_level_required_evaluators'].append(OUT.name+'/evaluate_known_roles.py')
        state['current_level_diagnostic_evaluators'] = [diagnostic]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action, latest_report=progress['report'], latest_research_progress=progress)
            elif task.get('id') == 'audit_independent_or_combined_level_foundations':
                task.update(status='in_progress_clock_fixed_general_limit_coverage_remaining',
                    latest_report=progress['report'], latest_inventory=progress['inventory'],
                    current_scope='Current97963 roles resolved; delayed limit-reaction clock corrected. General same-side group recovery and quality remain unproved.',
                    next_action='Review59081 residual quality rejection against its saved weaker-limit role, then existing62810 late contact; assess other independent groups against exact prior labels before general integration.')
        write(T/name, state)
    for p in OUT.rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
    checks = dict(all_required_reports_passed=True, all_bound_sources_current=True,
        protected_runtime_unchanged=all(sha(ROOT/p)==h for p,h in guards['runtime_before.json'].items()),
        previous_research_unchanged=all(sha(ROOT/p)==h for p,h in guards['active_inputs_before.json'].items()),
        states_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate'] for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        no_pending_author_question=True, all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json', dict(checks=checks, all_checks_passed=True,
        required_report_hashes=checked, protected_runtime_count=191,
        active_research_candidate=progress['candidate'], raw=687, working=20,
        production_promoted=False, overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json', {p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(json.dumps(dict(saved=True,raw=687,working=20,runtime_unchanged=True,overall_goal_complete=False)))


if __name__=='__main__':
    main()
