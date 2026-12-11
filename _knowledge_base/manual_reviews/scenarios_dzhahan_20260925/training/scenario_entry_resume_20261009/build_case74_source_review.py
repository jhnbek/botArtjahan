from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,sys
S=Path(__file__).resolve().parent;T=S.parent;R=next(p for p in S.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(R));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
sources={}
def rec(p):
 p=Path(p).resolve();sources[p.relative_to(R).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p
def rd(p):return json.loads(rec(p).read_text(encoding='utf-8'))
def q(p,a,b):
 p=rec(p);return dict(path=p.relative_to(R).as_posix(),lines=[a,b],quote='\n'.join(p.read_text(encoding='utf-8').splitlines()[a-1:b]))
a=rd(T/'author_tvx_corrections_20260928.json')['instructions'][7]
c=next(json.loads(x) for x in rec(T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines() if json.loads(x)['scenario_id']==74)
h=load_case_history(COLLECTION,c,'hourly');d=load_case_history(COLLECTION,c,'daily');o=rd(S/'learned_wait_H1_target_outputs.json')['74'];cut=o['decision_time_ms'];st=c['signal_d1_open_time_ms']+86400000;bounds=o['automatic_confirmation_zone_selection']['level_bounds']
prior=assess_prior_atr_chop(h,c['level'],cut,c['signal_d1_open_time_ms'],'long',level_bounds=bounds)
for tf in ['daily','hourly']:rec(COLLECTION/c['source_'+tf+'_cache'])
for tf in ['1D','1H']:rec(COLLECTION/f'images/{tf}_74.jpg')
for n in ['scenario_author_entry.py','scenario_daily_prerequisite_ledger.py','scenario_daily_body_breakout.py','scenario_pre_daily_chop_confirmation.py','scenario_prior_atr_chop.py','scenario_automatic_confirmation_zone.py']:rec(R/'knowledge_bot'/n)
rec(T/'automatic_confirmation_zone_20261007/author_rule.json')
primary=[q(R/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',7,21),q(R/'knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0002.md',385,417)]
result=dict(schema='case74_closed_H1_breakout_source_review_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),scenario_id=74,
 author_source=dict(path=(T/'author_tvx_corrections_20260928.json').relative_to(R).as_posix(),json_pointer='/instructions/7/author_text',quote=a['author_text'],scope='case74_specific_saved_author_correction'),
 primary_sources=primary,original_images_viewed=True,
 original_D1_caption='15 марта 2026 sol; 1) закрытие на уровне',original_H1_caption='открытие дневки; твх: сразу после пробоя уровня',
 interpretation='Автор74 уточнил вход после закрытия пробойногоH1. Это не внутрибаракасание и не следующий полныйH1. ГрупповаяA09 full-H1цитата не должна подменять конкретную геометрию74.',
 observed=dict(level=c['level'],level_bounds=bounds,signal_D1=next(b for b in d if b['open_time_ms']==c['signal_d1_open_time_ms']),closed_H1=[b for b in h if st<=b['open_time_ms']<cut+3600000],
 current_at04=dict(action=o['action'],reason=o['reason'],model_probabilities=o['model_readiness']['probabilities'],majority=o['prerequisite_majority']['counts']),
 current_first_H1_grid_signal=dict(utc='2026-03-16T05:00:00+00:00',price=93.59,family='pre_daily_chop_full_bar_confirmation',source='learned_wait_H1_report.json',not_first_M1_claim=True),
 author04_price=93.13,author04_distance_percent=(93.13/c['level']-1)*100,prior195=prior,
 fullH1_03_04=False,incoming01_02=dict(high=92.23,below_exact_line=92.23<c['level'],below_band_lower=92.23<bounds[0]),
 partial_ledger_uses_exact_line_while_D1_continuation_uses_band=True),
 conclusions=[
 'Точный74 допустимо восстановить отдельным подтверждённым семейством CLOSED H1 BODY BREAKOUT. Час04 не безусловныйтаймер; требуется фактическизакрытый03–04пробой и текущая наблюдаемаяцена. Это supervisedexecution, неслепоеулучшениемодели.',
 'Первичка различает предпосылку закрытиянауровне и окончаниераспилаполнымбаром. Она не задаёт универсальныйnearD1допуск, равныйpixelbandскриншота. Общая near_D1_close→anyH1bodycross ветка этимразборомнеобоснована.',
 'Prior195.applies=false:prior_ATR_hits=[]; одиндалёкийclose0.946% не включаетпозднееконтекстноеправило195. В74авторвыбралcloseпересекающегобара, неfullH1zone.',
 '01–02H1целикомнижеточнойлинии, но не нижекраяpixelband. Эточастьпричины, почемуобобщённаяbandгеометрияраспилаждётдольше. Не менятьуровеньилиbandглобально.',
 'ДоD1былподход6.104H1ATR. Source74неразрешает обходить195вдругихконтекстах. Не выдумыватьqualifyingpullback02–03:тело0.62/ATR1.446=0.429.',
 'Стараяцитаталекциипро любойкопеечныйпрокол уступаетпозднемупорогу0.03%. Здесьиспользуетсятолькоразличениеbodycloseиfullbar, непрежнийпорогпрокола.'
 ],
 minimum_source_bound_implementation=dict(review_binding=['market/category','original closedD1 OHLC','exact supplied level and sourceband','source_ref/SHA and exact74 wording','confirmed LONG family'],
 trigger='ПервыйподходящийпослеD1 закрытыйH1 пересекаеттеломлинию/весьbandснизувверх; в74это03–04, известно04. Исполнение понаблюдаемомуclose, неценеуровнявнутрибара.',
 no_hardcoded_hour=True,no_scenario_ID_runtime_gate=True,no_intrabar_prediction_or_future_OHLC=True,
 preserve=['original30h cycle','existing executed signal','source review validation','finalD1 direction guard','prior195/explicit zone or retest obligations'],
 must_not='Не переименовыватьfullH1политику и не обходитьеёобязательстваbodycrossсобытием. Не создаватьстарыйimmediatecloseсигналналюбойпозднейкотировке.',
 additional_author_question_needed_for_this_exact74_correction=False,
 general_family_activation_beyond_review='Неустановлена этимограниченнымразбором;нужныобоснованныйселекторипрогонкорпуса.'),
 runtime_changed=False,state_changed=False,source_sha256=sources)
rec(S/'learned_wait_H1_report.json');rec(__file__);result['source_sha256']=sources
p=S/'case74_source_review.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
