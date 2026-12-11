"""Promote a verified research candidate only, preserving trading/model files."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'weak_68839_continuation_20261020'
PREVIOUS=T/'sept20_breakout_attribution_20261021'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    reports={}
    for name in ('prefix_PN/report.json','result/verification.json',
                 'integration_review/review.json','april_remainder/review.json'):
        report=reports[name]=read(OUT/name)
        assert report['all_checks_passed'],name
        for path,digest in report.get('source_hashes',{}).items():
            assert sha(ROOT/path)==digest,(name,path)
    verification=reports['result/verification.json']
    assert verification['counts']==dict(raw=598,working_before=23,working=22,displayed=4,changed_audit_rows=1)
    assert verification['selected_removed']==[80092.3] and not verification['selected_added']
    evaluation=read(OUT/'result/author_evaluation.json')
    legacy=evaluation['legacy_evaluation']
    assert all(legacy['integrity'].values())
    assert legacy['failed_unary_ids']==['A20261019_APR6_EXISTS_WEAK_LOCAL']
    assert not any(legacy[k] for k in ('failed_pair_ids','failed_manual_target_ids','failed_scoped_selection_ids'))
    assert evaluation['selection_overrides_evaluation']['passes']
    assert not evaluation['passes_all_author_constraints']
    runtime,active=(read(OUT/n) for n in ('runtime_before.json','active_inputs_before.json'))
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in {**runtime,**active}.items())
    names=('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')
    states={n:read(T/n) for n in names}
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',*(T/n for n in names)):
        assert sha(p)==sha(OUT/'source_checkpoint'/p.name),p
    assert all(s['current_level_research_candidate']==BASE.name+'/candidate' for s in states.values())
    prefs=PREVIOUS.name+'/source_preferences_v28.json'
    assert all(s['current_level_preference_source']==prefs for s in states.values())
    questions=read(PREVIOUS/'questions.json');assert not questions['pending']
    next_action=(
        'Продолжить с native_breakout_attribution_20261021/README.md. Текущий исследовательский кандидат '
        'native_breakout_attribution_20261021/candidate, результат result/working_selection.json, '
        'предпочтения sept20_breakout_attribution_20261021/source_preferences_v28.json. '
        'Поправка 80 092,3 подключена к общему расчёту из OHLC: независимая граница 81 787 '
        'доказывается повторным восстановлением полного исторического PN-контекста до ПН. '
        'Сохранённый ledger и авторские цены не входят в детектор. Все 598 строк нативного расчёта '
        'совпали с проверенным опытом; полный публичный пересчёт совпал с нативным. '
        'Рабочий набор 23→22, удалена только 80 092,3; остальные 597 строк без изменений. '
        'Точная четырёхбаровая последовательность/удержание PNclose — ограниченная инженерная гипотеза, '
        'не универсальные пороги автора. Доказано историческое структурное основание границы, '
        'не полный рабочий выбор в каждом историческом префиксе. По явным требованиям v28 остаётся '
        '83 774,3. См. april_remainder/review.json: апрельский рост через соседнюю границу и '
        'декабрьское восстановление внутри самого LP-бара требуют отдельных причинных доказательств; '
        'сентябрьскую последовательность не расширять для их удаления. Следующий шаг — наблюдение '
        'same-bar LP recovery с доказательством ранее существовавшей границы-владельца движения, '
        'сохранить подтверждение Sep18/117896.7. Не переносить Dec17 hold85211 назад к Dec1 и не '
        'возвращать отвергнутые широкие маски чужих ЛП/штрафы. Использовать объединённый '
        'remaining_strength_review_20261020/evaluate_working_targets.py с --preferences v28. '
        'Причины отказа от Apr6 и Dec1 известны, повторных вопросов не нужно. Далее роли 97 963,2, '
        'остальные уровни и монеты. Минимум BTC 3,5% отменён, 100 688 локальный. Модель и '
        '191 файл рабочего торгового кода не изменены; общая задача не завершена.')
    marker='Подключение BTC, 21 октября 2026: native_breakout_attribution_20261021 (v28).'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        p=ROOT/name;text=p.read_text(encoding='utf-8-sig');assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1);text=title+'\n\n'+marker+'\n'+next_action+'\n\n'+body.lstrip('\n')
        else:text=marker+'\n'+next_action+'\n\n'+text
        p.write_text(text,encoding='utf-8')
    progress=dict(id='BTC_native_breakout_attribution_20261021',
        updated_utc=datetime.now(timezone.utc).isoformat(),
        status='verified_native_research_candidate_active_remaining_Apr6',
        report=OUT.name+'/README.md',preferences=prefs,candidate=OUT.name+'/candidate',
        working_selection=OUT.name+'/result/working_selection.json',
        evaluation=OUT.name+'/result/author_evaluation.json',
        questions=PREVIOUS.name+'/questions.json',pending_questions=0,
        working_before=23,working_after=22,removed=[80092.3],added=[],
        unchanged_other_audits=597,fresh_public_OHLC_pipeline_verified=True,
        historical_prefix_PN_recomputed=True,remaining_exact_working_failure=83774.3,
        active_research_candidate_changed=True,production_promoted=False,
        model_retrained=False,profit_evaluated=False,overall_goal_complete=False)
    for name,state in states.items():
        state.update(updated_utc=progress['updated_utc'],current_next_action=next_action,
            previous_level_research_candidate=state['current_level_research_candidate'],
            current_level_research_candidate=progress['candidate'],
            current_level_experimental_candidate=progress['candidate'],
            current_level_working_selection=progress['working_selection'],
            current_level_author_evaluation=OUT.name+'/result/legacy_author_evaluation.json',
            current_level_combined_author_evaluation=progress['evaluation'],
            current_level_origin_diagnostics=OUT.name+'/result/native_attribution.json',
            current_level_attribution_experiment=OUT.name+'/result/verification.json',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=progress['questions'],
            current_level_pending_author_question=None,
            current_level_selection_hypothesis_status='bounded_native_breakout_attribution_research_active',
            latest_BTC_native_attribution_progress=deepcopy(progress),
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'))
        state['current_pending_author_level_review'].update(status='all_current_questions_resolved',
            questions=progress['questions'],pending_ids=[],independent_work_can_continue=True)
        state['current_next_actions']=[deepcopy(progress)]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=next_action,latest_report=progress['report'],
                            latest_research_progress=deepcopy(progress))
        write(T/name,state)
    checks=dict(reports_and_sources_verified=True,
        candidate_and_result_links_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate']
            and read(T/n)['current_level_working_selection']==progress['working_selection'] for n in names),
        previous_artifacts_and_runtime191_preserved=all(sha(ROOT/p)==h for p,h in {**active,**runtime}.items()),
        current_v28_preserved=all(read(T/n)['current_level_preference_source']==prefs for n in names),
        root_state_hashes_match=all(read(T/n)['current_handoff_sha256']==sha(ROOT/'TRAINING_HANDOFF.md')
            and read(T/n)['current_standing_instructions_sha256']==sha(ROOT/'AGENTS.md') for n in names),
        partial_result_not_marked_complete=not progress['overall_goal_complete'])
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,
        active_research_working_count=22,remaining_working_failure=83774.3,pending_questions=0,
        report_check_counts={n:len(r['checks']) for n,r in reports.items()},
        model_retrained=False,production_promoted=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths.extend([ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*(T/n for n in names)])
    write(OUT/'artifact_manifest.json',{rel(p):sha(p) for p in paths})
    print(dict(saved=True,research_working=22,remaining_working_failure=83774.3,pending_questions=0))

if __name__=='__main__':main()
