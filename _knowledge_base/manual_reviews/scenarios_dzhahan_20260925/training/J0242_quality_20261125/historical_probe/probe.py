"""Direct current consumer on frozen Dec17/Dec25 inputs; no discovery/selection."""
import hashlib
import importlib
import importlib.util
import json
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
T = STAGE.parent
ROOT = T.parents[3]
DAY = 86_400_000
EARLY = frozenset(('no_confirmed_structural_basis', 'explicit_user_rejection',
                  'no_fast_strong_reaction', 'weak_price_origin',
                  'insufficient_clean_confirmations', 'unresolved_chop'))
SOURCES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    SOURCES[path.relative_to(ROOT).as_posix()] = sha(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    SOURCES[Path(__file__).relative_to(ROOT).as_posix()] = sha(Path(__file__))
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                    str(T / 'level_causal_lineage_20261014')]
    package = '_J0242_frozen_direct_consumer'
    candidate = STAGE / 'candidate'
    spec = importlib.util.spec_from_file_location(package, candidate / '__init__.py',
                                                  submodule_search_locations=[str(candidate)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[package] = module
    spec.loader.exec_module(module)
    review = importlib.import_module(package + '.engine.side_channel_quality').review_side_channel_quality
    channel_details = importlib.import_module(package + '.engine.channel_stop_quality').channel_review_details
    # Bind the tested code, but never call any producer or full selector.
    code_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in candidate.rglob('*.py')}
    market_path = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    market = read(market_path)['bars']
    results = []
    for date in ('2025-12-17', '2025-12-25'):
        gate_path = T / f'level_group_coverage_20261123/selected_source_review/J0242_{date}.json'
        gate = read(gate_path)
        snapshot_paths = [ROOT / p for p in gate['source_hashes']
                          if p.endswith('/snapshot.json') and '/historical_availability/' in p]
        assert len(snapshot_paths) == 1
        snapshot_path = snapshot_paths[0]
        snapshot = read(snapshot_path)
        folder = snapshot_path.parent
        verification = read(folder / 'verification.json')
        raw = read(folder / 'preselection.json')
        cutoff = snapshot['as_of_ms']
        bars = [SimpleNamespace(open_time=b['open_time_ms'], open=b['open'], high=b['high'],
                                low=b['low'], close=b['close'], volume=0.)
                for b in market if b['open_time_ms'] + DAY <= cutoff]
        records = {d['price']: d for d in snapshot['selection_audit']}
        levels = {r['price']: SimpleNamespace(**r) for r in raw}
        profiles = {r['price']: r['structure'] for r in raw}
        eligible = frozenset(price for price, d in records.items()
                             if not EARLY.intersection(d.get('reasons', [])))
        views, base_scores, score_sources = {}, {}, {}
        for price, d in records.items():
            ordinary_key = next((k for k in ('ordinary_strength_before_current_leg',
                                             'ordinary_strength_before_channel_role') if k in d),
                                'native_admission_strength_score')
            if 'channel_standalone_stop_quality' in d:
                view = d['channel_standalone_stop_quality']
                source = 'channel_standalone_stop_quality/native_admission_score'
                # This stored consumer already starts from pre-role ordinary score.
                assert view['original_native_admission_score'] == d[ordinary_key]
            else:
                view = dict(reaction_episodes=d['reaction_episodes'],
                            filtered_origin_evidence=d['origin_evidence'],
                            stopping_contacts=d['stopping_contacts'],
                            native_admission_score=d[ordinary_key])
                source = ordinary_key
            views[price] = channel_details(d, view)
            if price in eligible:
                base_scores[price] = view['native_admission_score']
                score_sources[price] = source
        channels = [c for p in profiles.values() for c in p.get('channels', [])]
        input_before = digest([raw, snapshot])

        def call(price, details=None, chosen_channels=None, chosen_bars=None):
            return review(bars if chosen_bars is None else chosen_bars,
                          levels[price], profiles[price], views[price] if details is None else details,
                          channels=channels if chosen_channels is None else chosen_channels,
                          records=records, profiles=profiles, base_scores=base_scores,
                          eligible_prices=eligible)

        price = 115749.
        result = call(price)
        episode = views[price]['reaction_episodes'][0]
        real_same_bar = call(111500.)
        # Controlled interface counterexamples. They are never claimed to be OHLC episodes.
        synthetic_same = deepcopy(views[price])
        e = synthetic_same['reaction_episodes'][0]
        e['end_index'] = e['index']
        e['best']['known_index'] = e['index']
        e['best'].pop('reaction_end_index', None)
        synthetic_same_result = call(price, synthetic_same)
        synthetic_future = deepcopy(views[price])
        synthetic_future['reaction_episodes'][0]['best']['known_index'] = len(bars)
        synthetic_future_result = call(price, synthetic_future)
        # Original complete episode cannot be consumed before its recorded availability.
        incomplete_bars_result = call(price, chosen_bars=bars[:episode['best']['known_index']])
        checks = {
            'frozen_gate_inputs_valid': gate['all_input_checks_passed'],
            'gate_snapshot_hash_valid': sha(snapshot_path) == gate['source_hashes'][snapshot_path.relative_to(ROOT).as_posix()],
            'gate_market_hash_valid': sha(market_path) == gate['source_hashes'][market_path.relative_to(ROOT).as_posix()],
            'gate_verification_hash_valid': sha(folder / 'verification.json') == gate['source_hashes'][(folder / 'verification.json').relative_to(ROOT).as_posix()],
            'closed_bar_count_matches': len(bars) == snapshot['closed_D1_count'] == verification['input_closed_count'],
            'cutoff_matches_gate': cutoff == gate['snapshot_as_of_ms'] == verification['as_of_ms'],
            'raw_audit_identity_sets_match': set(levels) == set(records),
            'raw_count_matches_frozen_producer': len(raw) == len(records) == verification['raw_count'] == gate['snapshot_candidate_count'],
            'full_index_date_mapping_no_rebase': all(0 <= r['bsu_index'] < len(bars) and
                int(datetime.fromisoformat(r['bsu_time']).timestamp() * 1000) == bars[r['bsu_index']].open_time for r in raw),
            'target_frozen_selected': records[price]['decision'] == 'kept',
            'target_pre_channel_eligible': price in eligible,
            'target_multibar_review_rejects': result is not None and result['reason'] == 'single_multibar_local_rejection_below_independent_same_side_boundary',
            'real_episode_preserved_in_review': result is not None and result['physical_reaction'] == episode,
            'reaction_not_causally_allocated_to_boundary': result is not None and result['reaction_causally_allocated_to_boundary'] is False,
            'synthetic_same_bar_uses_same_bar_schema': synthetic_same_result is not None and synthetic_same_result['schema'] == 'current_same_side_channel_quality_review_v1',
            'real_same_bar_consumer_route_preserved': real_same_bar is not None and real_same_bar['schema'] == 'current_same_side_channel_quality_review_v1',
            'real_same_bar_neighbor_was_already_rejected': records[111500.]['decision'] == 'rejected',
            'synthetic_future_reaction_known_refused': synthetic_future_result is None,
            'real_multibar_episode_not_available_early': incomplete_bars_result is None,
            'no_input_mutation': input_before == digest([raw, snapshot]),
        }
        if result is not None:
            side = result['same_side_boundary_price']
            other = result['opposite_boundary_price']
            context_open = int(datetime.fromisoformat(result['channel']['known_time']).timestamp() * 1000)
            witness = result['same_side_native_witness']
            expected_quality_known = max(context_open + DAY, witness['known_at_ms'],
                                         bars[episode['best']['known_index']].open_time + DAY)
            checks.update({
                'quality_known_is_latest_required_evidence': result['quality_evidence_known_at_ms'] == expected_quality_known,
                'quality_evidence_closed_before_evaluation': expected_quality_known <= cutoff == result['evaluation_known_at_ms'],
                'same_side_native_departure_independent': witness['origin_index'] != episode['index'] and
                    witness['reaction']['end_index'] < episode['index'],
                'opposite_uses_pre_role_score': score_sources[other] == 'ordinary_strength_before_current_leg',
                'old_min_comparison_gap_proved': base_scores[other] <= base_scores[price] < base_scores[side],
            })
            score_explanation = {str(p): dict(score=base_scores[p], source=score_sources[p],
                original_native=records[p]['native_admission_strength_score'],
                frozen_final_decision=records[p]['decision'], frozen_reasons=records[p]['reasons'])
                for p in (price, side, other)}
        else:
            score_explanation = {}
        record = dict(date=date, cutoff_ms=cutoff, cutoff_UTC=iso(cutoff),
            source_gate=gate_path.relative_to(ROOT).as_posix(), source_snapshot=snapshot_path.relative_to(ROOT).as_posix(),
            raw_candidates=len(raw), closed_D1_count=len(bars), frozen_selected_count=gate['selected_count'],
            pre_channel_eligible_count=len(eligible), early_exclusion_reasons=sorted(EARLY),
            reconstruction='Native raw.structure profiles + immutable snapshot selection_audit; no own-profile substitution. Stored channel quality view when present; otherwise pre-role ordinary score and native episode/evidence. No full selector, discovery, attribution recalculation or channel recomputation.',
            raw_preselection_binding='Adjacent frozen producer artifact; identity/date/count checked against bound snapshot and verification. SHA captured now; verification did not separately store its historical SHA.',
            same_side_quality_review=result, score_explanation=score_explanation,
            clocks_UTC=None if result is None else {k: iso(result[k]) for k in
                ('context_known_at_ms', 'quality_evidence_known_at_ms', 'evaluation_known_at_ms')},
            actual_same_bar_control=dict(price=111500., frozen_final_decision=records[111500.]['decision'],
                frozen_reasons=records[111500.]['reasons'], native_quality_episode=views[111500.]['reaction_episodes'],
                direct_review=real_same_bar, caller_selected=False, selection_not_rerun=True),
            synthetic_controls=dict(scope='Interface/clock counterexamples only; no altered episode claimed as real market evidence.',
                shortened_to_same_bar_review=synthetic_same_result,
                out_of_range_known_index_review=synthetic_future_result,
                before_real_reaction_close_review=incomplete_bars_result),
            checks=checks, all_checks_passed=all(checks.values()),
            final_selection_replayed=False, source_semantic_gate_rerun=False,
            historical_fix_claim='Target direct consumer rejects the frozen selected representative. No complete new historical selection or source gate PASS is claimed.')
        (HERE / f'{date}.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        results.append({k: record[k] for k in ('date', 'raw_candidates', 'closed_D1_count',
            'pre_channel_eligible_count', 'checks', 'all_checks_passed', 'clocks_UTC', 'score_explanation')})
        print(json.dumps(dict(date=date, passed=record['all_checks_passed'],
            reason=None if result is None else result['reason'], failed=[k for k, v in checks.items() if not v])), flush=True)
    source_unchanged = all(sha(ROOT / p) == h for p, h in SOURCES.items())
    code_unchanged = all(sha(ROOT / p) == h for p, h in code_hashes.items())
    report = dict(schema='J0242_two_frozen_prefix_direct_quality_consumer_v1', results=results,
        source_hashes=SOURCES, candidate_code_hashes=code_hashes,
        source_inputs_unchanged=source_unchanged, candidate_code_unchanged=code_unchanged,
        all_checks_passed=source_unchanged and code_unchanged and all(r['all_checks_passed'] for r in results),
        full_selector_runs=0, discovery_runs=0, PN_runs=0, runtime_or_frozen_artifacts_changed=False,
        limitations=['This is current consumer evaluation on preserved historical inputs, not fresh discovery or full final selection.',
                     'Raw preselection has contemporaneous producer/count/date correspondence, not a historical SHA certificate in the frozen verification.',
                     'Synthetic same-bar clock counterexample is not a physical reaction or author evidence.'],
        reproduce='python -X utf8 -B ' + Path(__file__).relative_to(ROOT).as_posix())
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
