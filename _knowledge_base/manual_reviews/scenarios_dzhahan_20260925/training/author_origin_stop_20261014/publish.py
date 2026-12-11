"""Publish the author clarification and verified research feature checkpoint."""
from datetime import datetime, timezone
import json
from prepare_author import OUT,T,ROOT,read,sha,write


def main():
    verification=read(OUT/'own_stop_verification.json')
    assert verification['all_passed'], verification
    corpus=read(OUT/'own_stop_corpus.json')
    assert len(corpus['rows'])==546
    before=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/p)==value for p,value in before.items())
    preferences=read(OUT/'source_preferences_v2.json')
    market=read(ROOT/preferences['market_source']['path'])['bars']
    identities=0
    for pair in preferences['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        for side in ('preferred','disfavored'):
            identity=pair[side]['observed_OHLC_identity']
            bar=market[int(identity['json_pointer'].split('/')[-1])]
            assert bar['open_time_ms']==identity['open_time_ms']
            assert bar[identity['wick']]==identity['observed_wick_price']
            identities+=1
    assert identities==12
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='author_comparison_resolved_research_feature_verified_not_promoted',
        report='author_origin_stop_20261014/README.md',date=stamp,
        preferences='author_origin_stop_20261014/source_preferences_v2.json',
        exact_author_pairs=6, previous_exact_author_pairs=5,
        own_stop_feature_corpus_count=546,
        scope='Own-origin historical evidence, not universal stop classifier, admission or working selection.',
        author_question_resolved=True,author_107432_vs107134_reason='29августа остановил падение и развернул движение;19мая не остановил рост.',
        future_level_review_policy='Спрашивать причины невыясненного отказа от конкретных баров робота, включая старые уровни, после сверки базы и сохранённых пояснений.',
        overall_goal_complete=False,production_promoted=False,
        quality_improvement_proven=False,model_refitted=False)
    paths=[T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']
    for path in paths:
        data=read(path)
        data['updated_utc']=stamp
        data['author_origin_stop_20261014']=stage
        data['current_work_focus']='BTC_foundation_confirmation_and_neighbor_selection'
        data['current_level_preference_source']=stage['preferences']
        data['current_next_action']='Проверить применение собственной остановки/разворота в выборе соседних опор на6точных парах и всём корпусе; вопрос19мая/29августа закрыт. Продолжить117896.7 и спрашивать автора о невыясненных отказах баров робота после сверки базы.'
        data['overall_goal_complete']=False
        if path.name=='NEXT_MODEL_TASKS.json':
            for task in data['current_next_actions']:
                if task['id']=='BTC_neighbor_priority_diagnostic':
                    task.update(status='diagnostic_complete_author_comparison_now_resolved',
                        author_question_resolved=True,resolution_report=stage['report'],
                        remaining='Исследовать собственную остановку опоры и границы переноса чужого ЛП; не повторять вопрос19мая/29августа.')
                elif task['id']=='BTC_historical_foundation_causal_transfer':
                    task['status']='own_mirror_verified_author_neighbor_reason_resolved_selection_remaining'
                    task['task']='Автор прямо предпочёл29августа107432.6 из-за остановки/разворота перед19мая107134.3, который не остановил рост. Это точное сравнительное предпочтение, не глобальная отрицательная метка. Признак собственного удержанного движения подготовлен; отбор и чужие запреты117896.7 остаются.'
                elif task['id']=='BTC_source_bound_pair_preferences':
                    task['status']='six_exact_pairs_prepared_not_fitted'
                    task['task']='Использовать source_preferences_v2.json изauthor_origin_stop_20261014:6точных пар вместо5, остальные19сравнений сохранены. Проверить попарный выбор без смешивания с существованием оснований и без оптимизации по известным будущим сделкам.'
                    task['source']=stage['preferences']
            data['current_next_actions'].insert(1,dict(id='BTC_own_origin_stop_feature',**stage,
                task='Применение собственного разворота к выбору соседей исследовать отдельно.15баров/1.5ATR — инженерные параметры прежнего helper, не новое авторское правило. Нет автоматического приоритета или глобального удаленияMay19.'))
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    path=ROOT/'TRAINING_HANDOFF.md'
    prefix=('Авторское уточнение выбора BTC,14октября2026: вопрос19мая/29августа закрыт.\n'
        '29августа107432.6 остановил падение и развернул движение;19мая107134.3\n'
        'не остановил рост. Источник и проверки:training/author_origin_stop_20261014/.\n'
        'source_preferences_v2.json содержит6точных пар; это сравнительный отказ,\n'
        'не глобальный запретMay19. Признак собственного удержанного движения\n'
        'проверен для546опор, без изменения рабочего отбора/модели. Последующее\n'
        'подтверждение до18сентября нельзя переносить в знания29августа.\n'
        'Автор просит дальше спрашивать причины невыбора конкретных баров робота,\n'
        'включая старые уровни; правило записано вAGENTS.md. Сначала читать\n'
        'сохранённые ответы/базу, затем показывать конкретное сравнение.\n'
        'Далее: использование собственной остановки в выборе соседей и117896.7.\n\n')
    path.write_text(prefix+path.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore'
    ignore.write_text(ignore.read_text('utf8')+'\n# Author-specific origin-stop evidence and reproducible checks.\n!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/author_origin_stop_20261014/**/*.py\n','utf8')
    docs=[ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',*paths]
    write('publication_verification.json',dict(
        source_checkpoint_preserved=True,
        documents={p.relative_to(ROOT).as_posix():sha(p) for p in docs},
        runtime_and_active_model_unchanged=all(sha(ROOT/p)==v for p,v in before.items()),
        author_pair_question_resolved=True,future_question_policy_saved=True,
        exact_other_19_preferences_unchanged=read(OUT/'source_preferences_v2.json')['verification']['unchanged_other_pairs'],
        observed_feature_corpus_count=546,feature_verification_passed=True,
        exact_pair_OHLC_identities_verified=identities,
        production_promoted=False,overall_goal_complete=False))
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p)
        for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts})
    print('Published: author pair resolved; future questions policy saved; research feature verified; runtime unchanged.')


if __name__=='__main__': main()
