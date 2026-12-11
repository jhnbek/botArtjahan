"""Read-only source/price reconstruction for the reviewed307 reaction context."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
C=T.parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.train_market_scenario_models import load_prepared_cases


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def utc(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()


def run():
    sources={}
    def record(p):
        p=Path(p).resolve()
        sources[p.relative_to(ROOT).as_posix()]=sha(p)
        return p
    def read(p):
        return json.loads(record(p).read_text(encoding='utf-8'))
    def excerpt(relative,spans,scope):
        p=record(ROOT/relative)
        lines=p.read_text(encoding='utf-8').splitlines()
        return dict(path=relative,sha256=sha(p),scope=scope,
            excerpts=[dict(lines=[lo,hi],text='\n'.join(lines[lo-1:hi])) for lo,hi in spans])
    for p in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json'):
        record(p)
    before={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    active=read(T/'ACTIVE_SCENARIO_MODEL.json')
    record(ROOT/active['model_path'])
    assert sha(ROOT/active['model_path'])==active['model_sha256']
    latest=read(T/'compression215_resume_20261008/author_307_D1_long_context.json')
    rejection=read(T/'early_entry260_and_chart307_20261007/author_307_rejection.json')
    source_review=read(T/'direction_entry_260_307_20261007/source_review_307.json')
    atr=read(T/'author_h1_atr_corrections_20260928.json')
    instruction=next(x for x in atr['instructions'] if x['scenario_id']==307)
    review=read(T/'direction_entry_260_307_20261007/review_inputs.json')['307']
    indices=read(T/'author_correction_kb_alignment_20261007/context_index.json')
    entries=read(T/'author_correction_kb_alignment_20261007/entries/correction_groups.json')
    direction=read(T/'author_correction_kb_alignment_20261007/direction/alignment.json')
    selected_entries=[{k:r.get(k) for k in ('id','author_explanation','applicable_meaning',
                         'precise_clarification','interpretation','prohibited_generalization')}
                      for r in entries if r.get('id') in ('A10','A25')]
    selected_direction=[{k:r.get(k) for k in ('id','exact_meaning','scope_limits','primary_context_ids')}
                        for r in direction['corrections'] if r['id']=='D25']
    images=[]
    for name in ('1D_307.jpg','1H_307.jpg'):
        p=record(C/'images'/name)
        images.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),visually_read=True))
    primary=[
        excerpt('knowledge/catalog/lectures/68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0001.md',
                [(97,163),(189,227)],'Ближний ретест: возврат к прежней цене в пределах описанных10баров; откат до30% исходного движения. Это не30%ATR и не0.3%цены.'),
        excerpt('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md',
                [(573,625)],'ЛП, неглубокий откат, возврат;30% исходного движения назван одним из вариантов, не единственным универсальным определением.'),
        excerpt('knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',
                [(693,707)],'В разборе описано сохранение лоу послеЛП и ближний ретест; привязку конкретного лоу нельзя подменить самым удобным дневным минимумом.'),
        excerpt('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md',
                [(413,469)],'Дневной контекст важнее локального противоположного H1; ждатьLONG не означает разрешитьSHORT.'),
        excerpt('knowledge/catalog/lectures/7f01fdb30f26421a5bbc94e39e6bdad4012561eae97db8d2fba921af24bbd4b8/transcript_segment-0001.md',
                [(235,253),(301,307)],'Неглубокий/глубокий прокол зауровень и опасность первого возврата; это другая геометрия, не универсальное отношение нижнегоH1хвоста к телу.'),
        excerpt('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/transcript_segment-0001.md',
                [(589,611)],'Более50%ATR — исключение для построения уровня по хвостуЛП; не переносить в новый фильтр опасного входа307.'),
    ]
    case=next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id']==307)
    d,h=[load_case_history(COLLECTION,case,tf) for tf in ('daily','hourly')]
    for tf in ('daily','hourly'):
        record(COLLECTION/case['source_'+tf+'_cache'])
    permission=case['signal_d1_open_time_ms']+DAY
    signal=next(b for b in d if b['open_time_ms']==case['signal_d1_open_time_ms'])
    prior=next(b for b in h if b['close_time_ms']==permission)
    post=[b for b in h if permission<=b['open_time_ms']<permission+7*HOUR]
    level=case['level']; bounds=review['level_bounds']
    def trim(b):
        return {k:b[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')}
    rows=[]
    for b in post:
        opening,closing=b['open_time_ms'],b['close_time_ms']
        a=closed_author_atr(h,opening,interval_ms=HOUR)
        next_a=closed_author_atr(h,closing,interval_ms=HOUR)
        body=abs(b['close']-b['open'])
        rows.append(dict(**trim(b),open_utc=utc(opening),close_utc=utc(closing),
            body=body,upper_wick=b['high']-max(b['open'],b['close']),
            lower_wick=min(b['open'],b['close'])-b['low'],
            range=b['high']-b['low'],signed_high_piercing_percent=100*(b['high']/level-1),
            close_above_upper_band=b['close']>bounds[1],
            opening_ATR=a['value'],opening_frozen_one_ATR_price=level+a['value'],
            closed_bar_high_reached_opening_ATR=b['high']>=level+a['value'],
            next_hour_ATR_known_only_at_close=next_a['value'],
            next_hour_one_ATR_price=level+next_a['value']))
    first_touch=next(b for b in post if b['high']>=bounds[1])
    first_close=next(b for b in post if b['close']>bounds[1])
    local_lp=next(b for b in post if b['open_time_ms']==permission+2*HOUR)
    anchor_results=[]
    for name,anchor,start in (
        ('original_signal_D1_low',signal,permission),
        ('last_H1_of_signal_D1_low',prior,permission),
        ('local_02_03_H1_LP_low',local_lp,local_lp['close_time_ms'])):
        observed=[b for b in post if b['open_time_ms']>=start]
        lower=next((b for b in observed if b['low']<anchor['low']),None)
        anchor_results.append(dict(anchor_name=name,anchor_bar=trim(anchor),
            observation_window_utc=[utc(start),utc(permission+7*HOUR)],
            observed_min_low=min(b['low'] for b in observed),
            strict_lower_low_seen=lower is not None,
            first_lower_low_known_at_utc=None if lower is None else utc(lower['close_time_ms']),
            equality_contact_seen=any(b['low']==anchor['low'] for b in observed)))
    report=dict(schema='source_bound307_reaction_retest_review_v1',
        created_utc=datetime.now(timezone.utc).isoformat(),scenario_id=307,
        active_model=active,original_images=images,
        original_D1_caption=dict(source_kind='original_author_image_manually_transcribed',
            date='19 апреля2025',long=['поджатие снизу','закрытие возле уровня'],
            short=['ложный пробой','длинное безоткатное движение'],
            conclusion='итог: принимаем решение на основе часовика',
            priority='Историческая подпись2:2 не отменяет более поздний явный D1LONG автора.'),
        original_H1_caption=dict(source_kind='original_author_image_manually_transcribed',
            text=['нету реакции на ложный пробой','ближний ретест через лп',
                  'твх в лонг: после того как будет пройден 1 атр на часовике']),
        author_confirmed=[
            dict(id='307.D1_LONG',source_kind='direct_author_quote',source=latest,
                 meaning='ЛюбойH1SHORT в исходном30hD1эпизоде запрещён. LONG требует собственного подтверждённого триггера.'),
            dict(id='307.LONG_one_H1_ATR',source_kind='saved_author_wording',source=instruction,
                 meaning='После пробития уровня вLONG дождаться1часовогоATR от уровня; вычислять только из закрытыхH1.'),
            dict(id='307.no_reaction_near_retest',source_kind='original_image_plus_direct_author_confirmation',
                 source=rejection,meaning='Сочетание отсутствия реакции и ближнего ретеста черезЛП подтверждено для этого разбора; раннийSHORT03:30 отвергнут.'),
            dict(id='307.large_tail_danger',source_kind='direct_author_quote',
                 quote=rejection['author_text'],meaning='Опасный большой хвост указан как причина отказа. Универсальный численный порог и точная геометрия хвоста этим сообщением не заданы.'),
        ],
        superseded_interpretations=[
            dict(source='early_entry260_and_chart307_20261007/author_307_rejection.json',
                 field='all_future_SHORT_entries_explicitly_forbidden:false',
                 superseded_by='compression215_resume_20261008/author_307_D1_long_context.json'),
            dict(source='author_correction_kb_alignment_20261007/direction/alignment.json#D25',
                 field='scope_limits: не запрещает любые будущиеSHORT',
                 superseded_by='Latest explicit D1LONG applies to all H1 families in the original episode; it does not govern unrelated future scenarios.'),
        ],
        correction_index_review=dict(index_refs=['entries:A10','entries:A25','direction:D25'],
            entries=selected_entries,direction=selected_direction,
            stale_ATR_excerpt_convention_note='The complete Pine script and mandatory active model now supersede historical formula-provenance wording; indices are navigation, not current authority.'),
        primary_KB=primary,
        market=dict(symbol=case['market_symbol'],category=case['market_category'],level=level,
            level_bounds=bounds,D1=trim(signal),last_H1_before_D1_close=trim(prior),
            H1_window='2025-04-20T00:00:00Z <= bar open < 2025-04-20T07:00:00Z',
            H1=rows,first_closed_H1_with_high_above_band=dict(bar=trim(first_touch),known_at_utc=utc(first_touch['close_time_ms']),intrabar_touch_time_not_claimed=True),
            first_H1_close_above_band=dict(bar=trim(first_close),known_at_utc=utc(first_close['close_time_ms'])),
            alternative_low_anchors=anchor_results),
        known_time_distinction=dict(review_known_at_ms=review['known_at_ms'],
            review_known_utc=utc(review['known_at_ms']),reviewed_H1_bars=len(review['hourly_bars']),
            source_review=source_review,
            source_kind='assistant_selected_complete_closed_context_prefix',
            explicit_author_six_bar_or06UTC_gate=False,
            first_closed_return_known_utc=utc(first_close['close_time_ms']),
            replacing06_with04_is_not_authorized_by_this_source_review=True,
            later_ATR_not_backdated=True,
            fact='При замороженном на05:00 ATR6.856 максимум05–06=304.37 ниже305.3775256361096. ЗначениеATR5.796 стало доступно лишь06:00; переносить его на предшествующий high нельзя.'),
        missing_for_general_detector=[
            'Однозначный исходный импульс и его начало/конец для доли отката.30% в базе относится к этому движению, не кATR.',
            'Какой конкретный минимум послеЛП требуется сохранить. Здесь D1low269.12 сохранён, последний преддневнойH1low289.69 нарушен, локальныйLP02–03low292.12 сохранён после его закрытия.',
            'Достаточно ли геометрического возврата/закрытия зауровнем для подтверждения отсутствия реакции или нужна иная структура. На04:00 есть факт возврата, но нет отдельного авторского общего правила arming.',
            'Общее определение большого опасного хвоста: верхний/нижний хвост, прокол отуровня, тело и контекст не взаимозаменяемы.',
            'Число баров/момент возврата не задаёт само по себе достаточный вход; сохранённое подтверждение шестиH1 не является универсальным правилом.'
        ],
        minimal_generic_piece=dict(name='measure_causal_return_and_reference_extreme',
            status='measurement_only_proposal',
            inputs=['Явно переданный исходный закрытый бар сTF/time/OHLC, направление сравнения и fixedlevel/band.',
                    'Начало окна наблюдения и только закрытыйH1префикс до cutoff; originalD1permission/30hdeadline сохраняются.'],
            outputs=['Первый H1, чей диапазон достиг уровня/границы, и время когда это стало известно после закрытия.',
                     'Первое закрытие H1 за соответствующей границей уровня и его known_at.',
                     'Наблюдаемые min/max, строгое обновление явно заданного экстремума, отдельный equalityflag и known_at события.',
                     'Количество наблюдённых баров как измерение, без порога достаточности.'],
            no_new_numeric_gate=True,does_not_choose_reference_anchor=True,
            creates_no_vote_or_entry=True,does_not_replace_reviewed_known_at=True,
            does_not_reopen_SHORT_question=True,
            mirror='Зеркальные сравнения для противоположной стороны, при явном исходном контексте.'),
        prohibited_inferences=['Не объявлять D1low-preservation достаточным no-reaction detector.',
            'Не вводить≥2/3/6баров или06:00 как новый gate.',
            'Не превращать30%начальногоимпульса в30%ATR,0.3%цены или50%ATRпорогхвоста.',
            'Не использовать будущий high/low илиATR более позднего закрытия для прошлого входа.',
            'Не возобновлять уже закрытый вопрос проSHORT и не превращать запретSHORT в автоматическийLONG.'],
        runtime_changed=False,model_or_training_state_changed=False,question_sent=False,
        source_sha256=sources,
        runtime_source_changes=[name for name,digest in before.items() if sha(ROOT/name)!=digest])
    assert not report['runtime_source_changes']
    target=OUT/'source307_review.json'
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(path=target.relative_to(ROOT).as_posix(),sha256=sha(target),
        H1_count=len(rows),first_close_return=utc(first_close['close_time_ms']),
        review_known=utc(review['known_at_ms']),anchors=anchor_results),ensure_ascii=False))


if __name__=='__main__':
    run()
