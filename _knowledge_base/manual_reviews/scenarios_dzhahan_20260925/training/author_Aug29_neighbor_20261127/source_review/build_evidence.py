"""Read-only dated source/geometry/profile review; no selector, discovery or PN calls."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'knowledge_bot').is_dir())
T = Path('_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training')
BASE = T / 'J0242_quality_20261125'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000
SOURCES = {}
CHECKS = {}


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def read(p):
    p = Path(p)
    SOURCES[p.as_posix()] = sha(p)
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def check(key, condition):
    CHECKS[key] = bool(condition)


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def write(name, obj):
    (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def row_for(rows, price):
    found = [(i, row) for i, row in enumerate(rows) if row.get('price') == price]
    assert len(found) == 1, (price, len(found))
    return found[0]


def normalize_event(event, offset, bars):
    """Known schema coordinates only; preserve raw event separately for auditability."""
    result = copy.deepcopy(event)
    for key in ('index', 'known_index', 'reaction_confirmed_index'):
        if type(result.get(key)) is int:
            result[key] += offset
    if isinstance(result.get('indices'), list):
        result['indices'] = [i + offset for i in result['indices']]
    index = result['index']
    result['actual_date_UTC'] = bars[index]['open_time'][:10]
    known = result.get('known_index')
    if type(known) is int:
        result['actual_known_at_ms'] = bars[known]['open_time_ms'] + DAY
        result['actual_known_at_UTC'] = utc(result['actual_known_at_ms'])
    reaction = result.get('reaction_confirmed_index')
    if type(reaction) is int:
        result['actual_profile_reaction_known_at_UTC'] = utc(bars[reaction]['open_time_ms'] + DAY)
    return result


def main():
    market = read(MARKET)
    bars = market['bars']
    manifest = read(BASE / 'manifest.json')
    pure_path = Path('knowledge_bot/scenario_author_piercing.py')
    SOURCES[pure_path.as_posix()] = sha(pure_path)
    spec = importlib.util.spec_from_file_location('review_existing_piercing', ROOT / pure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    piercing = module.classify_level_piercing
    check('market_exact_frozen_hash', SOURCES[MARKET.as_posix()] == '93a3205ca33754c421b1a9913f1fff542b9b8d204d46a863d2375334554d6a45')
    check('market_daily_cadence', all(bars[i]['open_time_ms'] - bars[i-1]['open_time_ms'] == DAY for i in range(1, len(bars))))

    author_specs = [
        ('new_comparison', 'author_Aug29_neighbor_20261127/author_reply.json', 'quote'),
        ('July_context_prior', 'post_PN_continuation_20261020/author_reply.json', 'verbatim'),
        ('historical_confirmations', 'btc_historical_confirmations_20261013/author_instruction.json', 'exact_text'),
        ('Aug29_origin_not_May19', 'author_origin_stop_20261014/author_instruction.json', 'exact_text'),
        ('close_rule', 'close_based_inflection_20261015/author_rule.json', 'clarification_quote'),
        ('LP_strength_and_entry_premise', 'author_touch_entry_quality_20261120/lp_entry_confirmation.json', 'verbatim'),
        ('LP_prebar_original', 'level_chop_context_20261014/author_instruction.json', 'verbatim'),
        ('LP_prebar_extended_scope', 'level_chop_context_20261014/author_followup.json', 'scope'),
    ]
    excerpts = []
    authors = {}
    for key, rel, field in author_specs:
        path = T / rel
        obj = read(path)
        authors[key] = obj
        excerpts.append(dict(id=key, path=path.as_posix(), sha256=SOURCES[path.as_posix()], json_pointer='/' + field,
                             excerpt=obj[field], verbatim=field != 'scope',
                             caveat='Stored verbatim text is corrupted; use only explicitly saved structured scope.' if field == 'scope' else None))
    for key, digest, start, end in [
        ('primary_origin_and_LP', '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce', 455, 491),
        ('primary_history_and_contacts', '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290', 57, 87),
        ('primary_confirmation_vs_limit_group', '70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777', 115, 145),
    ]:
        path = Path('knowledge/catalog/lectures') / digest / 'source_unit-0001.md'
        SOURCES[path.as_posix()] = sha(path)
        lines = (ROOT / path).read_text(encoding='utf-8').splitlines()
        excerpts.append(dict(id=key, path=path.as_posix(), sha256=SOURCES[path.as_posix()],
                             lines=[start, end], excerpt='\n'.join(lines[start-1:end]), verbatim=True))
    check('author_preferred_exact_origin', authors['new_comparison']['preferred'] == dict(price=107432.6, date='2025-08-29', wick='low'))
    prior_geometry = read(T / 'post_PN_continuation_20261020/geometry_review.json')
    check('prior_PN_geometry_same_market', prior_geometry['source_hashes'].get(MARKET.as_posix()) == SOURCES[MARKET.as_posix()])

    dates = ['2025-07-02', '2025-07-03', '2025-07-04', '2025-07-05', '2025-07-06', '2025-07-07', '2025-07-08',
             '2025-07-09', '2025-07-11', '2025-08-28', '2025-08-29', '2025-08-30', '2025-09-01', '2025-09-11',
             '2025-10-22', '2025-10-23', '2025-10-26']
    indices = {i for i, b in enumerate(bars) if b['open_time'][:10] in dates}
    geometry = []
    for index in sorted(indices):
        b = bars[index]
        item = dict(full_index=index, date_UTC=b['open_time'][:10], open_time_ms=b['open_time_ms'],
                    complete_OHLC_known_at_ms=b['open_time_ms'] + DAY,
                    complete_OHLC_known_at_UTC=utc(b['open_time_ms'] + DAY),
                    **{k: b[k] for k in ('open', 'high', 'low', 'close')}, relative_to={})
        for price in (107432.6, 108455.1):
            item['relative_to'][str(price)] = dict(
                open_minus_level=b['open'] - price, close_minus_level=b['close'] - price,
                low_minus_level=b['low'] - price, high_minus_level=b['high'] - price,
                body_entirely_above=min(b['open'], b['close']) > price,
                body_entirely_below=max(b['open'], b['close']) < price,
                lower_wick_piercing_existing_rule=piercing(price, b['low'], 'short'),
                upper_wick_piercing_existing_rule=piercing(price, b['high'], 'long'))
        geometry.append(item)
    july4, july3 = bars[255], bars[254]
    check('July4_LP_geometry_107432', july4['open'] > 107432.6 and july4['close'] > 107432.6 and
          piercing(107432.6, july4['low'], 'short')['breakout_confirmed'] and july3['low'] > 107432.6)
    check('July4_not_returned_one_bar_LP_108455', july4['close'] < 108455.1)
    check('July3_exact_touch_not_cross_108455', july3['low'] == 108455.1)
    check('July5_to_8_all_closes_above_107432', all(bars[i]['close'] > 107432.6 for i in range(256, 260)))
    check('July7_and_Oct23_nonpiercing_near_lows', bars[258]['low'] == 107449.6 and bars[366]['low'] == 107456.7)
    check('Aug29_origin_exact_low', bars[311]['open_time'][:10] == '2025-08-29' and bars[311]['low'] == 107432.6)
    check('Aug30_lower_wick_higher_close', bars[312]['low'] < bars[311]['low'] and bars[312]['close'] > bars[311]['close'])

    case_specs = [
        ('current', BASE / 'replays/current', T / 'author_88560_group_20261124/prefixes/current/preselection.json',
         T / 'author_88560_group_20261124/prefixes/current/selection_params.json'),
        ('2026-01-14', BASE / 'replays/2026-01-14', T / 'author_88560_group_20261124/prefixes/2026-01-14/preselection.json',
         T / 'author_88560_group_20261124/prefixes/2026-01-14/selection_params.json'),
        ('2025-12-17', BASE / 'december_selection/2025-12-17/trial', T / 'level_group_coverage_20261123/historical_availability/2025-12-17/preselection.json',
         T / 'channel_boundary_strength_20261123/experiments/candidate_own_compare/2025-12-17/selection_params.json'),
    ]
    results = []
    for label, folder, raw_path, params_path in case_specs:
        snap = read(folder / 'snapshot.json')
        selected = read(folder / 'selected_levels.json')
        audit = read(folder / 'selection_audit.json')
        verification = read(folder / 'verification.json')
        raw = read(raw_path)
        params = read(params_path)
        offset = params['working_offset']
        for name in ('snapshot.json', 'selected_levels.json', 'selection_audit.json', 'verification.json'):
            path = (folder / name).as_posix()
            check(label + ':BASE_manifest:' + name, manifest.get(path) == SOURCES[path])
        for path in (MARKET, raw_path, params_path):
            check(label + ':producer_input:' + path.name, verification['source_hashes'].get(path.as_posix()) == SOURCES[path.as_posix()])
        check(label + ':producer_verification_passed', verification['all_checks_passed'])
        check(label + ':snapshot_audit_exact', snap['selection_audit'] == audit)
        check(label + ':selected_exactly_kept_audit',
              {(x['price'], x['bsu_index']) for x in selected} ==
              {(x['price'], x['bsu_index']) for x in audit if x['decision'] == 'kept'})
        if label == '2025-12-17':
            check(label + ':snapshot_selected_exact', snap['levels'] == selected)
        else:
            provenance = snap['research_replay_provenance']
            check(label + ':snapshot_declares_display_subset_and_full_selected_source',
                  provenance['display_scope'] == 'prior snapshot subset; full fresh selected objects in selected_levels.json' and
                  provenance['complete_selected_objects'] == (folder / 'selected_levels.json').as_posix())
        cutoff = snap['as_of_ms']
        case = dict(case=label, snapshot=(folder / 'snapshot.json').as_posix(), raw_native_source=raw_path.as_posix(),
                    raw_local_to_full_index_offset=offset, as_of_ms=cutoff, as_of_UTC=utc(cutoff),
                    snapshot_display_level_count=len(snap['levels']), full_selected_level_count=len(selected),
                    final_selection_source=(folder / 'selected_levels.json').as_posix(), levels=[])
        for price, expected_index, expected_kind in [(107432.6, 311, 'L'), (108455.1, 254, 'L')]:
            ai, row = row_for(audit, price)
            ri, raw_row = row_for(raw, price)
            own = row['independent_strength']
            raw_profile = raw_row['structure']
            own_events = [normalize_event(e, 0, bars) for e in own['profile']['events'] if e['index'] in indices]
            native_events = [dict(raw_event=copy.deepcopy(e), normalized_full=normalize_event(e, offset, bars))
                             for e in raw_profile['events'] if e['index'] + offset in indices]
            check(f'{label}:{price}:exact_origin', row['bsu_index'] == expected_index and
                  raw_row['bsu_index'] + offset == expected_index and own['profile']['kind'] == expected_kind and
                  bars[expected_index]['low'] == price)
            for ei, e in enumerate(own_events + [x['normalized_full'] for x in native_events]):
                check(f'{label}:{price}:event{ei}:actual_time', e['time'][:10] == bars[e['index']]['open_time'][:10])
                check(f'{label}:{price}:event{ei}:known_closed', e['actual_known_at_ms'] <= cutoff)
                if type(e.get('reaction_confirmed_index')) is int:
                    check(f'{label}:{price}:event{ei}:profile_reaction_known_closed',
                          bars[e['reaction_confirmed_index']]['open_time_ms'] + DAY <= cutoff)
            touches = own['touch_entry_evidence']
            check(f'{label}:{price}:touch_evidence_no_numeric_weight', touches['ranking_weight'] is None and touches['not_connected_to_numeric_ranking'])
            selected_rows = [x for x in selected if x.get('price') == price]
            detail = dict(price=price, origin_full_index=expected_index, origin_kind=expected_kind,
                decision=row['decision'], reasons=row['reasons'], selected=bool(selected_rows),
                stronger_price=row.get('stronger_price'), gap_percent=row.get('gap_percent'),
                strength_score=row['strength_score'], ordinary_strength_before_current_leg=row.get('ordinary_strength_before_current_leg'),
                confirmed_inflection=row['confirmed_inflection'], own_current_leg_evidence=row.get('own_current_leg_evidence'),
                audit_reference=dict(path=(folder/'selection_audit.json').as_posix(), json_pointer=f'/{ai}'),
                raw_native_reference=dict(path=raw_path.as_posix(), json_pointer=f'/{ri}/structure',
                    stage='frozen native discovery preselection; not a fresh or final rejected-level native recalculation'),
                own_events=own_events, raw_native_events=native_events,
                own_touch_entry_evidence=touches, own_reaction_episodes=own['reaction_episodes'],
                selection_audit_reaction_episodes=row['reaction_episodes'],
                own_stopping_contexts=[x for x in own.get('stopping_contexts', []) if x.get('index') in indices],
                own_origin_strength_evidence=own['origin_strength_evidence'],
                own_mirror_pair=own['profile']['mirror_pair'], raw_native_mirror_pair=raw_profile['mirror_pair'],
                raw_native_inflection_check=raw_row.get('inflection_check'),
                postselection_native_profile_if_selected=selected_rows[0].get('structure') if selected_rows else None)
            if price == 107432.6:
                roles = {e['index']: e['role'] for e in own_events}
                native_roles = {e['normalized_full']['index']: e['normalized_full']['role'] for e in native_events}
                expected_roles = {255: 'false_breakout', 258: 'touch', 259: 'false_breakout', 311: 'touch', 366: 'touch'}
                check(label + ':dated_own_roles', all(roles.get(i) == role for i, role in expected_roles.items()))
                check(label + ':dated_native_roles', all(native_roles.get(i) == role for i, role in expected_roles.items()))
                check(label + ':July5_6_not_invented_contacts', not ({256, 257} & set(roles)))
                check(label + ':July4_LP_confirmation_saved', any(x['index'] == 255 for x in touches['LP_confirmations']))
                check(label + ':July7_Oct23_ordinary_saved', {258, 366}.issubset({x['index'] for x in touches['ordinary_contacts']}))
                proof = row['own_current_leg_evidence']
                check(label + ':late_proof_311_to_324', proof['index'] == 311 and proof['confirmation_index'] == 324 and
                      proof['closed_ordinary_departure_validation']['known_at_ms'] == bars[324]['open_time_ms'] + DAY and
                      proof['closed_ordinary_departure_validation']['known_at_ms'] <= cutoff)
                check(label + ':Aug29_final_selection_not_misreported', bool(selected_rows) == (label == 'current') and
                      (label == 'current' or (row['reasons'] == ['too_close_to_stronger_level'] and row['stronger_price'] == 108455.1)))
            case['levels'].append(detail)
        results.append(case)

    write('primary_excerpts.json', dict(schema='dated_author_and_primary_source_excerpts_v1', excerpts=excerpts))
    write('geometry.json', dict(schema='frozen_market_geometry_only_v1', market=MARKET.as_posix(), market_scope=market['scope'],
        close_clock='open_time_ms + 86400000; saved raw close_time_ms is not used', observations=geometry,
        prior_saved_PN_observations=[x for x in prior_geometry['observations'] if x['date_UTC'].startswith('2025-07')],
        prior_PN_not_recomputed=True, new_PN_calls=0,
        geometry_does_not_itself_prove_trend_stop_or_working_admission=True))
    write('events.json', dict(schema='frozen_own_native_dated_events_v1', cases=results,
        raw_native_is_preselection=True, no_new_level_calculation=True,
        clock_distinctions=['contact known_index', 'raw profile reaction_confirmed_index',
            'selection reaction best.known_index', 'own current leg confirmation_index / closed departure known_at_ms']))
    report = dict(schema='author_Aug29_neighbor_readonly_source_review_v1', all_checks_passed=all(CHECKS.values()),
        checks=CHECKS, scope='New author reply versus frozen OHLC and existing current/Jan14/Dec17trial own/native evidence only.',
        author_conclusion='Prefer Low29Aug2025 /107432.6 over Low3Jul2025 /108455.1 in this reviewed comparison.',
        author_facts=[
            dict(role='Aug29 stopped short trend', geometry='Exact Low107432.6. Aug30 Low107300 is lower, Close108780.7 exceeds Aug29 Close108355.3; strict close rule does not update lows.',
                 automatic='Confirmed inflection and current-leg proof311→324 persist in all3. Complete proof known after Sept11 close, Sept12 00UTC; not Aug29.'),
            dict(role='July7 bounce / July5–8 small accumulation', geometry='July5/6 lows107685.9/107762.6 stay above; July7 Low107449.6 is17 above; July8 Low107369.7 pierces62.9 while closing above. All4closes above107432.6.',
                 automatic='July7 touch in own/native; July5/6 no contacts; July8 LP. Existing July7 selection reaction episode258→262 is separate from raw profile reaction confirmed260. No new accumulation detector asserted.'),
            dict(role='July4 false breakout / workable entry premise', geometry='July3 Low108455.1 is wholly above107432.6. July4 O109540 C107947.4 above, Low107220.3 below212.3; existing0.03% piercing rule confirms break depth. Known July5 00UTC.',
                 automatic='LP-confirmation already saved separately from ordinary contacts in all3. Evidence schema has no numeric ranking weight. No trade fill, entry availability, profit or winrate proved.'),
            dict(role='Oct23 limit bar', geometry='Low107456.7 stays24.1 above107432.6; O107522.8 C110015 above. Its gap0.006626996348275131ATR is accepted by the saved native contact rule.',
                 automatic='Ordinary touch in own/native and own_touch_entry_evidence all3. Saved raw profile reaction1.9429198380923045ATR confirmed369 is not a final independent reaction episode. Own incoming_stop context exists; single bar is not automatically a new consecutive limit formation.'),
        ],
        prior_corrections_preserved=[
            '20Oct author rejected July7 as a separate stopped-pullback explanation, while preserving historical confirmation. New bounce wording supplies no explicit reversal of that distinction.',
            'Accumulation was after PNJuly2; it is directional/level context, not four ordinary contacts, not a newly numbered origin, and no duration/range threshold is supplied.',
            'May19 comparison remains specific to May19; no transfer to May27 or July3.',
            'Sept1 remains LP at107432.6, never ordinary origin credit.',
        ],
        neighbor_role_contrast=[
            'July3 Low108455.1 is exact touch at its own line, not a preceding crossing. July4 closes below108455.1, hence it is not the same returned LP as at107432.6.',
            'At108455.1 July6–7 is LP2; July7/July8 andOct23 own profile roles are chop. Aug29–30 is LP2 there, not proof of an Aug29 origin at108455.1.',
            'The neighbor has its own dated history and reactions; the author preference does not erase existence or authorize a permanent price blacklist.',
        ],
        engine_integration_boundary='Evidence already records the dated LP/contacts, but touch_entry_evidence ranking_weight=null and not_connected_to_numeric_ranking=true. No new ranking, weight, threshold or admission has been implemented here.',
        final_working_status=[dict(case=c['case'], levels=[{k:l[k] for k in ('price','decision','reasons','selected','stronger_price','strength_score')} for l in c['levels']]) for c in results],
        remaining='Jan14 and Dec17trial still reject107432.6 behind108455.1 despite preserved origin and confirmations. This evidence review does not fix historical selection or declare it PASS.',
        safety_scope=dict(candidate_edits=0, prior_stage_edits=0, selector_calls=0, discovery_calls=0, PN_calls=0, new_thresholds=0, author_questions=0),
        source_hashes=SOURCES.copy())
    report['source_hashes'][Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['artifact_hashes'] = {(HERE/name).relative_to(ROOT).as_posix(): hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                               for name in ('primary_excerpts.json', 'geometry.json', 'events.json')}
    check('source_inputs_unchanged_during_review', all(sha(Path(p)) == digest for p, digest in SOURCES.items()))
    report['checks'] = CHECKS
    report['all_checks_passed'] = all(CHECKS.values())
    write('report.json', report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(CHECKS),
                         failed=[k for k, v in CHECKS.items() if not v], source_hashes=len(SOURCES),
                         output=str(HERE / 'report.json')), ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
