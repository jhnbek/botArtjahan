"""Bounded channel-coordinate sensitivity, not a detector or price-rule change.

Run this file with Python. Writes only diagnostic.json next to this script.
Uses five saved profiles and actual closed OHLC; never runs discovery or PN graph.
Synthetic coordinates retain the original contact/role evidence deliberately.
They isolate a feature's sensitivity and are not new admissible price origins.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE = T / 'mirror_availability_20261016'
PRIOR = T / 'unlabelled_origin_review_20261016/winter_pair/review.json'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86400000
PAIR = (90589.8, 90599.9)
PROFILE_PRICES = (86148.4, 86252.6, 91254.5, *PAIR)
bindings = {}


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def source(path, first, last, scope):
    lines = bind(path).read_text(encoding='utf-8').splitlines()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': bindings[path.relative_to(ROOT).as_posix()],
            'lines': [first, last], 'text': '\n'.join(lines[first - 1:last]), 'scope': scope}


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    prior = read(PRIOR)
    rows = {x['price']: x for x in read(BASE / 'result/preselection.json')}
    snapshot = read(BASE / 'result/snapshot.json')
    audits = {x['price']: x for x in snapshot['selection_audit']}
    market = read(RAW)['bars']
    closed = [x for x in market if x['open_time_ms'] + DAY <= snapshot['as_of_ms']]
    offset = audits[PAIR[0]]['bsu_index'] - rows[PAIR[0]]['bsu_index']
    bars = [SimpleNamespace(open_time=x['open_time_ms'], open=x['open'], high=x['high'],
                            low=x['low'], close=x['close']) for x in closed[offset:]]
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
    candidate = BASE / 'candidate'
    name = '_winter_channel_stability'
    spec = importlib.util.spec_from_file_location(name, candidate / '__init__.py', submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    geometry = importlib.import_module(name + '.engine.level_structure')
    params = geometry.StructureParams()
    atrs = geometry.atr_series(bars, params.atr_period)
    for path in [candidate / '__init__.py', candidate / 'author_scale.py', candidate / 'pn.py',
                 T / 'level_chop_context_20261014/chop_context.py']:
        bind(path)
    checks = []

    def check(name, condition):
        checks.append({'name': name, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(name)

    check('accepted_pair_matches_prior_review', all(next(x for x in prior['records'] if x['price'] == p)['current_selection'] == audits[p] for p in PAIR))
    check('local_to_global_offset_unchanged', offset == 152)
    template = [deepcopy(rows[p]['structure']) for p in PROFILE_PRICES]
    for profile in template:
        profile['review_identity'] = profile['price']
        profile['strength_score'] -= min(2, len(profile['channels']))
        profile['channels'] = []
    episode = rows[90599.9]['structure']['channels'][0]
    start, end, lower = episode['start_index'], episode['end_index'], episode['lower']
    episode_bars = bars[start:end + 1]

    def probe(origin_price, coordinate):
        profiles = deepcopy(template)
        for p in profiles:
            if p['review_identity'] == origin_price:
                p['price'] = coordinate
        geometry.attach_channels(bars, profiles, params, atrs)
        pair = [p for p in profiles if p['review_identity'] in PAIR]
        ordered = sorted(pair, key=geometry.profile_priority)
        target = next(p for p in pair if p['review_identity'] == origin_price)
        inside = sum(lower <= b.close <= coordinate for b in episode_bars)
        channels = [{k: c[k] for k in ('lower', 'upper', 'start_index', 'end_index', 'score', 'close_inside_ratio')}
                    for c in target['channels']]
        return {'original_identity_price': origin_price, 'synthetic_upper_coordinate': coordinate,
                'delta_price_units': coordinate - origin_price,
                'fixed_window_inside_count': inside, 'fixed_window_bar_count': len(episode_bars),
                'fixed_window_inside_ratio': inside / len(episode_bars),
                'fixed_window_meets_existing_inside_rule': inside / len(episode_bars) >= params.channel_min_inside,
                'channel_bonus': min(2, len(target['channels'])), 'attached_channels': channels,
                'pair_channel_bonuses': {str(p['review_identity']): min(2, len(p['channels'])) for p in pair},
                'pair_structural_scores': {str(p['review_identity']): p['strength_score'] for p in pair},
                'representative_identity_in_fixed_evidence_control': ordered[0]['review_identity']}

    baseline = [probe(p, p) for p in PAIR]
    check('bounded_baseline_matches_existing_channel_and_choice', all(x['representative_identity_in_fixed_evidence_control'] == 90599.9 for x in baseline)
          and baseline[0]['channel_bonus'] == 0 and baseline[1]['channel_bonus'] == 1)
    probes = [probe(p, round(p + units / 10, 1)) for p in PAIR for units in range(-100, 101)]
    critical = sorted({b.close for b in episode_bars if PAIR[0] - 10 <= b.close <= PAIR[1] + 10})
    check('one_observed_close_in_entire_probe_bracket', critical == [90598.0])
    boundary_probes = [probe(p, price) for p in PAIR for price in
                       (math.nextafter(90598.0, -math.inf), 90598.0, math.nextafter(90598.0, math.inf))]
    check('inclusive_boundary_is_actual_Close_90598', all(x['fixed_window_inside_count'] == (18 if x['synthetic_upper_coordinate'] >= 90598 else 17) for x in probes + boundary_probes))
    check('feature_flip_confirmed_at_existing_060_only', all(x['channel_bonus'] == int(x['synthetic_upper_coordinate'] >= 90598) for x in probes + boundary_probes))
    check('all_402_grid_controls_keep_decisive_mapping', all(x['representative_identity_in_fixed_evidence_control'] ==
          (x['original_identity_price'] if x['channel_bonus'] else (90599.9 if x['original_identity_price'] == 90589.8 else 90589.8)) for x in probes))

    segments = []
    for p in PAIR:
        last = None
        for x in [x for x in probes if x['original_identity_price'] == p]:
            signature = (x['fixed_window_inside_count'], x['channel_bonus'], x['representative_identity_in_fixed_evidence_control'])
            if last is None or signature != last:
                segments.append({'origin_identity': p, 'grid_min_coordinate': x['synthetic_upper_coordinate'],
                    'grid_max_coordinate': x['synthetic_upper_coordinate'], 'inside_count': signature[0],
                    'channel_bonus': signature[1], 'control_representative_identity': signature[2]})
            else:
                segments[-1]['grid_max_coordinate'] = x['synthetic_upper_coordinate']
            last = signature
    flips = []
    for p in PAIR:
        changed = [x for x in probes if x['original_identity_price'] == p and x['representative_identity_in_fixed_evidence_control'] != 90599.9]
        first = min(changed, key=lambda x: abs(x['delta_price_units']))
        flips.append({'origin_identity': p, 'smallest_observed_grid_change': first['delta_price_units'],
                      'resulting_coordinate': first['synthetic_upper_coordinate'],
                      'change_percent_of_original_price': 100 * first['delta_price_units'] / p,
                      'change_in_origin_ATR': first['delta_price_units'] / rows[p]['structure']['atr_at_bsu']})

    own = []
    for p in PAIR:
        profile, audit = rows[p]['structure'], audits[p]
        local, global_index = profile['bsu_index'], audit['bsu_index']
        b = bars[local]
        contact = next(e for e in profile['events'] if e['index'] == local and e['kind'] == profile['kind'])
        stop = next(e for e in audit['stopping_contacts'] if e['index'] == global_index and e['kind'] == profile['kind'])
        evidence = audit['origin_evidence']
        body = abs(b.close - b.open) / atrs[local]
        check(str(p) + '_body_recomputed_from_exact_OHLC_and_ATR', abs(body - evidence['bsu_body_atr']) < 1e-12)
        check(str(p) + '_own_body_not_credited_as_price_origin', not any(e['index'] == global_index for e in evidence['body_strength_evidence']))
        own.append({'price': p, 'global_index': global_index, 'date_UTC': profile['bsu_time'], 'kind': profile['kind'],
                    'OHLC': {k: getattr(b, k) for k in ('open', 'high', 'low', 'close')},
                    'bar_available_after_close_UTC': utc(b.open_time + DAY),
                    'author_prior_closed_ATR': atrs[local], 'body_price_units': abs(b.close - b.open),
                    'body_ATR': body, 'range_ATR': (b.high - b.low) / atrs[local],
                    'own_stopping_context': stop,
                    'raw_profile_departure_ATR': contact['reaction_atr'],
                    'raw_profile_departure_confirmation_global_index': None if contact['reaction_confirmed_index'] is None else contact['reaction_confirmed_index'] + offset,
                    'raw_profile_departure_confirmation_closed_at_UTC': None if contact['reaction_confirmed_index'] is None else utc(bars[contact['reaction_confirmed_index']].open_time + DAY),
                    'own_working_reactions': evidence['own_reactions'], 'original_foundation_valid': evidence['original_foundation_valid'],
                    'confirmed_inflection': audit['confirmed_inflection'], 'own_mirror_research_route': evidence['own_mirror_research_route'],
                    'clean_limit_group': profile['clean_limit_group'], 'dense_group': evidence['dense_group'],
                    'reinforced_round_origin': profile['reinforced_round_origin'],
                    'exact_contact_count': profile['exact_price_contact_count'], 'precise_contact_count': profile['precise_contact_count'],
                    'credited_body_strength_evidence': evidence['body_strength_evidence'],
                    'working_score': audit['strength_score'], 'interaction_chop_fraction': audit['interaction_chopping']['fraction']})
    check('neither_exact_origin_has_independent_working_stop_or_turn', all(x['own_stopping_context']['basis'] is None and x['own_working_reactions'] == [] and not x['confirmed_inflection'] and not x['original_foundation_valid'] for x in own))
    check('Jan4_larger_body_and_raw_departure_are_observed_differences', own[1]['body_ATR'] > own[0]['body_ATR'] and own[1]['raw_profile_departure_ATR'] > own[0]['raw_profile_departure_ATR'])

    primary = [source(ROOT / 'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md', 455, 527,
                      'Meaningful historical origin and later confirming contacts have separate roles; not a universal earliest-bar preference.'),
               source(ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md', 35, 95,
                      'Close opposite contacts, history and later contacts can strengthen a level; no choice of these exact winter origins or numeric channel occupancy rule.'),
               source(T / 'author_reaction_priority_20261016/author_instruction.json', 1, 38,
                      'Exact June/August comparison; does not establish a winter label or a new body/ATR/score threshold.')]
    code = [source(candidate / 'engine/level_structure.py', 709, 810, 'Actual unchanged profile ordering and channel construction/deduplication/+1 feature.'),
            source(candidate / 'engine/level_evidence_strength.py', 145, 227, 'Own admissibility, later reaction body credit and conditional own-origin body credit.'),
            source(candidate / 'engine/level_selection.py', 499, 541, 'Actual same-area representative and independent-current-leg exception.')]
    bind(Path(__file__))
    check('read_inputs_and_candidate_code_unchanged', all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest for p, digest in bindings.items()))
    marginal = next((i + offset, b) for i, b in enumerate(bars) if start <= i <= end and b.close == 90598.0)
    report = {'schema': 'winter_channel_coordinate_stability_diagnostic_v1',
        'reproduce': 'python ' + Path(__file__).relative_to(ROOT).as_posix(),
        'all_checks_passed': all(c['passed'] for c in checks), 'checks': checks,
        'method': {'kind': 'fixed-evidence coordinate sensitivity', 'profile_count': 5, 'profile_prices': PROFILE_PRICES,
            'changed_only_in_memory': 'price coordinate of one competing profile; original contact/role evidence and all other profile fields retained',
            'grid': {'deltas_price_units': [-10.0, 10.0], 'step_price_units': 0.1, 'count_per_origin': 201, 'total_grid_probes': len(probes)},
            'grid_authority': 'Review sampling bracket only, not an exchange tick, accepted quote tolerance or proposed detector threshold.',
            'existing_channel_min_inside': params.channel_min_inside, 'existing_formula_unchanged': True,
            'discovery_run': False, 'PN_graph_recomputed': False,
            'counterfactual_limit': 'Synthetic coordinates are not exact observed wick origins. Fixed contacts and exact votes isolate the channel feature; controls do not prove full-engine outcomes for altered prices.'},
        'channel_window': {'start_global_index': start + offset, 'end_global_index': end + offset,
            'start_UTC': utc(bars[start].open_time), 'end_UTC': utc(bars[end].open_time), 'lower': lower,
            'new_channel_is_before_Jan4_origin': end < rows[90599.9]['bsu_index']},
        'critical_boundary': {'coordinate': 90598.0, 'inclusive': True, 'source_bar_global_index': marginal[0],
            'source_bar_date_UTC': utc(marginal[1].open_time), 'source_Close': marginal[1].close,
            'below_count': 17, 'at_or_above_count': 18, 'out_of': 30,
            'distance_from_actual_Dec13_quote': 8.2, 'distance_down_from_actual_Jan4_quote': 1.9,
            'Jan4_bonus_loss_requires_strictly_below_boundary': True,
            'only_close_breakpoint_in_sampled_coordinate_bracket': True},
        'segments_on_01_grid': segments, 'smallest_control_flips_on_grid': flips,
        'baseline_probes': baseline, 'nextafter_boundary_probes': boundary_probes, 'grid_probes': probes,
        'own_origin_features': own,
        'interpretation': {'confirmed_mechanism': 'Within the fixed-evidence controls, changing one inside-close vote switches the channel feature. Global channel deduplication can transfer its +1 from Jan4 to Dec13. Without either channel bonus, the existing profile priority reaches the earlier Dec13 origin tie-break.',
            'own_feature_answer': 'There are real own-bar differences: Jan4 has the larger body and larger raw later departure, while Dec13 has an upper tail and a small down body. Neither has a confirmed own working stopping basis/reaction, clean/dense holding group or inflection in the accepted evidence. A stronger independent own beginning has not been established for either exact origin.',
            'strength_ownership': 'Both working profiles credit the same Jan21 ordinary reaction/body after Jan25 close. The own BSU body is recorded but not awarded price_origin body credit. Jan4 raw departure reaches its profile criterion only after Jan13 close; that does not change its own working stopping basis from null.',
            'source_limit': 'Primary contexts do not justify choosing Jan4 from body size alone, choosing Dec13 solely because it is earlier, or changing0.60/adding a new robustness margin from this example. Unknown remains neither approval nor rejection.',
            'author_status': {'90589.8': 'unknown', '90599.9': 'unknown'}, 'confirmed_method_bug': None,
            'comparison_question_prepared_not_sent': 'If this pair is later reviewed, distinguish the meaningful origin from later mirror confirmation: which exact bar should remain and what event makes that origin stronger? Do not ask the author to select a numeric channel threshold.'},
        'primary_sources': primary, 'code_evidence': code, 'source_hashes': bindings,
        'changes': {'candidate': False, 'runtime': False, 'formula_or_threshold': False, 'preferences': False,
                    'labels': False, 'root_state_or_handoff': False, 'old_reports': False},
        'production_promotion_allowed': False}
    (OUT / 'diagnostic.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks), 'grid_probes': len(probes),
                      'boundary_probes': len(boundary_probes), 'segments': segments}, ensure_ascii=False))


if __name__ == '__main__':
    main()
