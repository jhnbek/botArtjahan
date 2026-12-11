"""Read-only catalog readiness projection. No trade-authorization path.

This adapter validates record membership and closed D1 evidence clocks from an
existing producer snapshot. It does not rerun formation geometry, evaluate H1,
or accept a caller's strategy/permission boolean as a strategy validation.
"""
from datetime import datetime, timezone
from math import isfinite

DAY = 86_400_000
PN_HELD_SCHEMA = 'independent_ordinary_held_limit_under_foreign_PN_chop_v1'
LABELS_RU = {
    'unknown_invalid_evidence': 'Недостаточно корректных данных',
    'blocked_future_evidence': 'Данные ещё не были доступны',
    'unknown_stale_snapshot': 'Нужен актуальный снимок',
    'pending_formation': 'Основание не подтверждено этим методом',
    'wait_own_chop': 'Распил: ожидание подтверждения',
    'pending_working_quality': 'Рабочее качество не проверено',
    'pending_strategy_validation': 'Вход по сценарию не проверен',
}
MISSING_STRATEGY_INPUTS = [
    'typed_strategy_validation', 'daily_scenario_context',
    'closed_H1_or_strategy_required_execution_bars', 'stop_and_room_validation',
]


class _EvidenceError(ValueError):
    def __init__(self, reason, *, future=False):
        self.reason, self.future = reason, future


def _require(condition, reason, *, future=False):
    if not condition:
        raise _EvidenceError(reason, future=future)


def _dict(value, name):
    _require(isinstance(value, dict), name+'_missing_or_malformed')
    return value


def _int(value, name, minimum=0):
    _require(type(value) is int and value >= minimum, name+'_missing_or_malformed')
    return value


def _price(value):
    return type(value) in (int, float) and isfinite(value) and value > 0


def _iso_ms(value, name):
    _require(isinstance(value, str), name+'_missing_or_malformed')
    try:
        instant = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise _EvidenceError(name+'_missing_or_malformed') from None
    _require(instant.tzinfo is not None, name+'_timezone_missing')
    return int(instant.astimezone(timezone.utc).timestamp()*1000)


def _no_permission(value, name):
    for key in ('entry_allowed', 'automatic_orders_allowed', 'working_selection_authorized'):
        if key in value:
            _require(value[key] is False, name+'_unsupported_permission_claim')


def _validate_PN_held_proof(record, *, index, stamped_index, open_ms,
                            count, offset, cutoff, as_of_ms):
    """Validate the stored PN-owned held-group contract, not new geometry.

    The native held pair supplies the stopping evidence. Other ordinary group
    members can have basis=None; no solitary strong origin is inferred.
    Actual OHLC equality is separately checked by the bound archive loader.
    """
    cert = _dict(record.get('certificate'), 'certificate')
    _no_permission(cert, 'certificate')
    _require(cert.get('schema') == PN_HELD_SCHEMA
             and cert.get('index_coordinates') == 'inherit_containing_formation_catalog'
             and cert.get('existence_proof_only') is True,
             'unsupported_PN_held_formation_proof')
    for value in (record, cert):
        _require(all(value.get(k) is False for k in (
            'entry_eligibility_evaluated', 'working_selection_authorized',
            'strength_change_authorized', 'automatic_orders_allowed')),
            'PN_held_proof_unsupported_permission_claim')
    _require(record.get('formation_status') == 'independently_proved_group'
             and record.get('entry_status') == 'not_authorized_catalog_only'
             and _price(record.get('price')) and record['price'] == cert.get('price'),
             'proof_price_or_status_mismatch')
    known = index(cert.get('known_index'), 'known_index')
    known_ms = _int(cert.get('known_at_ms'), 'known_at_ms', DAY)
    _require(known_ms <= as_of_ms and known_ms <= cutoff, 'proof_not_yet_known', future=True)
    _require(known_ms == open_ms(known)+DAY, 'proof_known_time_index_mismatch')
    _require(cert.get('current_evaluated_after_close_ms') == cutoff,
             'proof_current_evaluation_clock_mismatch')
    if 'current_evaluated_at_index' in cert:
        _require(index(cert['current_evaluated_at_index'], 'current_evaluated_at_index') == count-1,
                 'proof_current_evaluation_clock_mismatch')
    endpoint = _dict(cert.get('technical_price_endpoint'), 'technical_price_endpoint')
    endpoint_index = stamped_index(endpoint)
    kind = endpoint.get('kind')
    _require(kind in ('H', 'L') and endpoint.get('price') == record['price']
             and endpoint.get('author_BSU_assignment') is False,
             'proof_endpoint_identity_mismatch')
    group = _dict(cert.get('formation_group'), 'formation_group')
    participants = group.get('indices')
    _require(isinstance(participants, list) and len(participants) >= 2, 'group_participants_missing')
    participants = [index(i, 'participant_index') for i in participants]
    group_known = index(group.get('known_index'), 'group_known_index')
    _require(len(set(participants)) == len(participants) and endpoint_index in participants
             and group.get('kind') == kind and max(participants) <= group_known <= known,
             'group_endpoint_or_participants_invalid')
    contacts = cert.get('ordinary_contacts')
    _require(isinstance(contacts, list) and len(contacts) == len(participants), 'ordinary_contacts_missing')
    contact_indices = []
    for contact in contacts:
        contact = _dict(contact, 'ordinary_contact')
        i = stamped_index(contact); contact_indices.append(i)
        contact_known = index(contact.get('known_index'), 'contact_known_index')
        _require(i <= contact_known <= group_known and contact.get('role') in ('touch', 'near_touch')
                 and contact.get('kind') == kind and _price(contact.get('price'))
                 and not contact.get('entry_context_only'), 'ordinary_contact_clock_or_role_invalid')
    _require(sorted(contact_indices) == sorted(participants), 'ordinary_group_contact_mismatch')
    basis = _dict(cert.get('independent_held_limit_basis'), 'independent_held_limit_basis')
    basis_known = index(basis.get('known_index'), 'held_basis_known_index')
    pair = _dict(basis.get('limit_pair'), 'held_limit_pair').get('indices')
    _require(isinstance(pair, list) and len(pair) == 2, 'held_pair_missing')
    pair = [index(i, 'held_pair_index') for i in pair]
    pairs = group.get('limit_pairs')
    _require(isinstance(pairs, list), 'native_limit_pairs_missing')
    _require(basis.get('basis') == 'independently_confirmed_held_limit_group'
             and basis.get('indices') == participants and basis.get('fabricated_fast_reaction') is False
             and group_known <= basis_known <= known and pair[1] == pair[0]+1
             and set(pair) <= set(participants) and {'indices': pair} in pairs,
             'held_pair_or_basis_invalid')
    departure = _dict(basis.get('ordinary_departure'), 'ordinary_departure')
    departure_known = index(departure.get('known_index'), 'departure_known_index')
    excluded = departure.get('LP_positive_gain_excluded')
    _require(endpoint_index <= departure_known <= basis_known
             and _price(departure.get('ordinary_reaction_atr'))
             and type(excluded) in (int, float) and isfinite(excluded) and excluded >= 0,
             'ordinary_departure_clock_or_value_invalid')
    contexts = cert.get('stopping_contexts')
    _require(isinstance(contexts, list) and len(contexts) == len(participants), 'stopping_contexts_missing')
    context_indices = []
    for context in contexts:
        context = _dict(context, 'stopping_context')
        i = index(context.get('index'), 'stopping_context_index'); context_indices.append(i)
        context_known = index(context.get('known_index'), 'stopping_context_known_index')
        _require(i <= context_known <= known and context.get('kind') == kind,
                 'stopping_context_not_available_with_group')
        if i in pair:
            _require(context.get('basis') == 'clean_hold' and context.get('formation_chop') == []
                     and not context.get('continuation_context')
                     and context.get('hold_indices') == pair,
                     'native_held_pair_not_supported_by_clean_hold')
    _require(sorted(context_indices) == sorted(participants), 'stopping_context_group_mismatch')
    sources = cert.get('foreign_context_evidence')
    _require(isinstance(sources, list) and bool(sources), 'foreign_owner_evidence_missing')
    source_clocks = []
    for source in sources:
        source = _dict(source, 'foreign_owner')
        i = stamped_index(source)
        source_known = stamped_index(source, 'known_index', 'known_time')
        # This schema's native producer projects only in-window PN parents.
        # Full-history replay validates their provenance; it does not admit
        # prewindow parents as new local owners. Keep that supported scope.
        parent = stamped_index(source, 'origin_index', 'origin_time')
        parent_known = index(source.get('origin_known_index'), 'origin_known_index')
        _require(parent <= parent_known < i == source_known <= known and i in participants
                 and source.get('context_source') == 'research_causally_retained_PN_subset'
                 and source.get('role') == 'chop' and source.get('kind') == kind
                 and source.get('indices') == [i] and source.get('participating_indices') == [i]
                 and source.get('event_indices') == [i] and source.get('origin_kind') in ('H', 'L')
                 and source.get('entry_context_only') is False
                 and source.get('confirms_level') is False
                 and source.get('positive_strength_contribution') is False
                 and _price(source.get('origin_price'))
                 and source.get('known_at_ms') == open_ms(i)+DAY
                 and source.get('origin_known_at_ms') == open_ms(parent_known)+DAY,
                 'foreign_PN_owner_clock_or_identity_invalid')
        suppressed = source.get('suppressed_contacts')
        _require(isinstance(suppressed, list) and bool(suppressed), 'suppressed_contact_missing')
        for contact in suppressed:
            contact = _dict(contact, 'suppressed_contact')
            _require(stamped_index(contact) == i and contact.get('kind') == kind
                     and contact.get('timestamp') == open_ms(i) and _price(contact.get('price')),
                     'suppressed_contact_identity_invalid')
        source_clocks.append(source_known)
    _require(known == max(group_known, basis_known, *source_clocks), 'incomplete_group_availability_clock')
    prefix = _dict(cert.get('prefix_checks'), 'prefix_checks')
    _require(prefix.get('count_coordinates') == 'local_counts_except_explicit_full_counts',
             'unsupported_owner_prefix_count_namespace')
    _require(type(prefix.get('closed_count')) is int and prefix['closed_count']+offset == known+1,
             'proof_prefix_count_offset_mismatch')
    _require(prefix.get('owner_closed_counts') == sorted({i+1-offset for i in source_clocks})
             and prefix.get('authoritative_full_owner_closed_counts') == sorted({i+1 for i in source_clocks}),
             'owner_prefix_count_offset_mismatch')
    _require(all(type(v) is int for field in ('owner_closed_counts', 'authoritative_full_owner_closed_counts')
                 for v in prefix[field]), 'owner_prefix_count_offset_mismatch')
    _require(all(prefix.get(k) is True for k in ('exact_native_owner_replay',
             'all_current_owners_checked', 'scoped_native_group_reproduced')),
             'producer_proof_completion_not_recorded')
    _require(type(record.get('observed_current_chop')) is bool
             and cert.get('observed_current_chop') is record['observed_current_chop'],
             'own_chop_observation_missing')
    return known_ms


def classify_catalog_entry_readiness(snapshot, record, *, as_of_ms):
    """Return display/API status with ``entry_allowed=False`` for every input.

    Freshness is exact evaluation-instant alignment, not a new trading TTL.
    Rendering an archive may pass that archive's as-of explicitly; the returned
    timestamps remain visible. Using a later instant yields unknown/stale.
    A future strategy consumer must validate its own typed inputs independently.
    """
    clock = dict(requested_as_of_ms=as_of_ms, snapshot_as_of_ms=None,
                 observed_closed_cutoff_ms=None, evidence_known_at_ms=None)
    record_type = None
    working_quality = 'not_evaluated'
    reasons = []
    def result(status):
        return dict(schema='catalog_entry_readiness_v1', status=status,
            label_ru=LABELS_RU[status], reason_codes=list(reasons),
            record_type=record_type, evidence_clock=dict(clock),
            working_quality=working_quality, missing_inputs=list(MISSING_STRATEGY_INPUTS),
            entry_allowed=False, automatic_orders_allowed=False,
            strategy_validation_accepted=False, strategy_validator_connected=False,
            strategy_decision='not_evaluated',
            read_only=True, source_formation_recomputed=False,
            execution_timeframe_policy='required_by_future_strategy_not_defined_by_catalog')
    try:
        _int(as_of_ms, 'as_of_ms', DAY)
        snapshot = _dict(snapshot, 'snapshot')
        record = _dict(record, 'record')
        _require(snapshot.get('schema')=='isolated_D1_level_snapshot_PNrange18_v1',
                 'unsupported_snapshot_schema')
        snap_asof = _int(snapshot.get('as_of_ms'), 'snapshot_as_of_ms', DAY)
        clock['snapshot_as_of_ms'] = snap_asof
        _require(snap_asof <= as_of_ms, 'snapshot_from_future', future=True)
        count = _int(snapshot.get('closed_D1_count'), 'closed_D1_count', 1)
        last_open = _int(snapshot.get('last_closed_D1_open'), 'last_closed_D1_open')
        cutoff = last_open+DAY
        first_open = last_open-(count-1)*DAY
        clock['observed_closed_cutoff_ms'] = cutoff
        _require(last_open % DAY == 0 and first_open >= 0, 'invalid_D1_timeline')
        _require(cutoff <= snap_asof, 'snapshot_contains_unclosed_D1', future=True)
        _require(snapshot.get('close_time_convention')=='fixed_UTC_D1_open_plus_DAY',
                 'unsupported_close_time_convention')
        catalog = _dict(snapshot.get('formation_catalog'), 'formation_catalog')
        _require(catalog.get('schema')=='formation_catalog_v1'
                 and catalog.get('index_coordinates')=='original_supplied_bar_sequence',
                 'unsupported_catalog_schema_or_coordinates')
        _require(catalog.get('data_only') is True and catalog.get('reference_only') is True,
                 'catalog_reference_contract_missing')
        _require(catalog.get('status')=='partial_catalog_available', 'catalog_not_available')
        _require(catalog.get('requested_as_of_ms')==snap_asof
                 and catalog.get('observed_closed_cutoff_ms')==cutoff,
                 'catalog_snapshot_clock_mismatch')
        offset = _int(catalog.get('local_window_offset'), 'local_window_offset')
        _require(offset < count, 'local_window_offset_outside_history')
        for value, name in ((snapshot,'snapshot'),(catalog,'catalog'),(record,'record')):
            _no_permission(value,name)
        matches = []
        for field, kind in (('native_working_records','native_working'),
                            ('proved_formation_records','proved_formation'),
                            ('pending_candidates','pending_candidate')):
            rows = catalog.get(field)
            _require(isinstance(rows,list), field+'_missing_or_malformed')
            matches.extend(kind for row in rows if isinstance(row,dict) and row==record)
        _require(len(matches)==1, 'record_not_uniquely_bound_to_snapshot_catalog')
        record_type = matches[0]

        def index(value, name):
            value = _int(value,name)
            _require(value < count, name+'_not_closed_in_snapshot', future=True)
            _require(value >= offset, name+'_outside_supported_catalog_window')
            return value

        def open_ms(i):
            return first_open+i*DAY

        def stamped_index(row, field='index', time_field='time'):
            i = index(row.get(field),field)
            _require(_iso_ms(row.get(time_field),time_field)==open_ms(i),
                     time_field+'_index_mismatch')
            return i

        if record_type=='native_working':
            _require(_price(record.get('price')), 'native_price_invalid')
            _require(catalog.get('native_selection_evaluated') is True
                     and snapshot.get('raw_candidates_requested') is False,
                     'native_selection_not_evaluated')
            _require(record.get('working_status')=='selected_by_existing_native_selector',
                     'native_working_status_invalid')
            i = stamped_index(record,'bsu_index','bsu_time')
            evaluated = index(record.get('evaluated_at_index'),'evaluated_at_index')
            _require(evaluated==count-1 and record.get('evaluated_after_close_ms')==cutoff,
                     'native_evaluation_clock_mismatch')
            audit = snapshot.get('selection_audit')
            _require(isinstance(audit,list) and any(isinstance(r,dict)
                     and r.get('price')==record['price'] and r.get('bsu_index')==i
                     and r.get('decision')=='kept' for r in audit),
                     'native_selection_not_backed_by_existing_audit')
            working_quality='selected_by_existing_native_selector_at_snapshot'
            clock['evidence_known_at_ms']=cutoff
        elif record_type=='pending_candidate':
            seed = _dict(record.get('seed'),'pending_seed')
            i=index(seed.get('index'),'seed_index')
            _require(seed.get('open_time_ms')==open_ms(i) and _price(seed.get('price')),
                     'pending_seed_identity_invalid')
            _require(record.get('formation_status')=='not_proved_by_supported_catalog_route',
                     'pending_formation_status_invalid')
        elif _dict(record.get('certificate'), 'certificate').get('schema') == PN_HELD_SCHEMA:
            clock['evidence_known_at_ms'] = _validate_PN_held_proof(record,
                index=index, stamped_index=stamped_index, open_ms=open_ms,
                count=count, offset=offset, cutoff=cutoff, as_of_ms=as_of_ms)
            working_quality='not_admitted_by_this_formation_proof'
        else:
            cert = _dict(record.get('certificate'),'certificate')
            _no_permission(cert,'certificate')
            _require(cert.get('schema')=='independent_ordinary_limit_group_under_delayed_foreign_chop_v1'
                     and cert.get('existence_proof_only') is True,
                     'unsupported_formation_proof')
            _require(record.get('formation_status')=='independently_proved_group'
                     and _price(record.get('price')) and record['price']==cert.get('price'),
                     'proof_price_or_status_mismatch')
            known=index(cert.get('known_index'),'known_index')
            known_ms=_int(cert.get('known_at_ms'),'known_at_ms',DAY)
            clock['evidence_known_at_ms']=known_ms
            _require(known_ms<=as_of_ms and known_ms<=cutoff,'proof_not_yet_known',future=True)
            _require(known_ms==open_ms(known)+DAY,'proof_known_time_index_mismatch')
            _require(index(cert.get('current_evaluated_at_index'),'current_evaluated_at_index')==count-1
                     and cert.get('current_evaluated_after_close_ms')==cutoff,
                     'proof_current_evaluation_clock_mismatch')
            endpoint=_dict(cert.get('technical_price_endpoint'),'technical_price_endpoint')
            endpoint_index=stamped_index(endpoint)
            _require(endpoint.get('price')==record['price'] and endpoint.get('kind') in ('H','L'),
                     'proof_endpoint_identity_mismatch')
            group=_dict(cert.get('formation_group'),'formation_group')
            participants=group.get('indices')
            _require(isinstance(participants,list) and bool(participants), 'group_participants_missing')
            participants=[index(i,'participant_index') for i in participants]
            _require(len(set(participants))==len(participants) and endpoint_index in participants,
                     'group_endpoint_or_participants_invalid')
            group_known=index(cert.get('group_known_index'),'group_known_index')
            foreign_known=index(cert.get('foreign_known_index'),'foreign_known_index')
            _require(group.get('known_index')==group_known and max(participants)<=group_known<=known
                     and foreign_known<=known,'incomplete_group_availability_clock')
            contacts=cert.get('ordinary_contacts')
            _require(isinstance(contacts,list) and len(contacts)==len(participants),
                     'ordinary_contacts_missing')
            contact_indices=[]
            for contact in contacts:
                contact=_dict(contact,'ordinary_contact')
                i=stamped_index(contact);contact_indices.append(i)
                contact_known=index(contact.get('known_index'),'contact_known_index')
                _require(i<=contact_known<=group_known and contact.get('role') in ('touch','near_touch')
                         and contact.get('kind')==endpoint['kind'] and _price(contact.get('price')),
                         'ordinary_contact_clock_or_role_invalid')
            _require(sorted(contact_indices)==sorted(participants),'ordinary_group_contact_mismatch')
            sources=cert.get('foreign_context_evidence')
            _require(isinstance(sources,list) and bool(sources),'foreign_owner_evidence_missing')
            source_clocks=[]
            for source in sources:
                source=_dict(source,'foreign_owner')
                i=stamped_index(source)
                source_known=stamped_index(source,'known_index','known_time')
                parent=stamped_index(source,'origin_index','origin_time')
                parent_known=index(source.get('origin_known_index'),'origin_known_index')
                _require(i<source_known<=known and source.get('role')=='chop'
                         and parent<=parent_known<i
                         and source.get('context_source')=='prior_origin','foreign_owner_clock_or_role_invalid')
                source_clocks.append(source_known)
            _require(max(source_clocks)==foreign_known,'foreign_availability_clock_mismatch')
            contexts=cert.get('stopping_contexts')
            _require(isinstance(contexts,list) and len(contexts)==len(participants),
                     'stopping_contexts_missing')
            context_indices=[]
            for context in contexts:
                context=_dict(context,'stopping_context')
                i=index(context.get('index'),'stopping_context_index')
                context_known=index(context.get('known_index'),'stopping_context_known_index')
                _require(i<=context_known<=known,'stopping_context_not_available_with_group')
                context_indices.append(i)
            _require(sorted(context_indices)==sorted(participants),'stopping_context_group_mismatch')
            prefix=_dict(cert.get('prefix_checks'),'prefix_checks')
            _require(type(prefix.get('closed_count')) is int
                     and prefix['closed_count']+offset==known+1,
                     'proof_prefix_count_offset_mismatch')
            owner_counts=prefix.get('authoritative_owner_closed_counts')
            _require(isinstance(owner_counts,list)
                     and all(type(v) is int and v>0 for v in owner_counts)
                     and all(i+1-offset in owner_counts for i in source_clocks),
                     'owner_prefix_count_offset_mismatch')
            _require(prefix.get('scoped_native_group_reproduced') is True
                     and prefix.get('all_current_owners_checked') is True,
                     'producer_proof_completion_not_recorded')
            _require(type(record.get('observed_current_chop')) is bool,
                     'own_chop_observation_missing')
            working_quality='not_admitted_by_this_formation_proof'

        if snap_asof != as_of_ms or cutoff < (as_of_ms//DAY)*DAY:
            reasons.append('snapshot_not_current_for_requested_evaluation')
            return result('unknown_stale_snapshot')
        if record_type=='pending_candidate':
            reasons.append('formation_not_proved_by_supported_catalog_route')
            return result('pending_formation')
        if record_type=='proved_formation' and record['observed_current_chop']:
            reasons.extend(['observed_own_chop_wait','typed_strategy_validation_absent'])
            return result('wait_own_chop')
        if record_type=='proved_formation':
            reasons.extend(['formation_proof_does_not_establish_working_quality',
                            'typed_strategy_validation_absent'])
            return result('pending_working_quality')
        reasons.append('native_working_selection_is_not_entry_validation')
        return result('pending_strategy_validation')
    except _EvidenceError as error:
        reasons.append(error.reason)
        return result('blocked_future_evidence' if error.future else 'unknown_invalid_evidence')
