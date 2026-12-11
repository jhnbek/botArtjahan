"""Checkpoint previous handoff/state and publish this bounded research stage."""
from datetime import datetime, timezone
from pathlib import Path
import shutil
from replay import OUT, T, ROOT, read, write, sha


def main():
    checkpoint = OUT/'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    docs = [ROOT/'TRAINING_HANDOFF.md', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json', ROOT/'.gitignore']
    for path in docs:
        shutil.copy2(path, checkpoint/path.name)
    before_code = {p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    active = T/'ACTIVE_SCENARIO_MODEL.json'
    before_code[active.relative_to(ROOT).as_posix()] = sha(active)
    stamp = datetime.now(timezone.utc).isoformat()
    stage = dict(status='diagnostic_complete_candidate_not_promoted_author_comparison_pending',
        report='level_neighbor_priority_20261014/README.md', date=stamp,
        candidate_rows=546, exact_baseline_replay=True,
        full_regeneration_and_future_bar_check_passed=True,
        working_algorithm_changed=False, active_model_changed=False,
        general_quality_improvement_proven=False,
        author_question='BTC: почему19мая107134.3 хуже29августа107432.6 при уже учтённых20мая/7июля?',
        remaining='Сравнение собственных оснований и границы переноса чужого ЛП на ранее подтверждённый уровень.')
    bnb = dict(id='BNB_profit_difference_level_selection_audit',
        status='deferred_diagnostic_saved_BTC_remains_priority',
        task='Раздельно проверить потерю старых выигрышейBNB:5сентября717.1 — новый обязательный LP-prebar;21и25сентября781.1 — смена/отсутствие уровня. Не отменять подтверждённые правила ради исхода сделки.',
        sources=['portfolio_sep_2r_20261007/signals/BNBUSDT.json',
                 'portfolio_sep_3r_current_20261014/signals/BNBUSDT.json',
                 'portfolio_sep_3r_exit_followup_20261014/README.md'],
        attribution_complete=False)
    for source in bnb['sources']:
        assert (T/source).is_file(), source
    write('deferred_BNB_task.json', bnb)
    for path in [T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        data = read(path)
        data['updated_utc'] = stamp
        data['level_neighbor_priority_20261014'] = stage
        data['overall_goal_complete'] = False
        data['current_work_focus'] = 'BTC_foundation_confirmation_and_neighbor_selection'
        data['current_next_action'] = 'Уточнить авторское сравнение19мая/29августа; проверить область чужого ЛП117374.5→подтверждение117896.7. Перестановка приоритета зеркала не принята; LP-prebar и активная модель неизменны.'
        if path.name == 'NEXT_MODEL_TASKS.json':
            actions=data['current_next_actions']
            actions.insert(1,dict(id='BTC_neighbor_priority_diagnostic',**stage))
            if not any(item['id']==bnb['id'] for item in actions):
                actions.append(bnb)
        path.write_text(__import__('json').dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    handoff = ROOT/'TRAINING_HANDOFF.md'
    prefix = ('Продолжение уровней BTC: training/level_neighbor_priority_20261014/README.md.\n'
        'Воспроизведён отбор546кандидатов;138замен на соседей объяснены по решающему\n'
        'критерию. Перестановка силы и точности зеркала не вернула107432.6, не принята.\n'
        'Полный расчёт и проверка будущего бара прошли. У117896.7 отдельно доказано\n'
        'удаление подтверждения18сентября из-за ЛП чужого117374.5; универсальное\n'
        'исключение не введено. Автор предложил пояснить выбор: ожидается сравнение\n'
        'опор19мая107134.3 и29августа107432.6; картинкаBTC_107432_vs_107134_v2.png.\n'
        'Предыдущие пояснения20мая/7июля сохраняются. Рабочий код/модель не менялись.\n'
        'BNB-разница доходности записана отдельной задачей; приоритет остаётся BTC.\n\n')
    handoff.write_text(prefix+handoff.read_text('utf8'),'utf8')
    ignore = ROOT/'.gitignore'
    addition = '\n# BTC neighbor-choice diagnostics and reproducible research scripts.\n!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/level_neighbor_priority_20261014/**/*.py\n'
    ignore.write_text(ignore.read_text('utf8')+addition,'utf8')
    assert all(sha(ROOT/p)==v for p,v in before_code.items())
    write('publication_verification.json',dict(runtime_and_active_model_unchanged=True,
        runtime_sha256=before_code, previous_document_sha256={p.name:sha(checkpoint/p.name) for p in docs},
        publication_document_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in docs},
        author_answer_pending=True, overall_goal_complete=False))
    write('artifact_manifest.json', {p.relative_to(OUT).as_posix():sha(p)
        for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts})
    print('Published checkpoint, bounded diagnostic, pending author comparison and deferred BNB task.')


if __name__=='__main__': main()
