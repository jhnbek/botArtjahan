"""Latest author separates a multi-D1 approach fact from a PN-bar exception."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json
S=Path(__file__).resolve().parent;T=S.parent;ROOT=next(p for p in S.parents if (p/'knowledge_bot').is_dir())
manifest={}
def source(p):
 p=Path(p).resolve();h=hashlib.sha256(p.read_bytes()).hexdigest();manifest[p.relative_to(ROOT).as_posix()]=h;return p
def read(p):return json.loads(source(p).read_text(encoding='utf-8'))
def excerpt(p,a,b,meaning):
 p=source(ROOT/p);return dict(path=p.relative_to(ROOT).as_posix(),sha256=manifest[p.relative_to(ROOT).as_posix()],lines=[a,b],
 quote='\n'.join(p.read_text(encoding='utf-8').splitlines()[a-1:b]),meaning_and_limits=meaning,kind='primary_lecture_transcript')
primary=[
 excerpt('knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',401,423,
   'Длинное движение деньзаднём к уровню — предпосылкаЛП. Последующий ближнийретест/отсутствие реакции меняетконтекст. Здесь не сказано отменять многодневнуюпредпосылку при любом H1накоплении.'),
 excerpt('knowledge/catalog/lectures/a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/transcript_segment-0001.md',233,275,
   'Исключение обсуждается именно для последствий ОДНОГОпаранормальногобара: поступательное движение внутри него с базаминакопления повышаетвероятность продолжения. Это не текстоценки всего многодневного подхода.'),
 excerpt('knowledge/catalog/lectures/325c122a375e2d6e0ea48136d260d27ecad919260aa0343ae033b04d0f7f7b1a/transcript_segment-0001.md',487,503,
   'Качественно различаются подход с откатами/накоплениями и барзабаром. Масштаб и участокважны; нельзя считать любое разноцветиеH1 отменой безоткатногоD1. Последнийответавтора однозначно разрешает вопрос№38, не вводя универсальногочисловогодетектора.'),
]
comparison=read(S/'approach262_38_307_closed_H1_comparison.json');case=next(r for r in comparison['records'] if r['scenario_id']==38)
old=read(T/'general_chop_minute_audit_20261008/author_accumulation38_resolution.json')
rounding=read(T/'general_chop_minute_audit_20261008/author_rounding38_context.json')
read(T/'compression215_resume_20261008/author_approach262_ATR.json')
source(ROOT/'knowledge_bot/scenario_daily_uninterrupted_approach.py');source(__file__)
answer='уточни это правило из базы данных. Но как я знаю, предпосылка "длинное безоткатное движение остается". А то что было накопление внутри пн бара, это говорит о том, что мы убираем предпосылку "после пн бара будет откат"'
result=dict(schema='author_38_multiday_approach_distinct_from_PN_accumulation_exception_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),scenario_id=38,
 authority='latest_direct_author_reply_transmitted_verbatim_by_parent',author_answer_exact=answer,
 previous_question_context='ETH8–9июля2025:сохраняетсяли отдельнаяпредпосылка длинногоD1подхода при подтверждённомнакоплении внутри9июля? Это уточнение границдействия, не новыйвопросATR262 илиPNклассификации.',
 primary_sources=primary,
 observed_scope=dict(market_symbol=case['market_symbol'],market_category='linear',level=case['level'],
  D1_run_start_utc=case['D1_run_start_utc'],D1_run_end_exclusive_utc=case['D1_run_end_exclusive_utc'],
  D1_run=[x['daily_bar'] for x in case['by_day']],known_at_ms=case['daily_measurement']['known_at_ms'],
  origin_to_level_ATR=case['daily_measurement']['origin_to_level_ATR'],
  origin_price=case['daily_measurement']['origin_price'],accumulation_inside_day_UTC='2025-07-09',
  exact_H1_accumulation_boundaries_not_supplied=True),
 interpretation_separate_from_quote=dict(
  retained_approach=dict(prerequisite_id='D1.long_uninterrupted_approach',direction='short',confirmed=True,explicit_author_supervision=True),
  excluded_PN_reversal_premise=True,PN_class_retracted=False,
  accumulation_review_remains_true=True,rounding_review_preserved=True,compression_LONG_preserved=True,D1_LP_SHORT_preserved=True,
  strict_wick_10percent_body_not_waived=True,close_at_extreme_LONG_remains_false=True,
  corrected_distinct_counts=dict(long=2,short=2),
  LONG=['поджатие снизу','закругление'],SHORT=['ложный пробой','длинное безоткатное движение'],
  no_new_PN_SHORT_vote=True,no_automatic_LONG_accumulation_vote=True,
  original_caption_did_not_separately_name_long_approach=True,latest_reply_is_additional_author_context=True,
  D1_tie_resolves_via_existing_H1_rules=True,no_automatic_entry_from_D1_fact=True,
  generic_same_colour_detector_45_votes_not_authorized_by_this_case=True,
  unknown_H1_accumulation_detector_not_required_to_preserve_existing_confirmed_38_review=True),
 supersession=dict(previous_question38_answered=True,previous_resolved_counts_2_to_1_updated_to_2_to_2=True,
  old_PN_accumulation_resolution_substantively_preserved=True,
  earlier_option_accumulation_cancels_entire_two_D1_approach_rejected_for38=True,
  source307_long_approach_remains_original_author_fact=True,
  source262_ATR_origin_not_reopened=True),
 minimal_application='Источниксвязаннаяноваяпредпосылка38 SHORTподход с проверкойточныхD1баров/рынка/уровня/доступности иавторскойцитаты. Сохранить существующиеLONGrounding/compressionиaccumulationreview, не заменять одинreviewдругим с потерейфактов. Переиграть H1/M1при2:2 существующимиобщимиправилами; безновыхпорогов и безruntimecaseID.',
 runtime_changed=False,labels_changed=False,state_changed=False,automatic_order_execution_allowed=False,source_sha256=manifest)
p=S/'author_38_separate_approach_PN.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
