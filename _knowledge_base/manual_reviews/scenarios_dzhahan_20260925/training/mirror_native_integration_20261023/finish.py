"""Publish the verified research continuation and preserve all source artifacts."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'reaction_credit_scope_20261023'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    required = [
        'integration/report.json', 'integration/scope_checks.json',
        'collateral/review.json', 'native_group_assessment.json',
        'public_full/verification.json', 'collateral/native_review.json',
        'foundation_routes_review.json',
    ]
    for name in required:
        data = read(OUT / name)
        assert data['all_checks_passed'], name
        for p, digest in data.get('source_hashes', {}).items():
            if isinstance(digest, dict):
                digest = digest['sha256']
            assert sha(ROOT / p) == digest, (name, p)
    report = read(OUT / 'integration/report.json')
    assert report['target_native_selected'] and report['passes_all_author_constraints']
    assert not report['removed_working'] and report['added_working'] == [71805.2]
    assert not report['baseline_changed_scores']
    (OUT / 'README.md').write_text('''# Зеркальные группы и самостоятельные основания уровней — 23 октября 2026

В исследовательском построителе BTC восстановлен рабочий уровень **71 805,2**.
Итоговый набор изменился с **19 до 20 линий**: добавилась только эта линия.
Все прежние рабочие уровни, 598 исходных профилей и их баллы сохранены.
Торговая модель и 191 защищённый runtime-файл не менялись; доходность не пересчитывалась.

## Указания автора и база

Сильный одиночный опорный бар **не обязателен**. Уровень может выделяться
лимитными касаниями, зеркальными касаниями, ПН-барами — отдельно и вместе.
Точная новая цитата и девять первичных отрывков базы находятся в
[`author_independent_foundations.json`](author_independent_foundations.json).
Это общее правило, без нового численного порога и без отмены прежних отказов
от слабых, шумных или тесно расположенных уровней.

Для 71 805 автор указал пару 4 февраля / 10 марта 2026; она проверена отдельно
от более ранней автоматически обнаруженной пары 4 / 6 февраля.
Ни одна из этих проверок не назначает единственную авторскую БСУ.
Бар 23 марта даёт обычное усиление. Ложный пробой 25 марта качественно
подтверждает существование и отработку уровня; авторскую оценку успешного
входа не выдаём за измеренный PnL. ЛП не превращается в обычное касание,
новую опору или телесный бонус.

## Что изменено в алгоритме

Самостоятельное зеркальное основание подключено к обнаружению кандидатов.
Из 253 ранее исключённых концов баров получены 89 дополнительных доказательств
существования: всего 687 raw-кандидатов. Это не 89 новых рабочих уровней.
Чужой контекст ЛП/распила сохраняется в аудите; ограничение снимается только
для конкретного собственного касания, чья геометрия, закрытая история и
текущие источники ограничений проверены отдельно.

Поздние обычные подтверждения проходят такую же индивидуальную проверку.
Для 71 805 восстановлены 10 и 23 марта. Существующая группа разнесённых
остановок и её независимая обычная реакция теперь учитываются при жёстком
отказе от внутренней линии канала. Штраф канала ×0,75, численные веса и
сравнение соседей сохранены. Это ограниченное исследовательское сочетание
проверок, не универсальное требование ко всем зеркальным/лимитным уровням.

Три исторические пары получили поздний конфликт чужого контекста.
Их доказательства существования сохранены, но сами по себе не разрешают
текущий рабочий допуск. Общего снятия чужих ограничений нет.

## Проверка

Срез: **23 сентября 2026, 06:00 UTC**, 701 закрытый D1; рабочее окно — 549 баров.
Полный публичный вызов пересчитал PN-контексты заново из OHLC.
Весь снимок и все профили совпали с интеграционным результатом.

- [Интеграционный прогон](integration/report.json): все 598 прежних профилей
  и их баллы неизменны; все текущие авторские ограничения v32 соблюдены.
- [Независимая оценка группы](native_group_assessment.json): 22 проверки,
  включая нативные роли названных баров, рабочий допуск и временные границы.
- [Полный пересчёт](public_full/verification.json): без сохранённого PN-контекста.
- [Сверка всех 89 дополнительных кандидатов с базой](collateral/review.json):
  восемь точных отказов и два отказа без уникальной авторской БСУ не нарушены.
- [Независимая проверка механизма](collateral/native_review.json): защита
  собственных ЛП, будущих данных и необоснованного снятия ограничений.

Рабочее принятие проверено на указанном текущем историческом срезе.
Реакция от 23 марта подтверждена лишь закрытием 29 марта, то есть известна
с 30 марта UTC. Её не переносим на формирование зеркала или на вход 25 марта.
Самая ранняя дата обнаружения полным алгоритмом пока не доказана.

## Продолжение

Активный исследовательский кандидат — `candidate`, результат — `integration/candidate`.
Исходные предпочтения v32 не изменены. Вопросов к автору сейчас нет.

Первичная [проверка альтернативных путей](foundation_routes_review.json) не нашла
универсального требования сильного одиночного бара: например, 85 211,1 и 90 025
принимаются по группам, а 104 203,9 и 67 307,3 — по самостоятельному зеркалу.
Полнота всех семейств ещё не доказана. В частности, прежний узкий helper восстановления
лимитного основания после чужого запрета требует PN и сильного подхода;
его нельзя считать общим правилом всех лимитных уровней. Далее — роли
97 963,2 и остальные авторские уровни/монеты. Общее обучение не завершено.
''', encoding='utf-8')
    before = {name: read(OUT / name) for name in ('runtime_before.json', 'active_inputs_before.json')}
    for name, bindings in before.items():
        assert all(sha(ROOT / p) == h for p, h in bindings.items()), name
    assert len(before['runtime_before.json']) == 191
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md', 'TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        current = ROOT / name if name.endswith('.md') else T / name
        assert sha(current) == sha(OUT / 'source_checkpoint' / name), name
    now = datetime.now(timezone.utc).isoformat()
    next_action = (
        'Продолжить с mirror_native_integration_20261023/README.md. Активный исследовательский '
        'кандидат mirror_native_integration_20261023/candidate, результат integration/candidate; '
        'полный публичный пересчёт public_full подтверждает его из 701 закрытого D1 с новым '
        'расчётом PN-контекста. 598 прежних профилей и их баллы сохранены; 89 самостоятельных '
        'зеркальных групп добавлены в raw, рабочий набор 19→20: добавлен только 71805,2. '
        'Авторская группа4Feb/10Mar2026 и поздние роли23Mar/25Mar проверены нативно. '
        'Автоматическая ранняя пара4/6Feb отдельно от авторской разметки; единственная '
        'авторскаяБСУ не назначается. Поздние ordinary подтверждения имеют индивидуальную '
        'проверку закрытой истории и всех текущих чужих ограничений; собственныйЛП не '
        'получает обычный/телесный вес. ЛП25Mar качественно подтверждает существующий '
        'уровень; успешность отмечена автором, численныйPnL не измерен. Существующая '
        'разнесённая stopping-group с независимой реакцией учитывается при узкой проверке '
        'внутренней линии канала; прежний штраф0,75/spacing сохранён. Всеv32, восемь '
        'точных отказов новых цен и два отказа без уникальнойБСУ соблюдены. Три старых '
        'доказательства пары с новым чужим конфликтом сохранены как исторические, но '
        'не открывают текущий рабочий допуск. Новое общее указание: сильный одиночный '
        'опорный бар необязателен; лимитные/зеркальныекасания/ПН могут выделять уровень '
        'отдельно и вместе. Проверена зеркальная ветка и ограниченная инвентаризация '
        'альтернативных путей: универсальногоsingle-originтребования нет, выбранные '
        '85211,1/90025 допускаются группами. Полное покрытие ещё не доказано, особенно '
        'узкий foreign-limit helper, требующий '
        'PN/strong arrival. Это не универсальное авторское условие. Далее проверить эти '
        'пути и роли97963,2, остальные уровни/монеты. Не повторять уже закрытые вопросы. '
        'Торговая модель/191runtime-файл прежние, доходность не пересчитана; общая цель не завершена.'
    )
    marker = 'BTC, 23 октября 2026: mirror_native_integration_20261023 — зеркальная группа подключена к построению и рабочему отбору.'
    for name in ('AGENTS.md', 'TRAINING_HANDOFF.md'):
        p = ROOT / name
        text = p.read_text(encoding='utf-8-sig')
        assert marker not in text
        if name == 'AGENTS.md':
            title, body = text.split('\n', 1)
            text = title + '\n\n' + marker + '\n' + next_action + '\n\n' + body.lstrip('\n')
        else:
            text = marker + '\n' + next_action + '\n\n' + text
        p.write_text(text, encoding='utf-8')
    ignore = ROOT / '.gitignore'
    rule = '!/' + OUT.relative_to(ROOT).as_posix() + '/**/*.py'
    text = ignore.read_text(encoding='utf-8')
    if rule not in text:
        ignore.write_text(text.rstrip() + '\n\n# Native independent mirror groups and source-bound verification.\n' + rule + '\n', encoding='utf-8')
    write(OUT / 'questions.json', dict(pending_count=0, pending=[], clarification_needed=False))
    evaluation = read(OUT / 'integration/candidate/author_evaluation.json')
    write(OUT / 'integration/candidate/legacy_author_evaluation.json', evaluation['legacy_evaluation'])
    progress = dict(id=OUT.name, updated_utc=now,
        status='verified_bounded_native_mirror_research_candidate_active',
        report=OUT.name+'/README.md', candidate=OUT.name+'/candidate',
        result=OUT.name+'/integration/candidate',
        group_evaluation=OUT.name+'/native_group_assessment.json',
        clarification=OUT.name+'/author_independent_foundations.json',
        foundation_routes_review=OUT.name+'/foundation_routes_review.json',
        pending_questions=0, active_candidate_changed=True,
        raw_count=report['raw_after'], working_count=report['working_after'],
        native71805_group_integration_complete=True,
        general_foundation_coverage_complete=False, production_promoted=False,
        earliest_historical_full_engine_availability_proved=False,
        overall_goal_complete=False)
    followup = dict(id='audit_independent_or_combined_level_foundations', status='remaining',
        source=progress['clarification'],
        objective='Audit limit, mirror and PN foundation routes without a universal single strong origin; check combined and separate evidence against primary KB and all old author rejections.',
        current_scope='Mirror integration verified; narrow foreign-limit helper still has PN/strong-arrival assumptions and is not the universal limit detector.',
        no_new_numeric_threshold_authorized=True)
    for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
        state = read(T / name)
        assert state['current_level_research_candidate'] == BASE.name+'/candidate'
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=progress['result']+'/snapshot.json',
            current_level_working_selection=progress['result']+'/working_selection.json',
            current_level_author_evaluation=progress['result']+'/legacy_author_evaluation.json',
            current_level_combined_author_evaluation=progress['result']+'/author_evaluation.json',
            current_level_group_evaluation=progress['group_evaluation'],
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=None,
            current_level_pending_group_integration=None,
            current_level_independent_foundations_rule=progress['clarification'],
            current_level_foundation_routes_review=progress['foundation_routes_review'],
            current_level_selection_hypothesis_status='independent_mirror_group_and_later_confirmation_verified_research_active',
            latest_BTC71805_mirror_native_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions'] = [progress, followup] + state.get('current_next_actions', [])
        tasks = state.setdefault('tasks', [])
        tasks[:] = [t for t in tasks if t.get('id') != followup['id']]
        tasks.append(followup)
        for task in tasks:
            if task.get('id') == 'reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action, latest_report=progress['report'], latest_research_progress=progress)
        write(T / name, state)
    scripts = list(OUT.rglob('*.py'))
    for p in scripts:
        ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
    checks = dict(all_required_checks_passed=True, all_source_bindings_current=True,
        protected191_runtime_unchanged=all(sha(ROOT/p)==h for p,h in before['runtime_before.json'].items()),
        protected203_prior_inputs_unchanged=all(sha(ROOT/p)==h for p,h in before['active_inputs_before.json'].items()),
        both_states_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate'] and read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md') and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True, no_pending_question=True)
    assert all(checks.values())
    write(OUT/'verification.json', dict(checks=checks, all_checks_passed=True,
        required_reports=required, parsed_python_count=len(scripts),
        active_research_candidate=progress['candidate'], production_promoted=False,
        overall_goal_complete=False))
    files = [p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name != 'artifact_manifest.json']
    files += [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in files})
    print(dict(saved=True, raw=report['raw_after'], working=report['working_after'], runtime_unchanged=True, general_goal_complete=False))

if __name__ == '__main__':
    main()
