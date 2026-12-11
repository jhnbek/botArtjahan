from pathlib import Path
from datetime import datetime, timezone
from copy import deepcopy
import hashlib
import json

D=Path(__file__).resolve().parent;T=D.parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
assert not (D/'summary.json').exists()
stamp=datetime.now(timezone.utc).isoformat()
source=read(D/'source_chop_context.json')
source.update(author_followup='author_followup.json',author_followup_sha256=sha(D/'author_followup.json'),
 scope='Both LP1 and LP2 require a preceding non-crossing bar; previous-bar shape alone is insufficient.',
 scope_limits=['Exact touches and allowed luft are not crossing. Existing author 0.03% price piercing is retained.',
 'No new permission to trade chop, no cross-level LP exception, no change to ATR, PN, BSU, stops or expiry.'])
write(D/'source_chop_context.json',source)
old=read(D/'source_checkpoint/TRAINING_STATE.json')
remaining=deepcopy(old['current_next_actions'])
remaining=[q for q in remaining if q['id']!='BTC_cross_level_LP_and_existing_near_touch']
for q in remaining:
 if q['id']=='BTC_58042_confirmed_near_contact':
  q.update(status='June25_BSU_restored_after_author_chop_context_correction',
   task='Выбирать58042.6 по25июня.30июня — недоход, не новаяБСУ.30июня–1июля59081.4 — распил после пересечений28–29июня, неЛП2. Прежний вопрос о межуровневомЛП основан на неверной классификации; не повторять.')
 if q['id']=='BTC_causal_origin_lineage_before_LP_exclusions':
  q.update(status='LP_prebar_rule_corrected_in_candidate_selection_still_pending',
   task='Обязательный контекст доЛП1/ЛП2 исправлен и проверен на35тестах. Нельзя снова признаватьЛП внутри непрерывного распила. Общий PN/mirror-кандидат возвращаетJ237 и не принят; исследовать отбор при сохранении правильной классификации.')
remaining.insert(0,dict(id='activate_LP_non_crossing_prebar_rule',status='candidate_verified_runtime_feature_migration_remaining',
 task='Перенести отдельно обязательное условие предшествующего непересекающего бара дляЛП1/ЛП2 в основной алгоритм. Сначала проверить все затронутые сценарии/признаки моделей; не активировать целиком не прошедший PN/mirror-кандидат и не подменять старые обученные признаки без версионирования.'))
exact=read(D/'exact_origin_evaluation.json')
summary=dict(status='author_LP_prebar_rule_saved_and_candidate_verified_not_runtime_activated',updated_utc=stamp,
 report=D.name+'/README.md',author_rule_confirmed=True,LP1_and_LP2_guard=True,
 selected_BSU=dict(price=58042.6,date='2026-06-25'),June30_July1_at59081='chop_not_LP2',
 source=D.name+'/author_followup.json',source_sha256=sha(D/'author_followup.json'),
 exact_source_selection_coverage={k:{kk:vv for kk,vv in v.items() if not isinstance(vv,list)} for k,v in exact['results'].items()},
 selection_coverage_scope='full kept selection_audit before nearest_window_atr',
 new_context_tests=12,inherited_contracts=23,tests_passed=True,
 candidate_verification=D.name+'/candidate_verification.json',
 previous_cross_level_question=dict(status='closed_invalid_premise_corrected_by_author',general_exception_confirmed=False),
 production_promoted=False,active_model_retrained=False,overall_goal_complete=False,pending_author_questions=[],remaining=remaining)
write(D/'summary.json',summary)
rule='''

14 октября 2026: повторное обязательное уточнение автора о ЛП.
Перед ЛП одним ИЛИ двумя барами предшествующий первому бар не должен проходить
через уровень. Два и более последовательных прохода — распил, а не серия ЛП.
Не проверять только форму пары «выход–возврат». Точное касание и допустимый
люфт не считать проходом; действующая граница прокола — 0,03% цены уровня.
Для ЛП2 нужен закрытый возврат; отсутствие предшествующего бара не доказывает
условие. Сохранять зеркальность и проверки независимости от будущего.
Источник: training/level_chop_context_20261014/author_followup.json.
BTC 58042.6: БСУ25июня, а30июня — недоход.28–29июня проходят через59081.4,
поэтому30июня–1июля — распил, неЛП2. Старый вопрос о межуровневомЛП закрыт
из-за неверной классификации, а не подтверждён как общее исключение.
Правило реализовано в проверяемом алгоритме нового этапа (35 тестов),
но основная версия и модель ещё не заменены. Не считать миграцию завершённой
до проверки рабочих LP-путей и обученных признаков; обязательное правило
не отменять из-за ошибок отбора соседних уровней.
'''
(R/'AGENTS.md').write_text((D/'source_checkpoint/AGENTS.md').read_text('utf8')+rule,'utf8')
handoff='''Текущая точка продолжения: обязательный контекст ЛП, 14 октября 2026.

Этап training/level_chop_context_20261014/README.md и summary.json.
Автор повторил ранее проверенное правило: перед любым ЛП (1 или2 бара)
предыдущий бар не проходит через уровень. Иначе это распил; не распознавать
ЛП по одной паре выход–возврат. Сохранены прямые сообщения и первичная база.
В новом исследовательском коде исправлены LP1/LP2,12 новых и23 прежних теста
пройдены. Само правило подтверждено, но перенос в основной runtime ещё
не сделан: он затрагивает также входные признаки обученной модели.

BTC58042.6 снова выбран по25июня.30июня — недоход, не новаяБСУ.
30июня–1июля59081.4 теперь распил после28–29июня, неЛП2. Старый вопрос
о роли ЛП разных уровней закрыт как ошибочная постановка; не повторять.
Не приписывать автору подтверждение общего межуровневого исключения.

Полный исследовательский вариант:26 выбранных,5 из9 точных положительных,
2 из66 точных отрицательных (J185/J237), до nearest_window_atr. Он не принят
целиком.94000 сохранён,107432.6/117896.7 и другие ошибки отбора ещё остаются.
Следующее действие — отдельная миграция обязательного LP-условия в рабочие
пути и проверка обученных признаков, не перенос всего PN/mirror-эксперимента.
Все прежние задачи BTC и deferred_scenario_next_actions сохранены.
Более ранние записи ниже — история; общая задача не завершена.

'''
(R/'TRAINING_HANDOFF.md').write_text(handoff+(D/'source_checkpoint/TRAINING_HANDOFF.md').read_text('utf8'),'utf8')
ign=(D/'source_checkpoint/gitignore.before.txt').read_text('utf8')
ign+='\n# Author LP prebar context correction and closed-chart validation.\n'
for ext in ['py','log','txt']:ign+=f'!/{D.relative_to(R).as_posix()}/**/*.{ext}\n'
(R/'.gitignore').write_text(ign,'utf8')
for name in ['TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
 x=read(D/'source_checkpoint'/name)
 x.update(updated_utc=stamp,latest_BTC_LP_prebar_context=summary,
  previous_state_archive_before_BTC_LP_prebar_context=D.name+'/source_checkpoint/'+name,
  current_work_focus='author_LP_prebar_runtime_migration_and_BTC_selection',
  current_next_actions=remaining,current_next_action=remaining[0]['task'],
  author_rule_questions_open=False,pending_author_rule_questions=[],overall_goal_complete=False)
 if name=='TRAINING_STATE.json':
  x.update(current_standing_instructions_sha256=sha(R/'AGENTS.md'),current_handoff_sha256=sha(R/'TRAINING_HANDOFF.md'),latest_publication_gitignore_sha256=sha(R/'.gitignore'))
 else:
  q=next(q for q in x['tasks'] if q['id']=='reanalyze_all_author_levels_ultra_with_primary_KB')
  q.update(status='in_progress_LP_prebar_candidate_verified_runtime_migration_remaining',latest_report=D.name+'/README.md',current_remaining_work=remaining)
 write(T/name,x)
write(D/'publication_verification.json',dict(published_sha256={p.relative_to(R).as_posix():sha(p) for p in [R/'AGENTS.md',R/'TRAINING_HANDOFF.md',R/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json',D/'README.md',D/'summary.json']},production_promoted=False))
print('Saved standing LP1/LP2 rule, tests, corrected author interpretation and pending runtime migration.')
