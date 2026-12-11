"""Persist a reviewed research continuation without replacing the trading model."""
from datetime import datetime, timezone
import json
from prepare import OUT, T, ROOT, BASE, ROLES, read, write, sha


def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    checks = {}
    def check(name, condition):
        checks[name] = bool(condition)
        if not condition: raise AssertionError(name)

    review=read(OUT/'independent_review.json')
    result=read(OUT/'result/summary.json')
    focused=read(OUT/'march_review/focused_checks.json')
    check('independent_review_passed',review['all_checks_passed'])
    check('research_only',review['research_selection_promotion_allowed'] is True
          and review['production_promotion_allowed'] is False)
    check('independent_artifacts_unchanged',all(sha(ROOT/p)==h for p,h in review['checked_hashes'].items()))
    check('prior_sources_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    check('runtime_and_active_model_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    check('focused_checks_passed',focused['all_checks_passed'])
    check('full_geometry_and_PN_unchanged',result['full_preselection_geometry_unchanged']
          and result['historical_PN_context_unchanged'] and result['current_candidates']==597)
    check('working_selection_preserved',result['selected_current']==25 and result['added']==[] and result['removed']==[])
    check('March16_own_role_and_selected',result['March16_own_role_confirmed'] and result['March16_selected'])
    check('all_10_author_constraints_pass',result['pair_count']==10 and result['all_exact_author_selection_constraints_pass'])
    check('protected_origins_preserved',all(result['protected_origins_preserved'].values()))
    check('weak_neighbors_rejected',all(result['rejected_neighbors_stay_rejected'].values()))
    check('research_selection_guard',result['eligible_for_bounded_research_selection'])
    check('Nov13_not_claimed_complete',result['Jan14_all_reviewed_roles_match'] is False)
    active=read(T/'ACTIVE_SCENARIO_MODEL.json')
    check('active_model_matches_manifest',sha(ROOT/active['model_path'])==active['model_sha256'])
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить BTC с remaining_roles_resume_20261016/README.md. Текущий проверенный '
        'исследовательский кандидат remaining_roles_resume_20261016/candidate_march; '
        'предпочтения прежние author_reaction_priority_20261016/source_preferences_v13.json. '
        'У74 900 собственный March16 излом признан на отдельно допущенной границе канала; '
        '597 исходных опор, PN-контекст и набор25 линий сохранены,10 точных авторских '
        'ограничений выполнены. Роль доступна только на закрытом срезе с готовыми '
        'свидетельствами, не задним числом наMarch16. Численные пороги прежние; '
        'новая структурная интерпретация является исследовательской, не новой цитатой автора. '
        'Следующие задачи: Nov13/97963.2 — отделить историческое зеркальное соответствие '
        'от обычного касания/ЛП; June5/59081.4 — проверить область чужого chop-запрета '
        'для собственного основания и June24 подтверждения. Не отменять исторические '
        'PN-границы при каждом пересечении, не расширять порог0,03% по одному примеру, '
        'не превращать слабую59081.4 в отрицательную метку существования. Она уступает '
        '58042.6 в рабочем наборе. Старые ответы автора по этим случаям сохранены; '
        'повторно их не спрашивать. Затем продолжить оставшиеся уровни и общую силу движения. '
        'Торговая модель не заменена, общая цель не завершена.'
    )
    title='Продолжение BTC, 16 октября 2026: собственный мартовский излом74 900.'
    handoff=ROOT/'TRAINING_HANDOFF.md'
    note=(title+'\nЭтап training/remaining_roles_resume_20261016/README.md. '
          'Сверка с авторскими разборами и первичными материалами сохранена; '
          'проверка всех597 кандидатов не изменила25 рабочих линий.\n'+next_action+'\n\n')
    prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(title):handoff.write_text(note+prior,encoding='utf-8')
    instructions=ROOT/'AGENTS.md'
    marker='Актуальное продолжение BTC, 16 октября 2026: remaining_roles_resume_20261016.'
    standing=(marker+'\n'+next_action+'\n'
        'Дополнительная роль не расширяет native/PN-граф происхождения и не отменяет '
        'старый допуск либо канальные отказы. Полный current-asof результат консервативно '
        'фиксирует доступность роли последним закрытым баром; апрельские проверки '
        'сохранены отдельно и не являются доказательством самого раннего момента. '
        'Проверка Nov13 остаётся незавершённой: авторское положительное подтверждение '
        'уже известно, но универсальный автоматический критерий ещё не реализован.\n\n')
    prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        first,rest=prior.split('\n',1)
        instructions.write_text(first+'\n\n'+standing+rest.lstrip('\n'),encoding='utf-8')
    progress=dict(id='BTC_March16_own_channel_origin',status='bounded_research_role_verified',
        updated_utc=now,report=f'{OUT.name}/README.md',candidate=f'{OUT.name}/candidate_march',
        source_preferences=f'{BASE.name}/source_preferences_v13.json',raw_candidates=597,
        selected_before=25,selected_after=25,selected_set_unchanged=True,
        protected_origins=7,exact_constraints=10,fully_represented_pairs=6,absent_disfavored_pairs=4,
        source_review=f'{OUT.name}/march_review/source_review.json',
        independent_review=f'{OUT.name}/independent_review.json',
        known_author_answers_preserved=True,all_author_roles_complete=False,
        all_selected_origins_author_approved=False,model_retrained=False,
        production_promoted=False,overall_goal_complete=False)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path)
        before=read(OUT/'source_checkpoint'/name)
        check(name+'_model_preserved',state['current_model']==before['current_model']
              and (T/state['current_model']).resolve()==(ROOT/active['model_path']).resolve())
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_research_candidate=f'{OUT.name}/candidate_march',
            current_level_experimental_candidate=f'{OUT.name}/candidate_march',
            current_level_working_selection=f'{OUT.name}/result/working_selection.json',
            current_level_origin_diagnostics=f'{OUT.name}/result/summary.json',
            current_level_required_evaluators=[f'{BASE.name}/evaluate_preferences.py',f'{ROLES.name}/evaluate_roles.py'],
            latest_BTC_March16_own_channel_progress=progress,
            previous_state_archive_before_remaining_roles=f'{OUT.name}/source_checkpoint/{name}',
            current_standing_instructions_sha256=sha(instructions),current_handoff_sha256=sha(handoff))
        state['current_next_actions']=[progress]+[r for r in state.get('current_next_actions',[]) if r.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress,current_next_action=next_action)
        check(name+'_task_queue_preserved',[r.get('id') for r in state.get('tasks',[])]==[r.get('id') for r in before.get('tasks',[])])
        save(path,state)
    scope=read(OUT/'scope.json')
    scope.update(current_candidate_accepted=True,accepted_research_candidate=f'{OUT.name}/candidate_march',
                 previous_accepted_candidate=f'{BASE.name}/candidate',only_March16_role_completed=True,
                 all_objectives_complete=False)
    write('scope.json',scope)
    write('publication_verification.json',dict(published_utc=now,checks=checks,
        all_checks_passed=all(checks.values()),promoted_as_current_research_candidate=True,
        production_promoted=False,active_model_changed=False,overall_goal_complete=False))
    manifest={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*')
              if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts}
    for p in [instructions,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        manifest[p.relative_to(ROOT).as_posix()]=sha(p)
    write('artifact_manifest.json',manifest)
    print(dict(checks_passed=len(checks),artifact_bindings=len(manifest),active_model_changed=False),flush=True)


if __name__=='__main__':main()
