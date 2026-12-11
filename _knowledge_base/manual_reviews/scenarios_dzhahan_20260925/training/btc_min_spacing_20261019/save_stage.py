"""Publish the explicit spacing rule and verified, not promoted candidate."""
import argparse
from datetime import datetime, timezone
from record_rule import OUT, T, ROOT, OLD, BASE, read, write, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    if args.verify:
        bindings=read(OUT/'artifact_manifest.json')
        runtime=read(OUT/'runtime_before.json')
        assert all(sha(ROOT/p)==h for p,h in {**bindings,**runtime}.items())
        print({'artifacts':len(bindings),'runtime':len(runtime),'verified':True})
        return
    checks={}
    def check(name, value):
        checks[name]=bool(value)
        assert value,name
    for name in ['record_verification.json','atr_conversion.json','spacing_review.json','independent_spacing_review.json']:
        data=read(OUT/name)
        flag=data.get('all_checks_passed',data.get('all_technical_checks_passed'))
        check(name+':technical_checks',flag is True)
        check(name+':source_hashes',bool(data.get('source_hashes')) and
              all(sha(ROOT/p)==h for p,h in data['source_hashes'].items()))
    review=read(OUT/'spacing_review.json')
    independent=read(OUT/'independent_spacing_review.json')
    check('not_promoted',review['selection_promotion_allowed'] is False
          and independent['full_selection_promotion_allowed'] is False
          and independent['research_candidate_update_allowed'] is False)
    runtime=read(OUT/'runtime_before.json')
    check('runtime191_unchanged',len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items()))
    old_prefix=OLD.relative_to(ROOT).as_posix()+'/'
    old_bindings={p:h for p,h in read(OLD/'artifact_manifest.json').items() if p.startswith(old_prefix)}
    check('previous_stage_frozen',all(sha(ROOT/p)==h for p,h in old_bindings.items()))
    states={}
    for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        check(name+':preflight',sha(T/name)==sha(OUT/'source_checkpoint'/name))
        state=read(T/name)
        check(name+':baseline',state['current_level_research_candidate']==BASE.name+'/candidate')
        check(name+':preference',state['current_level_preference_source']==OLD.name+'/source_preferences_v17.json')
        check(name+':model',state['current_model']=='LP_runtime_guard_20261014/model.json')
        states[name]=state
    for name in ['AGENTS.md','TRAINING_HANDOFF.md']:
        check(name+':preflight',sha(ROOT/name)==sha(OUT/'source_checkpoint'/name))
    kb=read(OUT/'kb_alignment.json')
    check('primary_KB_current',all(sha(ROOT/p)==h for p,h in kb['source_hashes'].items()))
    now=datetime.now(timezone.utc).isoformat()
    next_action=(
        'Продолжить BTC с btc_min_spacing_20261019/README.md. Новое явное правило автора: '
        'между рабочими D1-уровнями BTC минимум 3,5%; равенство допускается. Выбирать сильнейший '
        'из близких, не отрицая существование удалённого из рабочего набора уровня. '
        'Это заменяет прежнее отсутствие численного порога BTC и условно ограничивает разрешение '
        '104 203,9. Разметка source_preferences_v18.json сохраняет старые данные. '
        'Процентная формула проекта: (верхний-нижний)/нижний. Для 15 мая 2025 на открытии '
        'авторский ATR=2938,28; 3,5% от104203,9=$3647,1365=1,24125ATR, после закрытия=1,26628ATR. '
        'Для также обсуждавшегося12мая/100688: priorATR2059,66;3,5%=$3524,08=1,71100ATR, '
        'после закрытия=1,76042ATR. Эти даты и базы не смешивать. '
        'Не превращать этот пересчёт в постоянный порог ATR и не переносить3,5% на другие активы. '
        'В candidate реализован отдельный последний фильтр BTC/D1 с явными symbol/interval; '
        'исходные основания, ATR, баллы и остальные активы сохранены. Проверка598профилей дала25→15 '
        'рабочих линий, ранее исключённые не возвращены. Целевая104203,9 уступила107432,6. '
        'Однако81787 уступила уже признанной слабой83774,3/6апреля, а90025 уступила88539,9; '
        'это нерешённая оценка силы, не повод отменять новый минимум. Потеря125849,7 рядом123742,2 '
        'отдельно связана с новым запретом совместного присутствия и требует сравнения силы; '
        'не превращать прежние положительные метки в отрицательные. Проверенный код сохранён, '
        'но полный новый рабочий набор не продвинут. Прежний active research candidate '
        'author_90025_review_20261019/candidate остаётся диагностическим baseline и НЕ выполняет '
        'новый минимум3,5%; не выдавать его за готовый совместимый BTC-отбор. '
        'Следующее действие: исправить общую оценку силы слабых локальных линий и подтвердить '
        'сравнения новых близких пар, затем повторить отбор с обязательным новым фильтром. '
        'По6апреля ответ уже есть, повторно его не спрашивать. Старые вопросы12мая/100688 '
        'и13апреля/86099 сохранены без новых ответов. Торговая модель и191runtime-файл прежние, '
        'переобучения и расчёта прибыли не было. Общая работа продолжается.')
    marker='Актуальное продолжение BTC, 19 октября 2026: btc_min_spacing_20261019.'
    agents=ROOT/'AGENTS.md'
    title,body=agents.read_text(encoding='utf-8-sig').split('\n',1)
    agents.write_text(title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n'),encoding='utf-8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(marker+'\n'+next_action+'\n\n'+handoff.read_text(encoding='utf-8-sig'),encoding='utf-8')
    progress=dict(id='BTC_min_spacing_3_5_author_20261019',updated_utc=now,
        status='rule_implemented_strength_comparison_still_incomplete',report=OUT.name+'/README.md',
        candidate=OUT.name+'/candidate',review=OUT.name+'/spacing_review.json',
        independent_review=OUT.name+'/independent_spacing_review.json',
        author_rule=OUT.name+'/author_instruction.json',ATR_conversion=OUT.name+'/atr_conversion.json',
        minimum_percent=3.5,scope='BTC_D1_working_selection',production_promoted=False,
        research_candidate_promoted=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=now,current_next_action=next_action,
            current_level_preference_source=OUT.name+'/source_preferences_v18.json',
            current_level_author_bar_review=OUT.name+'/README.md',
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=OUT.name+'/questions.json',
            current_pending_author_level_review=dict(
                status='May12_and_previous_Apr13_pending_BTC_spacing_now_explicit',
                questions=OUT.name+'/questions.json',
                pending_ids=[q['id'] for q in read(OUT/'questions.json')['pending']],
                resolved_ids=[q['id'] for q in read(OUT/'questions.json')['resolved']],
                independent_work_can_continue=True),
            current_level_spacing_candidate=OUT.name+'/candidate',
            current_level_spacing_policy=OUT.name+'/author_instruction.json',
            current_level_unaccepted_candidate_review=OUT.name+'/spacing_review.json',
            current_level_selection_hypothesis_status='BTC35_floor_verified_strength_selection_not_ready',
            current_level_research_candidate_complies_with_latest_BTC_spacing=False,
            latest_BTC_min_spacing_progress=progress,
            previous_state_archive_before_BTC_min_spacing=OUT.name+'/source_checkpoint/'+name,
            current_standing_instructions_sha256=sha(agents),current_handoff_sha256=sha(handoff))
        state['current_next_actions']=[progress]+[x for x in state.get('current_next_actions',[]) if x.get('id')!=progress['id']]
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(latest_research_progress=progress,current_next_action=next_action)
        (T/name).write_text(__import__('json').dumps(state,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    write('verification.json',dict(checks=checks,all_checks_passed=True,
        author_rule_saved=True,candidate_verified_not_promoted=True,runtime_changed=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and p.name!='artifact_manifest.json' and '__pycache__' not in p.parts]
    paths += [agents,handoff,ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write('artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print({'checks':len(checks),'artifacts':len(paths),'minimum_BTC_percent':3.5,'selection_promoted':False})


if __name__=='__main__':
    main()
