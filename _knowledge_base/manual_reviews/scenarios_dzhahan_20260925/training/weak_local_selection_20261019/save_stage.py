"""Record the rejected experiment and questions without changing the active algorithm."""
import argparse
from datetime import datetime, timezone
import json
from prepare_review import OUT, ROOT, T, BASE, read, write, sha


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
    checks = {}
    def check(name, condition):
        checks[name] = bool(condition)
        assert condition, name
    def verify_sources(name, report, key):
        bindings = report[key]
        check(name, bool(bindings) and all(sha(ROOT / p) == h for p, h in bindings.items()))
    source = read(OUT / 'source_review.json')
    check('source_review_passed', source['all_checks_passed'])
    verify_sources('source_bindings', source, 'source_bindings')
    experiment = read(OUT / 'experiment.json')
    check('experiment_technical_checks', experiment['all_technical_checks_passed'])
    verify_sources('experiment_sources', experiment, 'source_hashes')
    provenance = read(OUT / 'experiment_provenance.json')
    check('provenance_checks', provenance['all_checks_passed'])
    verify_sources('provenance_sources', provenance, 'source_hashes')
    review = read(OUT / 'independent_review.json')
    check('independent_review_passed', review['all_checks_passed'])
    verify_sources('independent_review_sources', review, 'source_hashes')
    check('known_unresolved_result_not_masked', 83774.3 in experiment['selected_removed']
          and 83755.3 in experiment['selected_added'] and 85211.1 not in experiment['selected_added'])
    runtime = read(OUT / 'runtime_before.json')
    check('runtime_191_unchanged', len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items()))
    old_manifest = read(BASE / 'artifact_manifest.json')
    base_prefix = BASE.relative_to(ROOT).as_posix()
    active_bindings = {p:h for p,h in old_manifest.items()
                       if p.startswith(base_prefix + '/candidate/') or p.startswith(base_prefix + '/result/')}
    check('active_candidate_and_result_unchanged', bool(active_bindings) and
          all(sha(ROOT / p) == h for p,h in active_bindings.items()))
    questions = read(OUT / 'questions.json')
    check('three_pending_two_new_questions', len(questions['pending']) == 3 and
          questions['new_questions_sent'] == 2 and all(q.get('answer') is None for q in questions['pending']))
    check('previous_answers_retained', questions['resolved'] == read(BASE / 'questions.json')['resolved'])
    states = {}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        check(name + '_preflight', sha(T / name) == sha(OUT / 'source_checkpoint' / name))
        state = read(T / name)
        check(name + '_active_candidate', state['current_level_research_candidate'] == BASE.name + '/candidate')
        check(name + '_active_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        states[name] = state
    for name in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(name + '_preflight', sha(ROOT / name) == sha(OUT / 'source_checkpoint' / name))
    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с weak_local_selection_20261019/README.md. Проверенный опыт слабого '
        'локального происхождения отвергнут: он удаляет 83 774,3/6 апреля, но выбирает '
        '83 755,3/1 декабря, используя прежнюю позднюю реакцию; 85 211,1 не возвращается. '
        'Также меняет 104 203,9 на 104 211,6 и 68 839 на 68 841,7. Это не улучшение качества. '
        'Старые 10 ограничений и 90 025 сохраняются, но такого контроля недостаточно для включения. '
        'proposal и experiment_before_existing_channel не активировать. Действующий кандидат '
        'author_90025_review_20261019/candidate и рабочие 25 линий прежние, предпочтения v15 прежние, '
        'торговая модель LP_runtime_guard_20261014/model.json не заменена. '
        'В J16 автор уже скрывал роботную рабочую цену 83 755,3 (мало касаний/нет сильной реакции), '
        'но дата БСУ отсутствует: не придумывать точную отрицательную метку Dec1 или вечный blacklist. '
        'Все три новые экспериментальные линии используют реакции от вытесненных соседей; '
        'сохранять проверку принадлежности реакции при последующих изменениях. '
        'Два новых вопроса отправлены: пригодность High5Apr2025/84 244 и принадлежность '
        'реакции Low1Dec2025/83 755,3 к старой 83 774,3 или авторской границе 85 211. '
        'Ответов пока нет; прежний High13Apr2025/86 099 также остаётся pending, не повторять. '
        'Актуальный список questions.json. Отказ Apr6 и подтверждения 85 211/90 025 уже объяснены. '
        'После ответа уточнить общую роль позднего контакта; не запрещать все зеркала/чужие ЛП, '
        'не считать геометрию цены внутри канала доказательством нахождения всего бара в распиле. '
        'Проверять предысторию до локального окна и даты знания подтверждений. Общая задача не завершена.'
    )
    marker = 'Актуальное продолжение BTC, 19 октября 2026: weak_local_selection_20261019.'
    agents = ROOT / 'AGENTS.md'
    title, body = agents.read_text(encoding='utf-8-sig').split('\n', 1)
    agents.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' + body.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    handoff.write_text(marker + '\n' + next_action + '\n\n' + handoff.read_text(encoding='utf-8-sig'), encoding='utf-8')
    progress = dict(
        id='BTC_weak_local_reanchoring_diagnosis_20261019', status='experiment_rejected_event_attribution_pending',
        updated_utc=now, report=OUT.name + '/README.md', experiment=OUT.name + '/experiment.json',
        provenance=OUT.name + '/experiment_provenance.json', source_review=OUT.name + '/source_review.json',
        independent_review=OUT.name + '/independent_review.json', questions=OUT.name + '/questions.json',
        candidate_changed=False, preferences_changed=False, model_retrained=False, production_promoted=False,
        Apr6_negative_working_target_passed_in_active_candidate=False, manual90025_target_passed=True,
        experimental_selected_added=experiment['selected_added'],
        experimental_selected_removed=experiment['selected_removed'], overall_goal_complete=False,
    )
    for name, state in states.items():
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_author_bar_review=OUT.name + '/README.md',
            current_level_author_bar_questions=OUT.name + '/questions.json',
            latest_BTC_weak_local_progress=progress,
            current_pending_author_level_review=dict(status='three_questions_pending',
                questions=OUT.name + '/questions.json', pending_ids=[q['id'] for q in questions['pending']],
                resolved_ids=[q['id'] for q in questions['resolved']], independent_work_can_continue=True),
            previous_state_archive_before_weak_local=OUT.name + '/source_checkpoint/' + name,
            current_standing_instructions_sha256=sha(agents), current_handoff_sha256=sha(handoff))
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions', [])
                                                    if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / name).write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    write('verification.json', dict(saved_utc=now, checks=checks,
        publication_integrity_passed=all(checks.values()), experiment_promoted=False,
        active_candidate_changed=False, model_changed=False, overall_goal_complete=False))
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json'
             and '__pycache__' not in p.parts]
    paths += [agents, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print({'integrity_checks':len(checks), 'artifact_bindings':len(paths),
           'candidate_changed':False, 'experiment_promoted':False, 'pending_questions':3})


if __name__ == '__main__':
    main()
