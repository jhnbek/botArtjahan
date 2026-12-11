"""Map preserved author corrections to primary context, without changing rules.

Journal comments are preserved byte-for-byte as decoded strings. Saved review
summaries are explicitly distinguished from verified verbatim user messages.
All 31 stages and all 246 journal events are represented, including reversals.
"""
from __future__ import annotations
import hashlib
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parents[6]
OUT=Path(__file__).resolve().parent
REVIEWS=ROOT/'_knowledge_base/manual_reviews'
PRIOR=REVIEWS/'scenarios_dzhahan_20260925/training/full_knowledge_audit_20261007/levels'

@lru_cache(maxsize=None)
def read(p):return p.read_text(encoding='utf-8-sig')
def load(p):return json.loads(read(p))
@lru_cache(maxsize=None)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def cite(path,needle=None,line=None):
    p=(ROOT/path).resolve();text=read(p);lines=text.splitlines()
    if line is None and needle:
        candidates=[needle,json.dumps(needle,ensure_ascii=False)[1:-1],json.dumps(needle,ensure_ascii=True)[1:-1]]
        found=next((text.find(s) for s in candidates if s in text),None)
        line=None if found is None else text[:found].count('\n')+1
    return {'path':rel(p),'sha256':sha(p),'line':line or 1,
            'line_scope':'exact_text_or_record' if line else 'whole_file_with_json_pointer'}
def block(path,anchor):
    p=ROOT/path;lines=read(p).splitlines()
    start=next(i for i,l in enumerate(lines) if anchor in l)
    end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('<a id=')),len(lines))
    return {**cite(path,line=start+1),'line_end':end,'anchor':anchor,'excerpt':'\n'.join(lines[start:end])}

L13='knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/'
L11='knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/'
L12='knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/'

THEMES={
 'local_channel':dict(topics=[],direct=[(L13+'source_unit-0002.md','e-13adc7adb17b2a46992d150260be7a01fb80e43d36a12acb37c94e97ea6c42e7'),(L13+'source_unit-0002.md','e-8c7a29ef19dcfd4187a65c9f7998f95ae988b1c11d90f583c35b403415e5fed0'),(L13+'source_unit-0002.md','e-f127f32b213f8d43919f91ab516b4ee234e51802bff5dde9c3595e36b273d76f')],
    meaning='Автор отделяет самостоятельную сильную границу от небольшого внутреннего колебания: важен след остановленного движения и масштаб, а не просто попадание между двумя ценами.',
    boundary='Не запрещать любую цену внутри канала; саму сильную границу и независимый подтверждённый излом сохранять.',code=[('level_selection.py','weak_channel_interior'),('level_discovery.py','inflection_context_lookback')]),
 'weak_reaction':dict(topics=[],direct=[(L11+'source_unit-0001.md','e-a396d87c560ebd85771012a2ba2e41f19d8d1ca1aa2e08611e71ab8dd0f7e22b')],
    meaning='Случайное совпадение хвостов или поздний большой отход не доказывает, что именно выбранный уровень остановил движение. Нужны собственная остановка/удержание и понятная реакция.',
    boundary='Не превращать слова «сильная реакция» в авторскую константу 2 ATR за 10 баров; не отрицать постепенный отход от чистой группы.',code=[('level_selection.py','def stopping_contexts'),('level_selection.py','def ordinary_departures'),('level_evidence_strength.py','def origin_evidence')]),
 'origin_type':dict(topics=['left_to_right'],direct=[(L11+'source_unit-0001.md','e-83efd26f36202b22434e2ba2c54f0ed40f54855b771426539018c381799ba55a')],
    meaning='Правится историческая опора или тип уровня: брать бар реального события и подтверждать его справа, а не автоматически сдвигать БСУ на новый длинный хвост.',
    boundary='Отрицание типа «излом» не означает запрета зеркального/лимитного уровня в той же области. Позднее подтверждение не известно раньше его закрытия.',code=[('level_origin_context.py','def pending_reversal_origins'),('level_discovery.py','inflection_replacement_window'),('chart_level_modes.py','def reviewed_level_rejections')]),
 'near_touch':dict(topics=['mirror_with_luft'],direct=[(L13+'source_unit-0001.md','e-c2ced961377c1d7ed2c2cc0409662d336c7da1f0b2cf81c0442818583e596f0a'),(L13+'source_unit-0001.md','e-3a813b2a6de759f0d64d4a449a81db3ec01b9ee4a81422dceb4ad41d997e9978')],
    meaning='Различать микроскопический недоход/допустимый люфт и далёкий бар. Сам длинный хвост не делает далёкую свечу подтверждением конкретной цены.',
    boundary='Отклоняется связь конкретный бар—уровень, а не вся свеча или вся линия. Допустимый малый недоход и подтверждённые прежние контакты сохраняются.',code=[('level_structure.py','def confirming_contact'),('level_structure.py','def penetration_limit'),('level_structure.py','def contact_is_excluded')]),
 'exact_price':dict(topics=[],direct=[(L12+'source_unit-0001.md','e-04e3f5fa0087033a291b51bb8a6d2fe2586730a20fe7c45b16f68a4a5856a63f')],
    meaning='Автор выбирает точную повторяющуюся цену среди близких хвостов; координата ручного клика и текстовое округление не заменяют реальный High/Low.',
    boundary='Не усреднять хвосты и не подгонять алгоритм к координате рисунка; точное касание и близкое подтверждение имеют разные роли.',code=[('level_structure.py','def exact_price'),('level_structure.py','def profile_priority')]),
 'limit_density':dict(topics=['limit_minimum_two','limit_precision_frequency'],direct=[],
    meaning='Смысл плотной лимитной группы — несколько близких удержанных касаний, особенно соседние бары без распила; точность, число и временная близость усиливают подтверждение.',
    boundary='Не суммировать ЛП как обычные касания. Три бара и последовательная пара дают особый приоритет, но общий минимум лимита остаётся два.',code=[('level_structure.py','def clean_limit_group'),('level_evidence_strength.py','def dense_stopping_group')]),
 'mirror':dict(topics=['mirror_with_luft'],direct=[],meaning='Одна цена удерживается с разных сторон после перехода через уровень; автор сохраняет одновременно полезность линии и зеркальный/лимитный тип.',boundary='Один двухбарный ЛП не заменяет два независимых обычных подтверждения; допустимый люфт не означает любой прокол.',code=[('level_structure.py','mirror_pair = None')]),
 'chop':dict(topics=['chop_direction_unknown','chop_not_tradeable'],direct=[],meaning='Повторные проходы и отсутствие удержания объясняют отказ от точки: пока идёт борьба, касания не доказывают готовность к сделке.',boundary='Историческое существование уровня и его текущая пригодность различаются. Изолированный двухбарный ЛП не тождественен любой серии распила.',code=[('level_structure.py','def chopping_runs'),('level_selection.py','def unresolved_chopping')]),
 'lp_not_origin':dict(topics=['one_bar_lp','two_bar_lp','old_lp_confirmation_overridden'],direct=[],meaning='Позднее авторское правило: ЛП хранится как контекст входа, не переносит БСУ на хвост, не добавляет касаний и силы уровня.',boundary='В лекциях встречается более широкое «подтверждает наличие уровня». Это не отменяет последующее прямое авторское разделение силы уровня и сценария входа.',code=[('level_structure.py','def contextual_entry_events'),('level_origin_context.py','prior_origin_false_breakouts')]),
 'round':dict(topics=['round_strength'],direct=[],meaning='Круглая цена усиливает уже объяснимое основание. В 94 000 автор указал конкретную хронологию ПН, лимита и зеркала.',boundary='Круглость не создаёт уровень сама и не разрешает округление найденной цены.',code=[('level_structure.py','def round_price_context'),('level_structure.py','def reinforced_round_origin')]),
 'body_strength':dict(topics=['limit_precision_frequency'],direct=[],meaning='Размер тела и сила остановленного движения учитываются раздельно. Автор уточнил ПН по телу от 1,6 ATR; тело 1,35 ATR может усиливать уровень без названия ПН.',boundary='ПН-классификация не определяется хвостами. Формула плавного веса — реализация смысла, не продиктованная автором формула.',code=[('level_evidence_strength.py','def progressive_body_strength'),('detector_prototype.py','PARANORMAL_BODY_ATR')]),
 'spacing':dict(topics=[],direct=[(L11+'source_unit-0001.md','e-83efd26f36202b22434e2ba2c54f0ed40f54855b771426539018c381799ba55a')],meaning='Автор предпочитает более сильный соседний уровень, оставляющий место для входа; позже прямо задан общий минимум 1,5%.',boundary='Первое конкретное предпочтение 74 900 вместо 73 768 не надо выдавать за универсальную формулу без последующего уточнения. Не оптимизировать количество линий.',code=[('level_selection.py','def enforce_minimum_spacing')]),
 'confluence':dict(topics=['limit_minimum_two','mirror_with_luft'],direct=[],meaning='У одной линии могут одновременно быть несколько подтверждённых типов, и это усиливает одну линию.',boundary='Не создавать дубликаты цен и не считать limit_level/two_bar_limit разными независимыми типами.',code=[('level_selection.py','def level_type_confluence')]),
 'annotation_scope':dict(topics=[],direct=[],meaning='Это изменение сохранённой разметки или интерфейса. Его смысл и область действия берутся из авторской операции, а не выводятся из лекций.',boundary='Не превращать удаление маркера в удаление уровня; восстановление/отмена не создаёт автоматического одобрения неизвестных будущих результатов.',code=[('chart_level_modes.py','def active_manual_prices'),('chart_level_modes.py','def working_rejected_level_prices')]),
}

# These signatures select already read semantic contexts; they are not new
# trading predicates and do not establish a market fact from text keywords.
MATCHERS={
 'local_channel':r'канал|локальн|рыночн.*шум', 'weak_reaction':r'реакц|останов|сильн.*движ|маленьк',
 'origin_type':r'излом|бсу|предыдущий бар|опор|основан', 'near_touch':r'люфт|недоход|не дош|не дош|далеко|не доб|недоби|не хватило.*косну',
 'exact_price':r'точн|цену робота|исправил.*цен|касани.*одн', 'limit_density':r'лимит|плотн|несколько.*кас|подтверждения|подтверждени',
 'mirror':r'зеркал', 'chop':r'пил|запилен', 'lp_not_origin':r'ложн|\bлп\b',
 'round':r'кругл', 'body_strength':r'паранорм|тело|размер.*бар', 'spacing':r'1[.,]5|расстоян|соседн|слабее|более сильн',
}

SPECIAL={
 40:('Хвост 1 июля не является новым самостоятельным изломом. Требование закрытия защищает прежнюю опору; позже уточнено, что это ЛП 58 042,6.', 'known_author_meaning_preserved'),
 58:('Нужен предыдущий бар именно как БСУ данного излома; это не правило всегда сдвигать любой БСУ на один бар назад.', 'case_specific_origin'),
 60:('Нужен предыдущий бар данного события, а не безусловный сдвиг всех экстремумов.', 'case_specific_origin'),
 97:('Раннее отклонение 29 августа как отката заменено поздним явным указанием взять этот БСУ; не оставлять оба решения одновременно текущими.', 'superseded_by_J0246'),
 98:('Отклонён только тип излома у 111 950. Область сохраняется как лимитная и зеркальная; запретить всю область означало бы исказить поправку.', 'type_only_not_whole_level'),
 101:('30 июня подтверждает уровень от 25 июня; подтверждающий бар не заменяет БСУ. Один уровень может иметь два типа.', 'known_author_meaning_preserved'),
 105:('13 марта — индивидуально разрешённый больший люфт из-за длинного хвоста; это не общее ослабление допуска для всех свечей.', 'explicit_case_exception'),
 106:('БСУ 5 мая сохраняется; 10–11 мая — двухбарный ЛП и контекст входа, не новое основание.', 'known_author_meaning_preserved'),
 111:('3 июня исключён из обычных подтверждений уровня и сохранён отдельно как ЛП. Близость хвоста не разрешает засчитать его обычным контактом.', 'known_author_meaning_preserved'),
 145:('В 85 211 важно сочетание трёх близких нижних хвостов с чистой парой 16–17 декабря. Не заменять смысл одним количеством касаний по всей истории.', 'requires_meaningful_group_check'),
 146:('В 94 000 важна последовательность: ранний круглый ПН 22 апреля, лимит 24 апреля, зеркало с реакцией 1 мая, подтверждение 4 мая.', 'known_author_meaning_preserved'),
 170:('Убрана близкая более слабая линия 73 768 в пользу 74 900 из-за места для входа. Историческое существование первой не отрицается.', 'selection_not_denial_of_level'),
 187:('Одна сильная последующая свеча могла совпасть с ценой случайно. Нужна объяснимая остановка/удержание самой линии, а не любой большой отход.', 'important_author_causal_constraint'),
 224:('Автор объясняет реакцию как остановку хвоста либо несколько удержанных баров без распила и последующее движение. Это не требование крупного хвоста у каждого бара.', 'important_author_causal_constraint'),
 232:('Зеркальные бары сами по себе недостаточны: автор не увидел остановки и реакции. Счётчик типов не должен обходить проверку основания.', 'important_author_causal_constraint'),
 246:('Последнее решение: БСУ 29 августа 2025 принят пользователем. Это заменяет раннюю оценку как отката; указание типа ПН сверяется отдельно с поздним телом 1,6 ATR, не отменяет выбор БСУ.', 'latest_author_origin_decision'),
}

def text_fields(obj):
    if isinstance(obj,str):return [obj]
    if isinstance(obj,list):return [s for v in obj for s in text_fields(v)]
    if isinstance(obj,dict):
        keys=['comment','note','statement','reason','explanation','rule','answer','interpretation','reason_labels','reason_label','micro_penetration_question']
        return [s for k in keys if k in obj for s in text_fields(obj[k])]
    return []
def theme_ids(record):
    if str(record.get('id','')).startswith('C') and 'lower' in record:return ['local_channel']
    if record.get('field')=='daily_lifetime_months':return ['annotation_scope','origin_type']
    if record.get('rule_key')=='paranormal':return ['body_strength']
    if record.get('rule_key') in ('false_breakout_origin','disabled_level_types'):return ['lp_not_origin']
    explicit={'chronological_oldest_to_newest':['origin_type'],
              'most_exact_contacts_not_averaged_price':['exact_price'],
              'near_touches_do_not_vote_for_exact_price':['near_touch','exact_price'],
              'round_number_strengthens_existing_structure':['round'],
              'false_breakouts_entry_only':['lp_not_origin']}
    if isinstance(record.get('statement'),str) and record['statement'] in explicit:return explicit[record['statement']]
    text=' '.join(text_fields(record)+[str(record.get('reason_codes','')),str(record.get('explicit_types','')),str(record.get('expected_types',''))]).lower()
    found=[key for key,pattern in MATCHERS.items() if re.search(pattern,text)]
    return found or ['annotation_scope']
def meanings(ids):
    return [{'theme':i,'interpretation':THEMES[i]['meaning'],'boundary':THEMES[i]['boundary'],
             'primary_context_ids':[i], 'implementation':[cite('knowledge_bot/'+p,n) for p,n in THEMES[i]['code']]} for i in ids]
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    prior=load(PRIOR/'primary_evidence.json')
    topics={x['topic']:x for x in prior['catalog_topics']}
    contexts={}
    for identifier,theme in THEMES.items():
        primary=[]
        for topic in theme['topics']:
            for e in topics[topic]['primary_evidence']:
                assert sha(ROOT/e['path'])==e['sha256']
                primary.append(e)
        primary += [block(p,a) for p,a in theme['direct']]
        contexts[identifier]={'interpretation':theme['meaning'],'boundary':theme['boundary'],
                              'primary_evidence':primary,
                              'primary_scope':'context_for_understanding_author_not_new_mandatory_rule'}
    save('primary_contexts.json',contexts)
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    main_records=[json.loads(line) for line in read(journal).splitlines() if line.strip()]
    occurrences={json.dumps(r,sort_keys=True,ensure_ascii=False):[] for r in main_records}
    sources=[journal]+[p for p in REVIEWS.glob('*/*.jsonl') if p.parent.name!='scenarios_dzhahan_20260925']
    for source in sources:
        for index,line in enumerate(read(source).splitlines(),1):
            if not line.strip():continue
            raw=json.loads(line);key=json.dumps(raw,sort_keys=True,ensure_ascii=False)
            assert key in occurrences,'Uncovered historical event'
            occurrences[key].append(cite(rel(source),line=index))
    corrections=[]
    for index,raw in enumerate(main_records,1):
        ids=theme_ids(raw);texts=text_fields(raw)
        specific,status=SPECIAL.get(index,(None,'preserved_author_correction_with_scoped_context'))
        row={'id':f'J{index:04d}','source_kind':'journal_event',
             'source':cite(rel(journal),line=index),'source_occurrences':occurrences[json.dumps(raw,sort_keys=True,ensure_ascii=False)],
             'author_record':raw,'saved_wording_verbatim':{k:raw[k] for k in ['comment','note','reason_labels','reason_label'] if k in raw},
             'verbatim_user_message_verified':False,
             'wording_provenance_note':'Точно сохранён текст поля журнала. Часть update/restore записана ассистентом по объяснению; без исходного сообщения не выдаётся за дословную речь автора.',
             'themes':ids,'meaning_alignment':meanings(ids),'specific_interpretation':specific,
             'status':status,'next_action':'Сохранять смысл и область исправления. Не менять порог по одному совпадению цены.',
             'further_reason_inference_allowed':bool(raw.get('note') or raw.get('comment'))}
        if not texts:
            row['next_action']='Причина не сохранена словами; не выдумывать мотив. Использовать только записанный тип/действие и подтверждённый контекст других авторских записей.'
        corrections.append(row)
    # Explicit chronology, not proximity matching of unrelated prices or modes.
    links=[('J0023','J0213','Снято старое скрытие 74 900 после явного предпочтения автора.'),
           ('J0093','J0094','Удаление 94 550 отменено; следующее J0095 является отдельным новым удалением.'),
           ('J0097','J0246','Позднее явное принятие БСУ 29 августа заменяет раннее отрицание.'),
           ('J0039','J0083','Ошибочно добавленный 126 157 исключён из положительной разметки; затем удалён J0087.'),
           ('J0080','J0083','Повторная метка ошибочного уровня также не остаётся положительным примером.'),
           ('J0022','J0169','Ручная линия 73 768 удалена; причина в J0170/J0211.'),
           ('J0105','J0170','Обсуждавшаяся полезность 73 768 не означает его дальнейший выбор вместо 74 900.'),
           ('J0100','J0150','Цена области 90 081/90 068 исправлена автором на 90 025.'),
           ('J0038','J0148','Ручной ориентир 120 114/120 115 исправлен на 120 321.'),
           ('J0036','J0246','Старая ручная линия 106 655 удалена J0245; добавлена 107 433 с иной опорой.')]
    for old,new,reason in links:
        corrections[int(old[1:])-1].setdefault('later_author_amendments',[]).append({'id':new,'meaning':reason})
    structured=[]
    documents=['channel_review_20260922/review.json','strong_levels_review_20260923/review.json',
               'price_consensus_20260923/review.json','user_corrections_20260924/review.json',
               'spacing_and_rejections_20260924/review.json','anchor_size_review_20260925/review.json',
               'strong_levels_algorithm_20260923/rule_clarification.json','bar_rules_20260925/review.json',
               'working_31_feedback_20260925/review.json']
    canonical={}
    for doc in documents:
        path=REVIEWS/doc;data=load(path)
        units=[]
        for collection in ('cases','levels','channels','examples','principles','method_requirements','implementation_requirements','open_parameters','amendment_rules','retired_levels'):
            for i,record in enumerate(data.get(collection,[])):
                units.append((f'/{collection}/{i}',record))
        if 'rule' in data:units.append(('/rule',{'rule':data['rule'],'micro_penetration_question':data.get('micro_penetration_question')}))
        if 'rules' in data:
            for key,value in data['rules'].items():units.append(('/rules/'+key,{'rule':value,'rule_key':key}))
        for field in ('price_semantics','type_semantics','unmentioned_levels','daily_lifetime_months','evaluation_requirement','interpretation'):
            if field in data:units.append(('/'+field,{'statement':data[field],'field':field}))
        for collection in ('changes','feedback_records'):
            for i,record in enumerate(data.get(collection,[])):
                match=next((c for c in corrections if c['author_record'].get('recorded_at')==record.get('recorded_at') and c['author_record'].get('action')==record.get('action')),None)
                if match:
                    match['source_occurrences'].append({**cite(rel(path),record.get('note') or record.get('comment') or record['recorded_at']),'json_pointer':f'/{collection}/{i}'})
        for pointer,record in units:
            if not isinstance(record,dict):record={'statement':record}
            key=json.dumps(record,sort_keys=True,ensure_ascii=False)
            texts=text_fields(record);needle=texts[0] if texts else (str(record.get('id')) if record.get('id') else None)
            source={**cite(rel(path),needle),'json_pointer':pointer}
            if key in canonical:
                canonical[key]['source_occurrences'].append(source);continue
            identifier=f'S{len(structured)+1:04d}'
            ids=theme_ids(record)
            row={'id':identifier,'source_kind':'preserved_review_summary','source':source,'source_occurrences':[source],
                 'author_record':record,'saved_wording_verbatim':texts,'verbatim_user_message_verified':False,
                 'wording_provenance_note':'Это точная сохранённая формулировка структурированного разбора; исходное сообщение автора здесь не сохранено дословно.',
                 'themes':ids,'meaning_alignment':meanings(ids),'status':'read_with_later_author_amendments',
                 'next_action':'Сверить по существу, не считать численные настройки в пересказе новым требованием автора.'}
            structured.append(row);canonical[key]=row
    coverage=load(PRIOR/'review_coverage.json')
    stage_rows=[]
    for stage in coverage:
        name=stage['stage'];directory=REVIEWS/name
        local_sources={rel(p) for p in directory.rglob('*') if p.is_file()}
        records=[r['id'] for r in corrections+structured if any(s['path'] in local_sources for s in r['source_occurrences'])]
        text_path=directory/'README.md'
        document_evidence=None
        if text_path.exists():
            lines=read(text_path).splitlines()
            # Preserve the stage document verbatim; it is not a fabricated user quotation.
            document_evidence={**cite(rel(text_path),line=1),'line_end':len(lines),'saved_stage_text':read(text_path),
                               'is_verbatim_user_message':False}
        stage_rows.append({'stage':name,'effective_status':stage['effective_status'],
            'linked_correction_ids':records,'preserved_stage_document':document_evidence,
            'coverage_note':('Все конкретные сохранённые записи связаны ниже; правило этапа читается с последующими уточнениями.' if records else
                             'Отдельного исходного сообщения автора в папке нет; сохранён документ этапа. Числа реализации не объявляются дословным указанием автора.'),
            'replacement_stage':{'dense_prices_20260924':'restored_early_mirror_20260924',
              'weighted_density_20260924':'restored_early_mirror_20260924','bar_rules_20260925':'paranormal_body_1_6_20260925',
              'inflection_algorithm_v2':'inflection_context_v3_20260922'}.get(name)})
    save('journal_corrections.json',corrections)
    save('structured_corrections.json',structured)
    save('author_amendment_links.json',[{'earlier':a,'later':b,'meaning':c} for a,b,c in links])
    save('stage_coverage.json',stage_rows)
    table=['# Все сохранённые события автора по уровням','',
           'Текст полей сохранён без исправления опечаток. Ссылки на темы — в primary_contexts.json; подробная интерпретация каждого события — journal_corrections.json.',
           '', '| ID / строка журнала | Действие / цена | Сохранённое объяснение | Контекст базы |', '|---|---|---|---|']
    def cell(s):return str(s).replace('|','/').replace('\n','<br>').replace('\r','')
    for r in corrections:
        raw=r['author_record'];words=raw.get('comment') or raw.get('note') or '; '.join(raw.get('reason_labels',[])) or raw.get('reason_label') or 'Объяснение словами не сохранено'
        table.append(f"| {r['id']} / {r['source']['line']} | {raw.get('action')} / {raw.get('price')} | {cell(words)} | {', '.join(r['themes'])} |")
    (OUT/'ALL_CORRECTIONS.md').write_text('\n'.join(table)+'\n',encoding='utf-8')
    summary={'journal_events':len(corrections),'journal_sources':len(sources),'journal_events_with_note_or_comment':sum(bool(r['author_record'].get('comment') or r['author_record'].get('note')) for r in corrections),
             'bsu_marker_corrections':sum(r['author_record'].get('action')=='reject_robot_bsu' for r in corrections),
             'unique_preserved_structured_units':len(structured),'stage_count':len(stage_rows),'primary_context_themes':len(contexts),
             'runtime_modified':False,'quality_metric_targets_used':False,'historical_sources_unchanged':True,
             'provenance_limit':'Preserved wording of summaries is not falsely described as verified verbatim chat; blank motives are not invented.'}
    save('summary.json',summary)
    print(json.dumps(summary,ensure_ascii=True))

if __name__=='__main__':main()
