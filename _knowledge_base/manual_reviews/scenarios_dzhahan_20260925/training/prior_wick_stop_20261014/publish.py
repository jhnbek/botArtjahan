"""Publish the resolved author comparison and the origin-only research result."""
from datetime import datetime,timezone
import json
from prepare import OUT,T,ROOT,read,sha,write

def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')

def main():
    broad=read(OUT/'result.json');result=read(OUT/'origin_only/result.json')
    tests=read(OUT/'origin_only/verification.json');review=read(OUT/'origin_only/review.json')
    assert tests['all_passed'] and not review.get('blocking_findings',[])
    before=read(OUT/'runtime_before.json')
    assert all(sha(ROOT/p)==v for p,v in before.items())
    old,new=result['metrics']['baseline'],result['metrics']['candidate']
    assert new['retained_exact']==old['retained_exact'] and result['selected_removed']==[116998.]
    prefs=read(OUT/'source_preferences_v3.json')
    assert prefs['verification']['previous_20_pairs_unchanged'] and prefs['summary']['exact_origin_learning_eligible']==7
    stamp=datetime.now(timezone.utc).isoformat()
    stage=dict(status='author_Aug23_rejection_resolved_origin_only_candidate_verified',date=stamp,
        report='prior_wick_stop_20261014/README.md',source='prior_wick_stop_20261014/author_instruction.json',
        author_question_resolved=True,incorrect_stop_origin=dict(price=116998.,date='2025-08-23',kind='H'),
        explanation='Prior Aug22High117374.5 already passed this price. Close-only arrival plus later decline falsely credited Aug23 with stopping the movement.',
        scope='Veto the incoming_stop shortcut only at the proposed origin; preserve ordinary later reactions and independently evidenced foundations.',
        rejected_broad_version='prior_wick_stop_20261014/result.json',
        research_candidate='prior_wick_stop_20261014/origin_only/candidate',
        selected_removed=result['selected_removed'],selected_added=result['selected_added'],
        prior_accepted_exact_retained=True,legacy_positive=new['retained_exact'],legacy_negative=new['rejected_exact'],
        legacy_benchmark_unchanged=True,exact_author_pairs=7,
        all_candidate_rows=result['candidate_count'],checks=tests['passed'],
        production_promoted=False,active_model_changed=False,model_refitted=False,
        remaining='117896.7 still loses to117374.5/Aug22; origin selection and remainingBTC tasks remain.')
    for path in [T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        data=read(path)
        data.update(updated_utc=stamp,overall_goal_complete=False,prior_wick_stop_20261014=stage,
            current_work_focus='BTC_foundation_confirmation_and_neighbor_selection',
            current_level_research_candidate=stage['research_candidate'],
            current_level_preference_source='prior_wick_stop_20261014/source_preferences_v3.json',
            current_next_action='Продолжить сравнение исторической опоры117896.7/10июля с117374.5/22августа и остальныеBTC. Причина отказа116998/23августа уже получена и исправлена вorigin-only-кандидате. Не повторять этот вопрос; не возвращать общийv1-guard, терявший позднее подтверждение81787. Сохранять7точных пар и различать основание/подтверждение/выбор соседа.')
        blocks=[data.get('foreign_contact_scope_20261014',{})]
        if path.name=='NEXT_MODEL_TASKS.json':
            actions=data['current_next_actions']
            actions.insert(1,dict(id='BTC_prior_wick_origin_stop_attribution',**stage))
            blocks.extend(actions)
            for task in actions:
                if task['id']=='BTC_source_bound_pair_preferences':
                    task.update(status='seven_pairs_prepared_two_fully_present_not_fitted',
                        source='prior_wick_stop_20261014/source_preferences_v3.json',
                        endpoint_report='prior_wick_stop_20261014/origin_only/exact_pair_evaluation.json',
                        task='7точных авторских пар; предыдущие20сравнений сохранены. В546наборе полностью присутствуют2пары. Не считать отсутствующие точки победами/поражениями, не вводить ручныецены вdetector. Попарное обучение ещё не выполнено.')
        for block in blocks:
            question=block.get('next_neighbor_question')
            if question and question.get('robot_price')==116998.:
                question.update(status='resolved_author_rejected_Aug23_origin',answer_source=stage['source'])
        dump(path,data)
    text=(
        '# Почему робот выбирал 23 августа и что исправлено\n\n'
        'Автор отвергHigh23августа2025/116998: он не остановил движение и относится к канальному '
        'шуму; High22августа117374,5 был выше. Прямой ответ сохранён вauthor_instruction.json, '
        'контекст базы иSHA — primary_contexts.json иcausal_score_trace.json. Новая точная пара '
        '117896,7/10июля >116998/23августа добавлена вsource_preferences_v3.json:7пар, '
        'предыдущие20сравнений неизменны. Это не новая предпосылка направления сделки.\n\n'
        'Ошибка кода: incoming_stop учитывал изменение закрытий предыдущих баров(1,0113ATR), '
        'а более высокий предыдущийHigh игнорировал. Позднейшее падение2,6119ATR засчитывалось '
        'как самостоятельная остановка именно у23августа. Полная оценка5,086855 воспроизведена '
        'с касаниями, зеркалом, телом и прежними штрафами; эти другие наблюдения сами по себе '
        'не доказывают исходную роль бара.\n\n'
        'Первая широкая версия сохранена как неуспешная: она блокировала incoming_stop у любых '
        'контактов и потеряла последующее подтверждение81787. Принятые точные опоры5→4. '
        'Её нельзя включать. Диагностика выявила смешение основания и подтверждения.\n\n'
        'Вorigin_only проверка применяется только к предлагаемойБСУ. Если предыдущий одноимённый '
        'хвост уже прошёл её цену, близкое предыдущее закрытие не доказывает остановку у новойБСУ. '
        'Допуск0,03% сохранён из прежнего правила прокола; новых порогов и ручныхцен нет. '
        'Самостоятельные PN/излом/зеркало/группа и поздние обычные реакции проходят свои проверки. '
        'У81787 сохранены5маяБСУ, известность излома после18мая и реакционногоэпизода после22мая; '
        'эти знания не перенесены на12мая.\n\n'
        f'Полный пересчёт{result["candidate_count"]}кандидатов и точное воспроизведение прежнего отбора. '
        f'Итоговых линий{old["selected_count"]}→{new["selected_count"]}, '
        f'прежних точных положительных{old["retained_exact"]}/9→{new["retained_exact"]}/9, '
        f'отрицательных{old["rejected_exact"]}/66→{new["rejected_exact"]}/66. '
        'Убрана116998, добавлена117374,5/22августа; новая линия не объявлена правильной автором. '
        'Новая пара проверяется отдельно и не подмешана в прежний75-фактный ориентир. '
        '117896,7 пока уступает117374,5.\n\n'
        f'{tests["passed"]}основная проверка и независимое ревью выполнены. '
        'Рабочий код и активная модель не заменены; это проверенная поправка в исследовательской '
        'версии уровней, общая задача обучения/выбора соседей не завершена.\n')
    (OUT/'README.md').write_text(text,'utf8')
    agents=ROOT/'AGENTS.md'
    agents.write_text(agents.read_text('utf8')+
        '\n\n14октября2026, prior_wick_stop_20261014: автор отвергHigh23августа2025/116998\n'
        'как обычный бар канального шума: предыдущийHigh22августа117374.5 уже был выше,\n'
        '23августа не является точкой остановки и не задаёт направление тренда.\n'
        'Вопрос о причине этого отказа закрыт. Не приписывать новойБСУ остановку\n'
        'только по росту предыдущих закрытий и последующему падению.\n'
        'Origin-only-кандидат проверяет предыдущий одноимённый хвост именно уБСУ;\n'
        'позднее обычное подтверждение не равно новой точке остановки. Общаяпервая\n'
        'версия отвергнута из-за потери подтверждения81787; её не возвращать.\n'
        'Не запрещать глобально каждыйlowerHigh/higherLow или самостоятельноеPN/зеркало.\n'
        'source_preferences_v3.json содержит7точных пар; ручныецены вдетектор не вводить.\n'
        '117374.5/22августа после удаления116998 — пока только выбор робота,\n'
        'не новая авторская положительная метка. Рабочая модель не заменена.\n','utf8')
    handoff=ROOT/'TRAINING_HANDOFF.md'
    handoff.write_text(
        'Последнее уточнениеBTC:23августа116998 не остановил движение —22августа хвост был выше.\n'
        'Ответ и исправление:training/prior_wick_stop_20261014/README.md. Вопрос закрыт.\n'
        'Исправлен close-only shortcutincoming_stop только дляновойБСУ. Общийv1 потерял\n'
        'позднее подтверждение81787 и отвергнут; origin_only сохраняет все прежние принятые\n'
        'опоры, убирает116998, но выбирает117374.5 вместо желаемого117896.7.\n'
        'Исходные546кандидатов сохранены;7точных авторских пар, модель ещё не переобучена\n'
        'наэтомэтапе. Далее выбор соседей и другиеBTC. Рабочие модели/код не заменены.\n\n'
        +handoff.read_text('utf8'),'utf8')
    ignore=ROOT/'.gitignore'
    ignore.write_text(ignore.read_text('utf8')+'\n# Author correction of origin-stop attribution and bounded research.\n'
        '!/_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/prior_wick_stop_20261014/**/*.py\n','utf8')
    write('publication_verification.json',dict(runtime_and_model_unchanged=all(sha(ROOT/p)==v for p,v in before.items()),
        previous_checkpoints_preserved=True,previous_20_pairs_unchanged=True,author_question_resolved=True,
        broad_v1_rejected=True,origin_only_validated=True,production_promoted=False,overall_goal_complete=False,
        docs={p.relative_to(ROOT).as_posix():sha(p) for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',
            T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']}))
    write('artifact_manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts})
    print('Published author rejection, failed broad variant, verified origin-only result and remaining tasks.')

if __name__=='__main__':main()
