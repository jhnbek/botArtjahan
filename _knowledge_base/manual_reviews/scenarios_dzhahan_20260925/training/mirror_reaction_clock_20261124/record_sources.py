"""Primary knowledge and author scope for this isolated clock correction."""
from pathlib import Path
import hashlib,json
OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def save(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def cite(relative,indices,scope):
    p=ROOT/relative;lines=p.read_text(encoding='utf-8').splitlines()
    return dict(path=relative,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),scope=scope,
                lines=[dict(line=i,text=lines[i-1]) for i in indices])
sources=[
 cite('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
      [79,87,535,681,689,695],
      'Позднее подтверждение хвоста прежнего ЛП позволяет признать уровень; источник отдельно указывает на падение от этой цены как его основание. Старое движение доступно как доказательство только после позднего подтверждения. Это причинная реализация текста, не новая формула силы.'),
 cite('knowledge/catalog/lectures/1650b5e63e59bd818a8ce3e8d83297c4ad6d5685f8a143cd8008aaa9823d399e/source_unit-0001.md',
      [59,73,79,85,91],
      'В контексте H1 после распила ждут сильного отхода либо целого бара с одной стороны, затем возврата. Перенос на отбор D1-уровней пока не внедрён: задан конкретный вопрос.'),
 cite('knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md',
      [267,275,281,287,295,301],
      'Подтверждения и удержание после прежнего распила могут сохранять значимость уровня. Наличие уровня и немедленная покупка разделены.')]
author=T/'author_88560_group_20261124/author_reply.json'
save('method_sources.json',dict(primary_sources=sources,
    author_source=str(author.relative_to(ROOT)).replace('\\','/'),author_sha256=hashlib.sha256(author.read_bytes()).hexdigest(),
    author_verbatim=json.loads(author.read_text(encoding='utf-8'))['verbatim'],
    applied_change='Разделены дата физического движения и дата доступности доказанной зеркальной группы. Старые ЛП, распил, чужие владельцы и сравнение собственной силы сохранены.',
    no_new_numeric_rule=True,no_entry_permission=True,
    January_contact_strength_consumer_still_remaining=True))
question=dict(id='BTC88560_D1_WORKING_RETURN_AFTER_JAN3',status='pending',
    question='BTC, уровень 88 560,1: 29 декабря 2025 — 2 января 2026 дневные бары проходят через уровень, а 3 января весь дневной бар уже находится выше него. После закрытия 3 января уровень снова оставляем на рабочем графике для будущих сделок или после такого распила нужно ещё новое касание с отскоком?',
    clarification='В первичной базе такой выход и возврат описан для H1. Уточняется применение к рабочему набору D1; не немедленная ТВХ и не повторная оценка самого авторского уровня.',
    chart='mirror_reaction_clock_20261124/BTC_88560_January_departure.png',
    dependent_rule_changed=False,answer=None)
save('questions.json',dict(pending=[question],resolved=[]))
save('harness_notes.json',dict(first_replay_attempt='Failed before output: JSON arrays in automatic_origin_exclusions required restoration to tuple keys for legacy own_mirror_foundation. Replay loader corrected; candidate logic unaffected.',
    completed_replays_overwritten=False,original_artifacts_overwritten=False))
print('Sources and pending question recorded.')
