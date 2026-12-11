"""Advance only the independently verified observation research checkpoint."""
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, read, write, sha


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def main():
    checks = {}
    def check(name, value):
        checks[name] = bool(value)
        if not value:
            raise AssertionError(name)
    review = read(OUT/'independent_review.json')
    result = read(OUT/'result/summary.json')
    check('independent_review_pass', review['all_checks_passed'])
    check('observation_research_allowed', review['observation_integration_allowed']
          and review['research_candidate_update_allowed'])
    check('no_behavior_or_production_promotion', not review['selection_behavior_change_allowed']
          and not review['production_promotion_allowed'])
    for filename, label in [('source_bindings.json', 'prior_sources'), ('runtime_before.json', 'runtime')]:
        check(label+'_unchanged', all(sha(ROOT/p)==h for p,h in read(OUT/filename).items()))
    check('review_bindings_current', all(sha(ROOT/p)==h for p,h in review['checked_hashes'].items()))
    check('native_snapshot_identical', result['snapshot_without_observations_unchanged'])
    check('native_raw_and_decisions_identical', result['current_candidates']==598
          and not result['new_raw_prices'] and not result['removed_raw_prices']
          and not result['changed_existing_raw_prices'] and not result['changed_audit_prices'])
    check('PN_graph_identical', result['historical_PN_context_unchanged'])
    check('working_selection_identical', result['selected_current']==25
          and not result['added'] and not result['removed'])
    check('nine_protected_origins', len(result['protected_origins_preserved'])==9
          and all(result['protected_origins_preserved'].values()))
    check('weak_neighbors_preserved', all(result['rejected_neighbors_stay_rejected'].values()))
    check('ten_exact_author_constraints', result['pair_count']==10
          and result['all_exact_author_selection_constraints_pass'])
    check('typed_confirmation_matches_without_replacing_ordinary', result['historical_relation_count']==1
          and result['source_typed_roles_match'] and result['old_Jan14_ordinary_contact_roles_match'] is False)
    check('actual_availability_checks', read(OUT/'availability/summary.json')['all_checks_passed'])
    for directory in ['observer_jan20', 'observer_before_window']:
        x=read(OUT/directory/'summary.json')
        check(directory+'_no_premature_origin_or_relation', x['focus']['97963.2'] is None
              and x['historical_relation_count']==0)
    after=read(OUT/'observer_after_window/summary.json')
    check('July14_raw_not_selected', after['focus']['97963.2']['decision']=='rejected'
          and 'same_area_qualified_origin' in after['focus']['97963.2']['reasons'])
    active=read(T/'ACTIVE_SCENARIO_MODEL.json')
    check('active_model_manifest', sha(ROOT/active['model_path'])==active['model_sha256'])
    check('primary_source_resolution', read(OUT/'source_resolution/summary.json')['all_checks_passed'])
    states={}
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        state=read(T/name); before=read(OUT/'source_checkpoint'/name)
        check(name+'_model_preserved', state['current_model']==before['current_model']
              and (T/state['current_model']).resolve()==(ROOT/active['model_path']).resolve())
        check(name+'_queue_preserved', [r.get('id') for r in state.get('tasks',[])]
              ==[r.get('id') for r in before.get('tasks',[])])
        states[name]=state
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить уровни BTC с mirror_availability_20261016/README.md. '
        'Проверенный исследовательский кандидат mirror_availability_20261016/candidate; '
        'предпочтения v13 и авторские метки сохранены. Историческая связь Nov13/Jan14 '
        'для 97 963,2 подключена только как наблюдение с нулевым вкладом в силу. '
        'Первичные материалы допускают хвост ЛП после нового подтверждающего касания; '
        'проверка использует полный PN-журнал, сохраняя чужой LP1 и независимое более позднее '
        'основание. Не присваивать старому бару новый BSU, обычное касание или силу от ЛП. '
        'Граница прокола 0,03% сохранена. 598 исходных кандидатов, все решения, 25 рабочих '
        'линий и PN-граф полностью прежние; 10 точных ограничений соблюдены. '
        'Реальные срезы: Jan20 и July13 не содержат Jan14 опоры; July14 содержит исходного '
        'кандидата, но он проигрывает 98 089,1. Внутренняя дата Jan19 не равна доступности '
        'алгоритму. Самая ранняя дата за всю историю не доказана; окно 18 месяцев не меняли. '
        'Далее остальные авторские уровни, сравнительная сила начала движения и неопределённые '
        'изменения без прямой авторской метки. Использовать первичные материалы и сохранённые '
        'ответы; по Nov13/June5/June24 новых вопросов нет. Рабочая торговая модель не заменена; '
        'общая задача не завершена.'
    )
    marker='Актуальное продолжение BTC, 16 октября 2026: mirror_availability_20261016.'
    handoff=ROOT/'TRAINING_HANDOFF.md'
    prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(marker):
        handoff.write_text(marker+'\n'+next_action+'\n\n'+prior, encoding='utf-8')
    instructions=ROOT/'AGENTS.md'
    prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title,rest=prior.split('\n',1)
        instructions.write_text(title+'\n\n'+marker+'\n'+next_action+'\n'
            'Текущая наблюдательная связь не отменяет LP1/LP2 у исходной линии. '
            'Узкая ветка старого LP1 требует полного происхождения события и независимого '
            'позднего основания; LP2, собственная зона, явные отказы, неизвестные источники '
            'и будущие события не обходятся. Исходный кандидат, рабочий отбор и фильтр '
            'ближайших отображаемых линий различаются. Архив before_full_event_coverage '
            'не использовать для продвижения.\n\n'+rest.lstrip('\n'), encoding='utf-8')
    progress=dict(id='BTC_historical_mirror_availability', status='observation_only_integration_verified',
        updated_utc=now, report=f'{OUT.name}/README.md', candidate=f'{OUT.name}/candidate',
        independent_review=f'{OUT.name}/independent_review.json',
        source_resolution=f'{OUT.name}/source_resolution',
        actual_availability=f'{OUT.name}/availability/availability_trace.json',
        raw_candidates=598, selected_levels=25, native_behavior_unchanged=True,
        exact_constraints=10, protected_origins=9, historical_relations=1,
        typed_Nov13_confirmation_complete=True, Nov13_ordinary_contact_granted=False,
        earliest_actual_availability_known=False, source_author_labels_changed=False,
        model_retrained=False, production_promoted=False, overall_goal_complete=False)
    for name in ['TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json']:
        path=T/name; state=states[name]
        state.update(updated_utc=now, current_next_action=next_action,
            current_level_research_candidate=f'{OUT.name}/candidate',
            current_level_experimental_candidate=f'{OUT.name}/candidate',
            current_level_working_selection=f'{OUT.name}/result/working_selection.json',
            current_level_origin_diagnostics=f'{OUT.name}/result/summary.json',
            current_level_historical_mirror_research=f'{OUT.name}/result/typed_author_roles.json',
            latest_BTC_historical_mirror_progress=progress,
            previous_state_archive_before_mirror_availability=f'{OUT.name}/source_checkpoint/{name}',
            current_standing_instructions_sha256=sha(instructions), current_handoff_sha256=sha(handoff))
        state['current_next_actions']=[progress]+[r for r in state.get('current_next_actions',[])
                                                if r.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress, current_next_action=next_action)
        save(path,state)
    scope=read(OUT/'scope.json')
    scope.update(accepted_as_current_research=True, accepted_candidate=f'{OUT.name}/candidate',
                 historical_mirror_observation_integrated=True, overall_goal_complete=False)
    write('scope.json',scope)
    write('publication_verification.json',dict(published_utc=now, checks=checks,
        all_checks_passed=all(checks.values()), research_observation_candidate_promoted=True,
        native_selection_changed=False, active_model_changed=False,
        production_promoted=False, overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_manifest.json'
           and '__pycache__' not in p.parts]
    paths.extend([instructions,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'])
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(dict(checks_passed=len(checks), artifact_bindings=len(paths), active_model_changed=False))


if __name__=='__main__':
    main()
