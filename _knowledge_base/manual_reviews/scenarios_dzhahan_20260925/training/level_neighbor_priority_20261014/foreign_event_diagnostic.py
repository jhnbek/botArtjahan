"""Reproduce one foreign-LP suppression diagnostic without changing the engine.

The in-memory one-event replacement is an engineering counterfactual, not an
author rule or candidate promotion. Only the sibling JSON report is written.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace


OUT = Path(__file__).resolve().parent
TRAINING = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
Q = TRAINING / 'level_chop_context_20261014'
A = TRAINING / 'level_causal_lineage_20261014/confirmed_PN_experiment'
DAY = 86_400_000
PRICE = 117896.7
EVENT_DATE = '2025-09-18'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc(timestamp):
    return datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).isoformat()


def binding(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def primary(path, start, end, interpretation):
    lines = path.read_text(encoding='utf-8').splitlines()
    return {**binding(path), 'line_start': start, 'line_end': end,
            'context_read': '\n'.join(lines[start - 1:end]),
            'interpretation': interpretation}


def main():
    raw_path = TRAINING / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    q_snapshot_path = Q / 'candidate_experiment/snapshot.json'
    q_preselection_path = Q / 'candidate_experiment/preselection.json'
    a_snapshot_path = A / 'snapshot.json'
    a_preselection_path = A / 'preselection.json'
    source_paths = [raw_path, q_snapshot_path, q_preselection_path,
                    a_snapshot_path, a_preselection_path]
    before_sha = {str(p): sha(p) for p in source_paths}
    q_snapshot, a_snapshot = read(q_snapshot_path), read(a_snapshot_path)
    q_level = next(v for v in read(q_preselection_path) if v['price'] == PRICE)
    a_level = next(v for v in read(a_preselection_path) if v['price'] == PRICE)
    q_audit = next(v for v in q_snapshot['selection_audit'] if v['price'] == PRICE)
    a_audit = next(v for v in a_snapshot['selection_audit'] if v['price'] == PRICE)
    raw = read(raw_path)['bars']
    full_bars = [SimpleNamespace(
        open_time=v['open_time_ms'], open=v['open'], high=v['high'],
        low=v['low'], close=v['close'], volume=v['volume'])
        for v in raw if v['open_time_ms'] + DAY <= q_snapshot['as_of_ms']]

    # Preselection profiles use the discovery window; selection audit uses the
    # full source index frame. Align by the actual source timestamp, not a magic
    # offset inferred from an earlier report.
    profile = q_level['structure']
    own = next(v for v in profile['events']
               if v['kind'] == 'H' and v['price'] == PRICE)
    own_full_index = next(i for i, v in enumerate(full_bars)
                          if utc(v.open_time) == own['time'])
    offset = own_full_index - own['index']
    assert offset >= 0
    bars = full_bars[offset:]
    for event in profile['events']:
        assert utc(bars[event['index']].open_time) == event['time']

    sys.path[:0] = [str(Q), str(ROOT)]
    package = '_neighbor_foreign_event_Q'
    spec = importlib.util.spec_from_file_location(
        package, Q / 'candidate/__init__.py',
        submodule_search_locations=[str(Q / 'candidate')])
    module = importlib.util.module_from_spec(spec)
    sys.modules[package] = module
    spec.loader.exec_module(module)
    selector = importlib.import_module(package + '.engine.level_selection')
    discovery = importlib.import_module(package + '.engine.level_discovery')
    params = discovery.DiscoveryParams()

    def selected_event(events):
        matches = [v for v in events
                   if v['time'].startswith(EVENT_DATE) and v['kind'] == 'H']
        assert len(matches) == 1
        return matches[0]

    events = deepcopy(profile['events'])
    foreign = selected_event(events)
    restored = deepcopy(selected_event(a_level['structure']['events']))
    assert foreign['context_source'] == 'research_causally_retained_PN_subset'
    assert foreign['origin_price'] == 117374.5
    assert foreign['entry_context_only'] and not foreign['confirms_level']
    assert restored['confirms_level'] and not restored['entry_context_only']
    assert restored['index'] == foreign['index']
    assert restored['time'] == foreign['time']
    assert restored['price'] == foreign['price'] == bars[foreign['index']].high
    assert foreign['known_index'] == foreign['index']
    assert q_audit['origin_evidence']['confirmed_PN_research_route']
    own_known_full = q_audit['origin_evidence']['PN_route_known_index']
    assert own_known_full < offset + foreign['origin_known_index']

    def departures(candidate_events):
        contexts = selector.stopping_contexts(
            bars, PRICE, candidate_events, params, profile['chopping_runs'])
        return selector.ordinary_departures(
            bars, PRICE, candidate_events, params, contexts=contexts)

    baseline = departures(events)
    changed = [deepcopy(restored) if v is foreign else deepcopy(v) for v in events]
    changed_count = sum(before != after for before, after in zip(events, changed))
    assert changed_count == 1 and len(events) == len(changed)
    counterfactual = departures(changed)
    assert baseline == [] and len(counterfactual) == 1
    assert len(a_audit['reaction_episodes']) == 1
    actual_best = counterfactual[0]['best']
    a_best = a_audit['reaction_episodes'][0]['best']
    compared_metrics = ['kind', 'distance_atr', 'efficiency', 'quality',
                        'entry_gain_excluded_atr']
    assert all(actual_best[k] == a_best[k] for k in compared_metrics)
    assert actual_best['index'] + offset == a_best['index']
    assert actual_best['known_index'] + offset == a_best['known_index']

    primary_contexts = [primary(
        ROOT / 'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',
        35, 95,
        'Historical recurrence and additional ordinary touches strengthen a level; '
        'the later author exclusion overrides old positive LP wording.'), primary(
        ROOT / 'knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',
        455, 527,
        'A historical origin and subsequent confirmation are distinct. This does '
        'not establish a universal cross-level LP exception. Older LP strength '
        'wording is superseded by later author instructions.')]
    author_paths = [
        TRAINING / 'btc_historical_confirmations_20261013/author_instruction.json',
        Q / 'author_instruction.json', Q / 'author_followup.json',
        ROOT / '_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json',
        ROOT / 'AGENTS.md']
    code_paths = [Q / 'historical_protection.py', Q / 'pn_causal_lineage.py',
                  *sorted((Q / 'candidate').rglob('*.py')),
                  Path(__file__).resolve()]
    unchanged = all(sha(p) == before_sha[str(p)] for p in source_paths)
    assert unchanged
    result = {
        'schema': 'single_foreign_LP_event_counterfactual_v1',
        'scope': 'One BTC historical level diagnostic; no general rule change.',
        'status': 'causal_attribution_reproduced_not_promoted',
        'as_of_ms': q_snapshot['as_of_ms'],
        'as_of_UTC': utc(q_snapshot['as_of_ms']),
        'closed_source_bar_count': len(full_bars),
        'profile_bar_count': len(bars), 'profile_to_source_index_offset': offset,
        'level_price': PRICE, 'origin_date': q_audit['bsu_time'],
        'independent_PN_known_after_bar': utc(full_bars[own_known_full].open_time),
        'independent_PN_known_at_UTC': utc(full_bars[own_known_full].open_time + DAY),
        'baseline_selection': {k: q_audit[k] for k in
                               ['decision', 'reasons', 'strength_score']},
        'reference_A_selection': {k: a_audit[k] for k in
                                  ['decision', 'reasons', 'strength_score']},
        'reference_A_is_not_final_selected_level': True,
        'foreign_event': foreign, 'ordinary_event_from_reference_A': restored,
        'geometry': {
            'own_line_underreach': PRICE - restored['price'],
            'own_line_underreach_percent': (PRICE - restored['price']) / PRICE * 100,
            'foreign_line_piercing_percent': (restored['price'] - foreign['origin_price']) /
                                            foreign['origin_price'] * 100,
            'event_author_prior_ATR': foreign['atr'],
            'existing_merge_ATR_coefficient': 0.15,
            'existing_merge_radius': 0.15 * foreign['atr'],
            'merge_coefficient_is_engineering_not_author_threshold': True},
        'baseline_episodes': baseline,
        'one_event_counterfactual_episodes': counterfactual,
        'counterfactual_known_after_bar': utc(bars[actual_best['known_index']].open_time),
        'counterfactual_known_at_UTC': utc(bars[actual_best['known_index']].open_time + DAY),
        'causal_chain': [
            {'path': (Q / 'historical_protection.py').relative_to(ROOT).as_posix(),
             'lines': [126, 150], 'role': 'Emits a pierced wick of the foreign parent line.'},
            {'path': (Q / 'candidate/engine/level_discovery.py').relative_to(ROOT).as_posix(),
             'lines': [904, 907], 'role': 'Combines PN lineage exclusions with global context.'},
            {'path': (Q / 'candidate/engine/level_structure.py').relative_to(ROOT).as_posix(),
             'lines': [136, 178], 'role': 'Extends exclusion to the nearby candidate price and imports foreign LP role.'},
            {'path': (Q / 'candidate/engine/level_structure.py').relative_to(ROOT).as_posix(),
             'lines': [346, 356], 'role': 'Consumes that wick before own-line ordinary contact classification.'},
            {'path': (Q / 'candidate/engine/level_selection.py').relative_to(ROOT).as_posix(),
             'lines': [155, 217], 'role': 'No ordinary departure remains; unchanged function reproduces the loss.'}],
        'checks': {
            'single_event_changed': changed_count == 1,
            'all_other_events_unchanged': changed_count == 1,
            'baseline_matches_saved_Q_no_departure': baseline == q_audit['reaction_episodes'],
            'counterfactual_metrics_exactly_match_reference_A': True,
            'counterfactual_index_frame_matches_reference_A': True,
            'foreign_event_known_on_same_closed_bar_not_future_veto': True,
            'own_foundation_known_before_foreign_foundation': True,
            'input_artifacts_unchanged': unchanged},
        'interpretation': 'Foreign-line role transfer alone removes the only accepted '
                          'ordinary departure. It is not future-event leakage in this example.',
        'boundaries': [
            'Counterfactual is a deliberate in-memory restoration, not a new author label.',
            'Foreign LP at 117374.5 remains a valid separate observation.',
            'No general cross-level exemption is established by this diagnostic.',
            'No thresholds, score formula, spacing or engine files were changed.',
            'Restoring eligibility does not prove final selection or broader quality improvement.',
            'Author rejection of the Sep17 local origin is not automatically a ban '
            'on that bar confirming every other level.',
            'The old cross-level question concerning June30 was closed because '
            'the example was chop, not because a universal exemption was approved.'],
        'source_bindings': [binding(p) for p in source_paths],
        'author_and_scope_bindings': [binding(p) for p in author_paths],
        'primary_KB_contexts': primary_contexts,
        'code_bindings': [binding(p) for p in code_paths],
        'production_promoted': False, 'active_model_changed': False,
        'profitability_claim': False,
    }
    output = OUT / 'foreign_event_diagnostic.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                 allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'output': output.relative_to(ROOT).as_posix(),
                      'checks_passed': all(result['checks'].values()),
                      'baseline_episode_count': len(baseline),
                      'counterfactual_episode_count': len(counterfactual),
                      'production_promoted': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
