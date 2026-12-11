"""Read-only six-case source audit; predictions are observations, never labels."""
from collections import Counter
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
U=T/'automatic_reaction_context_20261008'
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases

IDS=(37,38,201,250,376,387)
sources={}
def record(path, expected=None):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    value=hashlib.sha256(path.read_bytes()).hexdigest()
    assert expected is None or value==expected,(path,value,expected)
    sources[path.relative_to(ROOT).as_posix()]=value
    return path
def read(path):return json.loads(record(path).read_text(encoding='utf8'))
def jsonl(path):return [json.loads(line) for line in record(path).read_bytes().splitlines()]
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def excerpt(folder,part,a,b,meaning):
    path=record(ROOT/'knowledge/catalog/lectures'/folder/f'transcript_segment-{part:04d}.md')
    return dict(path=path.relative_to(ROOT).as_posix(),sha256=sources[path.relative_to(ROOT).as_posix()],
        source_kind='primary_lecture_transcript',lines=[a,b],
        quote='\n'.join(path.read_text(encoding='utf8').splitlines()[a-1:b]),limited_meaning=meaning)

captions={
37:dict(D1='16 ИЮЛЯ 2025 ETH\nПЛЮСЫ ЗА ПРОБОЙ:\n1) ЗАКРЫТИЕ ВОЗЛЕ УРОВНЯ\n2) ПОДЖАТИЕ СНИЗУ\nПЛЮСЫ ЗА ЛП:\n1) ПОДХОД ПН БАРОМ К УРОВНЮ\n2) ЗАКРЫТИЕ БАРА ВЫШЕ 50% АТР\nИТОГ: СМОТРИМ ЧАСОВИК',
 H1='1) НА ЧАСОВИКЕ МЫ ВИДИМ ОТСУТСТВИЕ РЕАКЦИИ НА ЛП (СЛЕДУЮЩИЕ 4 БАРА ПРИЛИПЛИ К УРОВНЮ)\n2) ДАЛЕЕ БЛИЖНИЙ РЕТЕСТ И ПРОБОЙ УРОВНЯ В ЛОНГ\n1) ПОВТОРНЫЙ ВХОД ЧЕРЕЗ ЛП И УХОД ЦЕНЫ В ЛОНГ'),
38:dict(D1='9 июля 2025 ETH\nситуация за пробой:\n1) закрытие на хаях\n2) поджатие снизу\n3) закругление\nна разворот (ложный пробой):\n1) подход к уровню пн баром\n2) ложный пробой\nитог: смотрим часовик и работаем по ситуации',
 H1='1) ОТСУТСТВИЕ РЕАКЦИИ НА ЛП\n2) ПРИЛИПАНИЕ К УРОВНЮ\n3) ПРОТОРГОВКА ВОЗЛЕ УРОВНЯ\n3) ЗАКРЕПЛЕНИЕ БАРА НАД УРОВНЕМ (ОТТУДА ЗАХОДИМ В ЛОНГ)\nТВХ: как только бар закрепился над уровнем'),
201:dict(D1='29 октября 2025 ada\n1) поджатие сверху\n2) закрытие рядом с уровнем\n3) если не будет завтра реакции на лп, то берем в шорт',
 H1='отсутствие реакции на лп\nзакрытие дневки\nтвх: после того как будет пройден 1 атр на часовике'),
250:dict(D1='25 ИЮНЯ 2026 LINK\n1) ЛОЖНЫЙ ПРОБОЙ',H1='ЗАКРЫТИЕ ДНЕВКИ\nТВХ'),
376:dict(D1='24 ИЮНЯ 2026 XLM\n1) ЗАКРЫТИЕ ВОЗЛЕ УРОВНЯ\n2) ОБЩИЙ ФОН В ШОРТ\n3) ЕСЛИ ЗАВТРА БУДЕТ ОТСУТСТВИЕ РЕАКЦИИ НА ЛП, ТО БЕРЕМ В ШОРТ',
 H1='ЗАКРЫТИЕ ДНЕВКИ\nМЫ НЕ ВЗЯЛИ В ЛОНГ, ХОТЬ И БЫЛА НЕБОЛЬШАЯ РЕАКЦИЯ НА ЛП, ПОТОМУ ЧТО ДО УРОВНЯ ОСТАВАЛОСЬ БОЛЕЕ 1%, А ДЛ ТВХ МЕЖДУ ЦЕНОЙ И УРОВНЕМ ДОЛЖНО БЫТЬ МЕНЕЕ 1%\nТВХ: ПОСЛЕ ПРОХОЖДЕНИЯ 1 АТР НА ЧАСОВИКЕ'),
387:dict(D1='10 июля 2025 xlm\n1) закрытие возле уровня\n2) нету отката после пн бара\n2) поджатие снизу',
 H1='закрытие дневки\nтвх: после как будет пройдено 1 атр на часовике')}

notes={
37:dict(classification='repeat_entry_caption_and_unlabelled_earlier_context',
 source_permission='На H1 отдельно подписаны первый пробой после ближнего ретеста и повторный LONG через ЛП. Сохранённая привязка относится ко второму входу.',
 old_labels='00–19 UTC не размечены; 20 UTC LONG — pre-hour proxy повторного входа. WAIT всем ранним часам не присваивался.',
 source_gap='Дневная подпись также называет PN-подход и закрытие выше 50% ATR. Эти слова нельзя считать автоматически опровергнутыми тем, что в partial ledger остались два голоса. Близкое закрытие при D1 ЛП исключается поздней общеродовой поправкой №262.',
 next_step='Сопоставить минутный сигнал с первым пробоем отдельно от повторной стрелки; ранний сигнал не считать ошибкой только потому, что он раньше повторного входа.'),
38:dict(classification='missing_explicit_D1_rounding_context_and_historical_WAIT_conflict',
 source_permission='На H1 указан полный бар над уровнем. На D1 отдельно пронумерованы поджатие и закругление; оба поддерживают LONG. Итог старой подписи — смотреть H1 по ситуации.',
 old_labels='12–17 UTC WAIT и 18 UTC LONG получены через визуальный review и генератор окна. Запрет каждого ATR-входа автор отдельно не давал.',
 source_gap='Третий D1 пункт — закругление, а не закрепление. Ранее ошибочная транскрипция исправлена только в этом новом этапе. Закругление пропущено partial ledger; поэтому его 1:1 недостаточно для вывода о полной авторской ничьей. Строгое закрытие на хаях не проходит 10% тела; PN-подход не следует объявлять отменённым автором.',
 next_step='Сначала восстановить подтверждённый отдельный D1-контекст через source-bound review закругления и проверить направления/минуты. Не менять старые WAIT по предсказанию.'),
201:dict(classification='caption_explicit_H1_ATR_and_intrabar_proxy',
 source_permission='SHORT после 1 H1 ATR прямо подписан. Предварительное условие в D1-подписи — отсутствие реакции на нижний ЛП.',
 old_labels='00–11 UTC не размечены; 12 UTC SHORT — входной час до его закрытия, а не авторское точное время. Нельзя считать этот proxy измеренным прохождением ATR.',
 source_gap='Стрелка D1 у следующего бара неоднозначна; подготовка явно взяла закрытый контекст 29 октября перед днём исполнения. Направление source-bound, но direction_daily_only_eligible=false. Близкое закрытие на ЛП не отдельный голос.',
 next_step='Проверить фактическую минуту прохождения ATR в указанном SHORT-направлении; не подгонять время к 12 UTC proxy и не объявлять прежний LONG разрешённым авторской подписью.'),
250:dict(classification='LP_long_arrow_intrabar_proxy_new_later_general_permission',
 source_permission='На дневке написан ложный пробой; часовая стрелка ТВХ направлена на ранний бар. Числовое ATR-условие и ожидание до 14 UTC на картинке не указаны.',
 old_labels='00 UTC не размечен; 01 UTC LONG — pre-hour proxy отмеченного внутрибараового входа. Поздние часы не размечены.',
 source_gap='Новый LONG14 в часовом replay — отдельное позднее общее разрешение, не доказательство правильной привязки ранней стрелки. Это не opposite-LP-reversal подсемья: подтверждённая общая формулировка не требует её.',
 next_step='Минутно разделить раннюю отмеченную ТВХ и поздний ATR-сигнал; если ранняя ТВХ не исполняется, отдельно проверить её геометрию и дистанцию, не заменять источник поздним предсказанием.'),
376:dict(classification='caption_explicit_SHORT_ATR_with_unimplemented_background',
 source_permission='SHORT после 1 H1 ATR прямо подписан. Предшествующий LONG явно пропущен из-за расстояния; картинка признаёт небольшую реакцию на ЛП.',
 old_labels='00–12 UTC не размечены; 13 UTC SHORT — pre-hour proxy. Он не является точным моментом прохождения ATR.',
 source_gap='Дневной общий фон в SHORT назван автором, но отсутствует в partial ledger. Из подписи нельзя вывести универсальный порог рынка/тренда. Историческое менее 1% относится к раннему LP LONG; не переносить его на все ATR-входы и не возвращать вместо поздних 0.2–0.3% условий.',
 next_step='Проверить минутную SHORT-границу; отдельно сохранять неавтоматизированный общий фон. При появлении LONG сверить его с явным пропуском раннего LONG, а не ссылаться только на partial1:1.'),
387:dict(classification='caption_explicit_LONG_ATR_with_unimplemented_PN_no_pullback',
 source_permission='LONG после 1 H1 ATR прямо подписан. На D1 написано отсутствие отката после PN, а не отсутствие реакции на D1 ЛП.',
 old_labels='00–04 UTC не размечены; 05 UTC LONG — pre-hour proxy, не фактическая ATR-минута.',
 source_gap='Отсутствие отката после PN присутствует в авторской подписи, но автоматически не классифицировано. PN-якорь/качественная реакция не восстанавливаются из нулевого голоса. Слабый верхний прокол по точному текущему уровню 0.0800% превышает 0.03%; сам факт ЛП не отменяет другие контекстные LONG-предпосылки.',
 next_step='Проверить минутное достижение ATR. Не объявлять полную D1-ничью и не расширять разрешение противоположного SHORT без учёта пропущенного контекста.')}

state=read(T/'TRAINING_STATE.json')
maps={k:read(T/v) for k,v in state['current_context_review_inputs'].items()}
labels=jsonl(T/state['latest_training_label_view']['path'])
bounds={s['scenario_id']:s['snapshot']['sides']['long']['confirmation']['level_bounds'] for s in labels}
cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION)[0]}
record(T/'market_v2/cases.jsonl')
idx={r['scenario_id']:r for r in read(T/'author_correction_kb_alignment_20261007/context_index.json')['subjects']}
anchors={r['scenario_id']:r for fn in ['anchor_reviews_market_001_153.jsonl','anchor_reviews_market_154_409.jsonl'] for r in jsonl(T/fn)}
align={r['scenario_id']:r for r in jsonl(T/'market_hourly_alignment.jsonl')}
cont={r['scenario_id']:r for r in read(U/'automatic_chop_continuous_30h.json')}
inventory={r['scenario_id']:r for r in read(U/'context_label_inventory.json')['records']}
read(U/'boundary38_source_review.json')
general=read(U/'author_general_chop_rule.json')
read(U/'general_scope_application.json')
rounding=read(OUT/'author_rounding38_context.json')
for fn in ['direction_wick_body_20261002/author_instruction.json','direction_false_breakout_262_20261005/author_instruction.json',
           'author_prerequisite_majority_compression_20261002.json']:
    read(T/fn)
for fn in ['knowledge_bot/active_scenario_model.py','knowledge_bot/scenario_author_daily_atr.py',
           'knowledge_bot/scenario_automatic_chop_atr.py','knowledge_bot/scenario_daily_prerequisite_ledger.py',
           'knowledge_bot/scenario_close_at_extreme.py','knowledge_bot/scenario_author_compression.py',
           'knowledge_bot/train_unified_setup_candidate.py','knowledge_bot/evaluate_market_scenario_pipeline.py',
           'knowledge_bot/prepare_market_training.py', 'knowledge_bot/detector_prototype.py']:
    record(fn)
record(T/'ACTIVE_SCENARIO_MODEL.json')
record(T/'d1_tie260_quarantine_20261008/model.json')
record(Path(__file__))

records=[]
for sid in IDS:
    c=cases[sid]; h={tf:load_case_history(COLLECTION,c,tf) for tf in ['daily','hourly']}
    for tf in h:record(COLLECTION/c[f'source_{tf}_cache'],c[f'source_{tf}_cache_sha256'])
    images=[]
    for tf,key in [('1D','D1'),('1H','H1')]:
        rel=f'images/{tf}_{sid}.jpg';path=record(COLLECTION/rel,c['source_images_sha256'][rel])
        images.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=c['source_images_sha256'][rel],
          timeframe=key,viewed_directly=True,caption=captions[sid][key],source_kind='original_author_image_caption',
          transcription='Linebreaks and casing normalized; words read from the original image. Arrows are separately described in the alignment record.'))
    a=align[sid]
    calculated_level=math.exp(a['price_axis_intercept']-a['price_axis_slope']*c['level_y'])
    assert math.isclose(calculated_level,c['level'],rel_tol=1e-12)
    changed=next(p for p in cont[sid]['observations'] if p['current']['action']!=p['previous']['action'])
    at=int(datetime.fromisoformat(changed['utc']).timestamp()*1000)
    r=predict_active_scenario(h['daily'],h['hourly'],c['level'],at,c['signal_d1_open_time_ms'],
        level_bounds=bounds[sid],price_event=dict(price=changed['price'],observed_at_ms=at),
        market_symbol=c['market_symbol'],market_category=c['market_category'],
        **{k:v.get(str(sid)) for k,v in maps.items()})
    assert r['action']==changed['current']['action']
    ledger=r['daily_prerequisite_ledger']
    assert ledger['complete_author_checklist'] is False
    assert len(ledger['facts'])==2,'Source audit expects frozen pre-rounding integration runtime'
    facts=ledger['facts']; names={'long':[],'short':[]}
    for f in facts:
        if f['prerequisite_id']=='D1.compression':name='Поджатие снизу (D1)' if f['direction']=='long' else 'Поджатие сверху (D1)'
        elif f['prerequisite_id']=='D1.false_breakout':name='Ложный пробой вниз с возвратом над уровнем (D1)' if f['direction']=='long' else 'Ложный пробой вверх с возвратом под уровнем (D1)'
        else:raise AssertionError(f['prerequisite_id'])
        names[f['direction']].append(dict(id=f['prerequisite_id'],name_ru=name))
    label_rows=[dict(cutoff_ms=s['cutoff_ms'],utc=utc(s['cutoff_ms']),label=s['label']) for s in labels if s['scenario_id']==sid]
    original_D1_close=c['signal_d1_open_time_ms']+86400000
    closed=[b for b in h['daily'] if b['close_time_ms']<=original_D1_close]
    records.append(dict(scenario_id=sid,market_symbol=c['market_symbol'],market_category=c['market_category'],
        split=c['split'],original_images=images,correction_index_entry=idx[sid],
        individual_author_chat_correction_found_before_this_stage=False,
        latest_general_rule_applies_conditionally='Positive complete-enough D1 tie + observed chop + observed author H1 ATR; existing obligations and direction guard preserved.',
        partial_registry_is_not_a_proven_complete_tie=True,
        source_context=notes[sid],
        source_level=dict(value=c['level'],method=c['level_method'],pixel_y=c['level_y'],
            alignment_path=(T/'market_hourly_alignment.jsonl').relative_to(ROOT).as_posix(),
            image_path=images[1]['path'],price_axis_scale=a['price_axis_scale'],
            price_axis_slope=a['price_axis_slope'],price_axis_intercept=a['price_axis_intercept'],
            reconstructed_level=calculated_level,level_bounds=bounds[sid],
            author_gave_this_exact_decimal=False,origin='Existing drawn blue H1 level projected to matched exchange OHLC log scale; not a new level chosen by this audit.',
            blue_line_change_or_level_error_established=False),
        alignment=dict(signal_D1_open_UTC=utc(c['signal_d1_open_time_ms']),source_D1_close_UTC=utc(original_D1_close),
            prepared_decision_UTC=utc(c['decision_time_ms']),entry_resolution=c['entry_resolution'],
            source_daily_anchor=c['source_daily_anchor'],direction_daily_only_eligible=c['direction_daily_only_eligible'],
            author_exact_execution_hour_verified=c['author_exact_execution_hour_verified'],
            marker_offset_hours=c['marker_offset_from_UTC_daily_close_hours'],
            anchor_review=anchors[sid],current_labels=label_rows,labels_by_type=dict(Counter(s['label'] for s in label_rows))),
        factual_current_D1=dict(names=names,counts={s:len(names[s]) for s in names},
            original_closed_D1_bars=closed[-4:],facts=facts,
            complete_author_checklist=False,registry=ledger['registry'],
            close_at_extreme=ledger['close_at_extreme'],near_level_close=ledger['near_level_close'],
            author_reviews_used={k:v[str(sid)] for k,v in maps.items() if str(sid) in v}),
        causal_H1_sample=dict(utc=changed['utc'],observed_price=changed['price'],cutoff_ms=at,
            previous=changed['previous'],current=changed['current'],
            current_automatic_diagnostic=r.get('automatic_chop_atr'),
            historical_hourly_sequence=dict(previous_signals=cont[sid]['previous_signals'],signals=cont[sid]['signals']),
            actual_first_public_M1_entry_not_asserted=True),
        caption_inventory_before_latest_rule=inventory.get(sid),
        labels_changed=False,runtime_changed=False))

primary=[excerpt('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8',1,383,469,
    'Absence of expected LP reaction supports continuation; it is not in itself a timed entry or a universal numerical classifier.'),
 excerpt('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8',3,413,469,
    'Chosen D1 context dominates local H1 direction. Later author explicitly distinguishes a true D1 tie; partial detector equality is not proof of that true tie.'),
 excerpt('68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4',1,381,467,
    'Chop and stronger nearby retest differ. This qualitative quality discussion does not revoke the latest explicit general chop+ATR permission.'),
 *rounding['primary_KB']]
for p in primary:record(p['path'],p['sha256'])
for path,digest in sources.items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
result=dict(schema='six_changed_chop_cases_source_context_audit_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
    scope=dict(scenario_ids=list(IDS),original_images_viewed=12,source_review_only=True,
        snapshot='Frozen automatic_reaction_context_20261008 runtime before proposed rounding38 integration',
        no_new_minute_loop=True,minute_sequence_owned_by_parallel_evaluator=True),
    findings=[
      'No historical individual author chat correction is indexed for these six; their original image annotations remain author evidence, while alignment timestamps/proxies are assistant work.',
      '37/38/387 LONG compression versus SHORT LP; 201/250/376 LONG LP versus SHORT compression. All current two-fact counts are1:1 but the ledger explicitly declares itself partial.',
      '38 has a concrete missing separately numbered LONG rounding annotation; restore its source-bound meaning before deciding that its early SHORT is justified by a complete D1 tie.',
      '376 market background and387 absence of pullback after PN are additional caption contexts missing from the automatic count; their numerical detectors/anchors are not established by this audit.',
      'Only38 has existing WAIT targets in the selected six. Other early/missing observations are unlabelled, late outside the annotation window, or before-bar-open proxies, not proof of bad trades.',
      'The new general rule authorizes an additional family conditionally; it does not authorize labels chosen to match predictions, invented votes, replacement levels or first-minute claims from hourly samples.'
    ],records=records,primary_KB_context=primary,
    latest_general_author_source=dict(path=(U/'author_general_chop_rule.json').relative_to(ROOT).as_posix(),
        sha256=sources[(U/'author_general_chop_rule.json').relative_to(ROOT).as_posix()],
        authority='Exact saved question/reply; its initial conservative application paragraph was superseded by general_scope_application.json.'),
    label_generator=dict(path='knowledge_bot/train_unified_setup_candidate.py',lines=[180,199],
        line193='WAIT for earlier selected state_close_times and direction at the final marked state; contingent on reviewed wait interval, not per-hour direct author quote.'),
    source_sha256=sources,all_source_hashes_verified_unchanged=True,
    runtime_changed=False,labels_changed=False,model_changed=False,automatic_order_execution_allowed=False)
with (OUT/'source_context_review.json').open('x',encoding='utf8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
with (OUT/'source_context_table_ru.csv').open('x',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['№','Монета','Уровень из синей линии','D1 LONG в коде','D1 SHORT в коде','Авторская ТВХ','Старая разметка','Важное расхождение','Следующий шаг'])
    for r in records:
        n=r['source_context'];d=r['factual_current_D1']['names']
        w.writerow([r['scenario_id'],r['market_symbol'],r['source_level']['value'],
            '; '.join(x['name_ru'] for x in d['long']),'; '.join(x['name_ru'] for x in d['short']),
            n['source_permission'],n['old_labels'],n['source_gap'],n['next_step']])
print(json.dumps({'records':len(records),'source_files':len(sources),'runtime_changed':False,
    'outputs':{name:hashlib.sha256((OUT/name).read_bytes()).hexdigest() for name in ['source_context_review.json','source_context_table_ru.csv']}}))
