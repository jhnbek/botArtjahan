"""Publish only independently reviewed own-limit research and continuation."""
from datetime import datetime,timezone
import json
from prepare import OUT,T,ROOT,BASE,PREFERENCES,ROLES,read,write,sha

def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    checks={}
    def check(name,value):
        checks[name]=bool(value)
        if not value:raise AssertionError(name)
    review=read(OUT/'independent_review.json');result=read(OUT/'result/summary.json')
    check('independent_review_pass',review['all_checks_passed'])
    check('research_only',review['research_selection_promotion_allowed'] and not review['production_promotion_allowed'])
    check('review_bindings_current',all(sha(ROOT/p)==h for p,h in review['checked_hashes'].items()))
    check('all_prior_sources_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'source_bindings.json').items()))
    check('runtime_unchanged',all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()))
    check('only_one_independent_limit_added',result['new_raw_prices']==[59081.4] and result['current_candidates']==598)
    check('no_old_candidates_or_decisions_changed',result['changed_existing_raw_prices']==[]
          and result['removed_raw_prices']==[] and result['changed_audit_prices']==[59081.4])
    check('PN_context_unchanged',result['historical_PN_context_unchanged'])
    check('working_selection_unchanged',result['selected_current']==25 and result['added']==[] and result['removed']==[])
    check('nine_protected_origins_preserved',len(result['protected_origins_preserved'])==9
          and all(result['protected_origins_preserved'].values()))
    check('weak_neighbors_stay_rejected',all(result['rejected_neighbors_stay_rejected'].values()))
    check('all_author_constraints_pass',result['pair_count']==10 and result['all_exact_author_selection_constraints_pass'])
    check('own_limit_before_retest_absent',read(OUT/'prefix_before/summary.json')['focus']['59081.4'] is None)
    after=read(OUT/'prefix_after/summary.json')['focus']['59081.4']
    check('own_limit_present_at_retest_close',after is not None
          and after['independent_limit_foundation']['known_at_ms']==1782345600000)
    row=result['focus']['59081.4']
    check('actual_rejection_not_spacing_or_inflection',row['reasons']==['no_fast_strong_reaction']
          and row['confirmed_inflection'] is False)
    check('Nov13_ordinary_requirement_not_falsely_closed',result['old_Jan14_ordinary_contact_roles_match'] is False)
    check('Jan20_actual_missing_foundation_preserved',read(OUT/'prefix_mirror_foundation/summary.json')['focus']['97963.2'] is None)
    active=read(T/'ACTIVE_SCENARIO_MODEL.json')
    check('active_model_manifest_valid',sha(ROOT/active['model_path'])==active['model_sha256'])
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить BTC с own_limit_scope_20261016/README.md. Проверенный исследовательский '
        'кандидат own_limit_scope_20261016/candidate; прежние предпочтенияv13. '
        '59 081,4 восстановлен как собственное лимитное основание June5 с June24 подтверждением, '
        'доступное25июня00UTC. Добавлен только этот кандидат:598 исходных / прежние25рабочих '
        'линий; старые597записей и PN-граф неизменны. В рабочий набор слабое основание '
        'не проходит по no_fast_strong_reaction; не приписывать этот отказ spacing-фильтру '
        'и не превращать его в отрицание существования уровня.10 авторских ограничений '
        'выполнены,7 пар представлены обеими опорами. '
        'Далее Nov13/97963.2: первичная лекция допускает старый простой хвост как один '
        'из концов позднего зеркала. Наблюдательный прототип november_research не подключён '
        'к кандидату/оценке силы. Обычный контакт по0,03% остаётся запрещён. '
        'Полный Jan20срез не содержит Jan14основания, несмотря на внутреннюю дату '
        'Jan19в сентябрьском доказательстве; не выдавать её за реальную раннюю доступность. '
        'Проверить типизированную историческую связь и её хронологию перед подключением, '
        'затем остальные авторские уровни и силу движения. Уже полученные ответы автора '
        'по June5/June24/Nov13 не спрашивать повторно. Рабочая торговая модель не заменена; '
        'общая цель не завершена.'
    )
    heading='Продолжение BTC, 16 октября 2026: восстановлено собственное основание59 081,4.'
    handoff=ROOT/'TRAINING_HANDOFF.md';prior=handoff.read_text(encoding='utf-8-sig')
    if not prior.startswith(heading):handoff.write_text(heading+'\n'+next_action+'\n\n'+prior,encoding='utf-8')
    instructions=ROOT/'AGENTS.md';marker='Актуальное продолжение BTC, 16 октября 2026: own_limit_scope_20261016.'
    prior=instructions.read_text(encoding='utf-8-sig')
    if marker not in prior:
        title,rest=prior.split('\n',1)
        instructions.write_text(title+'\n\n'+marker+'\n'+next_action+'\n'
            'Область исключения — только доказанный собственный уровень после всех закрытых '
            'свидетельств; старые PN-линии и события чужого распила остаются. '
            'LP1/LP2, собственный прокол/распил, явные отказы и запреты без источника '
            'не обходятся. Новый путь не создаёт PN-родителей и не присваивает финальный излом.\n\n'
            +rest.lstrip('\n'),encoding='utf-8')
    progress=dict(id='BTC_independent_own_limit_scope',status='bounded_research_recovery_verified',
        updated_utc=now,report=f'{OUT.name}/README.md',candidate=f'{OUT.name}/candidate',
        independent_review=f'{OUT.name}/independent_review.json',source_review=f'{OUT.name}/source_review/source_review.json',
        raw_candidates=598,raw_added=[59081.4],prior_raw_unchanged=597,
        selected_before=25,selected_after=25,exact_constraints=10,fully_represented_pairs=7,absent_disfavored_pairs=3,
        protected_origins=9,actual_prefixes_checked=['2026-06-24T00:00:00Z','2026-06-25T00:00:00Z'],
        target_known_at_UTC='2026-06-25T00:00:00Z',target_final_selection=False,
        target_rejection='no_fast_strong_reaction',all_author_roles_complete=False,
        Nov13_ordinary_confirmation_complete=False,Nov13_prototype_integrated=False,
        model_retrained=False,production_promoted=False,overall_goal_complete=False)
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        path=T/name;state=read(path);before=read(OUT/'source_checkpoint'/name)
        check(name+'_active_model_preserved',state['current_model']==before['current_model']
              and (T/state['current_model']).resolve()==(ROOT/active['model_path']).resolve())
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_research_candidate=f'{OUT.name}/candidate',current_level_experimental_candidate=f'{OUT.name}/candidate',
            current_level_working_selection=f'{OUT.name}/result/working_selection.json',
            current_level_origin_diagnostics=f'{OUT.name}/result/summary.json',
            current_level_historical_mirror_research=f'{OUT.name}/november_research/review.json',
            latest_BTC_own_limit_scope_progress=progress,
            previous_state_archive_before_own_limit_scope=f'{OUT.name}/source_checkpoint/{name}',
            current_standing_instructions_sha256=sha(instructions),current_handoff_sha256=sha(handoff))
        state['current_next_actions']=[progress]+[r for r in state.get('current_next_actions',[]) if r.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress,current_next_action=next_action)
        check(name+'_task_queue_preserved',[r.get('id') for r in state.get('tasks',[])]==[r.get('id') for r in before.get('tasks',[])])
        save(path,state)
    scope=read(OUT/'scope.json');scope.update(accepted_as_current_research=True,
        accepted_candidate=f'{OUT.name}/candidate',own_limit_recovery_complete=True,
        historical_mirror_integration_complete=False,overall_goal_complete=False)
    write('scope.json',scope)
    write('publication_verification.json',dict(published_utc=now,checks=checks,
        all_checks_passed=all(checks.values()),research_candidate_promoted=True,
        active_model_changed=False,production_promoted=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts]
    paths.extend([instructions,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'])
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(dict(checks_passed=len(checks),artifact_bindings=len(paths),active_model_changed=False),flush=True)

if __name__=='__main__':main()
