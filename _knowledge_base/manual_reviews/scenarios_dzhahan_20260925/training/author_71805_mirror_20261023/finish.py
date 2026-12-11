"""Persist the author correction and verified isolated logic, without premature selection."""
from record_author_reply import *
import ast

def main():
    names=('registration.json','lp_source_review.json','mirror_experiment/report.json',
        'confirmation_evidence/verification.json','group_assessment.json')
    for name in names:
        data=read(OUT/name);assert data['all_checks_passed'],name
        for p,h in data.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items()),name
    assert len(read(OUT/'runtime_before.json'))==191
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    counts=read(OUT/'mirror_experiment/report.json')['counts']
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить с author_71805_mirror_20261023/README.md. Автор уточнил71 805: '
        'бар4Feb2026 и бар10Mar2026 вместе образуют зеркальный уровень, этого достаточно; '
        'единственный бар/авторскую БСУ назначать не нужно. Mar23 усиливает уровень, '
        'удачный ЛП25Mar дополнительно подтверждает существующий уровень и его отработку. '
        'Прежнюю формулировку «ЛП никогда не подтверждает уровень» не применять: '
        'запрет нового основания/обычного касания из ЛП и последующее подтверждение '
        'существующей линии — разные роли. Не объявлять автоматически каждый ЛП прибыльной '
        'сделкой или новым опорным баром. Точный ответ/group_supervision и первичные источники '
        'сохранены; старая неоднозначная связь4Feb/10Mar/23Mar с84288 разрешена в пользуL19. '
        'ВопросBTC_L19_71805_FEB4_MAR10_MAR23_BINDING закрыт, вопросов нет. '
        'Изолированные independent_mirror_certificate и confirmation_evidence проверили '
        'названную пару и поздние роли без уникальнойБСУ/PN/сильногоотхода для самого '
        'существования. Автоматическая более ранняя пара4/6Feb сохранена отдельно, '
        'авторская метка на неё не перенесена. Инвентаризация дала '+str(counts['new_existence_certificates'])+
        ' новых доказательств существования из '+str(counts['excluded_seed_endpoints'])+
        ' исключённых H/L; это НЕ новые рабочие уровни. ЧужойLP/chop контекст и часы '
        'сохранены, поздняя реакция не используется для формирования пары. Новые функции '
        'ещё не подключены в native discovery/score/working selection: проверить все '
        'побочные кандидаты, затем интегрировать доказательство пары и отдельные поздние '
        'подтверждения, прогнать полный OHLC и прежние авторские отказы. Активный '
        'reaction_credit_scope_20261023/candidate/result,19линий и v32 остаются прежними. '
        'Прохождениеv32 не считать выполнением новой групповой разметки в полномалгоритме. '
        'Далее роли97963,2 и остальные уровни/монеты. Торговая модель/191runtime-файл '
        'прежние, доходность не пересчитывалась, общая цель не завершена.')
    marker='BTC, 23 октября 2026: author_71805_mirror_20261023 — зеркало образует пара, последующий успешный ЛП подтверждает существующий уровень.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf8')
    progress=dict(id=OUT.name,updated_utc=now,
        status='author_group_roles_recorded_isolated_modules_verified_native_integration_pending',
        report=OUT.name+'/README.md',group_supervision=OUT.name+'/group_supervision.json',
        group_evaluation=OUT.name+'/group_assessment.json',questions=OUT.name+'/questions.json',
        mirror_prototype=OUT.name+'/mirror_experiment/independent_mirror_certificate.py',
        confirmation_prototype=OUT.name+'/confirmation_evidence/evidence.py',
        pending_questions=0,new_existence_certificates=counts['new_existence_certificates'],
        active_candidate_changed=False,native_group_integration_complete=False,
        successful_trade_author_label=True,automatic_PnL_measured=False,
        production_promoted=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name);assert state['current_level_research_candidate']==BASE.name+'/candidate'
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_group_supervision=progress['group_supervision'],
            current_level_group_evaluation=progress['group_evaluation'],
            current_level_author_bar_review=progress['report'],current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=None,
            latest_BTC71805_mirror_group_progress=progress,
            current_level_pending_group_integration=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        pending=state['current_pending_author_level_review']
        pending.update(status='answered_mirror_group_and_later_confirmations',questions=progress['questions'],
            pending_ids=[],resolved_ids=list(dict.fromkeys(pending.get('resolved_ids',[])+['BTC_L19_71805_FEB4_MAR10_MAR23_BINDING'])),
            independent_work_can_continue=True)
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=progress)
        write(T/name,state)
    files=list(OUT.rglob('*.py'))
    for p in files:ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_source_bindings_current=True,isolated_pair_and_confirmation_checks_pass=True,
        active_candidate_and_old_results_unchanged=all(sha(ROOT/p)==h for name in ('runtime_before.json','active_inputs_before.json') for p,h in read(OUT/name).items()),
        no_pending_question=read(OUT/'questions.json')['pending_count']==0,
        state_consistent=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate' and read(T/n)['current_level_group_supervision']==progress['group_supervision'] and read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md') and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,parsed_python_files=len(files),
        pending_questions=0,active_candidate_changed=False,native_integration_pending=True,
        production_promoted=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,pending_questions=0,isolated_logic_verified=True,
        active_working_count=19,native_integration_pending=True))

if __name__=='__main__':main()
