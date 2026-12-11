"""Record the failed ordering experiment and verified source boundaries."""
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, AUTH, read, save, sha, rel


def main():
    public=read(OUT/'public_report.json')
    evaluation=read(OUT/'result/author_evaluation.json')
    legacy=evaluation['legacy_evaluation']
    expected={'A20261019_DEC1_LP_TAIL_NOT_WORKING',
              'J0053_APR02_88560_WORKING_REJECTION_RESTORED'}
    checks=dict(
        all_native_fields_and_scores_unchanged=all(public['checks'][key] for key in (
            'same687_raw_prices','all_native_raw_fields_unchanged','all_strength_scores_unchanged',
            'all_raw_context_records_unchanged','fresh_PN_context_exact')),
        only_two_rejected_lines_added=public['added_working']==[83755.3,88560.1] and not public['removed_working'],
        correct_author_failures=set(legacy['failed_scoped_selection_ids'])==expected,
        all_other_author_groups_unchanged=not any(legacy[k] for k in
            ('failed_unary_ids','failed_pair_ids','failed_manual_target_ids')),
        not_approved=evaluation['passes_all_author_constraints'] is False,
        old_salience_predicate_exact=sha(OUT/'candidate/engine/origin_salience.py')==sha(BASE/'candidate/engine/origin_salience.py'))
    bindings={}
    for report in (public,evaluation):
        bindings.update(report.get('source_hashes',{}))
    for name in ('runtime_before.json','active_inputs_before.json'):
        guard=read(OUT/name)
        checks[name+'_unchanged']=all(sha(ROOT/p)==h for p,h in guard.items())
    checks['bound_sources_unchanged']=all(sha(ROOT/p)==h for p,h in bindings.items())
    assert all(checks.values()),checks
    extracts=[]
    sources=[
        ('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',578,628),
        ('knowledge/catalog/lectures/d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf/source_unit-0001.md',236,266)]
    for path,start,end in sources:
        p=ROOT/path;bindings[path]=sha(p)
        extracts.append(dict(path=path,sha256=sha(p),start_line=start,end_line=end,
            text='\n'.join(p.read_text(encoding='utf-8').splitlines()[start-1:end])))
    for p in (T/'confirmed_limit_strength_20261019/author_reply.json',
              T/'local_level_revision_20261020/author_reply.json',
              AUTH/'J53_review/report.json'):
        bindings[rel(p)]=sha(p)
    save(OUT/'source_review.json',dict(primary_extracts=extracts,
        independent_alternatives=['long_false_breakout_tail','later_same_price_contact'],
        mandatory_late_strong_reaction_confirmed=False,new_tail_threshold_assigned=False,
        existence_is_not_working_strength=True,source_hashes=bindings))
    save(OUT/'review.json',dict(review_checks=checks,review_checks_passed=True,
        candidate_accepted=False,active_candidate=BASE.name+'/candidate',
        failed_scoped_selection_ids=sorted(expected),working_count_experiment=22,
        working_count_active=20,raw_count=687,scores_changed=False,
        new_author_rule_inferred=False,source_hashes=bindings))
    message=(
        'Перенос самостоятельного допуска перед вытеснением соседей проверен полным прогоном '
        'eligible_representative_20261026 и отклонён: возвращает ранее отвергнутые 83755,3/1 декабря 2025 '
        'и J53/88560,1/2 апреля 2025. Все 687 исходных профилей и баллы прежние; v34 обнаруживает оба отказа. '
        'Активный исследовательский кандидат остаётся full_contact_context_20261026/candidate, результат result, '
        '20 рабочих линий и все авторские проверки проходят. База допускает длинный хвост ЛП и позднее '
        'касание как разные исключения: обязательная поздняя сильная реакция не подтверждена, нового '
        'численного порога не добавлять. Далее — качество собственного основания и принадлежность движения '
        'после накопления, затем порядок выбора соседей и остальные группы. 62810 и прежние вопросы закрыты. '
        'Runtime/модель прежние, доходность не пересчитана, общая задача не завершена.')
    marker='BTC, 26 октября 2026: eligible_representative_20261026 — порядок допуска проверен, вариант отклонён.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+message+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+message+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id=OUT.name,status='completed_experiment_rejected_existing_quality_gaps_identified',
        updated_utc=datetime.now(timezone.utc).isoformat(),report=OUT.name+'/README.md',
        verification=OUT.name+'/review.json',active_candidate=BASE.name+'/candidate',
        active_working_count=20,experiment_working_count=22,pending_questions=0,
        model_retrained=False,overall_goal_complete=False)
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        state.update(updated_utc=progress['updated_utc'],current_next_action=message,
            latest_representative_admission_progress=progress,
            current_level_unaccepted_candidate=OUT.name+'/candidate',
            current_level_unaccepted_working_selection=OUT.name+'/result/working_selection.json',
            current_level_unaccepted_evaluation=OUT.name+'/result/author_evaluation.json',
            current_level_unaccepted_candidate_review=OUT.name+'/review.json',
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        state.setdefault('current_level_rejected_experiments',[]).append(
            dict(candidate=OUT.name+'/candidate',report=OUT.name+'/review.json'))
        for task in state.get('tasks',[]):
            if task.get('id') in ('reanalyze_all_author_levels_ultra_with_primary_KB',
                                 'audit_independent_or_combined_level_foundations',
                                 'causal_channel_accumulation_reaction_attribution'):
                task.update(current_next_action=message,latest_report=progress['report'],
                            latest_research_progress=progress)
        save(T/name,state)
    p=ROOT/'.gitignore';text=p.read_text(encoding='utf-8');rule='!/'+rel(OUT)+'/**/*.py'
    if rule not in text:p.write_text(text.rstrip()+'\n'+rule+'\n',encoding='utf-8')
    save(OUT/'completion_report.json',dict(saved=True,progress=progress,
        research_candidate_not_activated=True,runtime_unchanged=True,
        current_state_hashes={rel(p):sha(p) for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json')}))
    save(OUT/'manifest.json',{rel(p):sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts})
    print('Failed ordering experiment recorded; verified full-context candidate remains active.')


if __name__=='__main__':main()
