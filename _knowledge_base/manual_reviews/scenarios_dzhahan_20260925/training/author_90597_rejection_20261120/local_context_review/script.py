"""Read-only bounded diagnosis of origin-contact coverage; no PN replay or engine mutation."""
from copy import deepcopy
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
T = HERE.parent.parent
STAGE = T / 'native_start_priority_20261120'
spec = importlib.util.spec_from_file_location('_90597_source_common', STAGE / 'common.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
ROOT = common.ROOT
read, sha, rel = common.read, common.sha, common.rel


def main():
    assert not (HERE / 'report.json').exists(), 'Frozen report already exists'
    name = '_90597_local_read_only'
    modules = common.package(STAGE / 'candidate_scope', name)
    d = modules['engine.level_discovery']
    g = importlib.import_module(name + '.engine.level_structure')
    late_module = importlib.import_module(name + '.engine.late_contact_attribution')
    priority_module = importlib.import_module(name + '.engine.native_boundary_priority')
    chain = importlib.import_module(name + '.engine.breakout_chain')
    snapshot_path = STAGE / 'public_result/snapshot.json'
    raw_path = STAGE / 'public_result/preselection.json'
    params_path = T / 'own_strength_selection_20261120/selector_input.json'
    snapshot, raw = read(snapshot_path), read(raw_path)
    rows = read(common.MARKET)['bars']
    bars = [d.Bar(r['open_time_ms'], *(r[k] for k in ('open', 'high', 'low', 'close')), 0.) for r in rows]
    params_dict = deepcopy(read(params_path)['params'])
    for key in ('excluded_level_prices', 'excluded_contacts', 'automatic_origin_exclusions'):
        params_dict[key] = tuple(tuple(x) if isinstance(x, list) else x for x in params_dict[key])
    for key in ('automatic_origin_events', 'research_PN_lineage_origins', 'own_current_leg_evidence'):
        params_dict[key] = tuple(params_dict[key])
    params = d.DiscoveryParams(**params_dict)
    offset = snapshot['breakout_attribution']['working_offset']
    audit = next(r for r in snapshot['selection_audit'] if r['price'] == 90597.)
    item = next(r for r in raw if r['price'] == 90597.)
    contact = audit['bsu_index']
    local_contact = contact - offset
    event = next(e for e in item['structure']['events'] if e['index'] == local_contact and e['kind'] == 'H')
    stop = next(r for r in audit['stopping_contacts'] if r['index'] == contact and r['kind'] == 'H')
    context = {k: v - offset if k.endswith('_index') and type(v) is int else v
               for k, v in stop.items() if k not in ('index', 'kind')}
    count = len(bars) - offset
    actual_eligible = late_module.eligible_contact(event, context, item['bsu_index'], count)
    # A boolean sensitivity check only: this artificial origin is not a valid
    # alternative BSU and is never supplied to a real score/selection pipeline.
    predicate_sensitivity = late_module.eligible_contact(event, context, item['bsu_index'] - 1, count)
    identity = dict(origin_index=contact, kind='H', price=90597.)
    before_identity = priority_module.NativeBoundaryPriority._identity(identity, {'bars': bars[:contact]})
    closed_identity = priority_module.NativeBoundaryPriority._identity(identity, {'bars': bars[:contact + 1]})
    adjacent_pattern = chain.screen_origin(rows, contact, 90597., 'H')
    owner = SimpleNamespace(full=bars, rows=rows, offset=offset, lookup={}, refused={})
    late = late_module.LateContactAttribution(owner, params)
    # Only proposal geometry is replayed, explicitly bypassing the refused
    # origin-contact gate for diagnosis. No certificates, PN, or score call.
    seeds = late.screen(contact, 'H', 90597., event['atr'])
    neighbor_seed = (162, 'H', 88560.1)
    prefix = bars[:contact]
    neighbor = g.level_profile(prefix, 88560.1, 162, 'H',
                               d.structure_params(late.params), g.atr_series(prefix, late.params.atr_period))
    neighbor_ordinary = [{k: e.get(k) for k in ('index', 'kind', 'price', 'role', 'known_index', 'confirms_level')}
                         for e in neighbor['events'] if e.get('confirms_level') and e.get('role') in ('touch', 'near_touch')]
    late_saved = snapshot['breakout_attribution']['late_ordinary_contacts']
    prior_observations = late_saved['closed_start_priority']
    same_cutoff = []
    own_priority = []
    for i, observation in enumerate(prior_observations):
        subject = observation.get('subject', {}).get('identity', {})
        boundary = observation.get('boundary', {}).get('identity', {})
        brief = dict(snapshot_ordinal=i, subject=subject, boundary=boundary,
                     cutoff=observation.get('cutoff'), status=observation.get('status'),
                     reason=observation.get('reason'),
                     subject_score=observation.get('subject', {}).get('score'),
                     boundary_score=observation.get('boundary', {}).get('score'))
        if observation.get('cutoff') == contact:
            same_cutoff.append(brief)
        if subject.get('price') == 90597.:
            own_priority.append(brief)
    own_paths = [r for r in late_saved['applied_paths'] if r.get('subject_price') == 90597.]
    neighbor_qualifications = [r for r in late_saved['boundary_qualifications']
                              if r.get('price') == 88560.1 and r.get('closed_count') == contact]
    q = 88560.1
    current, following = rows[contact:contact + 2]
    geometry = dict(contact_index=contact, following_index=contact + 1,
                    contact_open=current['open'], contact_high=current['high'],
                    contact_low=current['low'], contact_close=current['close'],
                    next_close=following['close'], prior_closed_author_atr=event['atr'],
                    neighbor=q, close_gap_atr=abs(current['close']-q)/event['atr'],
                    existing_close_near_threshold_atr=late_module.BREAKOUT_CLOSE_NEAR_LEVEL_ATR,
                    contact_open_above_neighbor=current['open'] > q,
                    contact_close_above_neighbor=current['close'] > q,
                    next_close_below_neighbor=following['close'] < q,
                    return_crossing_refusal_for_neighbor=any(
                        r.get('boundary_price') == q for r in late.return_crossings.values()),
                    geometric_seed_would_pass=(q < 90597. and q <= current['close']
                        and following['close'] < q and abs(current['close']-q)/event['atr'] <= late_module.BREAKOUT_CLOSE_NEAR_LEVEL_ATR))
    checks = dict(
        origin_matches_contact=audit['bsu_index'] == item['bsu_index'] + offset == contact,
        stored_best_reaction_uses_this_origin=any(e['best']['index'] == contact and e['best']['quality'] == 4.0
                                                  for e in audit['reaction_episodes']),
        actual_late_contact_gate_refuses=actual_eligible is False,
        strict_order_is_decisive_in_boolean_gate=predicate_sensitivity is True,
        identity_unavailable_before_origin_close=before_identity == (None, 'identity_not_closed_or_invalid'),
        identity_valid_after_origin_close=closed_identity[1] is None,
        adjacent_PN_LP_route_not_triggered=adjacent_pattern is None,
        no_saved_priority_comparison_for_90597=not own_priority,
        no_saved_late_allocation_for_90597=not own_paths,
        Jan28_Jan29_geometry_crosses_88560=geometry['geometric_seed_would_pass'],
        no_new_PN_replay=late.stats['PN_prefix_count'] == 0,
        no_certificate_or_score_replay=not late.proofs and not late.priority_observations,
        no_engine_file_writes=True,
    )
    lecture = ROOT / 'knowledge/catalog/lectures/00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02'
    sources = [Path(__file__), STAGE/'common.py', common.MARKET, snapshot_path, raw_path, params_path,
               lecture/'source_unit-0002.md', lecture/'source_unit-0003.md',
               ROOT/'knowledge/catalog/items/fc/fc38b4bef29ce666e5f59ec85f2cb551c51135ab5f4ff62223556692fedb2e24.md',
               *(STAGE/'candidate_scope').rglob('*.py')]
    report = dict(
        schema='author_90597_local_context_read_only_v1', all_checks_passed=all(checks.values()), checks=checks,
        author_decision=dict(price=90597., status='exclude',
            exact_quote='уровень 90 597 исключаем. Слишком мало касаний и этот уровень очень локальный',
            source='current_user_message', universal_minimum_contact_count_defined=False,
            mechanical_price_blacklist_authorized=False),
        findings=[
            'Первый конкретный пропуск — область действия нового late-route: реакция начинается на самой БСУ 28 января (global463), а функция допускает только contact > subject_origin.',
            'До сравнения силы 90 597 против 88 560,1 исполнение этой ветви не доходит. Поэтому нельзя объявить это проигрышем 88 560,1 по баллу или отказом его качества.',
            'Замена < на <= недостаточна: closed-start provider использует cutoff=463 (бары 0..462), и БСУ463 ещё не закрыта. Его проверка identity закономерно возвращает unavailable.',
            'На следующем отдельном этапе можно исследовать origin-aware route с оценкой после закрытия БСУ, cutoff464, до следующего бара. Это гипотеза со своим временем допуска, не готовое правило причинной принадлежности.',
            'Геометрия Jan28→Jan29 допускает пересечение 88 560,1; этого недостаточно для подтверждения его допустимой зеркальной основы, превосходства и исключительной причинности.',
            'Сохранённый свежий прогон действительно рассчитывал prefix463 для другой линии 90 624,3 и перенёс её реакцию к 89 100. Эти сравнения не доказывают результат для origin463/90 597.',
            'Авторский отказ из-за малого числа касаний и локальности остаётся самостоятельным свидетельством качества; нельзя подменять его новой выдуманной причинной формулой.',
        ],
        diagnostic=dict(subject=dict(price=90597., origin_global=contact, origin_local=item['bsu_index']),
            stored_native_reaction_episodes=audit['reaction_episodes'], contact_event=event, stopping_context=context,
            actual_gate=actual_eligible, artificial_earlier_origin_boolean_sensitivity=predicate_sensitivity,
            hypothetical_origin_is_not_validated_or_used=True,
            identity_at_precontact_cutoff=before_identity, identity_after_origin_closed=closed_identity,
            adjacent_route_screen=adjacent_pattern, neighbor_geometry=geometry,
            proposal_only_mirror_screen_seeds=seeds, neighbor_mirror_proposed=neighbor_seed in seeds,
            neighbor_unmasked_ordinary_contacts=neighbor_ordinary,
            neighbor_full_closed_qualification_463_saved=neighbor_qualifications,
            saved_same_cutoff_other_subject_comparisons=same_cutoff,
            saved_comparisons_for_this_subject=own_priority,
            saved_precontact_prefix_463_exists=contact in late_saved['precontact_prefixes']),
        knowledge_review=[dict(path=rel(lecture/'source_unit-0002.md'),
            anchors=['e-8698634076bdac1994f4e80e8be17805475781ed7df45c11595a609a1b4a91f9',
                     'e-ce123e7a800c404f5427e87253ba09fcfa2608fa7464de19aa3c0fc06f05fe35'],
            summary='Первичный урок 14: внутренние линии между двумя сильными границами могут иметь несколько касаний, но оставаться слабыми локальными. Это не универсальный запрет любой промежуточной цены.',
            numeric_contact_threshold_given=False),
          dict(path=rel(lecture/'source_unit-0003.md'),
            anchors=['e-7927533e4dcacc4544d1d8ce395721e045478aff600871dc5018aae6b7b32058'],
            summary='Тот же первичный контекст: близость и многочисленность внутренних локальных линий затрудняет осмысленный рабочий выбор; не следует назначать качественный статус только по формальному касанию.')],
        next_hypothesis=dict(scope='research_only_origin_contact_closed_clock_coverage',
            steps=['Пересчитать closed guard на cutoff464, не используя PN из будущих баров.',
                   'Доказать исторически доступную основу и независимую силу обеих линий после закрытия origin463.',
                   'Проверить зависимость оснований и отделить путь ниже пересечённой границы от собственной реакции origin.',
                   'Сохранить собственные касания/ЛП и сравнение независимой силы без чужих масок.',
                   'Проверить зеркальный long-контроль и принятые 74 900/117 896,7/88 560,1 до полного прогона.'],
            no_numeric_threshold_or_weight_added=True, no_claim_it_will_remove_90597=True),
        limitations=['Полный PN и итоговый отбор не пересчитаны.',
                     'Exact guarded priority 90 597↔88 560,1 не вычислен; сохранённого сравнения нет.',
                     'Проекция геометрии и mirror-proposal не является guarded сертификатом или торговым разрешением.',
                     'Одинаковый cutoff для другой БСУ не позволяет переносить её score или результат.',
                     'Число автоматических contacts/LP-patterns не является числом доступных прибыльных сделок.'],
        active_candidate_changed=False, automatic_promotion=False, source_hashes={rel(p):sha(p) for p in sources})
    common.save(HERE/'report.json', report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=checks,
                         neighbor_geometry=geometry, neighbor_mirror_proposed=neighbor_seed in seeds,
                         saved_qualification_count=len(neighbor_qualifications)), ensure_ascii=False))


if __name__ == '__main__':
    main()
