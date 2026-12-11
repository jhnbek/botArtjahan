"""Independent dated source/market/role review; no candidate changes or discovery."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE, T = OUT.parent, OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_90422_rejection_20261123'
CANDIDATE = BASE / 'candidate'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY, PRICE = 86_400_000, 88560.1
NAMED = (162, 393, 399, 409, 411, 457, 458)
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)


def read(path):
    bind(path)
    return json.loads(path.read_text('utf-8-sig'))


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def dated_events(profile, index, offset=0):
    result = []
    for event in profile['events']:
        indices = [j + offset for j in event.get('indices', [event['index']])]
        if index not in indices:
            continue
        row = {k: deepcopy(event[k]) for k in ('time', 'kind', 'price', 'role', 'confirms_level',
            'entry_context_only', 'context_source', 'origin_price', 'origin_time') if k in event}
        row.update(index=event['index'] + offset, indices=indices,
                   known_index=event['known_index'] + offset)
        result.append(row)
    return result


def citation(path, line_numbers, topic):
    bind(path)
    lines = path.read_text('utf-8').splitlines()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path), 'topic': topic,
            'primary_source_text_verified': True,
            'lines': [{'line': number, 'text': lines[number - 1]} for number in line_numbers]}


def main():
    market = read(MARKET)['bars']
    answer = read(STAGE / 'author_reply.json')
    preferences = read(STAGE / 'source_preferences_v46.json')
    current = read(BASE / 'public_result/snapshot.json')
    raw = read(BASE / 'public_result/preselection.json')
    audit = next(r for r in current['selection_audit'] if r['price'] == PRICE)
    native = next(r for r in raw if r['price'] == PRICE)['structure']
    own = audit['independent_strength']['profile']
    offset = current['formation_catalog']['local_window_offset']
    touch_evidence = audit['independent_strength']['touch_entry_evidence']
    date_rows = []
    for index in NAMED:
        bar, previous = market[index], market[index - 1]
        wick = 'high' if index in (162, 399) else 'low'
        date_rows.append({
            'index': index, 'date': bar['open_time'][:10], 'OHLC': {k: bar[k] for k in ('open', 'high', 'low', 'close')},
            'market_pointer': '/bars/' + str(index), 'wick': wick, 'wick_price': bar[wick],
            'wick_gap_percent_signed': (bar[wick] - PRICE) / PRICE * 100,
            'available_after_close_ms': bar['open_time_ms'] + DAY,
            'available_after_close_utc': iso(bar['open_time_ms'] + DAY),
            'previous_bar_date': previous['open_time'][:10],
            'previous_range_crosses_line': previous['low'] < PRICE < previous['high'],
            'current_range_crosses_line': bar['low'] < PRICE < bar['high'],
            'current_own_events': dated_events(own, index),
            'current_native_events': dated_events(native, index, offset),
            'in_ordinary_confirmation_ledger': any(index in e.get('indices', [e['index']]) for e in touch_evidence['ordinary_contacts']),
            'in_LP_confirmation_ledger': any(index in e.get('indices', [e['index']]) for e in touch_evidence['LP_confirmations']),
            'author_role': 'LP_strength_confirmation' if index in (409, 411) else 'named_group_confirmation',
            'December_year_inferred_from_surrounding_context': index in (409, 411),
            'typed_author_confirmation_does_not_rewrite_ordinary_geometry': index in (457, 458),
        })
    code_roots = [CANDIDATE, ROOT / 'knowledge_bot', T / 'level_chop_context_20261014', T / 'level_causal_lineage_20261014']
    code_before = {p.resolve(): sha(p) for folder in code_roots for p in folder.rglob('*.py')}
    for path in CANDIDATE.rglob('*.py'):
        bind(path)
    bind(Path(__file__))
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    name = '_author88560_source_review'
    spec = importlib.util.spec_from_file_location(name, CANDIDATE / '__init__.py', submodule_search_locations=[str(CANDIDATE)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name + '.engine.level_discovery')
    g = importlib.import_module(name + '.engine.level_structure')
    mirror = importlib.import_module(name + '.engine.independent_mirror_certificate')
    prefix_rows = []
    for date in ('2026-01-06', '2026-01-14'):
        folder = T / 'J0234_january_admission_20261124/prefixes' / date
        snapshot, config = read(folder / 'snapshot.json'), read(folder / 'selection_params.json')
        prefix_raw = read(folder / 'preselection.json')
        params = d.DiscoveryParams(**config['params'])
        before_params = deepcopy(params)
        bars = [d.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.)
                for b in market if b['open_time_ms'] + DAY <= snapshot['as_of_ms']]
        before_bars = deepcopy(bars)
        atrs = g.atr_series(bars, params.atr_period)
        planes = {}
        for label, sp in [('native', d.structure_params(params)), ('own', mirror.own_geometry_params(d.structure_params(params)))]:
            profile = g.level_profile(bars, PRICE, 162, 'H', sp, atrs)
            named_rows = {str(index): dated_events(profile, index) for index in NAMED}
            first = next((e for e in profile['events'] if e['index'] == 162 and e['kind'] == 'H' and e['confirms_level']), None)
            second = next((e for e in profile['events'] if e['index'] == 393 and e['kind'] == 'L' and e['confirms_level']), None)
            pair_ok = bool(first and second and any(g.piercing(PRICE, bars[j].close, 'long') for j in range(163, 394)))
            planes[label] = {
                'named_bar_events': named_rows, 'selected_profile_mirror_pair': profile['mirror_pair'],
                'profile_qualified_index': profile['qualified_index'],
                'author_pair_indices': [162, 393],
                'author_pair_ordinary_two_sided_geometry': pair_ok,
                'author_pair_precision_condition': bool(first and second and abs(first['price'] - second['price'])
                    <= sp.mirror_pair_precision_atr * min(first['atr'], second['atr'])),
                'author_pair_available_after_19Nov_close_only_if_both_own_contacts_retained': iso(market[393]['open_time_ms'] + DAY),
                'pair_time_is_geometry_lower_bound_not_native_admission': True,
            }
        prefix_rows.append({
            'date': date, 'as_of_ms': snapshot['as_of_ms'], 'closed_D1_count': len(bars),
            'working_window_offset': config['working_offset'],
            'raw_exact_88560_origin_exists': any(r['price'] == PRICE for r in prefix_raw),
            'planes': planes, 'input_unchanged': bars == before_bars and params == before_params,
            'future_Jan22_23_excluded_from_bars_and_profile': len(bars) <= 457 and all(
                planes[p]['named_bar_events'][str(index)] == [] for p in planes for index in (457, 458)),
            'scope': 'Two fixed-price profiles using saved native params and existing own_geometry_params; not a discovery/PN/selector rerun.',
        })
    foundations_path = T / 'mirror_native_integration_20261023/author_independent_foundations.json'
    foundations = read(foundations_path)
    touch_source = read(T / 'author_touch_entry_quality_20261120/author_answers.json')
    LP_source = read(T / 'author_touch_entry_quality_20261120/lp_entry_confirmation.json')
    KB = [
        citation(ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
                 [79, 87, 535, 681, 689], 'Additional touches and LP reinforce a level; a former LP tail can later receive independent same-price contacts.'),
        citation(ROOT / 'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md',
                 [41, 57, 85], 'Two-sided mirror contacts can form a level without a separately strong first bar.'),
        citation(ROOT / 'knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md',
                 [663, 677], 'Two same-price hits establish a limit structure; additional contacts strengthen it.'),
    ]
    by_index = {r['index']: r for r in date_rows}
    def role(index):
        return by_index[index]['current_own_events'][0]['role']
    imported = []
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename:
            path = Path(filename).resolve()
            if path in code_before:
                imported.append(path)
                bind(path)
    author_observations = {r['index']: r for r in answer['observations']}
    checks = {
        'all_seven_author_dates_bound_to_actual_OHLC': set(author_observations) == set(NAMED)
            and all(author_observations[i]['OHLC'] == by_index[i]['OHLC'] for i in NAMED),
        'all_author_close_clocks_match_D1_close': all(author_observations[i]['available_after_close_ms']
            == by_index[i]['available_after_close_ms'] for i in NAMED),
        'current_own_native_named_roles_match': all(r['current_own_events'] == r['current_native_events'] for r in date_rows),
        'April_and_November_actual_contact_roles': [role(i) for i in (162, 393, 399)] == ['touch', 'touch', 'near_touch'],
        'December_false_breakouts_preserved_in_both_planes': all(role(i) == 'false_breakout'
            and by_index[i]['in_LP_confirmation_ledger'] and not by_index[i]['in_ordinary_confirmation_ledger'] for i in (409, 411)),
        'December_LP_prebars_do_not_cross_level': all(not by_index[i]['previous_range_crosses_line'] for i in (409, 411)),
        'January_confirmations_keep_raw_chop_roles': all(role(i) == 'chop'
            and not by_index[i]['in_ordinary_confirmation_ledger'] and not by_index[i]['in_LP_confirmation_ledger'] for i in (457, 458)),
        'January_piercings_are_not_sub003percent_luft': all(-by_index[i]['wick_gap_percent_signed'] > 0.03 for i in (457, 458)),
        'January_chop_has_preceding_line_passage': all(by_index[i]['previous_range_crosses_line'] for i in (457, 458)),
        'future_Jan22_23_not_used_in_either_closed_prefix': all(r['future_Jan22_23_excluded_from_bars_and_profile'] for r in prefix_rows),
        'January_own_pair_exists_but_primary_mirror_field_differs': all(r['planes']['own']['author_pair_ordinary_two_sided_geometry']
            and r['planes']['own']['author_pair_precision_condition'] and r['planes']['own']['selected_profile_mirror_pair'] != [162, 393] for r in prefix_rows),
        'January_native_masks_named_April_and_November_pair': all(not r['planes']['native']['author_pair_ordinary_two_sided_geometry'] for r in prefix_rows),
        'current_primary_precise_mirror_is_author_pair': own['precise_mirror']['indices'] == [162, 393],
        'LP_ledger_does_not_claim_numeric_weight_or_profitable_trades': touch_evidence['ranking_weight'] is None
            and touch_evidence['profitable_trade_count'] is None and touch_evidence['ordinary_reaction_credit_added'] is False,
        'no_input_or_imported_source_mutation': all(r['input_unchanged'] for r in prefix_rows) and all(sha(p) == code_before[p] for p in imported),
        'all_bound_sources_unchanged': all(sha(ROOT / path) == value for path, value in HASHES.items()),
    }
    report = {
        'schema': 'author88560_seven_bar_independent_source_role_review_v1',
        'author_source': {'id': answer['id'], 'path': (STAGE / 'author_reply.json').relative_to(ROOT).as_posix(),
                          'sha256': sha(STAGE / 'author_reply.json'), 'verbatim': answer['verbatim']},
        'preferences_binding_only': {'path': (STAGE / 'source_preferences_v46.json').relative_to(ROOT).as_posix(),
                                     'sha256': sha(STAGE / 'source_preferences_v46.json')},
        'subject_price': PRICE, 'dates': date_rows, 'January_closed_prefixes': prefix_rows,
        'current_strength_ledger': touch_evidence,
        'primary_KB': KB,
        'explicit_independent_foundation_author_source': {'path': foundations_path.relative_to(ROOT).as_posix(),
            'sha256': sha(foundations_path), 'id': foundations['id'], 'quote': foundations['quote'], 'interpretation': foundations['interpretation']},
        'previous_author_touch_reply_source': {'path': (T / 'author_touch_entry_quality_20261120/author_answers.json').relative_to(ROOT).as_posix(), 'source': touch_source},
        'previous_author_LP_reply_source': {'path': (T / 'author_touch_entry_quality_20261120/lp_entry_confirmation.json').relative_to(ROOT).as_posix(), 'source': LP_source},
        'semantic_findings': [
            'April2/Nov19/Nov25 already align with current own/native ordinary contact roles. April2 high and Nov19 low form the precise opposite-side pair.',
            'Dec5 and Dec7 are genuine own false breakouts with separated prebars. They already appear in LP-strength evidence, not ordinary exact/near contacts. Their numeric contribution is not implemented by this ledger.',
            'The newly named Jan22/23 confirmations are raw own/native chop after prior passages, with penetrations0.11043348% and0.06786352%. Preserve these roles and store author reinforcement separately; do not relabel as ordinary contacts or new LP patterns.',
            'Jan22/23 become closed only Jan23/24. They cannot justify either saved Jan6 or Jan14 admission.',
            'In January native geometry, April2 is a foreign PN LP2 and Nov19 is foreign PN chop. Independent own geometry retains both physical ordinary contacts. Its first mirror field is older[26,154], while the explicitly reviewed pair is[162,393]; inspect the dated pair rather than relying on the first mirror field.',
            'Primary KB distinguishes an initial LP tail from a price independently supported later. This supports investigating a dated, later foundation without erasing the old LP role; no universal recovery rule/threshold/mandatory BSU or score bonus is supplied by this review.',
        ],
        'checks': checks, 'all_checks_passed': all(checks.values()),
        'all_author_semantics_implemented_claimed': False,
        'unresolved_consumer_scopes': ['native historical seed admission for independently reinforced old wick',
            'typed author Jan22/23 reinforcement separate from raw chop', 'LP-quality numeric consumer remains outside this audit'],
        'fixed_profile_calls': 4, 'discovery_runs': 0, 'PN_resolver_runs': 0, 'population_selector_runs': 0,
        'runtime_candidate_or_model_changes': False, 'source_hashes': dict(sorted(HASHES.items())),
    }
    destination = OUT / 'report.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps({'report': str(destination), 'checks': checks}, ensure_ascii=False))
    if not report['all_checks_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
