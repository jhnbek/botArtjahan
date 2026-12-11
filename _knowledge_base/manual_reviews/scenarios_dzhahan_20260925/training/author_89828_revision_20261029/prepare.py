"""Supersede the author target without relabelling old quotes or candle geometry."""
from copy import deepcopy
from datetime import datetime,timezone
from common import OUT,T,ROOT,BASE,OLD_PREFS,MARKET,read,save,sha,rel,assert_bindings

SOURCE_ID='A20261029_AUTHOR89828_NOV11_PN_AND_REBOUND'
EXACT_ID='A20261029_89828_NOV11_EXACT_WORKING_ORIGIN'
PRICE_ID='A20261029_89828_EXACT_PRICE_COMPONENT'


def main():
    assert not (OUT/'author_reply.json').exists()
    protected={**read(BASE/'protected_inputs.json'),**read(BASE/'manifest.json')}
    runtime=read(BASE/'runtime_before.json')
    assert_bindings(protected)
    assert_bindings(runtime)
    save(OUT/'protected_inputs.json',protected)
    save(OUT/'runtime_before.json',runtime)
    for name in ['AGENTS.md','TRAINING_HANDOFF.md','TRAINING_STATE.json','NEXT_MODEL_TASKS.json']:
        source=ROOT/name if name.endswith('.md') else T/name
        path=OUT/'source_checkpoint'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(source.read_bytes())
    rows=read(MARKET)['bars']
    def date(row):
        return datetime.fromtimestamp(row['open_time_ms']/1000,timezone.utc).date().isoformat()
    index,bar=next((i,b) for i,b in enumerate(rows) if date(b)=='2024-11-11')
    assert bar['high']==89828.0
    identity=dict(source_path=rel(MARKET),source_sha256=sha(MARKET),json_pointer=f'/bars/{index}',
        open_time_ms=bar['open_time_ms'],bar_open_UTC='2024-11-11T00:00:00Z',
        actual_close_time_ms=bar['open_time_ms']+86400000,
        OHLC={k:bar[k] for k in ['open','high','low','close']},wick='high',
        observed_wick_price=89828.0,price_identity_exact=True)
    reply=dict(id=SOURCE_ID,source='direct_user_message_in_current_conversation',
        verified_verbatim_chat=True,
        verbatim='уровень 90 025 делает сильнее тот факт, что от него лучше отбивается цена. '
            'Например, с 10-12 было консолидация возде уровня а потом пошло резкое движение в лонг, '
            'а также крупный пн бар 11 ноября 2024. И кстати, я немного ошибся, авторсий уровень '
            'там не 90 025, а 89 828 ,взят по бару 11 ноября 2024',
        replaces_author_price=90025.0,correct_author_price=89828.0,
        explicit_price_anchor=identity,
        strength_reasons=['better_price_rebounds','nearby_consolidation_then_sharp_long_move',
                          'large_PN_bar_historical_anchor'],
        consolidation_context=dict(author_day_text='с 10-12',
            inferred_start='2026-01-10',inferred_end='2026-01-12',
            date_source='context_of_immediately_preceding_question_and_January_chart',
            month_and_year_explicit_in_this_reply=False,
            exact_ordinary_touches_asserted=False),
        neighbouring_rejection_preserved=dict(price=88560.1,preferred_price_now=89828.0,
            old_comparison_price=90025.0,same_author_line_corrected=True),
        source_question=rel(BASE/'questions.json'),source_question_sha256=sha(BASE/'questions.json'),
        no_new_numeric_threshold=True,no_other_context_price_blacklist=True)
    save(OUT/'author_reply.json',reply)
    prefs=read(OLD_PREFS)
    prefs['parent_binding']=dict(path=rel(OLD_PREFS),sha256=sha(OLD_PREFS))
    prefs['version_note']='v37: author corrects90025 to exact89828/High11Nov2024; PN plus better nearby consolidation/rebound. Historical quotes unchanged; no contact-tolerance change.'
    prefs['sources'][SOURCE_ID]=dict(path=rel(OUT/'author_reply.json'),sha256=sha(OUT/'author_reply.json'),
        json_pointer='/verbatim',quote=reply['verbatim'],source_kind='direct_user_reply',verified_verbatim_chat=True)
    previous=next(x for x in prefs['author_manual_working_level_reviews'] if x['id']=='A20261019_WINTER_MANUAL90025')
    prefs.setdefault('superseded_author_manual_working_level_reviews',[]).append(dict(
        record=deepcopy(previous),superseded_by=SOURCE_ID,
        scope='Current intended line and its origin are corrected; old source records remain historical verbatim.'))
    # The legacy manual evaluator checks numeric price independently of BSU.
    # Keep that component truthful and require the author's explicit origin in
    # the separate exact-origin constraint below; neither component replaces it.
    price=deepcopy(previous)
    price.update(id=PRICE_ID,author_price=89828.0,status='price_component_of_explicit_origin_revision',
        price_semantics='Exact price component only. The explicit High11Nov2024 anchor is independently mandatory in '+EXACT_ID,
        fixed_BSU_assigned=False,observed_origin_identity=None,
        component_does_not_deny_author_assigned_anchor=True,exact_origin_review_id=EXACT_ID,
        author_source_ids=[*previous['author_source_ids'],SOURCE_ID],
        supersession=dict(previous_author_price=90025.0,current_author_price=89828.0,
            explicit_historical_anchor='2024-11-11 High',source_id=SOURCE_ID),
        evaluation_contract=dict(positive_target_scope='Exact89828 price component; exact source origin required separately.',
            required_matching='Exact numeric price, no neighbouring-price tolerance.',
            exact_origin_required_in_separate_review=EXACT_ID,
            old90025_does_not_satisfy_new_target=True))
    price['contextual_working_price_target']=dict(
        preferred_manual_price=89828.0,source_id=SOURCE_ID,
        supersedes_previous_current90025_target=True,
        earlier_compared_origins_unchanged=deepcopy(previous['contextual_working_price_target']['compared_robot_origins']))
    for confirmation in price['confirmations']:
        confirmation.update(scope_after_price_revision='preserved_author_area_reference_not_new_exact_contact',
            exact_OHLC_binding_pending=False,exact_touch_to_new_price_asserted=False,
            geometry_requires_recalculation_at_new_price=True)
    price['inherited_channel_context_status']='Historical C05/C06 records preserved verbatim; boundaries not silently rewritten.'
    prefs['author_manual_working_level_reviews']=[price if x['id']==previous['id'] else x
                                                for x in prefs['author_manual_working_level_reviews']]
    exact=dict(id=EXACT_ID,type='author_scoped_exact_origin_working_selection_only',
        status='explicit_author_corrected_price_and_historical_origin',symbol='BTCUSDT',
        exchange='bybit',market='linear',interval='1d',price=89828.0,bsu_date='2024-11-11',wick='H',
        existence=None,existence_supervised=False,foundation_existence_label=None,
        working_selection=True,selection_label=1,author_source_ids=[SOURCE_ID],
        observed_origin_identity=identity,
        author_explicit_price_anchor_assigned=True,
        label_scope='The corrected current working line takes its exact price from High11Nov2024. '
            'A nearby Nov2025/Jan2026 wick may provide context but cannot impersonate this historical price anchor.',
        latest_author_source_id=SOURCE_ID,exact_working_selection_evaluation_eligible=True,
        runtime_price_lookup_authorized=False,no_new_numeric_threshold=True,
        new_author_label=True)
    prefs['author_scoped_origin_selection_reviews'].append(exact)
    j53=next(x for x in prefs['author_scoped_origin_selection_reviews']
             if x['id']=='J0053_APR02_88560_WORKING_REJECTION_RESTORED')
    j53.update(exact_rival_price=89828.0,neighbour_identity_source_id=SOURCE_ID,
        previous_rival_price=90025.0,latest_author_source_id=SOURCE_ID,
        latest_author_reason='near_stronger_historical_PN_and_better_rebound_area')
    j53['author_source_ids'].append(SOURCE_ID)
    area=dict(id='A20261029_89828_HISTORICAL_PN_NEARBY_REBOUND',source_id=SOURCE_ID,
        author_price=89828.0,author_price_anchor=identity,
        confirmation_type='source_typed_nearby_consolidation_and_rebound',
        author_day_text='10-12',contextual_date_interpretation=reply['consolidation_context'],
        exact_touch_count_increment_authorized=False,ordinary_event_reclassification_authorized=False,
        blanket_PN_over_limit_priority=False,earlier90025_wick_is_not_new_anchor=True,
        general_detector_complete=False)
    prefs.setdefault('author_historical_PN_area_reviews',[]).append(area)
    prefs['v37_extension']=dict(source_id=SOURCE_ID,old_author_price=90025.0,new_author_price=89828.0,
        exact_price_component=PRICE_ID,exact_origin_requirement=EXACT_ID,
        old90025_not_new_unconditional_negative=True,historical_quotes_and_channels_unchanged=True,
        no_numeric_tolerance_change=True,no_algorithm_activation=True,
        confirmation_context_not_equal_ordinary_contacts=True)
    save(OUT/'source_preferences_v37.json',prefs)
    save(OUT/'questions.json',dict(resolved=[dict(id='Q20261029_88560_VS90025_GROUP_PRIORITY',
        status='answered_with_price_and_origin_correction',answer_source=rel(OUT/'author_reply.json'),
        repeat_question_needed=False)],pending=[],new_questions_asked=0))
    save(OUT/'revision_summary.json',dict(old_author_price=90025.0,new_author_price=89828.0,
        exact_origin=identity,old_author_question_resolved=True,
        active_algorithm_unchanged=True,latest_requirements_satisfaction_not_assumed=True,
        source_hashes={rel(p):sha(p) for p in [OLD_PREFS,MARKET,OUT/'author_reply.json',OUT/'source_preferences_v37.json']}))
    print('v37 saved: exact 89828 / High11Nov2024; earlier price requirement superseded, question resolved.')


if __name__=='__main__':
    main()
