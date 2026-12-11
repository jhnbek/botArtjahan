"""Independent source and boundary review; no runtime or state mutation."""
import hashlib
import json
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent
COLLECTION=T.parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True


def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p,lines=None):
    result=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p))
    if lines:
        text=p.read_text(encoding='utf-8').splitlines()
        result['excerpts']=[dict(line=n,text=text[n-1])for n in lines]
    return result


def main():
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
    from knowledge_bot.prepare_market_training import DAY
    primary=[]
    prior_kb=load(T/'author_correction_kb_alignment_20261007/entries/primary_kb_context.json')
    for k in ('full_H1','closed_ATR','whole_approach','context_before_local_LP','near_entry_and_stop'):
        saved=next(x for x in prior_kb if x['id']==k)
        p=ROOT/saved['path']
        assert sha(p)==saved['sha256']
        primary.append(dict(id=k,kind='primary_imported_transcript',
                            **ref(p,[x['line']for x in saved['excerpts']]),
                            scope='База поясняет геометрию и причинность. Числа 0,2–0,3% и конкретный состав нового условия — указание автора, а не цитата этой лекции.'))
    authors=[]
    for name,keys in [
        ('author_prior_atr_chop_20261001.json',['verbatim_answer','eligibility_time','episode_boundary_is_research_convention']),
        ('author_confirmation_distance_129_195_20261002.json',['author_answer_verbatim','zone_distance_percent','existing_30h_lifetime_preserved']),
        ('author_confirmation_zone_283_20261002.json',['accepted_proposal','universal_zone_after_every_confirmation_authorized']),
        ('author_pullback_and_retouch_20260929.json',['author_text','size_answer','project_conventions','first_breakout_clarification']),
        ('author_setup_expiry_30h_20261002.json',['author_message']),
        ('user_scope.json',['direction_override_source','"103"'])]:
        p=T/name; lines=p.read_text(encoding='utf-8').splitlines()
        nums=[i for i,l in enumerate(lines,1)if any('"'+k+'"' in l or k=='"103"' and k in l for k in keys)]
        authors.append(dict(kind='saved_author_record_or_explicitly_identified_project_convention',**ref(p,nums)))
    cases=[json.loads(l)for l in (T/'market_v2/cases.jsonl').read_text(encoding='utf-8').splitlines()]
    states=[json.loads(l)for l in (T/'confirmation_distance_20261002/training_states.jsonl').read_text(encoding='utf-8').splitlines()]
    diagnostics=[]
    for sid in (103,129,173,195,283):
        c=next(x for x in cases if x['scenario_id']==sid)
        permission=c['signal_d1_open_time_ms']+DAY
        bounds=next(s['snapshot']['sides']['long']['confirmation']['level_bounds']for s in states if s['scenario_id']==sid)
        h=load_case_history(COLLECTION,c,'hourly')
        ctx=assess_prior_atr_chop(h,c['level'],permission,c['signal_d1_open_time_ms'],'long',level_bounds=bounds)
        first_whole=next((b for b in h if b['open_time_ms']>=permission and (b['low']>bounds[1] or b['high']<bounds[0])),None)
        first_outgoing=next((b for b in h if b['open_time_ms']>=permission and b['low']>bounds[1]),None)
        diagnostics.append(dict(scenario_id=sid,level=c['level'],level_bounds=bounds,
            D1_permission_ms=permission,
            pre_D1_context={k:ctx[k]for k in ('applies','extended_approach','prior_ATR_reached','unresolved_chop_at_D1','status','episode_start_ms')},
            first_whole_post_D1=first_whole,first_outgoing_post_D1=first_outgoing,
            first_outgoing_close_distance_percent=100*(first_outgoing['close']/c['level']-1)if first_outgoing else None,
            source_history=ref(COLLECTION/c['source_hourly_cache']),
            diagnostic_only='Future H1 is inspected solely to identify the first confirmation for the independent retrospective review. A runtime selector must wait until that bar closes.'))
    checks=[
        ('context_conjunction','Все четыре предпосылки должны совпасть: полный безоткатный подход, распил к закрытию D1, уже пройденный H1 ATR в том же незавершённом эпизоде, затем закрытый целый H1 дальше 0,3%. Одна большая дистанция не включает правило.'),
        ('173_negative_control','У №173 prior_ATR_reached=False на D1. Первое последующее прохождение ATR не должно само включать новый запрет задним числом.'),
        ('103_positive_control','№103 удовлетворяет тому же контексту, первый полный H1 закрывается примерно на 0,846906% выше уровня. Новое общее указание должно менять прежний дальний вход, если отсутствует отдельное авторское исключение.'),
        ('129_skip_preserved','№129 удовлетворяет рыночным условиям, но автор отдельно отказался от его входа. Новая автоматическая классификация не даёт права незаметно заменить сохранённую метку skip на вход.'),
        ('195_283_positive_controls','№195/283 должны выбирать ожидание автоматически, без scenario_id и без ручной after_full_H1_zone подсказки. Старые разрешённые наблюдения 01:14/01:03 остаются контрольными точками.'),
        ('first_confirmation_latched','Выбор основан на первом полном исходящем H1 после D1 и сохраняется при дальнейших барах. Поздний H1 с более близким закрытием не отменяет уже выбранное ожидание зоны.'),
        ('incoming_full_bar_is_episode_boundary','Если первым целым H1 эпизод закончился на исходной стороне подхода, не перескакивать к позднему противоположному H1 как к первому подтверждению того же распила. Сохранить существующие правила границ эпизода и явно пометить их соглашением проекта.'),
        ('strict_far_inclusive_zone','Ровно 0,3% не является расстоянием дальше 0,3%. Зона 0,2–0,3% включительна по обоим краям с только численной погрешностью. Для первого полного H1 ближе 0,2% новое условие «далеко» также ложно; нельзя автоматически запретить такой вход новым нижним порогом.'),
        ('short_mirror','Для SHORT полная H1 находится ниже нижней границы уровня, signed distance считается вниз, зона равна [level*(1-0.003), level*(1-0.002)]. Прежнее авторское указание о зеркальности сохраняется; не использовать LONG формулы без смены стороны.'),
        ('causal_observation','До закрытия подтверждающего H1 новая ветка не разрешает вход по его будущему low/high/close/цвету. После закрытия требуется текущая наблюдаемая цена в зоне. Пересечение зоны между предыдущей и текущей ценой либо минутным High–Low не объявляется точным исполнением.'),
        ('original_30h','Срок от исходного закрытия D1, на границе 30 ч WAIT. Полный H1, поздний H1, смена выбранной политики и цена в зоне не обновляют срок и не создают новый setup_cycle.'),
        ('retained_ATR_no_bypass','После выбора автоматической зоны прежний retained_D1_chop ATR не должен обойти ожидание. Это проверяется на публичном executor, не только на функции выбора политики.'),
        ('competing_families','D1 false-breakout, отдельный H1 ретест, full-bar tie, reviewed reverse-LP и veto №307 сохраняют свои условия. Автоматический выбор политики не выбирает новое направление, не превращает WAIT в разрешение противоположной сделки и не оживляет отменённую ветку.'),
        ('explicit_and_auto_paths','Проверить автоматически выбранную зону и существующую явную after_full_H1_zone; исторический режим at_confirmation должен быть версионно воспроизводим. Никакой маршрутизации по номеру кейса.'),
        ('deduplication','Несколько последовательных наблюдений в зоне дают один сигнал на исходный цикл. После сигнала нельзя считать последующее отдаление и возврат новой сделкой без отдельного жизненного цикла.'),
        ('future_invariance','Дописывание будущих H1 или изменение ещё незакрытого бара не меняет более раннее решение. Проверить также текущий event на закрытии и внутрибара, совпадающие по времени.'),
        ('regression_coverage','Сравнить все 2433 замороженных состояния и перечислить каждый изменённый номер/момент с причиной. Не требовать искусственно неизменного №103; объяснить его изменение по новому разрешённому обобщению.'),
    ]
    result=dict(schema='independent_source_scope_review_automatic_195_zone_v1',
        review_status='sources_and_boundaries_reviewed_before_new_code_independent_code_review_pending',
        new_author_authority=dict(answer='да, алгоритм в других ситтуациях должен действоать также как и в 195',
            source='Latest user reply conveyed by root task on 2026-10-07; not reconstructed from KB.',
            saved_current_author_source=ref(OUT/'author_rule.json') if (OUT/'author_rule.json').exists() else None,
            question_scope_paraphrase='Long uninterrupted approach plus unresolved chop and a prior H1 ATR by D1, followed by a whole confirming H1 farther than 0.3 percent: wait for 0.2–0.3 percent proximity.',
            new_reply_cancels_prior_no_generalization_limit_only_for_this_identified_context=True,
            does_not_authorize_zone_after_every_full_H1=True),
        applicable_interpretation='Теперь это общее правило для наблюдаемого сочетания условий №195. Его нужно выбирать автоматически по закрытой истории, не по номеру разбора. База поясняет смысл подтверждения и близкого входа, а новые численные условия и разрешение обобщения принадлежат автору.',
        primary_KB_sources=primary,prior_author_sources=authors,
        current_detector_source=ref(ROOT/'knowledge_bot/scenario_prior_atr_chop.py'),
        current_execution_sources=[ref(ROOT/'knowledge_bot'/n)for n in ('scenario_entry_execution.py','scenario_confirmation_zone_policy.py','scenario_retained_chop_breakout.py','scenario_setup_expiry.py')],
        factual_case_diagnostics=diagnostics,
        necessary_checks=[dict(id=k,requirement=v)for k,v in checks],
        do_not_invent=['Новую границу 1/2 ATR для определения длинного подхода в этом изменении.',
            'Требование цвета полного H1, дополнительных двух H1, обязательного нового отката телом 0,5 ATR после подтверждения.',
            'Новую границу люфта уровня, новый стоп, лимит 0,5% или отмену срока 30 часов.',
            'Предположение, что любое старое ожидание полного H1 автоматически имеет тот же pre-D1 контекст.',
            'Численное правило опасного хвоста №307 или запрет всех конкурирующих семейств без проверки их причин.'],
        no_runtime_files_modified=True,no_old_artifacts_modified=True,new_code_review_complete=False,
        script=ref(Path(__file__)))
    (OUT/'source_scope_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(primary_sources=len(primary),author_sources=len(authors),case_diagnostics=len(diagnostics),required_checks=len(checks))))


if __name__=='__main__':main()
