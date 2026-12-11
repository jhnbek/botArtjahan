"""Publish bounded neighbor work and resolved role supervision, never a PN shadow."""
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, PREVIOUS, read, write, sha


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    # The integrated candidate is assessed independently before these pointers move.
    independent=read(OUT/'neighbor_candidate_independent_review.json')
    if not independent.get('all_checks_passed'):
        raise ValueError('Independent integrated neighbor review must pass first.')
    checks={}
    def check(name, value):
        checks[name]=bool(value)
        if not value:raise AssertionError(name)

    check('runtime_and_active_model_unchanged', all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    check('independent_review_checked_hashes_current', all(sha(ROOT/p)==h for p,h in independent['checked_hashes'].items()))
    check('author_question_resolved', read(OUT/'question_resolution.json')['status']=='resolved_by_author')
    prefs=read(OUT/'source_preferences_v12.json')
    old=read(BASE/'source_preferences_v11.json')
    check('all_existing_preferences_preserved', len(prefs['preferences'])==len(old['preferences'])==23 and prefs['summary']==old['summary'])
    for key in ['author_instruction.json','author_neighbor_reaffirmation.json','role_supervision.json']:
        check('source_present_'+key,(OUT/key).is_file())
    check('general_price_piercing_boundary_unchanged',read(OUT/'author_instruction.json')['general_piercing_percent_unchanged']==0.03)
    check('both_January_roles_required',set(read(OUT/'role_supervision.json')['required_origin_types'])=={'mirror_level','inflection'})
    check('role_target_not_runtime_whitelist',read(OUT/'role_supervision.json')['assessment_only'] is True)
    check('candidate_has_actual_neighbor_module',(OUT/'candidate/engine/neighbor_spacing.py').is_file())
    check('annotation_guards_passed',all(x['passed'] for x in read(OUT/'annotation_review.json')['meaningful_synthetic_guard_checks']))
    integrated=read(OUT/'candidate_checks/evaluation_summary.json')
    check('baseline_decisions_unchanged',integrated['baseline_selected_before']==integrated['baseline_selected_after']==24 and integrated['baseline_added']==[] and integrated['baseline_removed']==[])
    check('shadow_only_weaker_neighbors_removed',integrated['shadow_selected_before']==27 and integrated['shadow_selected_after']==25 and sorted(integrated['shadow_removed'])==[73653.6,76200.9] and integrated['shadow_added']==[])
    check('protected_origins_preserved',integrated['protected_origins_preserved'])
    check('exact_pairs_evaluated',integrated['exact_pair_count']==9)
    check('shadow_not_promoted',integrated['parent_removal_shadow_promoted'] is False)
    check('roles_not_claimed_fixed',integrated['all_January_roles_automatically_fixed'] is False)
    check('research_input_source_hashes',all(sha(ROOT/p)==h for p,h in integrated['input_bindings'].items()))
    discovery=read(OUT/'candidate_checks/full_baseline_result.json')
    check('full_baseline_discovery_and_raw_geometry',discovery['full_discovery'] and
          discovery['candidates']==546 and discovery['selected']==24 and
          discovery['raw_preselection_exactly_unchanged'] and discovery['full_audit_matches_frozen_real_selector_replay'])
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить BTC с author_97963_roles_20261015/README.md. Фильтр сильнейшего соседа '
        'подключён к изолированному кандидату: исходные24линии сохранены; на диагностических641опорах '
        'удаляет73653.6/76200.9 в пользу74900. Масштаб<1D1ATR — инженерная гипотеза, не новый числовой '
        'порог автора. Исправить причинный граф ПН-оснований и зависимые узлы/поздний допуск при сдвиге '
        'окна; shadow_removal по-прежнему не активировать. Ответ Nov13 получен: это подтверждение97963.2, '
        'а Jan14 имеет обе роли — зеркало и собственный излом. Проверять evaluate_roles.py и девять '
        'точных пар evaluate_preferences.py; роль не считать исправленной по одному возврату цены. '
        'Продолжить Jan14/March16, чужой chop-запрет59081.4, остальные опоры и обучение. '
        'Текущий исследовательский кандидат author_97963_roles_20261015/candidate; предпочтенияv12. '
        'Активная торговая модель не заменена; повторных вопросов по полученным ответам нет.'
    )
    headline='Продолжение BTC, 15 октября 2026: выбор сильнейшего соседа и уточнённые роли 97 963,2.'
    note=(headline+'\n'
        'Текущий этап: training/author_97963_roles_20261015/README.md. '
        'Возвращённый76 200,9 исключается в пользу74 900 на этапе итогового отбора. '
        'Фильтр только удаляет более слабых из ранее выбранных линий, не возвращает прежние отказы. '
        'Семь контрольных сильных опор сохранены. Исходный набор24линии не изменился; '
        'диагностический27→25, удалены73 653,6 и76 200,9. Проверка не означает принятие неполногоPN-графа.\n'
        'Ноябрьский бар для97 963,2 автор подтвердил; вопрос закрыт. Оба типа Jan14 и отдельное '
        'подтверждениеNov13 сохранены в role_supervision.json. Глобальный порог0,03% не изменён.\n'
        +next_action+'\n\n')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(headline):handoff.write_text(note+prior,encoding='utf-8')
    instructions=ROOT/'AGENTS.md'
    marker='Актуальное уточнение BTC, 15 октября 2026: author_97963_roles_20261015.'
    standing=(marker+'\n'
        'Близкие уровни конкурируют: выбирать более сильную опору. Повторное указание автора '
        'по76 200,9 сохранено; 74 900 предпочтительнее. Историческое существование слабого основания '
        'не даёт права оставить его в рабочем наборе рядом с сильнейшим. Проверять итоговый набор '
        'и точные авторские пары, а не только баллы или общую сумму совпадений.\n'
        'Текущий исследовательский кандидат — training/author_97963_roles_20261015/candidate, '
        'предпочтенияsource_preferences_v12. Монотонный фильтр<1priorD1ATR после прежнего отбора '
        'реализует инженерную гипотезу близости из контекста запаса хода; автор не задавал новый '
        'универсальный числовой порог. Равные баллы не разрешают выдумать более сильную сторону. '
        'Не восстанавливать ранее отвергнутые линии после удаления соседей.\n'
        'Nov13/97 963,2: ответ получен, бар подтверждает уровень; Jan14 — одновременно зеркало '
        'и излом. Ожидание этого ответа в следующих старых блоках отменено. Проверять отдельные '
        'роли через role_supervision.json/evaluate_roles.py; новый детектор ещё не выполняет все '
        'требования. Глобальная граница прокола0,03% не меняется, подтверждение конкретного '
        'исторического контакта не является общим разрешением усиливать уровни ложным пробоем.\n'
        'Исправление соседнего отбора не исправляет причинный PN-граф: прежний shadow_removal '
        'остается отвергнутым. Собственные Jan14/March16, поздние усиления,59081.4 и оставшиеся '
        'уровни проверять отдельно. Активная торговая модель не заменялась.\n\n')
    prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title,rest=prior.split('\n',1)
        instructions.write_text(title+'\n\n'+standing+rest.lstrip('\n'),encoding='utf-8')
    progress=dict(id='BTC_stronger_neighbor_and_Jan14_roles',status='bounded_neighbor_candidate_verified_roles_pending',
        updated_utc=now,report=f'{OUT.name}/README.md',current_candidate=f'{OUT.name}/candidate',
        baseline_candidates=546,baseline_selected=24,shadow_candidates=641,shadow_selected_before=27,
        shadow_selected_after=25,shadow_removed=[73653.6,76200.9],exact_author_pairs=9,
        role_supervision=f'{OUT.name}/role_supervision.json',source_preferences=f'{OUT.name}/source_preferences_v12.json',
        old_author_question_resolved=True,active_model_unchanged=True,parent_removal_shadow_still_rejected=True,
        automatic_January_roles_fixed=False,overall_goal_complete=False)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path)
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_preference_source=f'{OUT.name}/source_preferences_v12.json',
            current_level_research_candidate=f'{OUT.name}/candidate',
            current_level_working_selection=f'{OUT.name}/candidate_checks/baseline_working_selection.json',
            current_author_reviewed_level_view=f'{OUT.name}/candidate_checks/baseline_working_selection.json',
            current_level_origin_diagnostics=f'{OUT.name}/candidate_checks/evaluation_summary.json',
            current_level_role_supervision=f'{OUT.name}/role_supervision.json',
            current_level_required_evaluators=[f'{OUT.name}/evaluate_roles.py',f'{OUT.name}/evaluate_preferences.py'],
            latest_BTC_neighbor_role_progress=progress,
            current_pending_author_level_review=dict(status='resolved',questions=[],
                resolution=f'{OUT.name}/question_resolution.json',independent_work_can_continue=True),
            current_standing_instructions_sha256=sha(instructions),current_handoff_sha256=sha(handoff),
            previous_state_archive_before_author97963=f'{OUT.name}/source_checkpoint/{name}')
        state['current_next_actions']=[progress]+[a for a in state.get('current_next_actions',[]) if a.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress,current_next_action=next_action,
                    latest_author_rule_resolution=f'{OUT.name}/question_resolution.json')
        save(path,state)
    write('publication_verification.json',dict(published_utc=now,checks=checks,all_checks_passed=all(checks.values()),
        active_model_changed=False,overall_goal_complete=False,parent_removal_shadow_promoted=False))
    artifacts={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*')
               if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [instructions,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        artifacts[p.relative_to(ROOT).as_posix()]=sha(p)
    write('artifact_manifest.json',artifacts)
    print(dict(checks_passed=len(checks),artifact_bindings=len(artifacts),model_changed=False),flush=True)


if __name__=='__main__':main()
