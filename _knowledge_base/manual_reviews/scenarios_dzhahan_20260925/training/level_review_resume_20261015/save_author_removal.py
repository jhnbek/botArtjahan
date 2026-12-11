"""Apply the new author selection decision without rewriting frozen evidence."""
from collections import Counter
from copy import deepcopy
from datetime import datetime,timezone
from prepare_review import OUT,T,ROOT,BASE,read,sha,write

def dump(path,data):
    import json
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    quote=('там на самом деле оченб жидкий и слабый уровень, темболее рядом есть уровень от 10 июля 2025. '
        'А наличие рядом двух уровней  (расстояние между ними около 2%). Такого близкого расстояния не должно быть, '
        'иначе мы не смоежм потом торговать, у нас дневной бар может касаться сразу двух уровней и будет только распил '
        'и не будет хорроших твх. Поэтому я решил удалить урвоень 120 321. Он очень жидкий (слабый)')
    stamp=datetime.now(timezone.utc).isoformat()
    source=OUT/'author_120321_removal.json'
    write(source.name,dict(source_kind='direct_user_reply',recorded_utc=stamp,exact_text=quote,
        reviewed_symbol='BTCUSDT',interval='1d',removed_price=120321.,preferred_neighbor_price=117896.7,
        preferred_neighbor_origin='2025-07-10',selection_label=0,foundation_existence_label=None,
        reason=['weak_level','nearby_stronger_July10_level','daily_bar_can_interact_with_both_lines_and_create_chop'],
        gap_percent_relative_to_July10=(120321./117896.7-1)*100,
        supersedes=['J148 positive selection of120321','user_corrections_20260924/levels/15 positive price selection',
                    'P120_119844 inferred preference for120321','Tasks to restore120321 merely because it was previously selected'],
        scope='Author selection/removal of this BTC price on the reviewed historical chart, not a universal absence of a foundation.',
        approximate_two_percent_is_not_a_confirmed_universal_numeric_cutoff=True,
        decision_on_119844_9_not_explicit_in_this_reply=True,
        detector_changed=False,model_retrained=False))
    old=read(BASE/'source_preferences_v4.json');prefs=deepcopy(old)
    for pair in prefs['preferences']:
        if pair['id']=='P120_119844':
            pair.update(status='superseded_author_withdrew_preferred_level',strict_pairwise_training_eligible=False,
                exact_origin_learning_eligible=False,pairwise_label=None,
                latest_decision_source=dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source)),
                interpretation='Author now removes120321 as weak next to July10. This is not permission to train120321 as preferred to119844.9.',
                supersession=[*pair['supersession'],'2026-10-15 author expressly removes120321; old positive selection is historical.'])
    prefs['sources']['A20261015_REMOVE120321']=dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source),
        json_pointer='/exact_text',source_kind='direct_user_reply',quote=quote)
    prefs['schema']='author_level_origin_preferences_v5'
    prefs['parent_binding']=dict(path=(BASE/'source_preferences_v4.json').relative_to(ROOT).as_posix(),sha256=sha(BASE/'source_preferences_v4.json'))
    prefs['summary']['status_counts']=dict(Counter(p['status'] for p in prefs['preferences']))
    prefs['selection_overrides']=[dict(symbol='BTCUSDT',interval='1d',price=120321.,selection_label=0,
        source_id='A20261015_REMOVE120321',foundation_existence_label=None,origin_BSU_relabelled=False)]
    prefs['verification']=dict(other_21_pairs_unchanged=all(a==b for a,b in zip(old['preferences'],prefs['preferences']) if a['id']!='P120_119844'),
        exact_eight_pairs_unchanged=True,universal_numeric_spacing_changed=False,pairwise_fit_performed=False,production_promoted=False)
    prefs['version_note']='Withdraws old positive120321 selection; preserves original evidence and all eight exact author-origin pairs.'
    write('source_preferences_v5.json',prefs)
    snapshot=read(BASE/'snapshot.json');rows={r['price']:r for r in snapshot['selection_audit']}
    old_labels=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
    scoped=read(T/'level_foundation_roles_20261014/scoped_training_view.json')['rows']
    write('supervision_change.json',dict(removed_positive_price=120321.,latest_selection_target=0,
        exact_legacy_75_fact_members=[f['id'] for f in old_labels if f['identity']['wick_price']==120321.],
        current_candidate_decision=rows[120321.]['decision'],current_candidate_reason=rows[120321.]['reasons'],
        current_candidate_suppressor=rows[120321.].get('stronger_price'),
        desired_author_neighbor=117896.7,current_suppressor_is_not_newly_approved=True,
        no_new_exact_BSU_negative_label=True,old_legacy_benchmark_unchanged=True,
        runtime_unchanged=all(sha(ROOT/p)==v for p,v in read(OUT/'runtime_before.json').items()),
        model_refit_required_only_when_new_selection_training_view_is_built=True))
    stage=dict(status='author_removed120321_old_positive_superseded',date=stamp,
        report='level_review_resume_20261015/README.md',source='level_review_resume_20261015/author_120321_removal.json',
        preference_source='level_review_resume_20261015/source_preferences_v5.json',
        author_question_resolved=True,removed_price=120321.,preferred_neighbor=117896.7,
        current_candidate_already_rejects120321=True,production_promoted=False,model_refitted=False,
        remaining='Current119844.9 is still selected; next compare its usefulness beside July10 using saved context and author clarification if needed. Continue P107 origin/confirmation separation.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path);data.update(updated_utc=stamp,overall_goal_complete=False,
            level_review_resume_20261015=stage,current_level_preference_source=stage['preference_source'],
            current_next_action='Автор удалил120321 как слабый сосед117896.7/10июля. Прежнюю положительную цель восстановления отменить. '
            'Текущий робот уже отвергает120321, но в пользу119844.9; это не доказывает верную причину и не является одобрением119844.9 автором. '
            'Проверить сосед119844.9 относительно сильной линии10июля; около2% не превращать в новый универсальный порог без уточнения. '
            'Параллельно продолжитьP107: собственная остановка, ранние подтверждения и поздние ретесты отдельно.')
        actions=data.get('current_next_actions',[])
        if isinstance(actions,list) and all(isinstance(a,dict) for a in actions):
            actions.insert(1,dict(id='BTC_author120321_removal',**stage))
            for task in actions:
                if task.get('id')=='BTC_source_bound_pair_preferences':
                    task.update(source=stage['preference_source'],status='eight_exact_pairs_preserved_120321_positive_withdrawn',
                        task='Восемь точных пар сохранены. P120_119844 больше не положительная сравнительная цель: автор удалил120321. '
                        'Новая отрицательная метка относится к выбору цены; не объявлять отсутствие любого основания и не переобучать по точнойБСУ без привязки.')
                if '120321' in str(task.get('task','')) or '120 321' in str(task.get('task','')):
                    task['latest_author_override']='Удаление120321 подтверждено15октября. Восстановление этой линии больше не критерий успеха; см.author_120321_removal.json.'
        dump(path,data)
    agents=ROOT/'AGENTS.md'
    agents.write_text(agents.read_text('utf8')+'\n\n15 октября2026: автор прямо удалил BTC120321 как слабый уровень рядом с сильным117896.7/10июля.\n'
        'Расстояние около2% и возможность касания двух линий дневным баром создают распил и плохиеТВХ.\n'
        'Отменить прежнюю положительную цель120321 изJ148/L16/P120_119844; старые источники оставить историческими.\n'
        'Новая запись: training/level_review_resume_20261015/author_120321_removal.json; текущие предпочтенияsource_preferences_v5.json.\n'
        'Около2% не означает подтверждённую универсальную численную границу. Оцениваются слабость и близость к сильной линии вместе.\n'
        'Автор не присвоил этим ответом отдельную отрицательную метку точнойБСУ22июля и не одобрил сосед119844.9.\n'
        'Не возвращать120321 ради старого числа совпадений. Рабочая модель этим уточнением не переобучена.\n','utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text('Последнее решение15октября2026: автор УДАЛИЛ BTC120321 — слабый уровень рядом с117896.7/10июля.\n'
        'Прежнее одобрение отменено; восстановление120321 больше не цель. Источник/разметка:training/level_review_resume_20261015/.\n'
        'Текущие предпочтенияsource_preferences_v5.json. Старые модели/бенчмарки сохранены.\n'
        'Текущий кандидат уже отвергает120321, но оставляет119844.9: проверить правильность этого соседа.\n'
        'Около2% — описание случая, не подтверждённая глобальная граница. ПродолжитьP107 по сохранённойtrace.\n\n'+handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore';ignore.write_text(ignore.read_text('utf8')+'\n# BTC source-bound review and author120321 withdrawal.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/level_review_resume_20261015/**/*.py\n','utf8')
    (OUT/'README.md').write_text('Автор удалил BTC120321\n\n'
        'После сравнения реальных дневных баров автор изменил своё прежнее решение:120321 — слабый, «жидкий» уровень '
        'слишком близко к117896,7 от10июля2025. Дневной бар может задевать обе линии, создавая распил и плохие точки входа. '
        'Расчётное расстояние относительно117896,7 —2,0563%. Ответ сохранён дословно вauthor_120321_removal.json.\n\n'
        'Вsource_preferences_v5.json отменено прежнее inferred-предпочтениеP120_119844. Добавлен override выбора цены120321:0. '
        'Остальные21сравнение и все8точных пар сохранены. Прежний75-фактный ориентир не содержал точной метки120321 и не изменён. '
        'Прежние источникиJ148/L16 положительного выбора являются историческими. ТочныеБСУ не перемечены по предположению.\n\n'
        'Автоматический кандидат уже исключал120321, но в пользу119844,9. Он не стал от этого автоматически верным: '
        'расстояние119844,9 до117896,7 —1,6525%. Авторский ответ не равен отдельному одобрению либо точной отрицательной метке119844,9. '
        'Нужно проверить общую роль слабого соседа сильной линии; около2% не превращать в новый универсальный численный порог.\n\n'
        'Параллельно сохраненыP107_read_only_trace.json иP107_next_step.json: собственная остановка29августа отличается '
        'от исторических подтверждений19мая; текущийmerge предпочитаетprecise_mirror. Новых весов или торговых правил не вводилось. '
        'Рабочийruntime и модель не заменялись.\n','utf8')
    write('publication_verification.json',dict(other_21_pairs_unchanged=prefs['verification']['other_21_pairs_unchanged'],
        runtime_and_active_model_unchanged=all(sha(ROOT/p)==v for p,v in read(OUT/'runtime_before.json').items()),
        old_120321_restoration_goal_withdrawn=True,exact_origin_pairs=8,universal_numeric_spacing_changed=False,
        source_v4_preserved=True,author_question_resolved=True))
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts})
    print('Saved author120321 removal; positive preference superseded; current tasks updated. Runtime unchanged.')

if __name__=='__main__':main()
