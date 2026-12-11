"""Publish this bounded scenario stage; preserve checkpoints and open questions."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

E=Path(__file__).resolve().parent
T=E.parent
ROOT=next(p for p in E.parents if (p/'knowledge_bot').is_dir())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))

def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def main():
    assert not (E/'publication_verification.json').exists()
    proofs=['boundary_verification.json','full_tests_verification.json',
        'case74_execution/public_verification.json','case380_replay/minute_verification.json',
        'case38_replay/minute_verification.json']
    checked=0
    for name in proofs:
        path=E/name;p=read(path)
        assert p['all_checks_passed'],name
        for field in ('code_sha256','source_sha256'):
            for rel,digest in p.get(field,{}).items():
                source=ROOT/rel
                assert sha(source)==digest,(name,field,rel)
                checked+=1
        for field in ('outputs_sha256','artifacts_sha256'):
            for rel,digest in p.get(field,{}).items():
                assert sha(path.parent/rel)==digest,(name,rel)
                checked+=1
    state=read(T/'TRAINING_STATE.json');tasks=read(T/'NEXT_MODEL_TASKS.json')
    assert state==read(E/'source_checkpoint/TRAINING_STATE.json')
    assert tasks==read(E/'source_checkpoint/NEXT_MODEL_TASKS.json')
    model=read(T/'ACTIVE_SCENARIO_MODEL.json')
    assert model==read(E/'source_checkpoint/ACTIVE_SCENARIO_MODEL.json')
    assert sha(ROOT/model['model_path'])==model['model_sha256']
    boundary=read(E/'boundary_report.json');tests=read(E/'full_tests_verification.json')
    r38=read(E/'case38_replay/minute_report.json');r380=read(E/'case380_replay/minute_report.json')
    assert boundary['cases']==404 and boundary['states']==2433 and boundary['other401_cases_unchanged']
    assert boundary['changed_scenario_ids']==[38,74]
    assert r38['SHORT_0300_removed'] and r38['first_LONG_preserved_at_0709']
    # This publisher intentionally does not call the newly surfaced later SHORT fixed.
    pending=read(E/'pending_author_38_later_direction.json')
    assert pending['status']=='awaiting_author_answer'
    now=datetime.now(timezone.utc).isoformat()
    signals=lambda r:[{k:x[k] for k in ('utc','price','action')} for x in r['signals']]
    remaining=[dict(id='case38_later_H1_direction_scope',status='awaiting_author_answer',scenario_ids=[38],
        task='Resolve whether the reviewed H1 LONG adhesion context forbids the later10:08 opposite1ATR trigger.',
        source=f'{E.name}/pending_author_38_later_direction.json'),
        dict(id='case346_prebreakout_D1_close_family',status='source_review_complete_implementation_pending',scenario_ids=[346],
        task='Evaluate the originally annotated immediate D1-close SHORT before level breakout; do not apply LP/195 distance rules outside their scope.',
        source=f'{E.name}/next_case346_source_review.json'),
        dict(id='other_learned_wait_contexts',status='remaining_source_and_M1_review',
        task='Continue remaining source-verified scenario cases; do not call every missed H1 grid point a missed trade.',
        report='scenario_entry_resume_20261009/learned_wait_candidates.json'),
        dict(id='automatic_entry_family_transfer',status='remaining',scenario_ids=[74,380],
        task='Generalize family selection from source context; current reviewed execution is not autonomous family recognition.'),
        dict(id='automatic_D1_context_transfer',status='remaining_source_bound_context',scenario_ids=[38,145,215,262,264,273,307],
        task='Validate general accumulation, rounding, approach and reaction recognition without inventing votes.')]
    latest=dict(status='reviewed_entry_families74_380_verified_38_early_veto_verified_later_scope_pending',
        updated_utc=now,report=f'{E.name}/README.md',author38_source=f'{E.name}/author_38_adhesion_resolution.json',
        author38_reaffirmation=f'{E.name}/author_38_reaffirmation.json',counts38=dict(long=2,short=2),
        early_SHORT38_removed=True,all_SHORT38_removed=r38['no_SHORT_anywhere_in_30h'],
        case38_signals=signals(r38),case380_signals=signals(r380),case74_first_LONG_UTC='2026-03-16T04:00:00Z',
        case74_previous_0500_duplicate_suppressed=True,
        minute38_public_calls=r38['actual_full_public_calls'],minute380_public_calls=r380['actual_full_public_calls'],
        boundary_report=f'{E.name}/boundary_report.json',boundary_scores=boundary['scores'],
        boundary_states=2433,boundary_cases=404,other401_cases_unchanged=True,
        full_tests=tests['test_count'],full_tests_report=f'{E.name}/full_tests_verification.json',
        model_weights_changed=False,labels_changed=False,model_sha256=model['model_sha256'],
        automatic_family_selector_implemented=False,automatic_adhesion_detector_implemented=False,
        source_reviews_are_supervision_not_blind_validation=True,profitability_evaluated=False,
        pending_author_questions=[f'{E.name}/pending_author_38_later_direction.json'],remaining=remaining)
    for document in (state,tasks):
        document['updated_utc']=now
        document['latest_entry_family_resume']=deepcopy(latest)
        document['current_next_actions']=deepcopy(remaining)
        document['current_work_focus']='remaining_scenario_direction_and_entry_tasks'
        document['overall_goal_complete']=False
        document['author_rule_questions_open']=True
        document['pending_author_rule_questions']=deepcopy(latest['pending_author_questions'])
        document['current_context_review_inputs']['entry_family_review']=f'{E.name}/entry_family_review_inputs.json'
        document['current_context_review_inputs']['h1_false_breakout_review']=f'{E.name}/h1_false_breakout_review_inputs.json'
        document['latest_full_tests']=dict(report=latest['full_tests_report'],test_count=tests['test_count'],exit_code=0,full_suite_rerun=True)
    tasks['current_next_action']='Clarify later H1 direction in38; continue source-verified remaining scenario contexts. Reviewed74/380 execution is complete.'
    for task in tasks['tasks']:
        if task['id']=='resolve_model_errors':
            task.update(status=latest['status'],latest_report=latest['report'],current_remaining_work=deepcopy(remaining),
                latest_experiment_report=latest['boundary_report'],next_focus=tasks['current_next_action'])
            task['completed_scoped_fixes']=sorted(set(task.get('completed_scoped_fixes',[]))|{74,380})
        elif task['id']=='verify_exact_execution':
            task['latest_scenario_verification']=dict(case74='closed_breakout_H1_0400_verified',
                case380='first_observed_M1_ATR_SHORT_0019_verified',
                case38='0300_SHORT_veto_verified_1008_SHORT_direction_scope_pending',report=latest['report'])
    state['previous_state_archive_before_entry_family_resume']=f'{E.name}/source_checkpoint/TRAINING_STATE.json'
    for p in ('knowledge_bot/active_scenario_model.py','knowledge_bot/scenario_author_daily_atr.py',
        'knowledge_bot/scenario_reviewed_entry_family.py','knowledge_bot/scenario_reviewed_h1_lp_veto.py',
        'tests/test_reviewed_entry_family.py','tests/test_reviewed_h1_lp_veto.py','tests/test_active_scenario_model.py'):
        state.setdefault('latest_continuation_code_sha256',{})[p]=sha(ROOT/p)
    intro=f'''Продолжение сценариев от9октября2026: entry_family_resume_20261009.

№74: исправлен LONG в04:00UTC16марта2026 после закрытия пробойногоH1.
Повторный raw-сигнал05:00 подавляется consume_once; запоздалый04:01 не разрешён.
№380: исправлен пропуск SHORT00:19UTC1декабря2025 по0.24118 после1H1ATR.
Это первые наблюдаемые минутные цены, а не доказанные исполнения ордеров.

Последний ответ по38: прилипание послеD1 без реакции на дневнойЛП поддерживает
LONG; раннийSHORT03:00 запрещён. Отменённое сообщение про опечатку не действует.
Дневной счёт2:2 сохранён, часовая предпосылка не переносится задним числом вD1.
Проверены1800минут: раннийSHORTубран; LONG07:09 сохранён. Обнаружен следующий
SHORT10:08 по2773.21 (1.042H1ATR ниже уровня). Раньше его raw-сигнал уже был,
но подавлялся после03:00. Теперь он становится первым SHORT своего цикла.
Автору задан вопрос, сохраняет ли прилипание LONG-направление и запрещает ли
этот новый вход. Вопрос открыт; нельзя писать, что всеSHORT38устранены.
Файлы: author_38_adhesion_resolution.json, pending_author_38_later_direction.json.

Проверки: {tests['test_count']} теста;2433состояния404примеров,прочие401случая
неизменны;1808publicвызовов380 и1807publicвызовов38 с причинностью и30ч.
Исправлена test-fixture для нового параметра; первый прогон сохранён как история.
Текущие reviews перечислены в TRAINING_STATE.json/current_context_review_inputs.
Семейства74/380 исполняются по явному source-bound выбору, автоматический
выбор на новых графиках ещё не реализован. МодельW и разметка сохранены.
Далее — открытая область38 и остальные сценарии. Уровни остаются в очереди;
исключённый260 и отдельное исследование прилипания не возобновлять.
Отчёт: training/{E.name}/README.md. Общая задача ещё не завершена.

---

Предыдущие точки ниже являются историей; текущие результаты указаны выше.

'''
    (ROOT/'TRAINING_HANDOFF.md').write_text(intro+(E/'source_checkpoint/TRAINING_HANDOFF.md').read_text(encoding='utf8'),encoding='utf8')
    readme=f'''Исправлены выбранные по источникам семейства входа №74 и №380. Для №38 введён запрет раннего SHORT; вопрос о более позднем SHORT остаётся открытым.

| Сценарий | Проверенный результат, UTC | Область |
| --- | --- | --- |
| 74 SOL | LONG16марта2026 в04:00; повтор05:00 подавлен | Закрытый пробойный H1; разрешение проверено до начала этого бара |
| 380 XLM | SHORT1декабря2025 в00:19 по0.24118 | Наблюдаемая цена прошла1закрытый авторскийH1ATR |
| 38 ETH | SHORT10июля2025 в03:00 запрещён; LONG07:09 сохранён | Прилипание без реакции на дневнойЛП — подтверждённая часовая предпосылка LONG |

В №38 появился первый выдаваемый SHORT в10:08 по2773.21. Сам raw-сигнал уже существовал; ранее его подавлял ранний03:00. Сейчас он проходит отдельное правило «положительное равенствоD1 + распил +1H1ATR». Автору задан [вопрос об области часового направления](pending_author_38_later_direction.json). Запрет только одного H1-события не решает этот последующий конфликт. Все SHORT в38 устранёнными не считаются.

Дневной счёт38 остаётся2:2: поджатие и закругление заLONG, ЛП и длинный подход заSHORT. Часовой контекст хранится отдельно. Слова автора и отменённое сообщение про опечатку сохранены в [источнике](author_38_adhesion_resolution.json); [последнее подтверждение](author_38_reaffirmation.json) закрепляет LONG-смысл. [Сверка первичной базы](case38/author_adhesion_context.json) различает геометрический ЛП и разрешение торговать его.

Семейство74 выбирается исходным авторским исправлением, семейство380 — исходной подписью. В runtime нет номеров сценариев, вручную заданных часов входа или будущих H1. Это всё ещё исполнение подтверждённого выбора семейства, не автоматическое распознавание семейства на новых графиках.

Проверено {tests['test_count']} теста,2433состояния404сценариев. На часовых контрольных точках изменились только38 и74; остальные401случай неизменны. Число совпадений с393положительными контрольными метками выросло33→34; противоположных сигналов0,сигналов на120WAIT-метках по-прежнему2. Эти старые WAIT-метки38 относятся к16–17часам, когда независимый LONG уже мог быть выдан в07:09. Метки не переписаны; эти числа не являются winrate.

№380:1800M1-open,1808полных вызовов,1выданный сигнал; №38:1800M1-open,1807полных вызовов. Проверены неизменность дневных предпосылок и модели, отсутствие чтения будущих OHLC, соответствие минут часовикам, исходный срок30ч, подавление повторов. Это сигналы, не сделки портфеля: стопы, исполнения и прибыльность этим этапом не оцениваются.

Отчёты: [корпус](boundary_report.json), [74](case74_execution/public_summary.json), [380](case380_replay/minute_report.json), [38](case38_replay/minute_report.json), [тесты](full_tests_verification.json). МодельW, ATR из присланного скрипта, PN High–Low1.8, правило195, разметка и исходные картинки сохранены. Дальнейшие задачи находятся в NEXT_MODEL_TASKS.json. Общая цель ещё не достигнута.

Следующий независимый случай — [№346](next_case346_source_review.json): исходная подпись требует SHORT сразу после закрытия D1, до пробоя рабочего уровня. Сверка источников выполнена, реализация и минутная проверка ещё впереди. Правила зоны для ЛП/195 сами по себе не отменяют эту отдельную семью.
'''
    (E/'README.md').write_text(readme,encoding='utf8')
    # Check exactly the maps being published, through the public active API.
    import sys
    sys.path.insert(0,str(ROOT))
    from knowledge_bot.active_scenario_model import predict_active_scenario
    from knowledge_bot.train_market_scenario_models import load_prepared_cases
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.prepare_market_training import DAY,HOUR
    from knowledge_bot.align_scenario_market import COLLECTION
    cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION,
        feature_code_root=T/'paranormal_range18_20261008/source_code/knowledge_bot')[0]}
    mappings={k:read(T/v) for k,v in state['current_context_review_inputs'].items()}
    labels=[json.loads(line) for line in (T/state['latest_training_label_view']['path']).read_bytes().splitlines()]
    bounds={row['scenario_id']:row['snapshot']['sides']['long']['confirmation']['level_bounds'] for row in labels}
    probes=[]
    for sid,minutes,price,expected in ((74,240,93.13,'long'),(380,19,0.24118,'short'),
            (38,180,2782.75,'wait'),(38,429,2810.88,'long'),(38,608,2773.21,'short')):
        c=cases[sid];at=c['signal_d1_open_time_ms']+DAY+minutes*60000;cut=at//HOUR*HOUR
        d,h=(load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly'))
        raw=predict_active_scenario(d,h,c['level'],cut,c['signal_d1_open_time_ms'],
            level_bounds=bounds[sid],price_event=dict(price=price,observed_at_ms=at),
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{k:m.get(str(sid)) for k,m in mappings.items()})
        assert raw['action']==expected and raw['execution_signal']==(expected!='wait')
        assert raw['active_model']['model_sha256']==model['model_sha256']
        probes.append(dict(scenario_id=sid,observed_at_ms=at,price=price,action=raw['action'],
            reason=raw['reason'],current_published_reviews_forwarded=True,
            pending_author_direction_scope=(sid==38 and minutes==608)))
    save(E/'published_review_smoke.json',dict(all_checks_passed=True,public_calls=len(probes),probes=probes))
    save(E/'completion_summary.json',latest)
    # The preceding stage refreshed direction reviews in STATE only. Keep
    # the task document aligned with the actual active configuration too.
    tasks['current_context_review_inputs']=deepcopy(state['current_context_review_inputs'])
    save(T/'NEXT_MODEL_TASKS.json',tasks)
    save(E/'publication_verification.json',dict(all_checks_passed=True,completed_utc=now,proofs=proofs,
        checked_source_or_artifact_hashes=checked,model_and_labels_unchanged=True,
        open_author_question_preserved=True,later_SHORT38_not_declared_fixed=True,
        source_bound_family_selection_not_claimed_autonomous=True))
    for path in E.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            state['artifacts_sha256'][path.relative_to(T).as_posix()]=sha(path)
    state['artifacts_sha256']['NEXT_MODEL_TASKS.json']=sha(T/'NEXT_MODEL_TASKS.json')
    state['current_handoff_sha256']=sha(ROOT/'TRAINING_HANDOFF.md')
    state['current_standing_instructions_sha256']=sha(ROOT/'AGENTS.md')
    state['latest_publication_gitignore_sha256']=sha(ROOT/'.gitignore')
    save(T/'TRAINING_STATE.json',state)
    print(json.dumps(dict(published=True,tests=tests['test_count'],pending38=True,model_unchanged=True)))

if __name__=='__main__':main()
