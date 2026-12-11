"""Bounded BTC April mirror provenance review; never changes detector or labels.

Run from repository root: python -B <this file>. Native PN resolution is read
from saved artifacts; only exact-price profiles and own-mirror witnesses replay.
"""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parents[1]
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'mirror_availability_20261016'
OLD = T/'author_97963_roles_20261015'
RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PRICE = 86099.0  # review identity only, never a detector exception
INPUTS = {}


def read(path):
    INPUTS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def load_engine(name, path):
    spec = importlib.util.spec_from_file_location(name, path/'__init__.py', submodule_search_locations=[str(path)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    return tuple(importlib.import_module(name+'.engine.'+module)
                 for module in ['level_discovery', 'level_structure', 'level_history'])


def source(path, first, last, meaning):
    text = path.read_text(encoding='utf-8')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    INPUTS[path.relative_to(ROOT).as_posix()] = digest
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=digest, lines=[first, last],
                exact_context='\n'.join(text.splitlines()[first-1:last]), supported_meaning=meaning)


def main():
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    d, s, h = load_engine('_april_mirror_current_review', BASE/'candidate')
    old_d, old_s, _ = load_engine('_april_mirror_previous_review', OLD/'candidate')
    from own_mirror_foundation import find_own_mirror
    from chop_context import separated_prebar, qualifying_two_bar_return
    queue = read(BASE/'next_level_review_queue.json')
    entry = next(x for x in queue['entries'] if x['price'] == PRICE)
    snapshot = read(BASE/'result/snapshot.json')
    rows = read(BASE/'result/preselection.json')
    row = next(x for x in rows if x['price'] == PRICE)
    audit = next(x for x in snapshot['selection_audit'] if x['price'] == PRICE)
    market = read(RAW)['bars']
    full = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
            for r in market if r['open_time_ms']+86400000 <= snapshot['as_of_ms']]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=snapshot['as_of_ms'])
    offset = history['start_index']
    origin = row['bsu_index']
    second = row['structure']['mirror_pair'][1]
    assert origin+offset == entry['global_index'] == 173
    assert full[origin+offset].high == PRICE
    lineage = read(BASE/'result/historical_PN_context.json')
    resolution = lineage['full_history_resolution']
    old_params_data = read(OLD/'candidate_checks/baseline546_params.json')
    old_params_data['automatic_origin_exclusions'] = tuple(map(tuple, old_params_data['automatic_origin_exclusions']))
    old_p = old_d.structure_params(old_d.DiscoveryParams(**old_params_data))
    captured = {}
    class Captured(Exception): pass
    def capture(bars, preferred, params):
        captured['params'] = params
        raise Captured()
    original = d.discover_strong_levels
    d.discover_strong_levels = capture
    try:
        d._discover_levels_in_window(bars, d.DiscoveryParams(), historical_PN_context=lineage)
    except Captured:
        pass
    finally:
        d.discover_strong_levels = original
    params = captured['params']
    atrs = s.atr_series(bars, params.atr_period)
    old_rows = read(OLD/'candidate_checks/baseline_preselection.json')
    old_snapshot = read(OLD/'candidate_checks/baseline_snapshot.json')
    old_events = [e for e in old_p.automatic_origin_events if any(
        c['index'] == second and c['kind'] == 'L' for c in e['suppressed_contacts'])]
    full_endpoint_events = [e for e in resolution['events'] if any(
        (c['index'], c['kind']) in [(origin+offset, 'H'), (second+offset, 'L')]
        for c in e['suppressed_contacts'])]
    missing_event = next(e for e in full_endpoint_events if e['role'] == 'false_breakout_two_bar'
                         and any(c['index'] == origin+offset and c['kind'] == 'H'
                                 for c in e['suppressed_contacts']))
    local_missing = h.rebase_bar_indices(deepcopy(missing_event), -offset)
    def plus_event(p, events):
        constraints = set(map(tuple, p.automatic_origin_exclusions))
        constraints.update((c['timestamp'], c['kind'], c['price'])
                           for e in events for c in e['suppressed_contacts'])
        return replace(p, automatic_origin_events=(*p.automatic_origin_events, *events),
                       automatic_origin_exclusions=tuple(sorted(constraints)))
    cases = [
        ('old_saved_context_old_engine', old_s, old_p),
        ('current_saved_context', s, params),
        ('current_plus_old_Apr2_parent_event_only', s, plus_event(params, old_events)),
        ('current_plus_actual_full_Apr13_LP2_only', s, plus_event(params, [local_missing])),
    ]
    replay = {}
    for name, engine, p in cases:
        profile = engine.level_profile(bars, PRICE, origin, 'H', p, atrs)
        endpoints = [engine.confirming_contact(bars, index, PRICE, kind, p, atrs)
                     for index, kind in [(origin, 'H'), (second, 'L')]]
        witness = find_own_mirror(bars, row, profile, p, atrs)
        replay[name] = dict(profile=profile, origin_contact=endpoints[0], later_contact=endpoints[1],
                           own_mirror_witness=witness)
    write('bounded_profile_replays.json', dict(scope='Exact-price profile and own-mirror-only counterfactuals; no new full discovery or PN graph run.',
        coordinate_scope='working_window_local', global_offset=offset, cases=replay))
    parent_keys = {(missing_event['origin_index'], missing_event['origin_kind']),
                   (old_events[0]['origin_index']+offset, old_events[0]['origin_kind'])}
    nodes = [n for n in resolution['nodes'] if (n['origin']['index'], n['origin']['kind']) in parent_keys]
    node_ids = {n['id'] for n in nodes}
    ledger = [e for e in resolution['causal_state_ledger'] if e.get('node_id') in node_ids]
    pn_evidence = dict(full_endpoint_events=full_endpoint_events,
        old_December_endpoint_exclusions=old_events, relevant_full_nodes=nodes,
        relevant_full_causal_ledger=ledger,
        currently_retained_parent=[a for a in resolution['retained_origins']
            if (a['index'], a['kind']) in parent_keys],
        projected_parent=[a for a in lineage['retained_origins']
            if (a['index']+offset, a['kind']) in parent_keys],
        projection_diagnostics=lineage['diagnostics'], no_graph_recalculated=True)
    write('PN_provenance.json', pn_evidence)
    prefixes = []
    for dirname in ['observer_jan20', 'observer_before_window', 'observer_after_window']:
        observed = read(BASE/dirname/'snapshot.json')
        prefix_lineage = read(BASE/dirname/'historical_PN_context.json')
        matches = [r for r in observed['selection_audit'] if r['price'] == PRICE]
        relevant = [e for e in prefix_lineage['events'] if any(
            c['timestamp'] == bars[origin].open_time and c['kind'] == 'H'
            for c in e['suppressed_contacts'])]
        prefixes.append(dict(directory=dirname, as_of_ms=observed['as_of_ms'],
            as_of_UTC=datetime.fromtimestamp(observed['as_of_ms']/1000, timezone.utc).isoformat(),
            candidate_in_complete_audit=bool(matches), selection=matches,
            projected_April_origin_LP2_events=relevant,
            projected_March2_parent_present=any(a['price'] == missing_event['origin_price']
                and a['time'] == missing_event['origin_time'] for a in prefix_lineage['retained_origins'])))
    write('existing_actual_prefixes.json', dict(prefixes=prefixes, full_engine_reexecuted=False,
        earliest_full_engine_availability_claimed=False,
        warning='The saved December mirror witness is not the availability of this candidate in a full-engine prefix.'))
    history_source = ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
    origin_source = ROOT/'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md'
    local_source = ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'
    primary = [source(history_source, 35, 95, 'Close opposing historical prices support mirror geometry; additional later contacts are separate evidence.'),
        source(origin_source, 455, 527, 'Origin on the left and subsequent confirmation have distinct roles; identify the historical movement event.'),
        source(local_source, 337, 405, 'Local internal movement is not automatically a strong origin; compare surrounding strong structure.'),
        source(ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md', 75, 99,
               'An earlier plain wick may participate in a later mirror; independent strong old departure is not universal.'),
        source(ROOT/'knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md', 275, 287,
               'A former false-breakout wick requires new later confirmation; does not authorize calling its original LP role ordinary.')]
    prebar_rule = read(T/'level_chop_context_20261014/author_instruction.json')
    journal_path = ROOT/'_knowledge_base/user_level_feedback.jsonl'
    INPUTS[journal_path.relative_to(ROOT).as_posix()] = hashlib.sha256(journal_path.read_bytes()).hexdigest()
    journal = [json.loads(line) for line in journal_path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    exact_labels = [dict(line=i+1, record=x) for i,x in enumerate(journal)
                    if x.get('symbol') == 'BTCUSDT' and x.get('interval') == '1d' and x.get('price') == PRICE]
    nearby = [dict(line=i+1, record=x, applied_to_April_origin=False) for i,x in enumerate(journal)
              if x.get('symbol') == 'BTCUSDT' and x.get('interval') == '1d' and x.get('price') == 86050.2]
    changed = read(T/'author_reaction_priority_20261016/changed_origins_review.json')
    preferences = read(T/'author_reaction_priority_20261016/source_preferences_v13.json')
    followup = read(T/'author_reaction_priority_20261016/author_instruction.json')
    def bar_record(index):
        return dict(global_index=index, local_index=index-offset, **market[index],
                    close_known_at_ms=market[index]['open_time_ms']+86400000,
                    time_UTC=datetime.fromtimestamp(market[index]['open_time_ms']/1000, timezone.utc).isoformat())
    foreign_price = missing_event['origin_price']
    lp2_context = dict(parent_price=foreign_price,
        prebar=bar_record(origin+offset-2), first_bar=bar_record(origin+offset-1),
        return_bar=bar_record(origin+offset), endpoint_role='second_return_bar_and_also_piercing_upper_wick',
        prebar_high_below_foreign_line=bars[origin-2].high < foreign_price,
        prebar_separated=separated_prebar(bars, origin-1, foreign_price),
        LP2_geometry=qualifying_two_bar_return(bars, origin-1, foreign_price, True),
        first_open_below_close_above=bars[origin-1].open < foreign_price < bars[origin-1].close,
        return_open_above_close_below=bars[origin].open > foreign_price > bars[origin].close,
        return_wick_pierces_foreign_line=s.piercing(foreign_price, bars[origin].high, 'long'),
        known_at_ms=missing_event['known_at_ms'],
        source_prebar_rule=prebar_rule['verbatim'],
        source_prebar_path=(T/'level_chop_context_20261014/author_instruction.json').relative_to(ROOT).as_posix())
    later_quote_row = next(x for x in rows if x['price'] == bars[second].low)
    later_quote_audit = next(x for x in snapshot['selection_audit'] if x['price'] == bars[second].low)
    later_pn = [dict(origin=n['origin'], status=n['status'], reason=n['reason'],
                     accepted_known_index=n['accepted_known_index']) for n in resolution['nodes']
                if n['origin']['index'] == second+offset and n['origin']['kind'] == 'L']
    checks = dict(exact_origin_identity=origin+offset == entry['global_index'] and row['bsu_time'] == entry['bsu_time'],
        old_raw_candidate_absent=not any(x['price'] == PRICE for x in old_rows),
        old_audit_absent=not any(x['price'] == PRICE for x in old_snapshot['selection_audit']),
        current_selected=audit['decision'] == 'kept',
        current_pair_replayed=replay['current_saved_context']['profile']['mirror_pair'] == row['structure']['mirror_pair'],
        old_later_endpoint_blocked=replay['old_saved_context_old_engine']['later_contact'] is None,
        isolated_old_LP2_event_blocks_mirror=replay['current_plus_old_Apr2_parent_event_only']['own_mirror_witness'] is None,
        actual_full_LP2_blocks_ordinary_origin=replay['current_plus_actual_full_Apr13_LP2_only']['origin_contact'] is None,
        actual_full_LP2_blocks_own_mirror_admission=replay['current_plus_actual_full_Apr13_LP2_only']['own_mirror_witness'] is None,
        actual_full_LP2_removes_exact_foundation_contact=not any(e.get('confirms_level') and e.get('price') == PRICE
            for e in replay['current_plus_actual_full_Apr13_LP2_only']['profile']['events']),
        no_direct_author_price_label=not exact_labels,
        all_existing_earlier_prefixes_absent=all(not x['candidate_in_complete_audit'] for x in prefixes),
        all_existing_earlier_prefixes_retain_March_parent=all(x['projected_March2_parent_present'] for x in prefixes),
        LP2_prebar_rule_holds=lp2_context['prebar_separated'] and lp2_context['prebar_high_below_foreign_line'],
        LP2_return_bar_is_actual_piercing_wick=lp2_context['LP2_geometry'] and lp2_context['return_wick_pierces_foreign_line'],
        later_own_quote_not_native_inflection=not later_quote_row['inflection_check'])
    report = dict(schema='bounded_April13_mirror_origin_review_v1', identity=entry,
        direct_author_status='unknown', author_status_scope='Exact price/date/wick; nearby November20 rejection is not transferred.',
        exact_journal_price_matches=exact_labels, nearby_author_records_not_transferred=nearby,
        later_comparative_author_rule=dict(source='author_reaction_priority_20261016/author_instruction.json',
            quote=followup['quote'], applicability='Two matching bars alone do not establish strong beginning of movement; the June/August label does not transfer to April.'),
        geometry=dict(origin=bar_record(origin+offset), later_contact=bar_record(second+offset),
            intervening_closed_cross=bar_record(audit['origin_evidence']['own_mirror_witness']['ordinary_close_cross']['index']),
            reaction_end=bar_record(audit['reaction_episodes'][0]['end_index']),
            price_gap=row['structure']['precise_mirror']['price_gap'], prior_ATR_gap=row['structure']['precise_mirror']['gap_atr'],
            precision_limit=0.02*min(atrs[origin], atrs[second]), numerical_authority='unchanged engineering mirror precision, not a new author tolerance'),
        current_saved_profile=row, current_selection_audit=audit,
        actual_LP2_pattern_scope=lp2_context,
        later_quote_separate_role=dict(price=later_quote_row['price'], bsu_time=later_quote_row['bsu_time'],
            inflection_check=later_quote_row['inflection_check'], basis_tags=later_quote_row['basis_tags'],
            selection_audit=later_quote_audit, full_PN_low_status=later_pn,
            implication='The December bar confirms the older April quote in the working profile, but its own price is not an independently admitted native inflection. Existing narrow LP1 observation prerequisites cannot simply be reused for this LP2 pair.'),
        strength_ownership=dict(origin_own_reactions=audit['origin_evidence']['own_reactions'],
            original_foundation_valid=audit['origin_evidence']['original_foundation_valid'],
            admitting_route='own_mirror_research_route',
            credited_reaction_origin_global_index=second+offset,
            credited_reaction_known_global_index=audit['reaction_episodes'][0]['best']['known_index'],
            April_profile_reaction_ATR=next(e['reaction_atr'] for e in row['structure']['events'] if e['index']==origin and e['kind']=='H'),
            April_own_inflection=False, later_confirmation_does_not_retroactively_prove_April_strong_turn=True),
        why_old_absent='Old window-only PN parent HighApr2/88560.1 classified Dec1–2 as LP2 and blocked LowDec2/86148.4. Full-history PN resolution suppresses that parent because its own wick was LP2 of preknown LowMar2/85007.7, releasing the December endpoint.',
        why_now_admitted='Current projection omits prewindow LowMar2 parent and its actual Apr12–13 LP2 role. The April High is consequently called ordinary and combines with the released December low; own-mirror admission then passes. The new zero-score Nov13/Jan14 observation does not cause this addition.',
        demonstrated_scope_difference='The current working-window April-origin ordinary contact coexists with a causal full-history LP2 event known after Apr13 close. Adding only that actual source event to the same exact-price profile removes April ordinary contact and own-mirror admission. This demonstrates differing event scopes under the configured projection policy, not by itself an author-method error.',
        configured_window_policy='historical_PN_context intentionally projects only retained parents inside the existing window; diagnostics outside_origins_not_added_as_local_vetoes is true. The observation consumer has broader full-event coverage, but native admission remains the accepted narrower policy.',
        author_negative_proved=False,
        automatic_selection_error_proved=False,
        interpretation_limit='Primary material permits a former false-breakout wick after NEW later confirmation, so the full LP2 event alone does not justify a permanent or immediate global origin veto. The present ordinary own-mirror route and a potential later-confirmed former-LP2 route need separate source-scoped semantics. Unknown remains unknown.',
        temporal=dict(current_observed_cutoff_ms=lineage['diagnostics']['closed_cutoff_ms'],
            constituent_mirror_known_ms=audit['origin_evidence']['own_mirror_witness']['known_at_ms'],
            full_graph_parent_known_ms=missing_event['origin_known_at_ms'],
            actual_April_LP2_known_ms=missing_event['known_at_ms'], earliest_actual_discovery_known=False,
            existing_prefix_results_path='existing_actual_prefixes.json'),
        concrete_remaining_criterion='Does the later opposite-side ordinary contact at Dec2/86148.4 independently validate the former Apr13 LP2 RETURN wick as a historical foundation at86099, despite no strong April own departure and no independently admitted native inflection at the later quote? Distinguish a mere price match from source-supported later confirmation before deciding whether either admission or strength should change.',
        next_bounded_plan_no_code_fix_claimed=[
            'Keep full PN resolution and native window policy unchanged for this review; do not restore the invalid Apr2 parent or infer an April author rejection.',
            'Carry the known full-history LP2 role as diagnostic provenance beside the existing working-window ordinary classification, with exact first/return/prebar identities.',
            'Evaluate a separately typed later-confirmed former-LP2 hypothesis against the primary later-confirmation scope. Existing LP1-only observation admission is narrower and does not authorize this extension.',
            'Separate historical association, independent foundation existence, origin reaction and December confirmation strength; do not retroactively attribute the December move to April.',
            'Only if that source-scoped distinction justifies a general native change, design the contact-mask/admission boundary and run full raw/selection plus exact-author regression checks. Preserve own-limit and March roles and avoid price/date exceptions.'
        ],
        conditional_first_automation={
            'if_author_confirms_later_mirror': 'First represent the actual former-LP2 return-wick role and later opposite confirmation as separate typed evidence. Use the answer scope to determine whether it authorizes foundation admission, working selection, or association only; never retroactively grant ordinary status or LP strength.',
            'if_author_rejects_as_local': 'First bind the exact rejected origin and stated reason, then evaluate the distinction between a later matching/confirming bar and a strong originating movement. Derive a general ranking/admission hypothesis only with preserved positive mirror controls; no blanket LP2, mirror, price-zone or zero-own-reaction ban.',
            'before_answer': 'No candidate, label, state, selection or threshold change; author status remains unknown.'},
        primary_sources=primary, checks=checks, all_checks_passed=all(checks.values()),
        candidate_changed=False, state_changed=False, author_labels_changed=False,
        native_full_replay_or_PN_graph_recomputed=False, detector_prices_or_dates_overridden=False)
    write('review.json', report)
    for candidate in [BASE/'candidate', OLD/'candidate']:
        for path in candidate.rglob('*.py'):
            INPUTS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    for path in [T/'level_causal_lineage_20261014/own_mirror_foundation.py', Path(__file__)]:
        INPUTS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    write('source_bindings.json', INPUTS)
    if not all(checks.values()):
        raise AssertionError([name for name, ok in checks.items() if not ok])
    print('April mirror review:', len(checks), 'checks passed; full-history LP2 scope difference reproduced; author status remains unknown.', flush=True)


if __name__ == '__main__':
    main()
