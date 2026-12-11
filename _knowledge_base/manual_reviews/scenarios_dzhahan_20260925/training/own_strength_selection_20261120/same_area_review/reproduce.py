"""Read-only source/priority review; writes only this review directory.

No selector, discovery, PN computation or runtime imports are executed. The two
small priority functions are extracted by AST from their bound source files.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
TRAINING = STAGE.parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge/catalog/lectures').is_dir())
OLD = TRAINING / 'author_74900_quality_20261120'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, (tuple, list)):
        return [clean(v) for v in value]
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    return value


def priority_from(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'profile_priority')
    namespace = {'isfinite': math.isfinite}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), 'exec'), namespace)
    return namespace['profile_priority'], tree, fn


def line_of(path, needle):
    return next(i for i, s in enumerate(path.read_text(encoding='utf-8').splitlines(), 1) if needle in s)


def main():
    old_structure = OLD / 'candidate/engine/level_structure.py'
    new_structure = STAGE / 'candidate/engine/level_structure.py'
    old_selection = OLD / 'candidate/engine/level_selection.py'
    new_selection = STAGE / 'candidate/engine/level_selection.py'
    raw_path = TRAINING / 'held_PN_catalog_20261030/result/preselection.json'
    trial_path = OLD / 'result/snapshot.json'
    prefs_path = OLD / 'source_preferences_v39.json'
    instruction_path = OLD / 'author_independent_strength.json'
    market_path = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    manual_root = ROOT / '_knowledge_base/manual_reviews'
    l15_path = manual_root / 'strong_levels_review_20260923/review.json'
    channel_path = manual_root / 'channel_review_20260922/review.json'
    anchor_path = manual_root / 'anchor_size_review_20260925/review.json'
    journal_path = ROOT / '_knowledge_base/user_level_feedback.jsonl'
    registry_path = TRAINING / 'author_correction_kb_alignment_20261007/levels/correction_registry.json'
    primary_paths = [ROOT / p for p in [
        'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',
        'knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',
        'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',
    ]]
    source_paths = [Path(__file__), old_structure, new_structure, old_selection, new_selection,
                    raw_path, trial_path, prefs_path, instruction_path, market_path,
                    l15_path, channel_path, anchor_path, journal_path, registry_path, *primary_paths]
    source_hashes = {rel(p): digest(p) for p in source_paths}

    raw = read(raw_path)
    complete_raw = [r for r in raw if all(k in r['structure'] for k in
                    ['exact_price_contact_count', 'strength_score', 'bsu_index', 'price'])]
    trial = read(trial_path)
    audits = trial['selection_audit']
    bars = read(market_path)['bars']
    rows = {r['price']: r for r in audits}
    pair = {p: rows[p] for p in (111968.0, 111950.0)}
    profiles = {p: r['independent_strength']['profile'] for p, r in pair.items()}
    old_priority, old_tree, old_fn = priority_from(old_structure)
    new_priority, new_tree, new_fn = priority_from(new_structure)
    before = deepcopy([raw, audits])

    checks = {}
    checks['all_673_complete_raw_default_priorities_unchanged'] = len(raw) == 687 and len(complete_raw) == 673 and all(
        old_priority(r['structure']) == new_priority(r['structure']) for r in complete_raw)
    checks['remaining_14_raw_profiles_are_empty_not_invented_priorities'] = len(raw)-len(complete_raw) == 14 and all(
        r['structure'] == {} for r in raw if r not in complete_raw)
    checks['all_687_own_profile_default_priorities_unchanged'] = len(audits) == 687 and all(
        old_priority(r['independent_strength']['profile']) == new_priority(r['independent_strength']['profile'])
        for r in audits)
    checks['all_687_explicit_none_is_legacy'] = all(
        new_priority(r['independent_strength']['profile'], comparison_strength=None) == old_priority(r['independent_strength']['profile']) for r in audits)
    checks['all_687_raw_score_explicit_is_legacy'] = all(
        new_priority(r['independent_strength']['profile'], comparison_strength=r['independent_strength']['profile']['strength_score']) == old_priority(r['independent_strength']['profile'])
        for r in audits)
    checks['all_687_working_only_score_component_changes'] = all(
        new_priority(r['independent_strength']['profile'], comparison_strength=r['strength_score'])[:7]
        == old_priority(r['independent_strength']['profile'])[:7]
        and new_priority(r['independent_strength']['profile'], comparison_strength=r['strength_score'])[7]
        == -r['strength_score']
        and new_priority(r['independent_strength']['profile'], comparison_strength=r['strength_score'])[8:]
        == old_priority(r['independent_strength']['profile'])[8:]
        for r in audits)
    checks['pair_first_seven_components_equal'] = old_priority(profiles[111968.0])[:7] == old_priority(profiles[111950.0])[:7]
    checks['pair_one_exact_price_contact_each'] = all(p['exact_price_contact_count'] == 1 for p in profiles.values())
    checks['old_raw_score_tiebreak_favors_111950'] = old_priority(profiles[111950.0]) < old_priority(profiles[111968.0])
    checks['working_score_tiebreak_favors_111968'] = new_priority(profiles[111968.0], comparison_strength=pair[111968.0]['strength_score']) < new_priority(profiles[111950.0], comparison_strength=pair[111950.0]['strength_score'])

    # Synthetic controls preserve each higher priority even against a very large
    # opposing score. This does not endorse those priorities as universal rules.
    neutral = {'price': 100.0, 'bsu_index': 10, 'strength_score': 3.0,
               'exact_price_contact_count': 1, 'reinforced_round_origin': None,
               'clean_limit_group': None, 'precise_mirror': None}
    for name, updates in [
        ('exact_count', {'exact_price_contact_count': 2}),
        ('reinforced_round', {'reinforced_round_origin': {'known_index': 9}}),
        ('clean_group', {'clean_limit_group': {'indices': [1, 3]}}),
        ('mirror', {'precise_mirror': {'known_index': 8}}),
    ]:
        stronger_evidence = {**deepcopy(neutral), **updates}
        checks[name + '_still_precedes_score'] = new_priority(stronger_evidence, comparison_strength=-1000) < new_priority(neutral, comparison_strength=1000)
    group_a = {**neutral, 'clean_limit_group': {'indices': [2, 4, 7]}}
    group_b = {**neutral, 'clean_limit_group': {'indices': [1, 3]}}
    checks['group_size_still_precedes_score'] = new_priority(group_a, comparison_strength=-1000) < new_priority(group_b, comparison_strength=1000)
    group_a['clean_limit_group'] = {'indices': [0, 4]}
    checks['earlier_group_still_precedes_score'] = new_priority(group_a, comparison_strength=-1000) < new_priority(group_b, comparison_strength=1000)
    mirror_a = {**neutral, 'precise_mirror': {'known_index': 5}}
    mirror_b = {**neutral, 'precise_mirror': {'known_index': 8}}
    checks['earlier_mirror_still_precedes_score'] = new_priority(mirror_a, comparison_strength=-1000) < new_priority(mirror_b, comparison_strength=1000)
    checks['equal_comparison_strength_uses_old_origin_then_price'] = (
        new_priority(neutral, comparison_strength=7) < new_priority({**neutral, 'bsu_index': 11}, comparison_strength=7)
        and new_priority(neutral, comparison_strength=7) < new_priority({**neutral, 'price': 101.0}, comparison_strength=7))
    checks['zero_and_negative_finite_scores_not_replaced_by_raw'] = (
        new_priority(neutral, comparison_strength=0)[7] == 0 and new_priority(neutral, comparison_strength=-2)[7] == 2)
    refusals = []
    for value in (math.nan, math.inf, -math.inf):
        try:
            new_priority(neutral, comparison_strength=value)
            refusals.append(False)
        except ValueError:
            refusals.append(True)
    checks['nonfinite_comparison_strength_refused'] = all(refusals)
    checks['inputs_not_mutated'] = before == [raw, audits]

    # AST equality binds the bounded implementation change independently of
    # formatting and comments. Other concurrently edited modules are not judged.
    normalized_structure = deepcopy(new_tree)
    for i, node in enumerate(normalized_structure.body):
        if isinstance(node, ast.FunctionDef) and node.name == 'profile_priority':
            normalized_structure.body[i] = deepcopy(old_fn)
        elif isinstance(node, ast.ImportFrom) and node.module == 'math':
            node.names = [n for n in node.names if n.name != 'isfinite']
    checks['structure_only_priority_function_and_isfinite_import_changed'] = ast.dump(normalized_structure, include_attributes=False) == ast.dump(old_tree, include_attributes=False)
    old_selector = ast.parse(old_selection.read_text(encoding='utf-8'))
    new_selector = ast.parse(new_selection.read_text(encoding='utf-8'))
    priority_calls = [n for n in ast.walk(new_selector) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'profile_priority']
    checks['one_selector_call_uses_scores_of_same_level'] = len(priority_calls) == 1 and ast.unparse(priority_calls[0]) == 'profile_priority(strength_profiles[v.price], comparison_strength=scores[v.price])'
    normalized_selector = deepcopy(new_selector)
    for n in ast.walk(normalized_selector):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'profile_priority':
            n.keywords = []
    checks['selector_only_priority_argument_changed'] = ast.dump(normalized_selector, include_attributes=False) == ast.dump(old_selector, include_attributes=False)
    checks['discovery_default_call_retained'] = 'profiles.sort(key=profile_priority)' in new_structure.read_text(encoding='utf-8').replace(' ', '')

    l15 = next(x for x in read(l15_path)['levels'] if x['id'] == 'L15')
    channel = next(x for x in read(channel_path)['cases'] if x['id'] == 'case_07')
    pref = next(x for x in read(prefs_path)['preferences'] if x['id'] == 'P111_AUG5')
    journal_lines = journal_path.read_text(encoding='utf-8').splitlines()
    journal = {n: json.loads(journal_lines[n-1]) for n in [98, 143, 144]}
    table = []
    for touch in l15['touches']:
        date = touch['date']
        index, bar = next((i, b) for i, b in enumerate(bars) if b['open_time'][:10] == date)
        quotes = {}
        for price, profile in profiles.items():
            events = [e for e in profile['events'] if e.get('index') == index]
            ordinary = [e for e in events if e.get('confirms_level') and not e.get('entry_context_only')]
            quotes[str(price)] = {
                'ordinary_contacts': [{k: e.get(k) for k in ['index', 'kind', 'price', 'role', 'known_index', 'gap_atr', 'reaction_atr']} for e in ordinary],
                'other_roles': [{k: e.get(k) for k in ['kind', 'role', 'known_index', 'entry_context_only']} for e in events if e not in ordinary],
                'exact_contact': index in profile['exact_price_indices'],
                'signed_wick_gap': (bar['high'] if date in ['2025-05-22', '2025-07-09', '2025-10-16', '2025-10-25'] else bar['low']) - price,
            }
        table.append({'date': date, 'global_index': index, 'OHLC': {k: bar[k] for k in ['open', 'high', 'low', 'close']}, 'author_role': touch['role'], 'native_comparison_views': quotes})
    checks['seven_source_named_dates_bound_to_market'] = len(table) == 7 and all(len(row['date']) == 10 for row in table)
    checks['literal_exact_bars_are_may22_high_and_aug2_low'] = profiles[111968.0]['exact_price_indices'] == [212] and profiles[111950.0]['exact_price_indices'] == [284] and bars[212]['high'] == 111968.0 and bars[284]['low'] == 111950.0
    checks['j98_is_type_rejection_not_whole_area_blacklist'] = journal[98]['review_mode'] == 'inflection' and 'лимитный и зеркальный' in journal[98]['note'] and channel['do_not_blacklist_price_for_other_types'] is True
    checks['j143_j144_are_only_marker_rejections'] = all(journal[n]['scope'] == 'bar_marker_only' for n in (143, 144))
    checks['v39_pair_is_against_aug5_not_exact_alias_binary_label'] = pref['disfavored']['reference_price'] == 112577.7 and pref['preferred']['author_explicitly_assigned_this_BSU'] is False and pref['exact_origin_learning_eligible'] is False
    checks['all_bound_inputs_unchanged_during_review'] = all(digest(ROOT / p) == h for p, h in source_hashes.items())

    rows_report = {}
    for price, row in pair.items():
        profile = profiles[price]
        rows_report[str(price)] = {
            'technical_origin': {'index': row['bsu_index'], 'time': row['bsu_time'], 'kind': profile['kind']},
            'old_trial_decision': row['decision'], 'old_trial_reasons': row['reasons'],
            'old_trial_representative_price': row.get('representative_price'),
            'exact_count': profile['exact_price_contact_count'], 'exact_indices': profile['exact_price_indices'],
            'precise_count': profile['precise_contact_count'], 'ordinary_count': profile['contact_count'],
            'raw_geometry_strong_count': profile['strong_reaction_count'],
            'raw_geometry_score': profile['strength_score'], 'working_score': row['strength_score'],
            'legacy_priority': old_priority(profile),
            'comparison_priority': new_priority(profile, comparison_strength=row['strength_score']),
            'precise_mirror': profile['precise_mirror'],
            'own_reaction_episodes': row['independent_strength']['reaction_episodes'],
        }

    primary = [
        {'path': rel(primary_paths[0]), 'lines': [465, 471, 479],
         'quote': 'Нам нужна точка, в которой произошло историческое событие.',
         'meaning': 'Выбор исторической основы и её подтверждения содержательнее механического выбора ближайшего правого бара.',
         'limit': 'Это не универсальная обязанность одной сильной БСУ и не абсолютный приоритет ранней даты; последующие авторские указания разрешают группы.'},
        {'path': rel(primary_paths[1]), 'lines': [123, 131, 137, 145],
         'quote': 'Один удар в уровень, отскочили, еще раз попытались уйти, не пустил, он удержал',
         'meaning': 'Сила лимита связана с удержанием и повторной реакцией, а не только числом ценовых совпадений.',
         'limit': 'В приведённом фрагменте нет численных весов или универсального lexicographic exact-count-first правила.'},
        {'path': rel(primary_paths[2]), 'lines': [41],
         'quote': 'Может быть незначительное расхождение в цене.',
         'meaning': 'Зеркальная область не требует копеечного равенства каждого касания.',
         'limit': 'Численный допуск из этой фразы не выводится и в данном исправлении не изменяется.'},
    ]
    source_report = {
        'schema': 'same_area_source_and_priority_review_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'source_hashes': source_hashes,
        'finding': '111 950 выиграл не числом точных касаний: у обеих цен оно равно 1. При равных первых семи компонентах старый raw geometry score выбрал 111 950 вопреки более высокому independently computed working score 111 968.',
        'pair': rows_report, 'source_named_contacts': table,
        'source_evidence': [
            {'path': rel(l15_path), 'pointer': '/levels/14', 'line': 96, 'source_id': 'L15', 'statement': l15['statement'], 'scope': 'Принятая область и семь дат подтверждений; не назначение единственной авторской БСУ.'},
            {'path': rel(channel_path), 'pointer': '/cases/6', 'line': 70, 'statement': channel['reason'], 'scope': 'Отказ от inflection на 2 августа при явном сохранении mirror/limit типа области.'},
            {'path': rel(anchor_path), 'pointer': '/examples/7', 'line': 15, 'scope': 'Ранняя структура May 22 / Aug 2 предпочтительнее поздней опоры 112 577.7. Не новая отрицательная метка 111 950.'},
            *[{'path': rel(journal_path), 'line': n, 'source_id': f'J{n}', 'text': journal[n].get('note', journal[n].get('comment')), 'scope': journal[n].get('scope', journal[n].get('review_mode'))} for n in [98, 143, 144]],
            {'path': rel(prefs_path), 'pointer': '/preferences/P111_AUG5', 'scope': 'Датированное сравнение с Aug 5; exact origin learning запрещён. J143 / J144 не отменяют всю область.'},
            {'path': rel(instruction_path), 'scope': 'Актуальное общее указание оценивать собственную силу независимо от другой линии; оно не назначает новый коэффициент или цену.'},
        ],
        'primary_KB': primary,
        'engineering_scope': {
            'change': 'Только существующий score tie-break использует уже вычисленный рабочий балл. Более высокие exact / round / group / mirror приоритеты и затем дата / цена сохранены.',
            'source_rule_not_claimed': 'Автор не задавал точный Python tuple и не утверждал универсальный приоритет количества точных касаний над любой качественной реакцией.',
            'no_new_question_needed_for_this_inconsistency': True,
            'no_new_label': True, 'no_new_threshold': True, 'no_PN_or_selector_run': True,
            'current_inflection_scope_gap': 'Текущее own profile 111 950 содержит confirmed_inflection=True, тогда как J98 / case_07 отклоняли именно этот тип. Это отдельная область классификации; исправление tie-break не превращает её в all-types working negative.',
        },
        'limitations': [
            'Тестируется малый контракт сортировки на 687 own profiles и 673 заполненных raw profiles. Ещё 14 raw structures пусты и не являются самостоятельным входом profile_priority. Новый полный отбор здесь не выполнен.',
            'Использованные working scores взяты из замороженного предыдущего опыта. Параллельное изменение own PN credit не оценивается этим отчётом.',
            'Native touch означает допущенный контакт, не буквальное равенство цены. Семь авторских дат не превращены в семь exact contacts.',
            'Устаревшие численные PN и spacing правила в старом manual review не переносятся в текущую методику.',
        ],
        'full_selection_promotion_approved': False,
    }
    implementation = {
        'schema': 'priority_optional_comparison_strength_independent_review_v1',
        'all_checks_passed': all(checks.values()), 'checks': checks,
        'source_hashes': source_hashes,
        'function_location': {'path': rel(new_structure), 'line': line_of(new_structure, 'def profile_priority(')},
        'selector_location': {'path': rel(new_selection), 'line': line_of(new_selection, 'for level in sorted(eligible, key=lambda v: profile_priority(')},
        'legacy_default_profile_count': len(audits), 'complete_raw_profile_count': len(complete_raw),
        'empty_raw_structures_not_tested_as_priority_inputs': len(raw)-len(complete_raw),
        'own_comparison_profile_count': len(audits),
        'default_unchanged_means': 'Все конечные scores на проверенных 687 профилях дают прежний tuple. Новый finite guard намеренно отвергает non-finite input; это не утверждение тождества поведения для malformed NaN / infinity.',
        'pair_first_seven': old_priority(profiles[111968.0])[:7],
        'pair': rows_report,
        'technical_contract_verified': all(checks.values()),
        'full_selection_promotion_approved': False,
        'scope': 'Independent AST and in-memory priority contract review only. No fresh PN, discovery or full selector. Does not judge the separate concurrently developed PN body credit change.',
    }
    HERE.mkdir(parents=True, exist_ok=True)
    for name, report in [('report.json', source_report), ('implementation_review.json', implementation)]:
        (HERE / name).write_text(json.dumps(clean(report), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': all(checks.values()), 'check_count': len(checks),
                      'failed': [k for k, v in checks.items() if not v],
                      'report_sha256': digest(HERE / 'report.json'),
                      'implementation_review_sha256': digest(HERE / 'implementation_review.json')}, ensure_ascii=False))
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
