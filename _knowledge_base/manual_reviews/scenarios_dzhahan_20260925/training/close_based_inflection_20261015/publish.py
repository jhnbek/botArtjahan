"""Persist the author's global definition without rewriting frozen research."""
from pathlib import Path
from datetime import datetime, timezone
import copy
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = T.parents[3]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    now = datetime.now(timezone.utc).isoformat()
    stage = OUT.name
    rule = read(OUT / 'author_rule.json')
    tests = read(OUT / 'rule_tests.json')
    assert tests['passed'] and tests['test_count'] == 8
    for binding in tests['bindings']:
        assert sha(ROOT / binding['path']) == binding['sha256'], binding['path']
    baseline = read(OUT / 'existing_runtime_before.json')
    for path, digest in baseline.items():
        assert sha(ROOT / path) == digest, path

    registry = copy.deepcopy(rule)
    registry['source_binding'] = {
        'path': (OUT / 'author_rule.json').relative_to(ROOT).as_posix(),
        'sha256': sha(OUT / 'author_rule.json'),
    }
    registry['implementation_sha256'] = sha(ROOT / 'knowledge_bot/author_bar_progression.py')
    registry['test_report'] = f'{stage}/rule_tests.json'
    registry['closed_history_audit'] = f'{stage}/closed_history_semantics.json'
    registry['automatic_inflection_integration_complete'] = False
    write(T / 'AUTHOR_BAR_SEMANTICS.json', registry)

    parent = T / 'origin_followthrough_20261015/source_preferences_v9.json'
    preferences = read(parent)
    old_preferences = copy.deepcopy(preferences)
    source_id = 'A20261015_GLOBAL_CLOSE_LOW_UPDATE_AND_AUG29_INFLECTION'
    preferences['sources'][source_id] = {
        **registry['source_binding'], 'source_kind': 'two_direct_user_messages',
        'quote': rule['clarification_quote'], 'global_scope_quote': rule['global_scope_quote'],
    }
    pair = next(p for p in preferences['preferences'] if p['id'] == 'P107_MAY19')
    pair['author_source_ids'].append(source_id)
    pair['preferred']['author_confirmed_origin_type'] = 'trend_inflection'
    pair['preferred']['author_origin_type_source_id'] = source_id
    pair['interpretation'] = (
        'Author prefers Aug29 as the trend-inflection origin over May19, which did not stop the advance. '
        'Globally, updating lows means current Close < previous Close on consecutive closed bars. '
        'Aug30 does not update lows despite its lower wick. Sep1 is an LP of the Aug29 level; '
        'its wick is not a new origin. No assertion that no wick touched before Oct10 is made. '
        'Author interpretation is resolved; automatic inflection detection and regional selection remain open.'
    )
    pair['constraints'] = [c for c in pair['constraints'] if 'unanswered August30' not in c]
    pair['constraints'] += [
        'Preserve raw OHLC. The global close-based low-update definition does not redefine wick prices.',
        'A single non-lower close alone is not an automatic inflection or trading signal.',
    ]
    preferences['global_training_constraints'].append(
        'Mandatory author semantics across all instruments/timeframes: updates_lows = current Close < previous Close '
        'for consecutive closed bars; equal closes do not update lows. Use knowledge_bot.author_bar_progression.updates_lows.'
    )
    preferences['parent_binding'] = {'path': parent.relative_to(ROOT).as_posix(), 'sha256': sha(parent)}
    preferences['version_note'] = 'v10: global close-based low-update definition; explicit Aug29 inflection and Sep1 LP; no pair labels or prices changed.'
    assert preferences['summary'] == old_preferences['summary']
    for old, new in zip(old_preferences['preferences'], preferences['preferences']):
        if old['id'] != 'P107_MAY19':
            assert old == new
        else:
            assert old['preferred']['observed_OHLC_identity'] == new['preferred']['observed_OHLC_identity']
            assert old['pairwise_label'] == new['pairwise_label']
    write(OUT / 'source_preferences_v10.json', preferences)

    next_action = (
        'Правило обновления лоёв подтверждено глобально: Close текущего закрытого бара строго ниже Close предыдущего. '
        'Использовать AUTHOR_BAR_SEMANTICS.json и author_bar_progression.updates_lows. '
        '29 августа 2025 автор подтвердил как излом; 30 августа лои не обновлены; 1 сентября — ЛП. '
        'Прежние вопросы разрешены. Продолжить автоматическое распознавание основания P107 и выбор представителя области: '
        'в текущем детекторе мешает инженерное ограничение экстремума за 60 дней; простая замена Low на Close его не решает. '
        'Не вводить абсолютный own-stop-first и не считать отсутствие обновления лоёв достаточным условием излома. '
        'Текущий исследовательский кандидат local_chop_neighbor_20261015 сохраняет 25 линий; далее остальные уровни и обучение.'
    )
    handoff = ROOT / 'TRAINING_HANDOFF.md'
    heading = 'Обязательное общее правило от 15 октября: «обновить лои».'
    prefix = (
        heading + '\n'
        '**Close текущего закрытого бара < Close предыдущего закрытого бара**. '
        'Равные закрытия — обновления нет; более низкий хвост сам по себе не означает обновления лоёв. '
        'Правило действует для всех инструментов, таймфреймов и разборов.\n'
        'Код: knowledge_bot/author_bar_progression.py::updates_lows. Реестр: '
        '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/AUTHOR_BAR_SEMANTICS.json.\n'
        f'Продолжение и проверка: training/{stage}/README.md. Восемь тестов прошли. '
        'На 700 парах закрытых D1 проверено отличие сравнения Close от Low.\n'
        'Предпочтения source_preferences_v10; 23 сравнения / 9 точных пар. '
        'Этот блок заменяет ожидание ответов в следующем историческом блоке origin_followthrough.\n'
        + next_action + '\n\n'
    )
    previous_handoff = handoff.read_text(encoding='utf-8-sig')
    if not previous_handoff.startswith(heading):
        handoff.write_text(prefix + previous_handoff, encoding='utf-8')

    progress = {
        'id': 'global_author_close_based_low_update', 'status': 'rule_recorded_and_verified',
        'updated_utc': now, 'report': f'{stage}/README.md',
        'global_rule': 'Close[current] < Close[previous]', 'test_count': 8,
        'closed_D1_pair_count': 700, 'wick_comparison_disagreement_count': 201,
        'pending_author_questions': [], 'P107_author_interpretation_resolved': True,
        'P107_automatic_selection_resolved': False, 'model_refitted': False,
    }
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path = T / name
        state = read(path)
        state['updated_utc'] = now
        state['current_author_bar_semantics'] = 'AUTHOR_BAR_SEMANTICS.json'
        state['latest_author_close_based_low_update'] = progress
        state['current_level_preference_source'] = f'{stage}/source_preferences_v10.json'
        state['current_author_confirmed_inflection'] = f'{stage}/author_confirmed_inflection.json'
        state['current_pending_author_level_review'] = {
            'status': 'resolved', 'questions': [], 'resolution': f'{stage}/question_resolution.json'
        }
        state['current_next_action'] = next_action
        state['current_standing_instructions_sha256'] = sha(ROOT / 'AGENTS.md')
        state['current_handoff_sha256'] = sha(handoff)
        state['previous_state_archive_before_close_based_low_update'] = f'{stage}/source_checkpoint/{name}'
        actions = state.setdefault('current_next_actions', [])
        for item in actions:
            if item.get('id') == 'BTC_P107_next_bar_and_current_origin_context':
                item['status'] = 'diagnostics_verified_author_interpretation_resolved_selection_pending'
                item['pending_author_questions'] = None
                item['author_resolution'] = f'{stage}/question_resolution.json'
        state['current_next_actions'] = [progress] + [a for a in actions if a.get('id') != progress['id']]
        for task in state.get('tasks', []):
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task['current_author_bar_semantics'] = 'AUTHOR_BAR_SEMANTICS.json'
                task['latest_author_rule_resolution'] = f'{stage}/question_resolution.json'
                task['current_next_action'] = next_action
        write(path, state)

    validation = {
        'global_rule_recorded': True, 'tests_passed': True,
        'preference_labels_and_prices_preserved': True,
        'existing_runtime_bindings_unchanged': len(baseline),
        'added_code': 'knowledge_bot/author_bar_progression.py',
        'active_model_replaced': False, 'P107_automatic_detection_complete': False,
    }
    write(OUT / 'publication_verification.json', validation)
    artifacts = {p.relative_to(ROOT).as_posix(): sha(p) for p in OUT.rglob('*')
                 if p.is_file() and p.name != 'artifact_manifest.json' and '__pycache__' not in p.parts}
    external = [T / 'AUTHOR_BAR_SEMANTICS.json', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json',
                ROOT / 'AGENTS.md', handoff, ROOT / '.gitignore',
                ROOT / 'knowledge_bot/author_bar_progression.py', ROOT / 'tests/test_author_bar_progression.py']
    artifacts.update({p.relative_to(ROOT).as_posix(): sha(p) for p in external})
    write(OUT / 'artifact_manifest.json', artifacts)
    print(json.dumps(validation, ensure_ascii=False))


if __name__ == '__main__':
    main()
