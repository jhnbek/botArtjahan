"""Save the bounded result without promoting its three-date research hook."""
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'native_breakout_attribution_20261021'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    reports={}
    for name in ('prefix_boundaries/report.json','source_scope/review.json',
                 'observer_checks.json','experiment/report.json','integration_review/review.json'):
        r=reports[name]=read(OUT/name)
        assert r['all_checks_passed'],name
        for p,h in r.get('source_hashes',{}).items():assert sha(ROOT/p)==h,(name,p)
    experiment=reports['experiment/report.json']
    assert experiment['removed']==[83774.3] and not experiment['added']
    assert experiment['counts']==dict(raw=598,before=22,after=21,changed_audits=8)
    evaluation=read(OUT/'experiment/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    assert not experiment['general_promotion_allowed']
    active,runtime=(read(OUT/n) for n in ('active_inputs_before.json','runtime_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items())
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json');states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    next_action=(
        'Продолжить с same_bar_recovery_20261021/README.md. Текущий исследовательский кандидат '
        'native_breakout_attribution_20261021/candidate сохраняет 22 рабочие линии; предпочтения v28. '
        'Ограниченный опыт на 598 опорах дал 21 линию: удалена только 83 774,3, добавлений нет, '
        'изменены 8 строк аудита, остальные 590 сохранены. Все явные требования рабочего выбора v28 '
        'прошли; 117 896,7 и 80 092,3 сохранены целиком. Опыт НЕ активирован. Свежие публичные '
        'исторические срезы до 20 апреля, 18 сентября и 1 декабря 2025 (180/331/405 баров) '
        'пересчитаны с PN-контекстом. Основания перечисляются автоматически: собственный подтверждённый '
        'ПН, излом, удержание либо закрытая собственная реакция, с проверкой цены/H/L/времени. '
        'Рабочий выбор после фильтра соседей отличается от наличия основания. Чужой ЛП внутри бара '
        'и близкое закрытие сами не различают Dec1 и принятое Sep18; собственное PN-основание '
        '117896, известное на баре 291, защищает подтверждение 331. У 83774 отдельное сильное '
        'основание не установлено; это не отрицательная авторская метка и не запрет зеркал. '
        'Опыт отдельно учитывает апрельский пробой следующим закрытием и декабрьский возврат после ЛП '
        'внутри бара; начальный возврат и отрицательные шаги сохранены. Автоматические границы '
        'опыта — 85150 и 86113,6; последняя НЕ объявляется авторским рабочим уровнем или заменой '
        '85211. Выбор по близости закрытия и распределение последующего движения остаются '
        'инженерной гипотезой. Следующий шаг — автоматический расчёт оснований на остальных датах '
        'реакций, проверка конкурирующих оснований и общий пересчёт без списка трёх дат; после '
        'этого полная интеграция в публичный расчёт из OHLC. Не переносить Dec17 hold85211 назад '
        'к Dec1 и не возвращать широкую маску чужих ЛП. Известные объяснения Apr6/Apr20/Dec1/Sep18 '
        'повторно не спрашивать. Далее роли 97963,2 и другие уровни/монеты. Минимум BTC 3,5% '
        'отменён, 100688 локальный. Модель и 191 торговый файл не изменены, доходность не '
        'пересчитывалась, общая задача не завершена.')
    marker='Продолжение BTC, 21 октября 2026: same_bar_recovery_20261021 (опыт, v28).'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_same_bar_recovery_20261021',updated_utc=datetime.now(timezone.utc).isoformat(),
        status='bounded_three_prefix_experiment_passes_v28_not_promoted',report=OUT.name+'/README.md',
        experiment=OUT.name+'/experiment/report.json',evaluation=OUT.name+'/experiment/author_evaluation.json',
        active_working_count=22,experimental_working_count=21,removed=[83774.3],added=[],
        known_working_constraints_pass_in_experiment=True,all_reaction_dates_covered=False,
        active_research_candidate_changed=False,pending_questions=0,
        production_promoted=False,model_retrained=False,profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            current_level_author_bar_review=progress['report'],
            current_level_attribution_experiment=progress['experiment'],
            current_level_selection_hypothesis_status='three_prefix_recovery_experiment_pending_generalization',
            current_level_pending_author_question=None,latest_BTC_same_bar_recovery_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],latest_research_progress=deepcopy(progress))
        write(T/name,state)
    checks=dict(all_reports_verified=True,
        active_candidate_and_result_preserved=all(read(T/n)['current_level_research_candidate']==BASE.name+'/candidate'
            and read(T/n)['current_level_working_selection']==BASE.name+'/result/working_selection.json' for n in names),
        previous_artifacts_and_runtime191_preserved=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        state_root_hashes_consistent=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names),
        limited_scope_not_promoted=not progress['active_research_candidate_changed'] and not progress['overall_goal_complete'])
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        report_check_counts={n:len(r['checks']) for n,r in reports.items()},
        active_working_count=22,experimental_working_count=21,pending_questions=0,production_promoted=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(dict(saved=True,active=22,experiment=21,pending_questions=0))

if __name__=='__main__':main()
