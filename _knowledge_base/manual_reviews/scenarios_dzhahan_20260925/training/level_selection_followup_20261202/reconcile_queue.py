"""Resolve the inherited level-only queue against existing decisions and the new experiments."""
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
PREVIOUS=T/'author_95420_neighbor_20261202'


def read(path):
    return json.loads(path.read_bytes())


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    items={r['id']:r for r in read(PREVIOUS/'next_actions.json')}
    done={
        'December_returned_origins': 'author_95420_neighbor_20261202/reviewed_selection.json',
        'compare_known_catalog_neighbor_with_working_levels': 'author_C02_both_Dec25_20261130/reviewed_selection.json',
        'next_day_native_working_spacing_clock': 'working_ATR_clock_20261130/report.json',
        '86113_author_quality': 'author_86113_neighbor_20261130/reviewed_selection.json',
        'historical_108455_neighbor_vs_Aug29': 'author_Aug29_neighbor_20261127/decision.json',
        'LEVEL-J0240_later_accepted_origin_with_shared_old_mirror_core': 'author_Aug29_neighbor_20261127/decision.json',
        'LEVEL-J0236_delayed_mirror_vs_author94000': 'J0240_J0236_source_roles_20261127/J0236_review/report.json',
        'D1_level_return_after_chop': 'author_chop_end_20261124/decision.json',
        'January_same_area_representative_after_chop_end': 'same_area_evidence_20261124/decision.json',
        'author_group_contact_reinforcement_during_own_chop': 'chop_contact_reinforcement_20261124/decision.json'
    }
    # These checks belong to future, newly changed selections. Original cases already have results.
    controls={'source_group_regression_guard_J0218':'author_Aug29_neighbor_20261127/validation_plan/gates_final/summary.json',
              'historical_J0242':'Dec25_replay_20261127/decision.json'}
    deferred={'return_to_scenarios_training_and_returns'}
    remaining=[
        ('J0057_original_origin_credit','correct_credit_allocation','Устранить начисление исходной опоре неподтверждённой реакции после нового ЛП. Сохранить самостоятельные поздние зеркальные и лимитные подтверждения. На 91 151 измерен эффект на независимый балл; остаётся применить причинное правило при допуске и в полном отборе.', 'reaction_credit.json'),
        ('Dec25_native_94000_displaced_before_quality','partly_corrected_order','После исправления начисления реакции проверить итоговый автоматический выбор 94 000. Одно изменение порядка вернуло уровень в январе, но декабрьский отбор всё ещё предпочитает 91 151. У 100 688 сохранить локальную роль.', '2025-12-25.json'),
        ('BTC_working_neighbor_after_native_quality','automatic_selection_only','Сохранить обе подтверждённые сентябрьские границы в автоматическом отборе. Разметка готова; проверять перенос на новые ситуации и исключение действительно слабых соседей.', '2026-09-23.json'),
        ('broader_existing_level_protorgovka_reinforcement','outside_closed_wick_scope','Разобрать подтверждения существующего уровня вне реализованного близкого возврата хвостом: пересечение телом, более дальний хвост и самостоятельное ПН-основание.', None),
        ('local_LP_full_pattern_quality_consumer','quality_transfer_remaining','Проверить, как качество ТВХ у локальной линии влияет на отбор. Использовать сохранённую геометрию ЛП и контекст. Считать качество по одному количеству ЛП оснований нет.', None),
        ('J0233_further_scope_review','new_cutoffs_only','Проверить доступность группы на новых исторических срезах. Два декабрьских старта и четыре рассмотренных представителя уже проверены.', None),
        ('expand_remaining_source_groups','uncovered_groups_only','Продолжать группы, для которых в реестре и датированных отчётах нет результата по соответствующей роли. Удаления без привязки к бару рассматриваются при появлении идентифицирующего источника.', None),
        ('Aug29_neighbor_broader_history_validation','cross_instrument_started','Проверить перенос сравнения соседних уровней. Первый полный год ETH уже проверен. Остаются самостоятельный положительный случай срабатывания на другом инструменте и сверка с доступной авторской разметкой.', 'ETH_2025-01-01_after.json')
    ]
    categories=[set(done),set(controls),deferred,{x[0] for x in remaining}]
    assert sum(map(len,categories))==len(items) and set.union(*categories)==set(items)
    for path in (*done.values(),*controls.values()):
        assert (T/path).is_file()
    assert read(T/controls['historical_J0242'])['historical_J0242_at_this_cutoff_pass']
    assert read(T/controls['source_group_regression_guard_J0218'])['all_required_checks_passed']
    assert read(T/done['January_same_area_representative_after_chop_end'])['current_required_gates_passed']
    assert read(T/done['D1_level_return_after_chop'])['local_controls_passed']
    assert read(T/done['author_group_contact_reinforcement_during_own_chop'])['closed_prefix_controls_passed']
    assert not read(T/done['author_group_contact_reinforcement_during_own_chop'])['broader_protorgovka_routes_completed']
    probe=read(OUT/'reaction_credit.json')
    assert probe['score_order_reverses'] and read(OUT/'2026-09-23.json')['rejected_group_J0218']=='PASS'
    eth=[read(OUT/f'ETH_2025-01-01_{v}.json') for v in ('before','after')]
    for key in ('symbol','as_of_ms','archive_sha256','raw_identity_and_own_evidence_digest','working'):
        assert eth[0][key]==eth[1][key]
    eth_final=eth[1]['final_frame_direct_comparisons']
    assert eth_final and not any(c['preferred'] for c in eth_final)
    active=[]
    for key,status,task,new_report in remaining:
        item=dict(items[key],status=status,task=task)
        if new_report:
            assert (OUT/new_report).is_file()
            if 'report' in item:
                item['prior_report']=item['report']
            item['report']=OUT.name+'/'+new_report
        if key=='J0057_original_origin_credit':
            item['next_check']='Проверить причинное распределение силы между старой опорой и последующим ЛП в общем расчёте без ценовых исключений.'
        active.append(item)
    save(OUT/'next_actions.json',active)
    save(OUT/'task_reconciliation.json',dict(previous=PREVIOUS.name+'/next_actions.json',
        completed_in_recorded_scope=[dict(id=k,description=items[k]['task'],evidence=v) for k,v in done.items()],
        regression_controls=[dict(id=k,evidence=v) for k,v in controls.items()],
        deferred_non_level_tasks=sorted(deferred),remaining_level_task_ids=[r['id'] for r in active],
        answered_questions=PREVIOUS.name+'/questions.json',pending_author_questions=[],
        historical_deletions_with_unproven_identity=26,scope_of_count='queue items, not distinct chart lines',
        ETH_transfer=dict(closed_bars=eth[1]['closed_bars'],raw_candidates=eth[1]['raw'],working=eth[1]['working'],
                          direct_comparisons=len(eth_final),substitutions=0,author_precision_measured=False)))
    print('Completed',len(done),'controls',len(controls),'deferred',len(deferred),'remaining',len(active))


if __name__=='__main__':
    main()
