"""Record the corrected answer; the withdrawn wrong-year explanation is not a label."""
from copy import deepcopy
from datetime import datetime, timezone
from common import *


def main():
    assert not (OUT/'source_preferences_v40.json').exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime)
    assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime)
    save(OUT/'protected_inputs.json',protected)
    for source in (ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json'):
        target=OUT/'source_checkpoint'/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(source.read_bytes())
    instruction={
        'id':'A20261120_REMOVE116123_WEAKER_THAN114710',
        'question_id':'BTC_116123_JUL22_LOW_VS_117896_JUL10_HIGH',
        'verbatim':'уровень робота исключаем. слишком слабая реакция, рядом есть 114 710, вот он более сильный',
        'year_correction_verbatim':'я перепутал годы, и смотрел уровень от 2026 года за 22июля, сейчас дам новый ответ',
        'superseded_wrong_year_answer_verbatim':'исключаем. ВО-первых, я уже неоднократно говорил, что опорный бар не может быть какой-то бар, который ничем не выделяется. минимум 22 июля - это обычный бар ,он не является пн баром. не остановил движение и т.д. во-вторых, рядом есть уровень 65 770 там есть более крупные бары как например 27 июля,14 июня и т.д. Поэтому когда рядом два уровня, мы выбираем сильнейший. И это 65 770. А уровень робота исключаем',
        'superseded_answer_used_for_training':False,
        'status':'corrected_current_author_answer',
        'symbol':'BTCUSDT','interval':'1d',
        'disfavored_price':116123.0,'disfavored_origin_date':'2025-07-22',
        'disfavored_origin_wick':'low','working_selection_label':0,
        'stronger_comparison_price':114710.0,
        'new_explicit_numeric_reaction_threshold':None,
        'stronger_level_working_restoration_explicitly_authorized':False,
        'stronger_level_working_status_clarification_pending':True,
        'universal_no_PN_no_level_rule_inferred':False,
        'saved_utc':datetime.now(timezone.utc).isoformat(),
    }
    save(OUT/'author_instruction.json',instruction)
    bars=read(MARKET)['bars']
    def identity(day,price):
        i,b=next((i,b) for i,b in enumerate(bars)
            if datetime.fromtimestamp(b['open_time_ms']/1000,timezone.utc).date().isoformat()==day)
        assert b['low']==price
        return dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{i}',
            open_time_ms=b['open_time_ms'],bar_open_UTC=day+'T00:00:00Z',
            actual_close_time_ms=b['open_time_ms']+DAY,OHLC={k:b[k] for k in ('open','high','low','close')},
            wick='low',observed_wick_price=price,price_identity_exact=True)
    old=read(PREFS)
    prefs=deepcopy(old)
    sid=instruction['id']
    prefs['sources'][sid]=dict(path=rel(OUT/'author_instruction.json'),sha256=sha(OUT/'author_instruction.json'),
        json_pointer='/verbatim',quote=instruction['verbatim'],source_kind='corrected_direct_user_reply',verified_verbatim_chat=True)
    prefs['selection_overrides'].append(dict(symbol='BTCUSDT',interval='1d',price=116123.0,
        selection_label=0,source_id=sid,foundation_existence_label=None,origin_BSU_relabelled=False,
        observed_origin_identity=identity('2025-07-22',116123.0),reason='weak_reaction_and_stronger_nearby_114710',
        evaluation_only=True,no_runtime_price_blacklist=True))
    prefs.setdefault('author_relative_strength_selection_reviews',[]).append(dict(
        id='Q114710_OVER116123_WEAK_REACTION',source_id=sid,symbol='BTCUSDT',interval='1d',
        preferred_price=114710.0,disfavored_price=116123.0,
        preferred_observed_identity=identity('2025-07-25',114710.0),
        disfavored_observed_identity=identity('2025-07-22',116123.0),
        preferred_BSU_is_observed_binding_not_new_author_assignment=True,
        relation='comparative_strength_not_automatic_working_admission',
        disfavored_working_selection=False,preferred_working_selection=None,
        preferred_prior_exclusion_preserved_pending_clarification=True,
        numerical_threshold_provided=False,
        reaction_period_or_exact_role_newly_labelled=False))
    prefs['parent_binding']=dict(path=rel(PREFS),sha256=sha(PREFS))
    prefs['version_note']='v40: corrected2025 answer excludes116123 for weak reaction;114710 stronger comparatively. Its previous working exclusion is not silently revoked.'
    prefs['v40_extension']=dict(source_ids=[sid],old25_pairs_unchanged=True,
        new_selection_only_override=116123.0,new_comparative_review='Q114710_OVER116123_WEAK_REACTION',
        withdrawn_wrong_year_reason_not_used=True,prior114710_selection_review_unchanged=True,
        model_retrained=False,detector_changed=False)
    assert prefs['preferences']==old['preferences']
    assert prefs['author_scoped_origin_selection_reviews']==old['author_scoped_origin_selection_reviews']
    save(OUT/'source_preferences_v40.json',prefs)
    save(OUT/'questions.json',dict(resolved=[dict(id=instruction['question_id'],source=rel(OUT/'author_instruction.json'),
        decision='Exclude116123;weakreaction;114710comparativelystronger')],pending=[dict(
        id='BTC_114710_WORKING_STATUS_AFTER_116123_COMPARISON',status='asked_awaiting_author',
        text='116123 исключаем. Прежнее исключение114710 из рабочего набора из-за близости к117896.7 и111968 сохраняем или возвращаем114710?',
        answer=None,already_asked_via='request_user_input_async',
        no_restoration_inferred_from_comparative_strength=True)],
        withdrawn=[dict(id='BTC_116123_NEIGHBOR65770_WRONG_YEAR',reason='User explicitly corrected year; do not use withdrawn explanation.')]))
    ignore=ROOT/'.gitignore'
    text=ignore.read_text(encoding='utf-8')
    line='!/'+rel(OUT)+'/**/*.py'
    if line not in text.splitlines():
        ignore.write_text(text.rstrip()+'\n'+line+'\n',encoding='utf-8')
    print('Corrected reply andv40 saved;116123 exclusion, relative114710 strength; wrong-year answer withdrawn.')


if __name__=='__main__':main()
