"""Bounded source audit. Writes this stage only; no execution/label mutations."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

S=Path(__file__).resolve().parent
T=S.parent
ROOT=next(p for p in S.parents if (p/'knowledge_bot').is_dir())
sources={}

def read(path):
    p=Path(path)
    if not p.is_absolute():p=ROOT/p
    sources[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return p

def doc(path):return json.loads(read(path).read_text(encoding='utf-8'))

def quote(path,start,end):
    p=read(path); lines=p.read_text(encoding='utf-8').splitlines()
    return dict(path=p.relative_to(ROOT).as_posix(),sha256=sources[p.relative_to(ROOT).as_posix()],
                lines=[start,end],text='\n'.join(lines[start-1:end]),kind='primary_lecture_transcript')

def author(rel,field):
    p=T/rel;d=doc(p);lines=p.read_text(encoding='utf-8').splitlines()
    return dict(path=p.relative_to(ROOT).as_posix(),sha256=sources[p.relative_to(ROOT).as_posix()],
                json_pointer=field,lines=[i+1 for i,x in enumerate(lines) if '"'+field+'"' in x],
                quote=d[field],kind='saved_exact_author_words')

primary=[
 quote('knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',401,429),
 quote('knowledge/catalog/lectures/325c122a375e2d6e0ea48136d260d27ecad919260aa0343ae033b04d0f7f7b1a/transcript_segment-0001.md',487,503),
 quote('knowledge/catalog/lectures/74100fbf616867553e112942c2a95cb0db033b9a5595952dbdaf90dbab4cbb2f/transcript_segment-0003.md',363,391),
 quote('knowledge/catalog/lectures/a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/transcript_segment-0001.md',233,275),
]
authors=[author('author_whole_approach_20260929.json','author_text'),
 author('author_pullback_and_retouch_20260929.json','author_text'),
 author('author_pullback_and_retouch_20260929.json','size_answer'),
 author('direction_false_breakout_262_20261005/author_instruction.json','author_text'),
 author('compression215_resume_20261008/author_approach262_ATR.json','question'),
 author('compression215_resume_20261008/author_approach262_ATR.json','author_reply_verbatim'),
 author('general_chop_minute_audit_20261008/author_accumulation38_resolution.json','author_answer_exact')]
three=doc(T/'context_and_signal_resume_20261008/pending_author_questions.json')['questions'][0]
authors.append(dict(path=(T/'context_and_signal_resume_20261008/pending_author_questions.json').relative_to(ROOT).as_posix(),
 json_pointer='questions/0/author_answer_verbatim',quote=three['author_answer_verbatim'],kind='saved_exact_author_words'))
state=doc(S/'source_checkpoint/TRAINING_STATE.json')
index=doc(T/'author_correction_kb_alignment_20261007/context_index.json')
for rel in ['main_work_resume_20261007/README.md','automatic_context_gap_20261007/README.md',
 'automatic_d1_context_20261008/README.md','compression215_resume_20261008/automatic_approach_final_review.json',
 'compression215_resume_20261008/automatic_approach_corpus_impact.json','remove_pn264_20261008/author_instruction.json',
 'automatic_confirmation_zone_20261007/README.md','reaction_retest_resume_20261008/README.md',
 'automatic_reaction_context_20261008/README.md','paranormal_range18_20261008/README.md']:
    read(T/rel)
for p in ['AGENTS.md','knowledge_bot/scenario_daily_uninterrupted_approach.py','knowledge_bot/scenario_daily_prerequisite_ledger.py']:
    read(p)
maps={k:dict(path=v,scenario_ids=list(doc(T/v))) for k,v in state['current_context_review_inputs'].items()}
fresh=doc(S/'daily_context_inventory.json')
public=doc(S/'reviewed_context_public_comparison.json')
comparison=doc(S/'approach262_38_307_closed_H1_comparison.json')
closed=[
 dict(item='262_origin_and_ATR',status='closed',source='compression215_resume_20261008/author_approach262_ATR.json',meaning='Красные D1 26–28 мая; open26=662.8; ATR по закрытой истории25мая=14.06; путь2.078722943880571. Не округлять текущий1.996 до2 и не возвращаться к старомуTR14.'),
 dict(item='195_general_confirmation_zone',status='implemented_general_context_rule',source='automatic_confirmation_zone_20261007/README.md',meaning='При прежнем ATR+длинном подходе+распиле первый полный исходящий H1 дальше0.3% запускает ожидание0.2–0.3%; не любой полныйH1.'),
 dict(item='264_PN_question',status='closed_PN_withdrawn',source='remove_pn264_20261008/author_instruction.json',meaning='Автор отменил PN и два зависимых голоса; отдельное предыдущее близкое закрытие и исходный H1контекст сохранены.'),
 dict(item='185_307_manual03_06_timing',status='superseded_removed_from_current_mapping',source='automatic_reaction_context_20261008/README.md',meaning='Распил закрытыхH1+наблюдаемый1H1ATR; отдельные ручные03/06 и обязательныйno-reactionclassifier больше не требуются для общего пути при положительнойD1ничьей.'),
 dict(item='215_two_D1_compression',status='answered_implemented_source_bound',source='compression215_resume_20261008/author_compression215.json',meaning='Именно20–21апреля; не новый универсальный минимум2бара.'),
 dict(item='ATR_PN_feature_refit',status='implemented_verified',source='paranormal_range18_20261008/README.md',meaning='АвторскийATR и PNHighLow>=1.8 действуют. Не смешивать PN1.8, подход2, откат0.5тела и хвост10%тела.'),
 dict(item='260_and_adhesion',status='outside_current_scope',meaning='Не возобновлять исключённое обучениеТВХ260 или отдельную работу прилипания.'),
]
pending=[
 dict(item='D1_approach_context_transfer',scenario_ids=[262],status='numeric_detector_exists_registry_still_review_gated',meaning='Другие46кандидатов не становятся авторскими голосами от одного цветаD1+расстояния2ATR;45удержаны. Нужно проверить непрерывность и конкурирующий контекст, не переобучать заново формулуATR.'),
 dict(item='intraday_accumulation',scenario_ids=[145,273,38],status='source_bound_manual_context',meaning='Оценкиfalse/true/true подтверждены, общего детектора накопления нет. Не считать отсутствиеreview доказанным отсутствием накопления.'),
 dict(item='264_no_reaction_prior_close',scenario_ids=[264],status='source_bound_manual_context',meaning='PNвопросзакрыт; контекстno-reaction и отдельное предыдущее близкое закрытие всё ещёreview.'),
 dict(item='215_compression_and_zone',scenario_ids=[215],status='confirmed_manual_scope',meaning='Нужен перенос геометрии поджатия без необоснованной замены всех окон на2.'),
 dict(item='38_rounding',scenario_ids=[38],status='confirmed_manual_scope',meaning='Самостоятельный пункт исходной подписи; автоматический детектор не реализован.'),
 dict(item='307_D1_direction_and_H1_risky_LP',scenario_ids=[307],status='explicit_author_context_preserved',meaning='Это не открытый вопрос о правеSHORT. Общую автоматизацию контекста проверять с сохранением авторскогоD1LONG.'),
 dict(item='retry2_3',status='research_completed_no_production_policy',meaning='Первое сравнение выполнено, устойчивое улучшение не доказано; дальнейшая независимая проверка и структурапослестопа остаются исследованием, не приоритетом этой проверкиD1.'),
]
result=dict(schema='scenario_remaining_source_scope_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
 scope='Возврат к сценарным зависимостям доATR; уровни/ultra-переразбор вне текущего этапа.',
 priority='latest_author_correction_then_applicable_primary_KB_then_current_code',
 primary_sources=primary,author_sources=authors,
 context_index_refs=[x for x in index['subjects'] if x['scenario_id']==262],
 context_index_limitation='Archived query rejects the changed ledger SHA; navigation only, direct author/primary files read. Historical index not rewritten.',
 rule_boundaries=dict(whole_approach_minimum_ATR=2,origin='open_first_same_colour_D1_in_current_observable_run',
 ATR='author_script_last_closed_D1_before_origin',case262_bars='2026-05-26..2026-05-28',
 minimum_three_bars=False,same_colour_proves_intrabar_continuity=False,
 author_ATR_answer_directly_confirms_freeze=True,all_unreviewed_context_votes_authorized_by_that_reply=False,
 H1_half_ATR_body_reset_not_silently_imported_into_D1=True,PN_accumulation_exception_not_global_PN_class_retraction=True),
 closed_dependencies=closed,remaining_dependencies=pending,current_manual_mappings=maps,
 fresh_parent_observations=dict(cases=fresh['cases'],status_counts=fresh['status_counts'],
 manual_D1_dependent_ids=fresh['manual_D1_dependent_ids'],
 note='Fresh diagnostic artifact generated by parent; source hashes registered. Historical45candidate discussion is not misrepresented as a new trade replay.'),
 next_executable_step='Сопоставить закрытыйH1внутри D1run для262/38/307 с подтверждёнными подписями; проверить качественное исключение накопления/ближнего ретеста прежде любого включения45голосов. Не менятьATRначало262 и не вводить новые численные пороги.',
 bounded_sample_comparison=dict(path='approach262_38_307_closed_H1_comparison.json',
   findings=comparison['findings'],
   observations=[dict(scenario_id=r['scenario_id'],run_start_utc=r['D1_run_start_utc'],
      run_end_exclusive_utc=r['D1_run_end_exclusive_utc'],closed_H1_count=r['closed_H1_count'],
      origin_to_level_ATR=r['daily_measurement']['origin_to_level_ATR'],
      largest_opposite_closed_H1=r['largest_opposite_H1_bodies'][0]) for r in comparison['records']],
   question38_status='parent_reports_equivalent_scope_question_pending_no_unreviewed_votes_activated',
   source307_long_approach_is_original_author_fact_not_proven_detector_false_positive=True),
 runtime_changed=False,labels_changed=False,levels_changed=False,automatic_order_execution_allowed=False,
 source_sha256=sources)
read(__file__)
result['source_sha256']=sources
(S/'scenario_source_scope.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('scenario_source_scope.json',hashlib.sha256((S/'scenario_source_scope.json').read_bytes()).hexdigest())
