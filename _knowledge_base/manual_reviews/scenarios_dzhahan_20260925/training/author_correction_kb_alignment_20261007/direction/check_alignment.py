"""Author-first direction correction alignment; no old files are changed."""
from __future__ import annotations
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
C = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
T = C / 'training'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
SOURCES = {}


def rel(p):
    return Path(p).relative_to(ROOT).as_posix()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    p = Path(p)
    SOURCES[rel(p)] = sha(p)
    return p.read_text(encoding='utf-8-sig')


def obj(p):
    return json.loads(read(p))


def quote(file, pointer=None, line=None, kind='saved_author_quote'):
    p = T / file
    text = read(p)
    if pointer:
        value = json.loads(text)
        for part in pointer.split('/'):
            value = value[int(part)] if isinstance(value, list) else value[part]
        last = pointer.split('/')[-1]
        positions = [n for n, s in enumerate(text.splitlines(), 1) if f'"{last}"' in s]
    else:
        value = text.splitlines()[line-1]
        positions = [line]
    return dict(path=rel(p), sha256=sha(p), json_pointer=pointer,
                key_lines=positions, quote=value, source_kind=kind)


def code(module, needle):
    p = ROOT / 'knowledge_bot' / module
    text = read(p)
    ast.parse(text)
    lines = text.splitlines()
    hits = [n for n, s in enumerate(lines, 1) if needle in s]
    assert hits, (module, needle)
    return dict(path=rel(p), sha256=sha(p), needle=needle,
                excerpts=[dict(line=n, text=lines[n-1]) for n in hits])


PRIMARY = {
    'majority': ('68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0002.md', [(221, 259), (595, 615)],
        'Several premises and the whole context support direction. The lecture is not the source of the author\'s exact unweighted7:3 example.'),
    'compression': ('06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/transcript_segment-0001.md', [(231, 249)],
        'Compression is a sequence near a level. The older higher-lows AND higher-closes example is superseded by the author\'s explicit adverse-wick exception.'),
    'extreme': ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0002.md', [(139, 223)],
        'Historical10% was measured from full High-Low. The latest author uses body and requires accumulation for PN: the old denominator must not replace that correction.'),
    'near_close': ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md', [(773, 801)],
        'A close near the level is a premise in its context; this does not overrule262 excluding the same LP close, nor264 using a different prior day.'),
    'no_reaction': ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md', [(381, 411), (565, 623)],
        'After LP one expects a reverse response; staying nearby and returning supports breakout.30% here refers to original movement, not ATR or universal adhesion distance.'),
    'retest': ('68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4/transcript_segment-0001.md', [(91, 107), (151, 163), (211, 229), (349, 369)],
        'Return to the same region with a shallow pullback explains nearby retest. It does not turn every local LP into an opposite-direction trade.'),
    'adhesion': ('677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/transcript_segment-0001.md', [(479, 519)],
        'Adhesion is narrow trading near the level with little departure. The passage also contains an OLD LP-strengthens-level explanation, which is unrelated to these corrections and must not be restored.'),
    'relative_size': ('416601167d01acf7eab435182d5ef50240c180511d18f14a9b683d7bac1a7fd3/transcript_segment-0002.md', [(89, 109)],
        'Bar sizes are understood against the earlier chart. This supplies comparative context, not a numeric adhesion cutoff.'),
    'small_bars': ('677c1629eb4471f7434e314e0bbc8251e05bf7e59cb7841b951c2b24efa75666/transcript_segment-0003.md', [(15, 49)],
        'Small bars and volatility contraction are contextual continuation evidence, not a proof of a specific group without author annotation.'),
    'D1_context': ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md', [(413, 469), (489, 517)],
        'Waiting for LONG does not mean opening SHORT. Opposite local H1 signals can conflict with a daily nearby-retest/no-reaction plan; this explains307 without inventing votes.'),
    'tail': ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md', [(281, 301)],
        'Short LP tails often give stronger reversal energy. This is not a numerical definition of the dangerous lower wick in307.'),
    'deep_LP': ('7f01fdb30f26421a5bbc94e39e6bdad4012561eae97db8d2fba921af24bbd4b8/transcript_segment-0001.md', [(235, 273), (301, 309)],
        'Do not short the first return after a deep excursion through the level. Its30%ATR discussion is penetration beyond the level, not307 lower wick/body ratio; cannot mechanically transplant.'),
    'whole_bar': ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md', [(7, 21)],
        'A whole bar on one side including wicks confirms who won the local fight. Author260 approval supplies this example\'s permission; the lecture does not set its price zone or exact time.'),
}


def primary_records():
    out = {}
    for key, (name, windows, meaning) in PRIMARY.items():
        p = ROOT / 'knowledge/catalog/lectures' / name
        lines = read(p).splitlines()
        out[key] = dict(path=rel(p), sha256=sha(p), role='primary_imported_lecture_context',
                        original_audio_newly_verified=False, meaning_and_limits=meaning,
                        windows=[dict(start=a, end=b, text='\n'.join(lines[a-1:b])) for a,b in windows])
    return out


def build_registry():
    rows = []
    def add(id, cases, authors, kb, meaning, bounds, implementation, status='aligned_current_rule', artifacts=()):
        rows.append(dict(id=id, cases=cases, author_evidence=[quote(*a) for a in authors],
                         primary_context_ids=kb, exact_meaning=meaning, scope_limits=bounds,
                         implementation=[code(*c) for c in implementation], alignment=status,
                         saved_artifacts=[dict(path=rel(T / p), sha256=sha(T / p)) for p in artifacts]))
    majority = ('author_prerequisite_majority_compression_20261002.json','author_text_verbatim')
    extreme = ('direction_wick_body_20261002/author_instruction.json','author_quote')
    author264 = ('no_reaction_264_20261006/author_instruction.json','author_text')
    full = ('adhesion_full_range_20261007/author_rule.json','author_text')
    external = ('adhesion_examples_20261006/author_examples.json','author_text')
    bounds150 = ('adhesion_author_150_197_20261007/author_labels.json','author_quote')
    add('D01', [103], [('user_scope.json','direction_override_source',None,'saved_author_instruction_summary_not_verbatim')], [],
        '№103 — LONG; подпись SHORT признана опечаткой.', 'Исправление авторской метки одного примера; БД не может заменить автора при исправлении подписи.',
        [('prepare_market_training.py','user_direction=user_contract')], artifacts=['user_scope.json','market_v2/cases.jsonl'])
    add('D02', [310], [('author_daily_false_breakout_20260929.json','author_teaching/310'),('author_entry_followup_20261001.json','answers/310')], ['D1_context'],
        '№310 рассматривается в LONG по авторской интерпретации D1 ЛП; отмеченный вход пропускается из-за расстояния.',
        'LONG-направление не разрешает покупку далеко от уровня; поздний WAIT заменяет старую метку ТВХ, не дневную сторону.',
        [('scenario_entry_execution.py','daily_false_breakout'),('daily_false_breakout_pipeline.py','def assess_daily_false_breakout')], artifacts=['author_entry_followup_20261001.json'])
    add('D03', ['general',260], [majority], ['majority'], 'Считать различные подтверждённые предпосылки в каждую сторону и сравнивать числа.',
        '7:3 — пример, не обязательные10 признаков; одна предпосылка не размножается по барам. Выбор стороны отдельно от ТВХ.',
        [('scenario_prerequisite_majority.py','def count_prerequisites'),('scenario_daily_prerequisite_ledger.py','excluded_derived_votes')])
    add('D04', ['general',260], [majority,('author_prerequisite_majority_compression_20261002.json','mirror_confirmation_verbatim')], ['compression'],
        'LONG: растут минимумы, либо минимум ниже, но закрытие выше предыдущего. SHORT зеркально по максимумам и закрытиям.',
        'Равенство экстремумов не оговорено; лимит числа исключений не выдуман. Старое AND-определение лекции не отменяет поправку.',
        [('scenario_author_compression.py','if extreme_progress > 0:'),('scenario_author_compression.py','elif extreme_progress < 0 and close_progress > 0:')])
    add('D05', [260], [majority], ['compression'], 'В №260 учитываются4 закрытых D1, включая ЛП; пятый день входа исключён.',
        'Четыре бара — подтверждённое окно №260. Окно4 в автоматических других случаях остаётся конвенцией, не новым универсальным минимумом.',
        [('scenario_daily_prerequisite_ledger.py','known = signal_daily_open + DAY'),('scenario_daily_prerequisite_ledger.py','observation_window=4')])
    add('D06', ['general'], [('direction_without_extreme_20261002/README.md',None,3),('direction_extreme_restored_20261002/author_instruction.json','author_quote'),extreme], ['extreme'],
        'Сначала исключение предпосылки, затем её возврат, затем окончательное уточнение:10% тела и особое условие ПН.',
        'Архивные12/16 блокировок не причина вернуть10% полного бара после более позднего указания.',
        [('scenario_close_at_extreme.py','threshold = .1 * body')], status='superseded_earlier_steps_latest_rule_applied')
    add('D07', ['general'], [extreme], ['extreme'], 'Закрытие на экстремуме: направленный хвост≤10% тела, нулевой хвост допустим; SHORT зеркально.',
        'Для нулевого тела нет направления. Это текущий счётчик; старые замороженные признаки не переименовываются в новую формулу.',
        [('scenario_close_at_extreme.py','threshold = .1 * body'),('scenario_close_at_extreme.py','boundary_inclusive=True')])
    add('D08', ['general',145,273], [extreme], ['small_bars','relative_size'],
        'У ПН закрытие у экстремума даёт предпосылку только при накоплении внутри этого же D1 на H1, вместо резкого безоткатного движения.',
        'БД объясняет форму движения; универсального автоматического детектора накопления эти слова не задают. Unknown не означает отсутствие.',
        [('scenario_close_at_extreme.py','confirmed = None if qualifies and pn'),('scenario_close_at_extreme.py','intraday_accumulation_detector_implemented=False')])
    add('D09', [273], [('author_273_accumulation_20261002.json','author_quote')], ['small_bars'],
        'В №273 автор подтвердил накопление на H1; для его ПН разрешена предпосылка закрытия у максимума.',
        'Прямоугольники — авторская разметка этого D1, а не готовая формула новых накоплений; отдельный второй голос не добавляется.',
        [('scenario_close_at_extreme.py','confirmed = review[\'accumulation_present\']')], artifacts=['direction_accumulation_reviews_20261002/review_inputs.json'])
    add('D10', [145], [('author_145_accumulation_20261002.json','author_quote')], ['small_bars'],
        'В №145 накопления нет: закрытие ПН на хаях не даёт этот отдельный голос.',
        'Отрицание накопления не отменяет другие предпосылки или поздний H1 ЛП.',
        [('scenario_close_at_extreme.py','PN_accumulation_absent_by_author')], artifacts=['direction_accumulation_reviews_20261002/review_inputs.json'])
    add('D11', [145], [('author_145_direction_tie_20261002.json','author_quote'),('author_entry_family_followup_20261001.json','answers/145')], ['majority','D1_context'],
        'В №145 LONG за закрытие за уровнем, SHORT за ПН-подход:1:1, далее смотреть H1; красный H1 ЛП усиливает LONG.',
        '50:50 — равенство голосов, не вероятность исхода. Отдельное H1 подтверждение не подменяет дневное большинство.',
        [('scenario_author_direction_review.py','def reviewed_daily_direction_facts'),('scenario_author_direction_review.py','def apply_reviewed_daily_tie')])
    add('D12', ['general',262], [('direction_false_breakout_262_20261005/author_instruction.json','author_text')], ['near_close','no_reaction'],
        'Близкое закрытие текущего D1 ЛП не является независимым голосом: оно обычно присуще самому ЛП.',
        'Это исключение не запрещает отдельное близкое закрытие ПРЕДЫДУЩЕГО ПН-бара №264 и не меняет зону исполнения.',
        [('scenario_daily_prerequisite_ledger.py','excluded_by_false_breakout=has_false_breakout')])
    add('D13', [262], [('direction_false_breakout_262_20261005/author_instruction.json','author_text')], ['majority'],
        '№262 LONG: ЛП и длинный безоткатный подход; SHORT: поджатие сверху. Счёт2:1.',
        'Длинный подход подтверждён автором в этом примере; новый универсальный D1 порог не задавался.',
        [('scenario_reviewed_approach.py','def reviewed_approach_fact')], artifacts=['direction_false_breakout_262_20261005/direction_review_inputs.json'])
    add('D14', [264], [author264], ['majority','near_close','no_reaction'],
        '№264 SHORT: ЛП и предшествующий ПН-подход; LONG: отсутствие отката после подхода и близкое закрытие ПН20апреля. Счёт2:2.',
        'Близкое закрытие относится20апреля, не к ЛП21апреля. Численный ПН-прокси не воспроизводит эту метку; runtime сохраняет явное авторское подтверждение.',
        [('scenario_no_reaction_review.py','def validate_no_reaction_review')], status='aligned_via_explicit_review_PN_proxy_disagreement_preserved', artifacts=['no_reaction_264_20261006/review_inputs.json'])
    add('D15', [264], [author264], ['no_reaction','adhesion','retest'],
        'После двух первых закрытых H1 у уровня отсутствие реакции поддерживает LONG; ТВХ при последующем наблюдаемом пробое.',
        'Последние слова заменяют старую подпись1ATR только для этого примера;2бара не универсальный срок любого прилипания.',
        [('scenario_no_reaction_breakout.py','def apply_reviewed_no_reaction_breakout')], artifacts=['no_reaction_264_20261006/minute_replay.json'])
    add('D16', ['general',264], [('no_reaction_264_20261006/author_adhesion_relative_bars.json','author_text')], ['adhesion','relative_size'],
        'Прилипание сравнивается с соседними предшествующими барами; одного процента расстояния недостаточно.',
        'Нельзя автоматически принять бары лишь потому, что близко закрылись или совпал процент из №264.',
        [('scenario_adhesion_full_range.py','REFERENCE_LENGTHS'),('scenario_adhesion_full_range.py','adhesion_confirmed=None')])
    add('D17', ['general','ZEC_20260819'], [full], ['adhesion','relative_size','small_bars'],
        'В прилипании мал полный размерHigh−Low с обоими хвостами, относительно предшествующих баров; касание линии необязательно.',
        'Касание не veto. Размер одного тела, медиана, перекрытие и близость закрытия по отдельности недостаточны; численные границы не придуманы.',
        [('scenario_adhesion_full_range.py','full_range=high - low'),('scenario_adhesion_full_range.py','level_touch_required=False')])
    for id, exid, count, text in [('D18','BTC_20260703',2,'BTC3июля18–20UTC,62240; последний ЛП усиливает пример отсутствием реакции.'),
                                  ('D20','ZEC_20260819',3,'ZEC19августа09–12UTC,509.30; касания линии не требуются.'),
                                  ('D21','XRP_20260721',5,'XRP21июля07–12UTC,1.1367; пять баров;2026 в сохранённой разметке.')]:
        add(id,[exid],[external,('adhesion_examples_20261006/author_examples.json','author_timezone_reply')],['adhesion','relative_size'],text,
            f'Подтверждено членство{count}баров данной группы, а не точка входа, прибыль или отрицательные метки всех иных окон.',
            [('scenario_adhesion_full_range.py','selected_bar_count=len(rows)')],status='aligned_exact_annotation',artifacts=['adhesion_author_150_197_20261007/training_label_view.json'])
    add('D19',['ETH_20260725'],[external,('adhesion_examples_20261006/author_correction_ETH.json','author_text')],['adhesion','relative_size'],
        'ETH25июля14–16UTC,1870.28: два бара.16–17UTC исключён из группы из-за длинного хвоста.',
        'Первоначальные3бара сохранены в исходной цитате; эффективная разметка должна иметь2. Исключённое продолжение не означает отрицательный класс любого окна.',
        [('scenario_adhesion_full_range.py','Every selected bar is retained')],status='aligned_latest_two_bar_annotation',artifacts=['adhesion_author_150_197_20261007/training_label_view.json'])
    add('D22',[150],[bounds150],['adhesion','relative_size'],
        '№150:08–11UTC25марта2025,три бара;11–12 уже уходит на пробой и в группу не входит.',
        'Отмечена граница группы; разрешение ТВХ и универсальный процент ухода из этого не выводятся.',
        [('scenario_adhesion_boundary.py','def ')],status='aligned_exact_boundary_annotation',artifacts=['adhesion_author_150_197_20261007/training_label_view.json'])
    add('D23',[197],[bounds150],['adhesion'], '№197: четыре предложенных бара18–22UTC22февраля2026 подтверждены.',
        '«Всё верно» относится показанному окну и не утверждает универсальный детектор или сделку.',
        [('scenario_adhesion_boundary.py','def ')],status='aligned_exact_annotation',artifacts=['adhesion_author_150_197_20261007/training_label_view.json'])
    add('D24',[260],[('early_entry260_and_chart307_20261007/author_instruction.json','author_text')],['whole_bar','D1_context'],
        'Ранний LONG разрешён после показанного закрытого H1 и цены в ранее заданной зоне.',
        '06:01 — первая сохранённая M1котировка зоны после подтверждения06:00, а не дословно заданное автором время или биржевой fill; окноM1 начинается05:00.',
        [('scenario_full_h1_zone_tie.py','def apply_full_h1_zone_tie')],status='aligned_author_approved_entry_context',artifacts=['false_breakout_retest307_20261007/minute_replay.json'])
    add('D25',[307],[('early_entry260_and_chart307_20261007/author_307_rejection.json','author_text'),('early_entry260_and_chart307_20261007/author_307_rejection.json','author_followup')],['D1_context','retest','no_reaction','tail','deep_LP'],
        'Показанный ранний SHORT не брать: это ближний ретест через ЛП и опасный большой хвост. Этот локальный ЛП нельзя использовать как разрешение SHORT.',
        'Отказ не создаёт автоматическийLONG, общий численный фильтр хвостов или запрет любых будущих SHORT. Глубина прокола за линию и большой нижний хвост — разные величины.',
        [('scenario_reviewed_h1_lp_veto.py','def apply_reviewed_h1_lp_veto')],status='aligned_exact_reviewed_confirmation_veto',artifacts=['false_breakout_retest307_20261007/review_inputs.json','false_breakout_retest307_20261007/minute_replay.json'])
    # A compound author message is not copied wholesale into each unrelated row.
    # Keep exact substring offsets so the narrowed excerpt remains reproducible.
    for row in rows:
        row['scenario_ids']=[x for x in row['cases'] if isinstance(x,int)]
        for i, item in enumerate(row['author_evidence']):
            original=item['quote']
            start,end=0,len(original)
            id=row['id']
            if id=='D03':end=original.index('Теперь обясню')
            elif id=='D04' and i==0:
                start=original.index('Поджтие снизу');end=original.index('В данном случае')
            elif id=='D05':start=original.index('В данном случае')
            elif id=='D07':end=original.index('Но, это правило')
            elif id=='D08':start=original.index('Но, это правило')
            elif id=='D14':end=original.index('поэтому смотрим')
            elif id=='D15':start=original.index('поэтому смотрим')
            elif id in ('D18','D19','D20','D21') and i==0:
                bounds={'D18':('btc:','; eth:'),'D19':('eth:','; zec:'),
                        'D20':('zec:','; xrp'),'D21':('xrp',None)}
                first,last=bounds[id]
                start=original.index(first);end=original.index(last,start) if last else len(original)
            elif id=='D22':end=original.index('\n\n197')
            elif id=='D23':start=original.index('197 -')
            elif id=='D24':end=original.index('\nв 307')
            selected=original[start:end]
            item['quote']=selected.strip()
            # Offsets refer to the emitted excerpt, including the trimming step.
            # Keep the original starting position so a repeated phrase cannot
            # accidentally resolve to an earlier occurrence in the message.
            start += len(selected) - len(selected.lstrip())
            end = start + len(item['quote'])
            assert original[start:end] == item['quote'], (id, i)
            item['exact_substring_of_source_value']=True
            item['source_value_substring_offsets']=[start,end]
    return sorted(rows,key=lambda r:r['id'])


def fresh_checks():
    from knowledge_bot.scenario_author_compression import analyze_author_compression
    from knowledge_bot.scenario_close_at_extreme import analyze_close_at_extreme
    from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger
    from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
    from knowledge_bot.scenario_prerequisites import analyze_prerequisites
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    checks = []
    def check(name, condition, details=None):
        checks.append(dict(check=name, passed=bool(condition), details=details))
        assert condition, name
    # Positive normal pair even with falling close; then author's lower-low exception.
    b=[dict(open=5,high=8,low=2,close=7),dict(open=6,high=8,low=3,close=6),
       dict(open=6,high=8,low=2.5,close=7),dict(open=7,high=9,low=4,close=8)]
    comp=analyze_author_compression(b,10)
    mirror=[dict(open=20-x['open'],high=20-x['low'],low=20-x['high'],close=20-x['close']) for x in b]
    check('compression_normal_adverse_close_and_lower_wick_exception',comp['sides']['long']['confirmed'],comp['sides']['long']['pairs'])
    check('compression_mirror',analyze_author_compression(mirror,10)['sides']['short']['confirmed'])
    poisoned=[*b,dict(open=float('nan'),high=0,low=0,close=0)]
    check('compression_excludes_entry_day',analyze_author_compression(poisoned,10,decision_index=3)==comp)
    for side,bar in [('long',dict(open=100,high=111,low=99,close=110)),('short',dict(open=110,high=111,low=99,close=100))]:
        check('exact_ten_percent_body_'+side,analyze_close_at_extreme(bar,20)['confirmed'] is True)
        check('PN_without_accumulation_unknown_'+side,analyze_close_at_extreme(bar,5)['confirmed'] is None)
    facts=[dict(prerequisite_id=str(i),direction='long' if i<7 else 'short',known_at_ms=0,confirmed=True) for i in range(10)]
    facts += [facts[0],dict(prerequisite_id='unknown',confirmed=None,known_at_ms=0)]
    result=count_prerequisites(facts,0)
    check('author_7vs3_distinct_not_model_probability',result['counts']==dict(long=7,short=3) and result['duplicate_facts_not_counted']==1 and result['entry_permission_granted'] is False,result)

    case_file=T/'market_v2/cases.jsonl'
    cases={x['scenario_id']:x for x in (json.loads(s) for s in read(case_file).splitlines())}
    prep=obj(T/'market_v2/preparation_report.json')
    check('prepared_case_file_hash',sha(case_file)==prep['cases_sha256'])
    reviews={name:obj(T/path) for name,path in {
        'intraday_accumulation_review':'direction_accumulation_reviews_20261002/review_inputs.json',
        'direction_prerequisite_review':'direction_false_breakout_262_20261005/direction_review_inputs.json',
        'no_reaction_review':'no_reaction_264_20261006/review_inputs.json'}.items()}
    def verify_refs(value):
        if isinstance(value,dict):
            if 'source_ref' in value and 'source_sha256' in value:
                source=ROOT/value['source_ref']
                if not source.is_file():source=C/value['source_ref']
                read(source)
                assert sha(source)==value['source_sha256'],str(source)
            for child in value.values():verify_refs(child)
        elif isinstance(value,list):
            for child in value:verify_refs(child)
    verify_refs(reviews)
    check('all_used_review_source_bytes_match_pinned_author_SHA',True)
    selected={}
    for sid in (103,145,260,262,264,273,307,310):
        c=cases[sid]
        d=load_case_history(C,c,'daily')
        SOURCES[rel(C/c['source_daily_cache'])]=sha(C/c['source_daily_cache'])
        kwargs={key:value.get(str(sid)) for key,value in reviews.items()}
        known=c['signal_d1_open_time_ms']+86400000
        ledger=build_daily_prerequisite_ledger(d,c['level'],known,c['signal_d1_open_time_ms'],
            market_symbol=c['market_symbol'],market_category=c['market_category'],**kwargs)
        counts=count_prerequisites(ledger['facts'],known)
        selected[str(sid)]=dict(prepared_direction=c['direction'],market_symbol=c['market_symbol'],
             level=c['level'],counts=counts['counts'],facts=ledger['facts'],
             context_bar_open_times=ledger['context_bar_open_times'],
             close_at_extreme=ledger['close_at_extreme'],near_level_close=ledger['near_level_close'],
             complete_author_checklist=ledger['complete_author_checklist'])
        if sid in (145,260,262,264):
            expected={145:(1,1),260:(1,1),262:(2,1),264:(2,2)}[sid]
            check(f'actual_{sid}_author_counts',counts['counts']==dict(zip(('long','short'),expected)),counts['counts'])
        if sid in (145,273):
            check(f'actual_{sid}_PN_accumulation_vote',ledger['close_at_extreme']['confirmed'] is (sid==273))
        if sid==260:
            check('actual260_four_closed_D1_no_entry_day',len(ledger['context_bar_open_times'])==4 and max(ledger['context_bar_open_times'])==c['signal_d1_open_time_ms'])
        if sid==262:
            check('actual262_no_independent_near_LP_close',not any(f['prerequisite_id']=='D1.close_near_level' for f in ledger['facts']))
        if sid==264:
            prefix=[x for x in d if x['close_time_ms']<=c['signal_d1_open_time_ms']]
            prior=prefix[-1]
            scale=analyze_prerequisites(prefix,c['level'])['scale_prior_tr']
            comparison=analyze_close_at_extreme(prior,scale)
            selected[str(sid)]['prior_PN_author_and_proxy']=dict(author_PN=True,
                body=comparison['body'],prior_ATR=scale,body_prior_ATR=comparison['body_prior_ATR'],
                numerical_proxy_PN=comparison['paranormal'],author_review_vote_preserved=True)
            check('actual264_author_PN_vote_not_deleted_by_proxy_disagreement',
                comparison['paranormal'] is False and any(f['prerequisite_id']=='D1.paranormal_approach' and f['confirmed'] for f in ledger['facts']),
                selected[str(sid)]['prior_PN_author_and_proxy'])
    check('actual103_author_long_label',selected['103']['prepared_direction']=='long')

    labels=obj(T/'adhesion_author_150_197_20261007/training_label_view.json')
    positive={r['id']:r for r in labels['positive_windows']}
    for name,n in [('BTC_20260703',2),('ETH_20260725',2),('ZEC_20260819',3),('XRP_20260721',5),('scenario264',2),('scenario150',3),('scenario197',4)]:
        check('author_group_'+name,positive[name]['H1_count']==n and positive[name]['known_at_ms']-positive[name]['start_ms']==n*3600000,positive[name])
    check('excluded_extensions_not_general_negative_windows',labels['negative_windows']==[] and all(x['generic_negative_label'] is False for x in labels['boundary_constraints']))
    check('adhesion_group_labels_do_not_relabel_entries',labels['existing_entry_direction_training_labels_changed'] is False)
    # These are independently recorded execution results, not a new minute replay.
    replay=obj(T/'false_breakout_retest307_20261007/minute_replay.json')
    verify_refs(obj(T/'false_breakout_retest307_20261007/review_inputs.json'))
    archived={r['scenario_id']:r for r in replay['cases']}
    events307=archived[307]['per_side_consumed_events_candidate']
    check('saved307_rejected_SHORT_removed_LONG_preserved',len(events307)==1 and events307[0]['candidate']['action']=='long' and events307[0]['utc']=='2025-04-20T06:01:00+00:00')
    return checks, selected, {'source':rel(T/'false_breakout_retest307_20261007/minute_replay.json'),
                             'new_replay_performed':False,'cases':sorted(archived)}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    read(ROOT/'AGENTS.md')
    primary=primary_records()
    rows=build_registry()
    checks, selected, replay=fresh_checks()
    report=dict(schema='author_direction_corrections_KB_alignment_v1',
        priority='Latest author corrections define intended behavior; KB explains their terms and context. This report does not replace the algorithm with lecture defaults.',
        correction_count=len(rows),corrections=rows,primary_context=primary,
        fresh_checks=checks,selected_current_ledgers=selected,saved_execution_evidence=replay,
        unambiguous_new_runtime_distortions_found=[],
        immediate_runtime_patch_proposed=False,
        remaining_interpretation_limits=[
          dict(id='L1',cases=[264],detail='Author PN label is preserved explicitly. Current numerical prior-D1-ATR detector disagrees; that does not authorize lowering the global threshold or deleting the author\'s vote.'),
          dict(id='L2',cases=['general',260],detail='Current window4 and incoming-side convention implement a bounded observable compression. They are not the author\'s universal count/duration definition; no contrary author example in this review proves a new required change.'),
          dict(id='L3',cases=['general'],detail='Frozen model features retain older compression/extreme descriptions; author-aligned runtime votes are separate. Rewriting old feature schema without a versioned refit would not be a faithful correction.'),
          dict(id='L4',cases=[145,264,273,307],detail='Confirmed author assessments are source-bound supervision. General detector completeness is not claimed. Missing automatic generalization is distinct from misreading the confirmed example.'),
          dict(id='L5',cases=['ETH_20260725',150,197],detail='Adhesion work is kept at its accepted group boundaries and conditional boundary model. No expanded annotation/training/search project is reopened.'),
        ],
        limits=['Original audio and every chart were not re-reviewed here; direct primary transcript contexts and saved author sources were read.',
                'Case103 correction survives in a saved instruction summary; not presented as a recovered verbatim user message.',
                'Fresh checks cover the requested author semantics and selected ledgers, not a blind profitability test or new all-market validation.',
                'Earlier complete Git inventory remains separate; this register is organized by author corrections, including superseded stages.',
                'No runtime/model/global metadata/old reports changed.'],
        source_sha256=SOURCES,reproduction_script_sha256=sha(__file__))
    (OUT/'alignment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(corrections=len(rows),checks=len(checks),all_passed=all(c['passed'] for c in checks),
        immediate_runtime_patch_proposed=False,report_sha256=sha(OUT/'alignment.json'))))


if __name__=='__main__':main()
