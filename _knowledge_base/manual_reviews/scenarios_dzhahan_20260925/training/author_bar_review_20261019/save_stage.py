"""Save the reviewed comparison and pending questions, without model promotion."""
from datetime import datetime, timezone
import json
from prepare_review import OUT, T, ROOT, sha, write


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        if not value:
            raise AssertionError(name)

    april = read(OUT / 'april_question_context.json')
    winter = read(OUT / 'winter_stability/diagnostic.json')
    questions = read(OUT / 'questions.json')
    chart = read(OUT / 'charts/BTC_April6_vs_author85211.json')
    check('april_source_checks', all(april['checks'].values()))
    check('winter_bounded_checks', winter['all_checks_passed'])
    for name, bindings in [('april', april['source_bindings']),
                           ('winter', winter['source_hashes']),
                           ('runtime', read(OUT / 'runtime_before.json'))]:
        check(name + '_bindings_current', all(sha(ROOT / path) == digest
                                              for path, digest in bindings.items()))
    check('chart_bound_to_actual_image', chart['image_sha256'] ==
          sha(OUT / 'charts/BTC_April6_vs_author85211.png'))
    check('chart_market_source_current', sha(ROOT / chart['raw_source']) == chart['raw_sha256'])
    check('known_author_source_current', sha(ROOT / chart['journal_source']) == chart['journal_sha256'])
    check('new_question_answer_not_inferred', questions['questions'][0]['answer'] is None and
          questions['questions'][0]['status'] == 'asked_awaiting_author_reply')
    previous = questions['previous_pending_question']
    check('previous_question_preserved', sha(ROOT / previous['path']) == previous['sha256'])
    chain = april['baseline_selection_chain']
    check('exact_spacing_competitor_preserved',
          chain['exact_candle_candidate']['record']['stronger_price'] == 86099.0)
    states = {}
    for filename in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        source = T / filename
        check(filename + '_preflight', sha(source) == sha(OUT / 'source_checkpoint' / filename))
        state = read(source)
        check(filename + '_candidate', state['current_level_research_candidate'] ==
              'mirror_availability_20261016/candidate')
        check(filename + '_model', state['current_model'] == 'LP_runtime_guard_20261014/model.json')
        states[filename] = state
    for filename in ['AGENTS.md', 'TRAINING_HANDOFF.md']:
        check(filename + '_preflight', sha(ROOT / filename) == sha(OUT / 'source_checkpoint' / filename))

    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить BTC с author_bar_review_20261019/README.md. Пользователь попросил '
        'спрашивать причины непринятия баров робота. Отправлен новый вопрос по максимуму '
        '6 апреля 2025, 83 774,3, с графиком рядом с авторской линией 85 211,74. '
        'Ответ пока отсутствует; questions.json. Прежний вопрос по 86 099 от '
        '13 апреля также остаётся открытым, повторно не отправлялся. Объяснения '
        '85 211,74 по хвостам 24 ноября, 16 и 17 декабря уже сохранены в J107/J145, '
        'их не спрашивать заново. В текущем расчёте кандидат 85 211,1 от 24 ноября '
        'исключён из-за 86 099, а не 83 774,3. Ручная цена и подтверждающий бар не '
        'объявлены одним авторским БСУ; предпочтение между точными роботными опорами '
        'не выдумывать. После ответа связать причину с базой и проверить конкретное '
        'обобщение. Зимняя проверка установила переход канального признака ровно '
        'по Close 8 декабря 2025, 90 598: 17/30 против 18/30. Сдвиг январской '
        'границы на минус 2 доллара убирает балл в ограниченном контроле с прежними '
        'контактами. Это не новый допуск и не результат полного пересчёта. '
        'Более сильный собственный старт зимних опор не подтверждён. '
        'Исследовательский кандидат mirror_availability_20261016/candidate, '
        'предпочтения v13 и торговая модель прежние. Общая задача не завершена.'
    )
    marker = 'Актуальное продолжение BTC, 19 октября 2026: author_bar_review_20261019.'
    instructions = ROOT / 'AGENTS.md'
    old = instructions.read_text(encoding='utf-8-sig')
    title, rest = old.split('\n', 1)
    instructions.write_text(title + '\n\n' + marker + '\n' + next_action + '\n\n' +
                            rest.lstrip('\n'), encoding='utf-8')
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    old = handoff.read_text(encoding='utf-8-sig')
    handoff.write_text(marker + '\n' + next_action + '\n\n' + old, encoding='utf-8')
    progress = {
        'id': 'BTC_author_bar_comparison_20261019',
        'status': 'comparison_prepared_author_answer_pending',
        'updated_utc': now, 'report': OUT.name + '/README.md',
        'questions': OUT.name + '/questions.json',
        'winter_diagnostic': OUT.name + '/winter_stability/diagnostic.json',
        'new_questions_sent': 1, 'previous_unanswered_questions_retained': 1,
        'author_labels_changed': False, 'candidate_changed': False,
        'model_retrained': False, 'overall_goal_complete': False,
    }
    for filename, state in states.items():
        state.update(updated_utc=now, current_next_action=next_action,
                     current_level_author_bar_review=OUT.name + '/README.md',
                     current_level_author_bar_questions=OUT.name + '/questions.json',
                     latest_BTC_author_bar_comparison_progress=progress,
                     previous_state_archive_before_author_bar_review=OUT.name + '/source_checkpoint/' + filename,
                     current_standing_instructions_sha256=sha(instructions),
                     current_handoff_sha256=sha(handoff))
        state['current_next_actions'] = [progress] + [x for x in state.get('current_next_actions', [])
                                                      if x.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        (T / filename).write_text(json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
                                  encoding='utf-8')
    write('verification.json', {
        'saved_utc': now, 'checks': checks, 'all_checks_passed': all(checks.values()),
        'research_candidate_changed': False, 'trading_model_changed': False,
        'author_labels_changed': False, 'overall_goal_complete': False,
    })
    paths = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json'
             and '__pycache__' not in p.parts]
    paths += [instructions, handoff, ROOT / '.gitignore', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in paths})
    print({'checks': len(checks), 'artifact_bindings': len(paths), 'new_questions': 1,
           'candidate_changed': False, 'model_changed': False})


if __name__ == '__main__':
    main()
