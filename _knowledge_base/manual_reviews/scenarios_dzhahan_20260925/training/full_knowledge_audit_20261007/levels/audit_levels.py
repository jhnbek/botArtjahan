"""Read-only provenance audit of every level review and accessible Git version.

Writes only this new audit directory. Does not execute archived trading code,
modify runtime, reconstruct missing source files, or claim independent accuracy.
"""
from __future__ import annotations
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
REVIEWS = ROOT / '_knowledge_base/manual_reviews'
TRAIN = REVIEWS / 'scenarios_dzhahan_20260925/training'

STAGES = {
 'inflection_20260921T105717032508Z': ('historical_author_labels', '25 отклонений изломов; прежние БСУ и канал; последующие правила v2/v3.', 'inflection'),
 'inflection_algorithm_v2': ('superseded_by_v3', 'Закрытия, экстремум20, эффективность0.55, приход/отход2.5ATR; остающийся внутренний100350.', 'inflection'),
 'inflection_context_v3_20260922': ('active_refined_later', 'Контекст60баров/0.06ATR; независимая смена БСУ40баров/1ATR; временная причинность.', 'inflection'),
 'typed_review_20260922T045800Z': ('historical_author_labels', '13 ручных цен и54 отклонения; точный состав оставленных линий окна не сохранён.', 'labels'),
 'channel_review_20260922': ('historical_author_labels', '10 пунктов: каналы, полезность/тип/сила отдельно, ранние и поздние БСУ.', 'channel'),
 'tail_boundary_20260922': ('historical_author_labels', 'Снимки OHLC, автоматических линий, сравнений и исходных отзывов; отдельного README нет.', 'luft'),
 'bsu_deletions_reset_20260923': ('missing_archive_contents', 'Каталог пуст; README strong_levels_algorithm ссылается на отсутствующий reset.json.', 'labels'),
 'strong_levels_review_20260923': ('historical_author_labels', '18 уровней/72 датированных контакта/10 каналов; последующие уточнения цен/ЛП важнее.', 'channel'),
 'strong_levels_algorithm_20260923': ('active_refined_later', 'Раздельные касания/ЛП/недоход; ЛП не опора и не сила; канал по волнам, не одному бару.', 'lp'),
 'price_consensus_20260923': ('active_refined_later', 'Точный реальный хвост и большинство точных контактов; 18месяцев; круглая цена без округления.', 'price'),
 'levels_rebuild_20260924': ('historical_recalculation', 'Пересчёт той же истории без смены цен; метрика ближайших цен не точность всего алгоритма.', 'price'),
 'bsu_distance_20260924': ('active', '0.08ATR/0.15%; расширенный контакт0.06ATR/0.20% с хвостом и реакцией; 20 scoped исключений.', 'luft'),
 'early_mirror_20260924': ('active_refined_later', 'Ранняя зеркальная пара; распил телами; зеркальный люфт0.02ATR и2.5%диапазона.', 'mirror'),
 'dense_prices_20260924': ('rolled_back', 'Эксперимент распила всем диапазоном и плотности90баров отменён restored_early_mirror.', 'density'),
 'weighted_density_20260924': ('rolled_back', 'Эксперимент возрастных весов1/0.8/0.7 и глобальной плотности отменён restored_early_mirror.', 'density'),
 'restored_early_mirror_20260924': ('historical_author_rollback', 'Явный откат двух экспериментов; запрещено трактовать их active_methodology как текущую конфигурацию.', 'density'),
 'user_corrections_20260924': ('historical_author_labels', 'L10 плотные хвосты; L11=90025; L12 ранний94000; L16=120321.', 'density'),
 'clean_limit_group_20260924': ('active', '3контакта одной стороны с последовательной парой; компактность0.02ATR/0.1%; ранний хвост.', 'density'),
 'round_origin_20260924': ('active_pn_definition_superseded', 'КруглыйПН→лимит→зеркало с реакцией→подтверждение; старый диапазонПН заменён телом1.6ATR.', 'round'),
 'spacing_and_rejections_20260924': ('historical_author_labels', '58новых удалений; сильный74900 предпочтён73800; позднее добавлено общее1.5%.', 'spacing'),
 'working_selection_20260924': ('active_refined_later', 'Отбор реакции/распила/силы/1.5%; ручные удаления до конкуренции; нет целевого числа линий.', 'selection'),
 'near_manual_candidates_20260925': ('diagnostic_ui_active', 'Кандидаты±1% намеренно обходят финальный strength/spacing; это не рабочая выдача.', 'ui'),
 'bar_rules_20260925': ('pn_2_5_superseded_rest_active', 'ПН по телу; запрет GAP/проторговка/LP как опоры; порог2.5 заменён1.6.', 'pn'),
 'paranormal_body_1_6_20260925': ('active_author_override', 'Единое тело>=1.6ATR предыдущих14TR; зеркально, без альтернативыHigh-Low.', 'pn'),
 'working_31_review_20260925': ('historical_ui_snapshot', 'Кнопка31 показывает архив; обычные типы пересчитывают переданную историю.', 'ui'),
 'working_31_feedback_20260925': ('historical_author_labels', 'Все20 удалений; реальный общий отбор не объявлен полным воспроизведением.', 'selection'),
 'clean_reaction_selection_20260925': ('active_refined_later', 'Остановка/удержание перед реакцией; исторический распил; LP не даёт прибыли реакции.', 'selection'),
 'anchor_size_review_20260925': ('active_refined_later', 'Сама БСУ требует собственной структуры; LP предыдущей опоры запрещён;9 разобранных цен.', 'origin'),
 'progressive_body_strength_20260925': ('active', 'Плавный вес2.5*r/(r+1.5); два разных бара; тело и приход независимы.', 'body'),
 'type_confluence_20260925': ('active', 'Одна цена/несколько подтверждённых типов; +0.5 за тип; aliases не дублируются.', 'confluence'),
 'confirmed_methodology_20260925': ('latest_level_methodology_checkpoint', 'Подтверждение всех перечисленных активных методов; сохранённые незакрытые расхождения.', 'selection'),
}

ITEMS = {
 'left_to_right': '14/1493da636f56b63a1175406e4210f7e5a7f772048edafeba23e7b5df0b25923c.md',
 'exact_price_priority': 'd4/d495872ff763e411f1c85942499bfef2f2d48b0f57c0561e293fd99c8477a32f.md',
 'compact_contacts': '18/182799df5dc85a50e663f75d098790e4f91828e5ec0b1c184394cac9b4791ebb.md',
 'round_strength': '27/27982861aa1e587934cc145075f15ec57abbd76b7e2d0597fe9b189f141b2917.md',
 'one_bar_lp': '13/130162844524eb67770fab7bd09a34d71e26ea67761ce3eaaa609a9f0a375920.md',
 'two_bar_lp': 'bf/bf74206f41a19d30018ccd2ad17597d3eb367a0a59e2c902f2d0f9228ab1b953.md',
 'limit_minimum_two': '19/1906fe7aaccde39193f6aa7ab1bed73231754545110e84db239bc8efcb23320e.md',
 'limit_precision_frequency': 'b2/b2796cd0f0ed42292122cfd60a7f8a0d05d6766c6cf10bd9150b6e6f47c9dcc1.md',
 'mirror_with_luft': 'ba/ba7558ea3257485049fb854181ce660fe279902f64bef0ddb53aafa1ccb26862.md',
 'old_lp_confirmation_overridden': '52/52112eb6fd5ebe3a706741c054d990af8bdfb4ebccb9991bf07eb07f5cdc58a4.md',
 'ordinary_reaction': 'ee/eeec55466b238b4b947aafbb2a0df1780579e920d726503498154f3eec429377.md',
 'chop_direction_unknown': '6a/6ad0e754a2cee0438da80b3cd0e52d71805dc0501ea9047a7dc3f339aa270014.md',
 'chop_not_tradeable': '44/44038ed89e1270a358839512aa1c541458a00f9a4ae405cfd731e096cf977769.md',
 'channel_boundary_old_lp_override': '1b/1b9821d6e070d48dc55b3a8f02fe9b14cf41ea9b41ae7ca9b1e446baf8c75bf8.md',
}

CODE = ['level_discovery.py','level_structure.py','level_selection.py','level_origin_context.py',
        'level_evidence_strength.py','level_history.py','chart_level_modes.py',
        'detector_prototype.py','build_level_feedback_statistics.py','scenario_level_band.py']

def sha(data): return hashlib.sha256(data).hexdigest()
def rel(path): return path.relative_to(ROOT).as_posix()
def read(path): return path.read_text(encoding='utf-8-sig')
def dump(name, value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=lambda x:sorted(x) if isinstance(x,set) else str(x))+'\n',encoding='utf-8')
def metadata(path):
    data=path.read_bytes()
    return {'path':rel(path),'sha256':sha(data),'bytes':len(data)}
def git(*args):
    proc=subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}',*args],cwd=ROOT,capture_output=True)
    if proc.returncode: raise RuntimeError(proc.stderr.decode('utf-8','replace'))
    return proc.stdout
def cite(path, needle):
    path=ROOT/path
    lines=read(path).splitlines()
    hits=[{'line':i+1,'text':line} for i,line in enumerate(lines) if needle in line]
    return {**metadata(path),'needle':needle,'hits':hits}
def ast_inventory(text):
    try: tree=ast.parse(text)
    except SyntaxError: return {'parse_error':True}
    assignments=[]
    functions=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            functions.append({'name':node.name,'line':node.lineno,'end_line':node.end_lineno})
        if isinstance(node,(ast.Assign,ast.AnnAssign)):
            target=(node.targets[0] if isinstance(node,ast.Assign) else node.target)
            if not isinstance(target,ast.Name) or node.value is None:continue
            try:value=ast.literal_eval(node.value)
            except (ValueError,TypeError):continue
            if isinstance(value,(int,float,str,bool,tuple,list,dict)):
                assignments.append({'name':target.id,'line':node.lineno,'value':value})
    return {'literal_assignments':assignments,'functions':functions}

def primary_evidence():
    records=[]
    for topic,item in ITEMS.items():
        path=ROOT/'knowledge/catalog/items'/item
        text=read(path)
        evidence=[]
        for lecture,filename,anchor in re.findall(r'\.\./\.\./lectures/([^/]+)/(source_unit-[^#)]+)#([^\)]+)',text):
            source=ROOT/'knowledge/catalog/lectures'/lecture/filename
            lines=read(source).splitlines()
            hits=[i for i,line in enumerate(lines) if anchor in line]
            if not hits:raise ValueError(f'missing primary anchor {source}:{anchor}')
            start=hits[0]
            end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('<a id=')),min(start+14,len(lines)))
            evidence.append({**metadata(source),'anchor':anchor,'line_start':start+1,'line_end':end,
                             'excerpt':'\n'.join(lines[start:end])})
        records.append({'topic':topic,'catalog_item':metadata(path),'catalog_status':'imported_unverified',
                        'primary_evidence':evidence})
    # Additional direct primary passages for numerical/non-numerical distinctions.
    direct=[
      ('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md','1,8'),
      ('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md','20%'),
      ('knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0003.md','люфты'),
    ]
    return {'catalog_topics':records,'direct_primary_passages':[cite(*p) for p in direct]}

def decisions():
    def rule(identifier,classification,claim,topics,code,author,limits):
        return {'id':identifier,'classification':classification,'claim':claim,'primary_topics':topics,
                'implementation':[cite('knowledge_bot/'+name,needle) for name,needle in code],
                'author_or_revision_evidence':[cite('_knowledge_base/manual_reviews/'+name,needle) for name,needle in author],
                'limits':limits}
    rules=[
      rule('L01','KB_supported','Реальная цена хвоста; построение слева направо; точные повторения важнее близких цен.',
           ['left_to_right','exact_price_priority','compact_contacts'],[('level_structure.py','def profile_priority'),('level_structure.py','def exact_price')],
           [('price_consensus_20260923/README.md','Цена уровня')],'Точный порядок разрешения равенства после числа касаний — инженерная конвенция.'),
      rule('L02','confirmed_author_override','ЛП — контекст входа; не основание, не касание, не усиление уровня.',
           ['old_lp_confirmation_overridden','channel_boundary_old_lp_override'],[('level_structure.py','false breakouts are ENTRY'),('detector_prototype.py','Keep their count')],
           [('strong_levels_algorithm_20260923/rule_clarification.json','не подтверждает')],'Старая KB допускает подтверждение существования уровня через ЛП; позднее прямое указание пользователя имеет приоритет.'),
      rule('L03','KB_supported','Лимит минимум два обычных удержанных контакта; зеркало — контакты с противоположных сторон.',
           ['limit_minimum_two','mirror_with_luft'],[('level_structure.py','limit = any'),('level_structure.py','mirror_pair = None')],
           [('strong_levels_algorithm_20260923/README.md','В лимитном уровне')],'Допуски контактов не становятся дословными числами KB.'),
      rule('L04','inferred_convention','Точный люфт: прокол0.01ATR; особый зеркальный0.02ATR и2.5% размаха; контакт0.08ATR/0.15%.',
           ['mirror_with_luft'],[('level_structure.py','penetration_atr:'),('level_structure.py','mirror_overlap_range_fraction:'),('level_structure.py','touch_atr:')],
           [('strong_levels_algorithm_20260923/rule_clarification.json','threshold_is_user_confirmed'),('bsu_distance_20260924/README.md','Числа')],'Пользователь подтвердил принцип малого люфта, не универсальное численное значение; пример323 не задаёт всем инструментам порог0.1%.'),
      rule('L05','confirmed_author_override','История дневных уровней ограничена18 календарными месяцами.',
           [],[('level_history.py','DAILY_LEVEL_MONTHS =')],[('price_consensus_20260923/README.md','Срок 18 месяцев задан')],
           'Не цитата KB; начальный прогрев ATR полностью внутри окна — сохранённая реализация.'),
      rule('L06','confirmed_author_override','Минимум1.5% между рабочими автоматическими уровнями; более сильная цена сохраняется.',
           ['ordinary_reaction'],[('level_discovery.py','min_level_distance_fraction:'),('level_selection.py','def enforce_minimum_spacing')],
           [('working_selection_20260924/README.md','Явно заданный')],'Авторский порог применяется ко всем типам; диагностические кандидаты±1% — отдельный режим.'),
      rule('L07','confirmed_author_override','Паранормальность по телу>=1.6ATR; прежние1.8 из лекции, диапазонные пороги и2.5 больше не определяют текущий тип.',
           [],[('detector_prototype.py','PARANORMAL_BODY_ATR'),('level_structure.py','def paranormal_bar')],
           [('paranormal_body_1_6_20260925/README.md','1.6')],'ATR14 предыдущихTR — сохранённая формализация; движение излома2.5ATR является другим правилом.'),
      rule('L08','confirmed_author_override','GAP/проторговка/хвостЛП не создают самостоятельный рабочий уровень.',
           ['old_lp_confirmation_overridden'],[('detector_prototype.py','DISABLED_LEVEL_BASIS')],
           [('bar_rules_20260925/README.md','ГЭП, проторговка')],'Не отменяет анализ накопления/проторговки как контекста у уже существующего уровня.'),
      rule('L09','inferred_convention','Подтверждённый излом:20баров экстремума, контекст60,0.06ATR,2.5ATR подход/разворот, эффективность0.55.',
           ['ordinary_reaction'],[('level_discovery.py','inflection_context_lookback:'),('level_discovery.py','inflection_min_efficiency:')],
           [('inflection_algorithm_v2/README.md','Порог эффективности'),('inflection_context_v3_20260922/README.md','Окна и допуски')],
           'Качественно сильная остановка поддержана KB; точные окна и фильтры не доказаны универсально.'),
      rule('L10','inferred_convention','Смена самостоятельной БСУ подтверждается закрытием, а не появлением более дальнего хвоста;40баров/1ATR.',
           ['left_to_right'],[('level_origin_context.py','def pending_reversal_origins'),('level_discovery.py','inflection_replacement_window:')],
           [('inflection_context_v3_20260922/README.md','Ближайший более глубокий'),('anchor_size_review_20260925/README.md','Самостоятельная смена')],
           'Пользовательские примеры задают смысл и время подтверждения; численные пределы конвенциональны.'),
      rule('L11','inferred_convention','Чистая плотная лимитная группа:3контакта, последовательная пара,0.02ATR и0.1% полный разброс.',
           ['compact_contacts','limit_precision_frequency'],[('level_structure.py','def clean_limit_group')],
           [('clean_limit_group_20260924/README.md','параметры реализации')],'Отдельный приоритет группы, не универсальное требование минимум3 вместо2 для любого лимита.'),
      rule('L12','KB_supported','Круглая цена усиливает существующую структуру; округление не создаёт новую цену.',
           ['round_strength'],[('level_structure.py','def round_price_context')],
           [('price_consensus_20260923/README.md','Сетка и')],'Сетка3значащих разряда и+0.5 балла — inferred_convention.'),
      rule('L13','confirmed_author_override','Ранний круглыйПН с лимитом, зеркалом/реакцией и дальнейшим подтверждением получает приоритет.',
           ['round_strength','mirror_with_luft'],[('level_structure.py','def reinforced_round_origin')],
           [('round_origin_20260924/README.md','В алгоритм внесено')],'Специальная последовательность авторскогоL12; текущийПН определяется1.6 по телу.'),
      rule('L14','inferred_convention','Обычная реакция2ATR за10баров, для чистойгруппы/круглого основания1.5ATR; эффективность0.55.',
           ['ordinary_reaction'],[('level_discovery.py','working_min_reaction_atr:'),('level_selection.py','minimum=1.5')],
           [('working_selection_20260924/README.md','Пороги реакции')],'Исторический85211.1 показывает возможный пропуск из-за этих чисел; снижение порога без оценки всей выдачи не обосновано.'),
      rule('L15','inferred_convention','Приход0.5ATR/3бара, хвост0.2ATR, удержание≤3бара; исключение LP из обычного отхода.',
           ['ordinary_reaction'],[('level_selection.py','def stopping_contexts'),('level_selection.py','def ordinary_departures')],
           [('clean_reaction_selection_20260925/README.md','инженерные пороги')],'Качественное требование сильной остановки подтверждено; числа не цитаты.'),
      rule('L16','KB_supported','Распил/неопределённость ухудшают пригодность уровня; после нового обычного подтверждения восстановление возможно.',
           ['chop_direction_unknown','chop_not_tradeable'],[('level_structure.py','def chopping_runs'),('level_selection.py','def interaction_chopping')],
           [('restored_early_mirror_20260924/README.md','Отменены'),('clean_reaction_selection_20260925/README.md','Распил проверяется')],
           'Численная реализация телами+повторными хвостами и0.08ATR — конвенция. Нельзя самовольно вернуть отменённый вариант всемHigh-Low.'),
      rule('L17','inferred_convention','Каналы:30/60/90баров,≥60%закрытий, повторные контакты и чередование; внутренние слабые цены ослабляются.',
           ['channel_boundary_old_lp_override'],[('level_structure.py','def attach_channels'),('level_selection.py','weak_channel_interior')],
           [('strong_levels_algorithm_20260923/README.md','0 из 10')],'Полная валидация границ десяти авторских каналов не установлена.'),
      rule('L18','inferred_convention','Плавная сила тела2.5*r/(r+1.5), два разных бара; приход и тело раздельно.',
           ['ordinary_reaction'],[('level_evidence_strength.py','def progressive_body_strength')],
           [('progressive_body_strength_20260925/README.md','Формула и её коэффициенты')],'Плавное усиление при большем теле автором подтверждено; численный закон не задан.'),
      rule('L19','inferred_convention','Несколько подтверждённых типов у одной линии дают+0.5 за дополнительный тип без дубликатов.',
           ['limit_minimum_two','mirror_with_luft'],[('level_selection.py','def level_type_confluence')],
           [('type_confluence_20260925/README.md','Коэффициент 0,5')],'Качественное совмещение типов авторское; коэффициент не обучен и не цитата.'),
      rule('L20','confirmed_author_override','Отменённые возрастные веса и экспериментальная глобальная плотность не возвращаются автоматически.',
           ['limit_precision_frequency'],[('level_structure.py','def profile_priority')],
           [('restored_early_mirror_20260924/README.md','Отменены последующие')],'Возврат возможен лишь как отдельный согласованный эксперимент, не как механическая синхронизация сKB.'),
      rule('L21','confirmed_author_override','Ручные scoped удаления/возвраты учитываются до отбора; непомеченные цены не объявляются одобренными.',
           [],[('level_selection.py','explicit_user_rejection'),('level_structure.py','def contact_is_excluded')],
           [('bsu_distance_20260924/README.md','не самообучение'),('working_selection_20260924/README.md','до отбора')],'Статистика с ручными ограничениями отделена от обобщающего алгоритма.'),
      rule('L22','not_established','Качество входов на авторской синей линии не доказывает качество автоматического поиска уровней.',
           [],[('scenario_level_band.py','calibration, never a claim of a live level detector')],
           [],'338 level/anchor/alignment артефактов включены в provenanceinventory; снимки не превращаются в causalleveldiscovery.'),
    ]
    sys.path.insert(0,str(ROOT/'knowledge_bot'))
    from level_evidence_strength import dense_stopping_group
    spacing_probe=[]
    for pair in [(20,21),(20,200)]:
        events=[{'index':i,'kind':'L','atr':2.0,'price':100.0} for i in pair]
        contexts={(i,'L'):{'basis':'clean_hold','known_index':i} for i in pair}
        result=dense_stopping_group(events,contexts,100.0)
        spacing_probe.append({'indices':pair,'density':result['density'],'known_index':result['known_index']})
    latest=json.loads(read(REVIEWS/'type_confluence_20260925/active_methodology.json'))
    checkpoint_comparison=[]
    for path,expected in latest['sources_sha256'].items():
        actual=sha((ROOT/path).read_bytes()) if (ROOT/path).exists() else None
        checkpoint_comparison.append({'path':path,'archived_sha256':expected,'current_sha256':actual,'matches':actual==expected})
    findings=[
      {'id':'LF01','classification':'not_established','severity':'remaining_methodology_work',
       'finding':'Не найдено документального закрытия старых расхождений БСУ107433, конкуренции110485.7/111968/112577.7, допуска85211.1 после фильтра реакции.',
       'evidence':[cite('_knowledge_base/manual_reviews/confirmed_methodology_20260925/README.md','Не все расхождения'),cite('_knowledge_base/manual_reviews/anchor_size_review_20260925/README.md','85 211')],
       'next_action':'Пересчитать сохранённый срез текущим кодом и сопоставить все19 авторскихцен, лишнюювыдачу и9 anchorcases; не переиспользовать старые числа как сегодняшний результат.'},
      {'id':'LF02','classification':'not_established','severity':'remaining_validation',
       'finding':'Исторический отчёт сообщил0/10 авторскихканалов; более поздней полной независимой валидации тех же границ не обнаружено.',
       'evidence':[cite('_knowledge_base/manual_reviews/strong_levels_algorithm_20260923/README.md','0 из 10')],
       'next_action':'Повторить отдельно канальныеграницы/периоды, не оценивать по одному совпадению цены.'},
      {'id':'LF03','classification':'inferred_convention','severity':'numeric_provenance',
       'finding':'Численные окна/люфт/реакция/веса вL04,L09-L11,L14-L15,L17-L19 имеют проверяемую качественную основу, но не авторскую илиKBуниверсальную константу.',
       'next_action':'Оставить явный статус настроек, проверять независимые примеры при изменении; не объявлять их дословными правилами базы.'},
      {'id':'LF04','classification':'not_established','severity':'partial_KB_implementation',
       'finding':'KB учитывает временную частоту лимитных касаний; основной densityscore учитывает цену и число, но не интервалмежду ними. Есть отдельные признаки соседнейпары/cleanhold.',
       'primary_topic':'limit_precision_frequency','code_evidence':[cite('knowledge_bot/level_evidence_strength.py','density ='),cite('knowledge_bot/level_selection.py','working_hold_max_gap')],
       'diagnostic':spacing_probe,
       'next_action':'Проверить, нужно ли отдельное влияние временногоинтервала на общую силу, сохраняя явный откат возрастныхвесов. Не менять пороги в рамках аудита.'},
      {'id':'LF05','classification':'not_established','severity':'provenance_gap',
       'finding':'Два SOURCE_SPECS отсутствуют на диске и во всех11 доступныхGitдеревьях; ссылки в документации не являются доступными первоисточниками.',
       'paths':['_knowledge_base/rulebook/level_selection_strength.md','_knowledge_base/detector_specs/level_selection_strength_spec.md'],
       'code_evidence':[cite('knowledge_bot/level_discovery.py','SOURCE_SPECS')],
       'next_action':'Использовать новые ссылки на реальные lecture/source_unit + авторскиеисключения; не фабриковать отсутствующие specs. Расчётотсутствиемфайлов не блокирован.'},
      {'id':'LF06','classification':'not_established','severity':'provenance_gap',
       'finding':'bsu_deletions_reset_20260923 пуст; обещанный reset.json отсутствует. Историю активных исключений брать из журнала с restore-событиями.',
       'evidence':[cite('_knowledge_base/manual_reviews/strong_levels_algorithm_20260923/README.md','reset.json')],
       'next_action':'Проверить цепочку reject/restore в сохранившихсяjournal snapshots, не восстанавливать отменённые удаления из старых списков.'},
      {'id':'LF07','classification':'confirmed_author_override','severity':'intentional_KB_difference',
       'finding':'ЛП не усиливаетуровень, PNтело1.6ATR,18месяцев,1.5%расстояния и запретGAP/проторговкикакоснования — намеренные авторские уточнения; возврат старойKB отменит их.',
       'rules':['L02','L05','L06','L07','L08','L20'],'next_action':'Сохранять и явно показывать приоритет пользователя над старой лекцией.'},
      {'id':'LF08','classification':'not_established','severity':'evaluation_scope',
       'finding':'Прежние18/18ближайшихцен и новое качествоentryмодели не оценивают весь автоматический leveldetector; screenshotlinegeometry и priceproximity не доказывают правильныйБСУ.',
       'rules':['L22'],'next_action':'Раздельно оценивать точнуюцену,БСУ,типы,контакты,пропуски/лишниеуровни и торгуемость.'},
    ]
    recalculation=OUT/'current_recalculation/comparison_current_vs_checkpoint.json'
    if recalculation.exists():
        recent=json.loads(read(recalculation))
        findings[0].update(classification='conflict',severity='confirmed_remaining_author_mismatch',
          finding='Текущий пересчёт на тех же OHLC/журнале подтвердил:112577.7 остаётся; новая нужнаяБСУ107432.6 не выбирается;85211.1 отсутствует врабочейвыдаче. Также67679 и84288 проходятобщиеправила и убираются толькоавторскимиудалениями.',
          recalculation=metadata(recalculation),
          next_action='Разобрать причины по всем9anchorcases и19manualreferences; настройки не менять по одному примеру.')
        findings[1].update(classification='conflict',severity='confirmed_channel_mismatch',
          finding=f"Пересчёт текущего кода: {recent['raw_automatic_channel_count']} автоматический канал до окончательногоотбора; {recent['matched_author_channels']}/{recent['author_channel_count']} авторскихпарграниц совпали по обеимграницам0.1% и пересечениюдат.",
          recalculation=metadata(recalculation),
          next_action='Разобрать10ожидаемыхканалов, как выборграниц/цен, так и периоды; не объявлять историческиесовпаденияотдельныхцен валидациейканалов.')
        findings.append({'id':'LF09','classification':'conflict','severity':'current_output_differs_from_saved_checkpoint',
          'finding':'На тех же701закрытомD1/549вокне18месяцев и том жеjournal рабочаявыдача16вместо20. Совпадения с19ручнымиценами:9/19вmirror/limitвместо13/19; все типы11/19. Исчезли пятьстарыхцен, добавлена117900 вместо117896.7.',
          'input_parity':recent['input_parity'],'recalculation':metadata(recalculation),
          'removed':[r['price'] for r in recent['changed_levels']['full_selected_levels']['removed']],
          'added':[r['price'] for r in recent['changed_levels']['full_selected_levels']['added']],
          'next_action':'Отдельная регрессияобоснованности62235.4,67287.8,79388.5,90025; проверитьсмену117896.7→117900. Не сбрасывать код к архиву автоматически.'})
    dump('rule_registry.json',rules)
    dump('findings.json',{'findings':findings,'latest_level_checkpoint_hash_comparison':checkpoint_comparison,
                          'runtime_modified':False,'historical_data_recalculated':recalculation.exists()})
    return len(rules),len(findings)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    inventory=[]
    directories=sorted(p for p in REVIEWS.iterdir() if p.is_dir() and p.name!='scenarios_dzhahan_20260925')
    assert {p.name for p in directories}==set(STAGES),'Unclassified review directory: update complete coverage map'
    for directory in directories:
        files=sorted(p for p in directory.rglob('*') if p.is_file())
        state,summary,topic=STAGES[directory.name]
        docs=[]
        for path in files:
            if path.suffix=='.md' or path.name in {'review.json','changes.json','active_methodology.json','rule_clarification.json'}:
                text=read(path)
                docs.append({**metadata(path),'line_count':len(text.splitlines()),
                             'declared_limitations':[{'line':i+1,'text':line} for i,line in enumerate(text.splitlines())
                               if re.search('не реш|требу|гипотез|параметр|не задан|не гарант|не означ|rolled_back|не воспроизвод|не найден',line,re.I)]})
        inventory.append({'stage':directory.name,'effective_status':state,'semantic_review':summary,'topic':topic,
                          'files':[metadata(p) for p in files],'documents':docs})
    dump('review_coverage.json',inventory)
    evidence=primary_evidence()
    dump('primary_evidence.json',evidence)
    rule_count,finding_count=decisions()
    history=[]
    unique_blobs={}
    commits=git('rev-list','--all','--reflog').decode().splitlines()
    for commit in commits:
        listing=git('ls-tree','-r','--name-only',commit).decode().splitlines()
        relevant=[p for p in listing if p.startswith('knowledge_bot/') and Path(p).name in CODE]
        review_dirs=sorted({p.split('/')[2] for p in listing if p.startswith('_knowledge_base/manual_reviews/') and len(p.split('/'))>3 and p.split('/')[2]!='scenarios_dzhahan_20260925'})
        files=[]
        for path in relevant:
            data=git('show',f'{commit}:{path}')
            digest=sha(data)
            files.append({'path':path,'sha256':digest,'bytes':len(data)})
            if digest not in unique_blobs:
                text=data.decode('utf-8-sig')
                unique_blobs[digest]={'first_seen_commit':commit,'path':path,**ast_inventory(text)}
                archive=OUT/'historical_sources'/f'{digest}.txt'
                archive.parent.mkdir(exist_ok=True)
                archive.write_bytes(data)
        history.append({'commit':commit,'summary':git('show','-s','--format=%s',commit).decode().strip(),
                        'level_code_files':files,'level_review_directories':review_dirs})
    dump('git_history.json',{'commits':history,'unique_source_blobs':unique_blobs})
    code=[{**metadata(ROOT/'knowledge_bot'/name),**ast_inventory(read(ROOT/'knowledge_bot'/name))} for name in CODE]
    dump('current_code_inventory.json',code)
    scenario_files=[]
    for p in TRAIN.rglob('*'):
        if not p.is_file() or OUT.parent in p.parents:continue
        if ('level' in p.name.lower() or 'anchor' in p.name.lower() or 'alignment' in p.name.lower()
                or p.parent.name=='levels'):
            scenario_files.append(metadata(p))
    dump('scenario_level_artifact_inventory.json',scenario_files)
    corpus=list((ROOT/'knowledge/catalog/lectures').glob('*/source_unit-*.md'))
    keywords=['уров','люфт','излом','лимит','зеркал','БСУ','распил','паранорм']
    coverage={'review_directories':len(inventory),'review_files':sum(len(s['files']) for s in inventory),
              'review_documents':sum(len(s['documents']) for s in inventory),
              'empty_review_directories':[s['stage'] for s in inventory if not s['files']],
              'git_commits':len(commits),'unique_historical_code_blobs':len(unique_blobs),
              'current_code_modules':len(code),'scenario_level_artifact_files':len(scenario_files),
              'primary_topics':len(evidence['catalog_topics']),
              'reviewed_rule_families':rule_count,'findings':finding_count,
              'primary_evidence_blocks':sum(len(x['primary_evidence']) for x in evidence['catalog_topics']),
              'primary_source_files_scanned':len(corpus),'keyword_scope':keywords,
              'source_scan':[{'path':rel(p),'sha256':sha(p.read_bytes()),'matching_line_count':sum(any(k.lower() in ln.lower() for k in keywords) for ln in read(p).splitlines())} for p in corpus],
              'limits':['Historical saved examples are development data; this audit is not an independent accuracy test.',
                        'Every available level review directory is classified; empty missing archive is explicitly reported.',
                        'Primary corpus keyword scan is navigation, not a claim that every lecture proposition is formalized.',
                        'Scenario artifact inventory checks provenance, not renewed visual approval of all 409 screenshot levels.']}
    dump('coverage_summary.json',coverage)
    table=['| Этап | Статус сейчас | Содержание проверки |','|---|---|---|']
    table += [f"| {s['stage']} | {s['effective_status']} | {s['semantic_review']} |" for s in inventory]
    (OUT/'COVERAGE.md').write_text('# Все этапы работы с уровнями\n\n'+'\n'.join(table)+'\n',encoding='utf-8')
    links=[]
    for page in sorted(OUT.rglob('*.md')):
        for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)',read(page)):
            if re.match(r'^[a-zA-Z]+://',target):
                continue
            # Normalize parent components before filesystem lookup on Windows.
            destination=(page.parent/target.split('#',1)[0]).resolve()
            links.append({'source':rel(page),'target':target,'resolved_path':rel(destination),
                          'exists':destination.exists()})
    assert all(row['exists'] for row in links),links
    dump('markdown_link_validation.json',{'local_links_checked':len(links),'all_exist':True,'links':links})
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json')
    unchanged=[sha((ROOT/f['path']).read_bytes())==f['sha256'] for stage in inventory for f in stage['files']]
    assert all(unchanged)
    dump('manifest.json',{'files':[metadata(p) for p in files],
                         'source_review_files_unchanged':len(unchanged),
                         'all_rule_citations_found':True,'markdown_local_links_checked':len(links),
                         'runtime_modified':False})
    print(json.dumps({k:v for k,v in coverage.items() if k not in {'source_scan','limits','keyword_scope'}},ensure_ascii=True))

if __name__=='__main__':main()
