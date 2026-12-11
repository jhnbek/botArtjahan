"""Build the searchable author-first registry; never change trading code."""
from __future__ import annotations
import json
import re
import hashlib
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote
import align_author_corrections as a

# The following statements interpret preserved review documents. They are NOT
# additional author quotations, rules, labels, or requests to recover old metrics.
STAGES = {
 'anchor_size_review_20260925':(['origin_type','weak_reaction','lp_not_origin','limit_density'], 'Проверять силу собственной опоры и остановленного ею движения. Маленькое тело допустимо в плотной группе; большой отход от чужого касания не оправдывает слабую БСУ. Девять примеров читаются по отдельности.'),
 'bar_rules_20260925':(['body_strength','lp_not_origin'], 'Первоначальный переход к телу, а не диапазону; ЛП не переносит старую БСУ, самостоятельные уровни ГЭПа/проторговки/ЛП отключены. Только число 2,5 ATR заменено позднее на 1,6; остальные части не отменены.'),
 'bsu_deletions_reset_20260923':(['annotation_scope'], 'Архивная папка пуста: не приписывать ей новые отрицательные примеры или доказанное содержимое reset.json. Последующие действующие 20 поправок БСУ читаются из журнала отдельно.'),
 'bsu_distance_20260924':(['near_touch','annotation_scope'], 'Все 20 авторских удалений относятся к связи бар–сторона хвоста–область уровня. Не удалять исходные OHLC и всю линию, не считать большой хвост разрешением далёкого недохода. Численные допуски этапа — реализация, не дословное правило автора.'),
 'channel_review_20260922':(['local_channel','origin_type','near_touch'], 'Не принимать внутреннюю волну или откат за самостоятельный излом. Граница канала может быть изломом; отвергнутый излом может остаться лимитным/зеркальным. Позднее решение о БСУ 29 августа отменяет раннее отрицание 107 432,6.'),
 'clean_limit_group_20260924':(['limit_density','exact_price'], 'Для 85 211 важны три близких нижних хвоста и чистая соседняя пара 16–17 декабря; старшая опора 24 ноября. Это отдельное уточнение после отмены двух опытов, а не их восстановление.'),
 'clean_reaction_selection_20260925':(['weak_reaction','chop','local_channel','lp_not_origin','annotation_scope'], 'После 20 удалений из набора 31 исправлен смысл реакции: приход/остановка/удержание у самой цены. Канал оценивается в момент взаимодействий; собственная чистая граница не запрещена. Удаления действуют до конкуренции соседей, в согласованной области режима.'),
 'confirmed_methodology_20260925':(['body_strength','origin_type','confluence','spacing'], 'Это контроль подключения уже обсуждённых правил. Он не даёт нового требования повторно увеличить бонусы, вернуть прежний состав уровней или считать подтверждённым любой будущий результат.'),
 'dense_prices_20260924':(['limit_density','chop'], 'Отменённый опыт изменения плотности и распила диапазонами. Его исходный мотив — правильная группа 85 211 — сохраняется, но отменённые алгоритмические средства не возвращаются автоматически.'),
 'early_mirror_20260924':(['mirror','exact_price','chop','near_touch'], 'При равных точных голосах автор предпочитает раннюю полноценную зеркальную пару. Распил ослабляет цену, а ЛП не даёт подтверждений. Позднее чистая группа и круглый подтверждённый исток уточняют приоритет; 73 768 затем уступает 74 900.'),
 'inflection_20260921T105717032508Z':(['origin_type','annotation_scope'], 'Исходная разметка изломов и опор; изменения предыдущего бара относятся к конкретному событию. Не переносить отрицательную метку типа на всю область цены и не объявлять неизменённые линии одобренными.'),
 'inflection_algorithm_v2':(['origin_type','local_channel'], 'Историческая реализация первых исправлений изломов; широкий контекст и смена статуса уточнены v3. Использовать сохранённые авторские пояснения, а не прежнюю версию окна как последнее правило.'),
 'inflection_context_v3_20260922':(['local_channel','origin_type','near_touch'], 'Уточнено различение волны/излома, сохранение 59 081 как второстепенного лимитного и замена БСУ только после отдельного подтверждения. Ранний отказ 107 432,6 заменён поздним авторским выбором 29 августа; численные окна не авторские константы.'),
 'levels_rebuild_20260924':(['annotation_scope'], 'Архив пересчёта, самостоятельное новое указание автора не сохранено. Состав рассчитанных линий не является набором новых положительных/отрицательных решений.'),
 'near_manual_candidates_20260925':(['annotation_scope'], 'Кнопка ±1% показывает кандидатов для разбора, включая слабые, без финального отбора. Это не рабочая выдача и не отмена ограничения 1,5%. Позже явные удаления этого режима подключены к обычному расчёту.'),
 'paranormal_body_1_6_20260925':(['body_strength','lp_not_origin'], 'Последнее определение ПН: abs(Close−Open) >= 1,6 ATR, хвосты не считаются. Заменяет 2,5 по телу и старую классификацию по диапазону; не меняет самостоятельно правила излома или запрет опоры от ЛП.'),
 'price_consensus_20260923':(['exact_price','near_touch','round','lp_not_origin'], 'Автор уточняет порядок от старых баров к новым, большинство точных хвостов без среднего, отдельный статус недоходов, круглый усилитель существующей структуры и ЛП только для входа. Ручные цены могут быть приблизительными.'),
 'progressive_body_strength_20260925':(['body_strength','limit_density'], 'Бар 1,35 ATR обычный, но более крупное допустимое тело должно сильнее влиять на оценку. Не смешивать классификацию ПН и вес тела; плавная формула — выбранная реализация, не процитированная авторская формула.'),
 'restored_early_mirror_20260924':(['mirror','annotation_scope'], 'Явная отмена dense_prices и weighted_density с возвратом ранней зеркальной пары и распила телами. Сохраняются журнал и 20 исключений БСУ. Поздние независимые уточнения вновь применяются поверх восстановленной методики.'),
 'round_origin_20260924':(['round','mirror','limit_density','body_strength'], 'Для 94 000 автор задаёт конкретную последовательность: ранний круглый ПН, лимит, зеркало с реакцией, ещё подтверждение. Круглость не создаёт цену сама. Старое определение ПН этапа заменено телом >=1,6 ATR.'),
 'spacing_and_rejections_20260924':(['weak_reaction','local_channel','chop','spacing'], '58 удалений объясняются слабой реакцией/распилом/внутренним положением; 73 768 убран в пользу 74 900 из-за близости и силы. Это выбор рабочих линий, не отрицание исторического существования всех удалённых цен.'),
 'strong_levels_algorithm_20260923':(['exact_price','near_touch','lp_not_origin','round'], 'Не усреднять цены хвостов. Недоход способен подтвердить существующий уровень, но не голосует за точную цену. ЛП не даёт силы или подтверждения согласно позднему авторскому указанию.'),
 'strong_levels_review_20260923':(['weak_reaction','local_channel','limit_density','mirror'], 'Первичный положительный разбор 18 ориентиров, контактов и 10 каналов. Положительная разметка имеет конкретный масштаб и дату; позже исправленные цены, удалённый 73 768 и перенесённая область 106 655 не остаются текущими без оговорки.'),
 'tail_boundary_20260922':(['origin_type','annotation_scope'], 'Уточнения типа/границы и ручных линий читаются с журналом; длинный хвост не доказывает излом. Ошибочно добавленный 126 157 впоследствии исключён из положительных примеров и удалён.'),
 'type_confluence_20260925':(['confluence','lp_not_origin'], 'Несколько подтверждённых типов усиливают одну линию. Дубликаты лимитных названий не считаются независимыми типами, ЛП не даёт бонус; коэффициент 0,5 — настройка реализации.'),
 'typed_review_20260922T045800Z':(['origin_type','annotation_scope'], 'Разбор типов не тождественен запрету цены во всех режимах. Положительная метка ошибочно добавленного 126 157 отменена позднее, а один уровень может сохранять другие подтверждённые типы.'),
 'user_corrections_20260924':(['exact_price','limit_density','round'], 'Явные уточнения: группа 85 211, история 94 000 и замены ручных 90 068→90 025, 120 115→120 321. Старые варианты сохраняются как история, не как конкурирующие действующие ориентиры.'),
 'weighted_density_20260924':(['limit_density','annotation_scope'], 'Отменённый опыт возрастных весов и глобальной плотности. Не восстанавливать коэффициенты 0,8/0,7 на основании существования старого отчёта; сохранение 18 месяцев не восстанавливает возрастные веса.'),
 'working_31_feedback_20260925':(['weak_reaction','local_channel','chop','spacing'], 'Все 21 действие этого разбора связаны с конкретными строками журнала: 20 удалений и ручная линия. Оставшиеся 11 линий не превращаются автоматически в положительные примеры; важны сохранённые причины каждого удаления.'),
 'working_31_review_20260925':(['annotation_scope'], 'Кнопка открывает исходный фиксированный набор 31 для воспроизводимого разбора. Число 31 — свойство снимка, не требование к алгоритму. Новый обычный расчёт использует поздние правила и удаления.'),
 'working_selection_20260924':(['spacing','weak_reaction','local_channel','chop'], 'Отбирать сильные объяснимые основания, а не все совпадения хвостов; при расстоянии менее 1,5% предпочитать сильное. Удаления работают до конкуренции. Численные окна реакции и веса не заданы автором, число линий не является целью.'),
}

def main():
    contexts=a.load(a.OUT/'primary_contexts.json')
    source_rows=a.load(a.OUT/'journal_corrections.json')+a.load(a.OUT/'structured_corrections.json')
    stages=a.load(a.OUT/'stage_coverage.json')
    registry=[]
    def primary(ids):
        result={}
        for key in ids:
            for e in contexts[key]['primary_evidence']:
                line=e.get('line',e.get('line_start'))
                result[(e['path'],line)]={**e,'line':line,'context_id':key,'support_scope':contexts[key]['primary_scope']}
        return list(result.values())
    def implementation(ids):
        result={}
        for x in a.meanings(ids):
            for c in x['implementation']:
                result[(c['path'],c['line'])]=c
        return list(result.values())
    for row in source_rows:
        r=row['author_record'];ids=row['themes']
        target={k:r[k] for k in ['price','price_approx','robot_price','manual_price','observed_origin_high','bsu','bsu_date','origin_date','bar','bar_open_time_ms','side','explicit_types','expected_types','review_mode','review_case_id','symbol','interval','exchange','scope','rule_key','field','channel','lower','upper','start','end','boundary_levels','touches','human_confirmation_bars','human_false_breakouts'] if k in r}
        target['action']=r.get('action') or r.get('decision') or 'saved_review_interpretation'
        if 'price' not in target:target['price']=r.get('robot_price',r.get('price_approx',r.get('manual_price')))
        target['record_id']=r.get('id')
        source_kind=row['source_kind']
        entry={'id':'LEVEL-'+row['id'],'target':target,'source_kind':source_kind,
          'author_source':row['source'],'author_sources':row['source_occurrences'],
          'author_text':{'source_kind':source_kind,'saved_fields':{k:r[k] for k in ['comment','note','statement','reason','explanation','rule','interpretation','reason_labels','human_explanation'] if k in r},'saved_wording':row['saved_wording_verbatim'],'verified_verbatim_chat':False,'provenance_note':row['wording_provenance_note']},
          'primary_sources':primary(ids),'themes':ids,
          'interpretation':row.get('specific_interpretation') or ' '.join(x['interpretation'] for x in row['meaning_alignment']),
          'interpretation_boundaries':[x['boundary'] for x in row['meaning_alignment']],
          'status':'preserved_author_decision_read_with_later_amendments','source_status':row['status'],
          'supersedes':[],'superseded_by':[],'implementation':implementation(ids),
          'implementation_assessment':'Relevant current code is linked; this semantic alignment alone does not assert that every original market case is reproduced.',
          'evidence_scope':'Primary KB explains the preserved corrective intent; it is not independent confirmation of this price, date, algorithmic threshold or a profitability claim.',
          'required_runtime_change':None,'next_action':row['next_action']}
        if r.get('action')=='reject_robot_bsu':
            entry['interpretation']='Отклонена именно связь данного бара с данным уровнем: '+(r.get('comment') or '')+'. Это не удаление OHLC или всей линии. Свеча может участвовать в других задачах и у иных уровней.'
            entry['target']['scope']='bar_wick_level_relation'
        if r.get('action')=='invalidate_manual_level':entry['interpretation']='Действие invalidate отменяет положительную разметку, несмотря на оставшиеся технические поля label/training_signal исходной записи. Позднее линия удалена.'
        if row['id'].startswith('S'):
            entry['preserved_structured_record']=r
            if r.get('id','').startswith('C') and 'lower' in r:
                entry['interpretation']=f"Авторская основная граница канала: {r['lower']}–{r['upper']} с {r.get('start')} по {r.get('end')}. Это временной контекст волн, а не безусловный запрет каждой внутренней цены. Проверять независимую остановку и тип каждой линии отдельно."
            if r.get('id')=='case_10':entry['interpretation']='Авторское подтверждение относится к остальным просмотренным линиям именно того снимка. Оно не является автоматическим одобрением всех будущих или неразобранных результатов алгоритма.'
            if r.get('field')=='daily_lifetime_months':entry['interpretation']='Авторское окно дневной истории — 18 календарных месяцев. Оно ограничивает доступные опоры и подтверждения; не включает отменённые возрастные веса 0,8/0,7.'
        registry.append(entry)
    by_id={r['id']:r for r in registry}
    def link(old,new,reason):
        left,right=by_id[old],by_id[new]
        if new not in left['superseded_by']:left['superseded_by'].append(new)
        if old not in right['supersedes']:right['supersedes'].append(old)
        left['status']='superseded_in_specified_scope'
        left.setdefault('amendment_reason',[]).append(reason)
    for x in a.load(a.OUT/'author_amendment_links.json'):link('LEVEL-'+x['earlier'],'LEVEL-'+x['later'],x['meaning'])
    # Exact identity only: no grouping neighboring levels just by proximity.
    manual={}
    for row in registry:
        t=row['target']
        if t['action'] in ('add_manual_level','update_manual_level','remove_manual_level','invalidate_manual_level'):
            key=(t.get('exchange'),t.get('symbol'),t.get('interval'),t.get('price'))
            if key in manual:link(manual[key],row['id'],'Следующее действие над той же точной ручной ценой в том же контексте; прежнее объяснение остаётся историческим.')
            manual[key]=row['id']
    link('LEVEL-J0094','LEVEL-J0095','После возврата выполнено отдельное новое удаление с пояснением о локальном уровне внутри канала.')
    for stage in stages:
        name=stage['stage'];ids,meaning=STAGES[name];doc=stage['preserved_stage_document']
        sources=[] if doc is None else [{k:v for k,v in doc.items() if k not in ('saved_stage_text','is_verbatim_user_message')}]
        row={'id':'LEVEL-STAGE-'+name,'target':{'stage':name,'scope':'stage_methodology_or_archive','price':None},
          'source_kind':'preserved_stage_summary_not_original_user_quote','author_source':sources[0] if sources else None,'author_sources':sources,
          'author_text':{'source_kind':'preserved_stage_summary_not_original_user_quote','saved_wording':doc['saved_stage_text'] if doc else None,'verified_verbatim_chat':False},
          'primary_sources':primary(ids),'themes':ids,'interpretation':meaning,
          'interpretation_boundaries':[a.THEMES[i]['boundary'] for i in ids],
          'status':stage['effective_status'],'supersedes':[],'superseded_by':[],
          'implementation':implementation(ids),'required_runtime_change':None,
          'linked_correction_ids':['LEVEL-'+x for x in stage['linked_correction_ids']],
          'evidence_scope':'Saved stage description, not proof of a verbatim original author instruction or current numerical reproduction.'}
        if name=='bar_rules_20260925':row['partial_supersession_scope']='Only PN threshold 2.5 ATR; LP-origin and disabled-type meanings remain active.'
        registry.append(row);by_id[row['id']]=row
    for stage in stages:
        if stage['replacement_stage']:
            link('LEVEL-STAGE-'+stage['stage'],'LEVEL-STAGE-'+stage['replacement_stage'],'Явная сохранённая последующая замена; см. partial_supersession_scope для частичной замены.')
    structured_identities={}
    for original in source_rows:
        if not original['id'].startswith('S'):continue
        record=original['author_record'];pointer=original['source'].get('json_pointer','');identifier='LEVEL-'+original['id']
        if record.get('id') and pointer.startswith(('/levels/','/channels/')):
            key=(pointer.split('/')[1],record['id'])
            if key in structured_identities:link(structured_identities[key],identifier,'Поздняя редакция того же авторского ориентира/канала; её текст и координаты заменяют прежние в этом разборе.')
            structured_identities[key]=identifier
        if pointer.startswith('/retired_levels/') and record.get('id'):
            key=('levels',record['id'])
            if key in structured_identities:link(structured_identities[key],identifier,'Автор явно снял этот ручной ориентир из рабочего выбора в пользу более сильного соседа.')
        if record.get('rule_key')=='paranormal':link(identifier,'LEVEL-STAGE-paranormal_body_1_6_20260925','Порог 2,5 по телу явно заменён автором на 1,6 ATR.')
    # Structured early case_06 and its repeated copied summaries must not be
    # returned as the current judgement about the August 29 origin.
    for row in registry:
        if row['id'].startswith('LEVEL-S') and row['target'].get('robot_price')==107432.6:
            link(row['id'],'LEVEL-J0246','Позднее явное принятие БСУ 29 августа заменяет ранний вывод об откате.')
    def ends(identifier,seen=None):
        seen=set() if seen is None else set(seen)
        if identifier in seen:raise AssertionError('cyclic author chronology '+identifier)
        seen.add(identifier);nexts=by_id[identifier]['superseded_by']
        return sorted(set(end for x in nexts for end in ends(x,seen))) if nexts else [identifier]
    for row in registry:
        row['latest_resolution']=ends(row['id'])
        row['primary_context_ids']=row['themes']
    a.save('correction_registry.json',registry)
    summary=a.load(a.OUT/'summary.json')
    summary.update(registry_records=len(registry),registry_id_unique=len(by_id)==len(registry),stage_interpretations=len(STAGES),author_chronology_cycles=0,proposed_runtime_edits=0)
    a.save('summary.json',summary)
    # Validate every cited path, SHA and line; same-file reads are cached.
    refs={}
    for row in registry:
        for c in row['author_sources']+row['primary_sources']+row['implementation']:
            refs[(c['path'],c['sha256'],c['line'])]=c
    failures=[]
    for c in refs.values():
        p=(a.ROOT/c['path']).resolve()
        if not p.is_file() or a.sha(p)!=c['sha256'] or not 1<=c['line']<=len(a.read(p).splitlines()):failures.append(c)
    a.save('validation.json',{'registry_records':len(registry),'unique_source_citations':len(refs),'source_failures':failures,'unique_ids':len(by_id)==len(registry),'stages_covered':sorted(STAGES),'required_stage_count':31,'runtime_edits':0})
    assert not failures and len(STAGES)==31 and len(by_id)==len(registry)
    current={json.dumps(r['author_record'],sort_keys=True,ensure_ascii=False) for r in source_rows if r['id'].startswith('J')}
    historical=[];missing=[]
    for commit in a.load(a.PRIOR/'git_history.json')['commits']:
        result=subprocess.run(['git','-c','safe.directory='+a.ROOT.as_posix(),'show',commit['commit']+':_knowledge_base/user_level_feedback.jsonl'],cwd=a.ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        item={'commit':commit['commit'],'journal_present':result.returncode==0}
        if result.returncode==0:
            events=[json.loads(line) for line in result.stdout.decode('utf-8-sig').splitlines() if line.strip()]
            novel=[event for event in events if json.dumps(event,sort_keys=True,ensure_ascii=False) not in current]
            item.update(sha256=hashlib.sha256(result.stdout).hexdigest(),record_count=len(events),not_in_current=len(novel));missing.extend(novel)
        historical.append(item)
    a.save('historical_author_journal_coverage.json',{'commits':historical,'commit_count':len(historical),'historical_events_missing_from_current':missing,'all_historical_records_represented':not missing,'scope':'Main author journal versions across all 11 locally available commits; archived journal files are separately covered by align_author_corrections.py.'})
    assert not missing,'Historical author corrections require additional records; do not report complete coverage.'
    print(json.dumps(summary,ensure_ascii=True))

if __name__=='__main__':main()
