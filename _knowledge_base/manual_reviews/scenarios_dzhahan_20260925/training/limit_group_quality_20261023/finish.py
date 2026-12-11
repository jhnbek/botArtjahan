"""Publish the verified research continuation, preserving runtime and old work."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'foundation_roles_resume_20261023'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    required = ['public_report.json','source_review/review.json','quality_review/review.json',
                'quality_review/verification.json','contact_62810/report.json','role_evaluation/report.json',
                'neighbor_rule_review/review.json']
    report_hashes = {}
    for name in required:
        obj = read(OUT/name)
        assert obj.get('all_checks_passed') is True, name
        for source, digest in obj.get('source_hashes', {}).items():
            assert sha(ROOT/source)==digest, (name,source)
        report_hashes[name] = sha(OUT/name)
    for name in ('runtime_before.json','active_inputs_before.json'):
        assert all(sha(ROOT/p)==h for p,h in read(OUT/name).items()), name
    assert len(read(OUT/'runtime_before.json'))==191
    for name in ('AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        path = ROOT/name if name.endswith('.md') else T/name
        assert sha(path)==sha(OUT/'source_checkpoint'/name), name
    public = read(OUT/'public_report.json')
    assert public['raw_after']==687 and public['working_after']==20
    evaluation = read(OUT/'result/author_evaluation.json')
    assert evaluation['passes_all_author_constraints']
    write(OUT/'result/legacy_author_evaluation.json', evaluation['legacy_evaluation'])
    progress = dict(id=OUT.name,updated_utc=datetime.now(timezone.utc).isoformat(),
        status='verified_existing_limit_group_quality_research_active',
        candidate=OUT.name+'/candidate',result=OUT.name+'/result',report=OUT.name+'/README.md',
        public_report=OUT.name+'/public_report.json',quality_review=OUT.name+'/quality_review/review.json',
        role_evaluation=OUT.name+'/role_evaluation/report.json',contact_review=OUT.name+'/contact_62810/report.json',
        raw_count=687,working_count=20,raw_profiles_and_scores_unchanged=True,
        changed_audit_prices=[59081.4],hard_channel_group_gap_fixed=True,
        current59081_rejection='nearby_stronger_level_within_snapshot_author_ATR',
        author59081_keep_fully_reconciled=False,late62810_contact_integrated=False,
        general_limit_group_coverage_complete=False,production_promoted=False,
        model_retrained=False,profit_recomputed=False,overall_goal_complete=False)
    action = (
        'Продолжить с limit_group_quality_20261023/README.md. Активный исследовательский '
        'кандидат candidate, результат result. Полный публичный расчёт701 закрытого D1 '
        'с новым PN-контекстом: все687 профилей/баллов прежние,20 рабочих линий. '
        'У59081,4 устранён ложный отказ weak_channel_interior: подтверждённая лимитная '
        'группа5/24июня и самостоятельная обычная реакция теперь учитываются, usable '
        'после close24июня, без backdating. Чужие/собственные LP/chop, ×0.75 и прежний '
        'отбор соседей сохранены. Текущий отказ59081 теперь nearby_stronger_level_within_snapshot_author_ATR: '
        '58042,6 сильнее, зазор0.758 текущегоATR. Это старый исследовательский численный '
        'фильтр, не новое авторское правило; согласование с сохранённым keep_visible '
        'ещё не завершено. Автору задан вопрос об области прежней отмены минимального '
        'расстояния: распространяется ли она и на старый1ATR. До ответа фильтр не менять; '
        'не возвращать отменённый минимум3.5% и его ATR-пересчёты. Контакт62810/13августа проверен: '
        'чужойLP относится к63232,7; собственное касание допустимо, но ещё не подключено. '
        'Его большой последующий рост нельзя автоматически приписывать нижней опоре: '
        'сверить накопление62240–65770/продолжение20августа до изменения веса. '
        'Роли71805 и97963 проверены повторно. Затем остальные группы/уровни/монеты. '
        'Торговая модель/191runtime-файл прежние; доходность не пересчитана. '
        'Общее обучение не завершено.'
    )
    marker = 'BTC, 23 октября 2026: limit_group_quality_20261023 — лимитная группа в проверке качества канала.'
    for name in ('AGENTS.md','TRAINING_HANDOFF.md'):
        path = ROOT/name
        text = path.read_text(encoding='utf-8-sig')
        assert marker not in text
        if name=='AGENTS.md':
            title,body=text.split('\n',1)
            text=title+'\n\n'+marker+'\n'+action+'\n\n'+body.lstrip('\n')
        else:
            text=marker+'\n'+action+'\n\n'+text
        path.write_text(text,encoding='utf-8')
    ignore=ROOT/'.gitignore'
    text=ignore.read_text(encoding='utf-8')
    rule='!/'+OUT.relative_to(ROOT).as_posix()+'/**/*.py'
    if rule not in text:
        ignore.write_text(text.rstrip()+'\n\n# Verified limit group quality and source review.\n'+rule+'\n',encoding='utf-8')
    questions=OUT/'questions.json'
    if not questions.exists():
        write(questions,dict(pending_count=0,pending=[],clarification_needed=False))
    progress['pending_questions']=read(questions)['pending_count']
    for name in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json'):
        state=read(T/name)
        assert state['current_level_research_candidate']==BASE.name+'/candidate_clock'
        state.update(updated_utc=progress['updated_utc'],current_next_action=action,
            current_level_research_candidate=progress['candidate'],current_level_experimental_candidate=progress['candidate'],
            current_level_research_snapshot=progress['result']+'/snapshot.json',
            current_level_working_selection=progress['result']+'/working_selection.json',
            current_level_author_evaluation=progress['result']+'/legacy_author_evaluation.json',
            current_level_combined_author_evaluation=progress['result']+'/author_evaluation.json',
            current_level_group_evaluation=OUT.name+'/role_evaluation/71805_source_group.json',
            current_level_source_typed_role_evaluation=progress['role_evaluation'],
            current_level_historical_mirror_research=OUT.name+'/role_evaluation/97963_source_typed_roles.json',
            current_level_author_bar_review=progress['report'],
            current_level_author_bar_questions=OUT.name+'/questions.json',
            current_level_pending_author_question=read(questions)['pending'] or None,
            current_level_selection_hypothesis_status=progress['status'],
            latest_limit_group_quality_progress=progress,
            current_standing_instructions_sha256=sha(ROOT/'AGENTS.md'),
            current_handoff_sha256=sha(ROOT/'TRAINING_HANDOFF.md'),
            current_level_role_evaluator_arguments={
                '--snapshot':progress['result']+'/snapshot.json',
                '--preselection':progress['result']+'/preselection.json',
                '--working-evaluation':progress['result']+'/author_evaluation.json',
                '--output-dir':OUT.name+'/role_evaluation'})
        state['current_next_actions']=[progress]+state.get('current_next_actions',[])
        for task in state.get('tasks',[]):
            if task.get('id')=='reanalyze_all_author_levels_ultra_with_primary_KB':
                task.update(current_next_action=action,latest_report=progress['report'],latest_research_progress=progress)
            if task.get('id')=='audit_independent_or_combined_level_foundations':
                task.update(status='in_progress_limit_channel_gap_fixed_neighbor_policy_and_late_contacts_remaining',
                    latest_report=progress['report'],next_action=action)
        write(T/name,state)
    for p in OUT.rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    checks=dict(all_required_reports_passed=True,source_bindings_current=True,
        runtime191_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        previous_research_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'active_inputs_before.json').items()),
        states_consistent=all(read(T/n)['current_level_research_candidate']==progress['candidate'] for n in ('TRAINING_STATE.json','NEXT_MODEL_TASKS.json')),
        all_python_parsed=True)
    assert all(checks.values())
    write(OUT/'verification.json',dict(checks=checks,all_checks_passed=True,required_report_hashes=report_hashes,
        progress=progress,production_promoted=False,overall_goal_complete=False))
    paths=[p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json']
    paths += [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    write(OUT/'artifact_manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in paths})
    print(json.dumps(dict(saved=True,raw=687,working=20,runtime_unchanged=True)))


if __name__=='__main__':
    main()
