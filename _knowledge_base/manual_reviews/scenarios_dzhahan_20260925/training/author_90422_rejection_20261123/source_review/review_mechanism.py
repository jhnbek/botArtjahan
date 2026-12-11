"""Independent bounded review of the frozen current-side quality consumer.

Uses saved raw/own profiles and existing exception functions. No selector, PN
discovery, candidate edits or active-state writes.
"""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import evaluate as ev

OUT, T, ROOT = ev.OUT, ev.T, ev.ROOT
STAGE = OUT.parent
PREV = T / 'author_91227_rejection_20261123'
HELPER = STAGE / 'reaction_review/side_channel_quality.py'
RESULT = STAGE / 'reaction_review/result.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def quality_view(row):
    q = row.get('channel_standalone_stop_quality')
    return dict(row, reaction_episodes=q['reaction_episodes'], origin_evidence=q['filtered_origin_evidence'],
                stopping_contacts=q['stopping_contacts']) if q else row


def fixture(snapshot_path=PREV / 'public_result/snapshot.json', raw_path=PREV / 'public_result/preselection.json'):
    common = load(PREV / 'common.py', '_independent_side_common')
    name = '_independent_side_quality_candidate'
    mods = common.package(STAGE / 'candidate', name)
    h = importlib.import_module(name + '.engine.side_channel_quality')
    historical = importlib.import_module(name + '.engine.historical_second_crossing')
    snapshot, raw = ev.read(snapshot_path), ev.read(raw_path)
    history = [r for r in ev.read(MARKET)['bars'] if r['open_time_ms'] + common.DAY <= snapshot['as_of_ms']]
    Bar = mods['engine.level_discovery'].Bar
    bars = [Bar(r['open_time_ms'], *(r[k] for k in ['open', 'high', 'low', 'close']), 0.) for r in history]
    records = {r['price']: r for r in snapshot['selection_audit']}
    offset = len(history) - snapshot['scale']['working_window_count'] if 'working_window_count' in snapshot.get('scale', {}) else 152
    profiles = {r['price']: historical._rebase(r['structure'], offset) for r in raw}
    initial = {'no_confirmed_structural_basis', 'explicit_user_rejection', 'no_fast_strong_reaction',
               'weak_price_origin', 'insufficient_clean_confirmations', 'unresolved_chop'}
    eligible = {price for price, r in records.items() if not initial.intersection(r['reasons'])}
    scores = {price: r.get('channel_standalone_stop_quality', {}).get('native_admission_score',
        r.get('ordinary_strength_before_current_leg', r.get('ordinary_strength_before_channel_role',
        r['native_admission_strength_score']))) for price, r in records.items()}
    channels, seen = [], set()
    for profile in profiles.values():
        for channel in profile.get('channels', []):
            identity = json.dumps(channel, sort_keys=True)
            if identity not in seen:
                seen.add(identity); channels.append(channel)
    return SimpleNamespace(h=h, bars=bars, history=history, snapshot=snapshot, records=records,
        profiles=profiles, eligible=eligible, scores=scores, channels=channels)


def review(f, price, *, record=None, profiles=None, records=None, channels=None, scores=None, eligible=None):
    profile = f.profiles[price] if profiles is None else profiles[price]
    return f.h.review_side_channel_quality(f.bars, SimpleNamespace(price=price, bsu_index=profile['bsu_index']),
        profile, quality_view(f.records[price]) if record is None else record,
        channels=f.channels if channels is None else channels,
        records=f.records if records is None else records, profiles=f.profiles if profiles is None else profiles,
        base_scores=f.scores if scores is None else scores, eligible_prices=f.eligible if eligible is None else eligible)


def main():
    evidence = ev.read(RESULT)
    bindings = ev.read(STAGE / 'integration_binding.json')
    boundary = ev.read(OUT / 'boundary_source_review.json')
    f = fixture()
    before = hashlib.sha256(json.dumps([f.records, f.profiles, f.scores, f.channels], sort_keys=True).encode()).hexdigest()
    found = review(f, 90422.)
    expected = next(r['review'] for r in evidence['reviews'] if r['price'] == 90422.)
    tests = {}
    tests['exact_saved_proof_reproduced_independently'] = found == expected
    tests['current_evaluation_not_backdated_to_subject'] = found['evaluation_known_at_ms'] == f.bars[-1].open_time + 86400000 > found['quality_evidence_known_at_ms'] > f.bars[433].open_time + 86400000
    tests['native_edge_known_and_disjoint'] = found['same_side_native_witness']['known_index'] == 460 and found['same_side_native_witness']['reaction']['best']['index'] == 456
    tests['source_scope_different_from_90597'] = boundary['all_checks_passed'] and not boundary['source_mirror_comparison']['historical_group_match']
    tests['correct_score_side_only'] = found['opposite_native_score'] <= found['subject_native_score'] < found['same_side_native_score']
    tests['no_causal_or_historical_trade_claim'] = not found['reaction_causally_allocated_to_boundary'] and not found['earliest_historical_admission_or_trade_claimed']
    # Independent mutations focus on input/manual scope and witness clocks.
    ps = deepcopy(f.profiles)
    for event in ps[90422.]['events']:
        if event['index'] == 433:
            event['confirms_level'] = False; event['role'] = 'explicit_user_excluded'
    tests['manually_excluded_subject_contact_not_recreated'] = review(f, 90422., profiles=ps) is None
    ps = deepcopy(f.profiles)
    for event in ps[90542.2]['events']:
        if event['index'] == 456:
            event['confirms_level'] = False; event['role'] = 'explicit_user_excluded'
    tests['manually_excluded_boundary_contact_not_recreated'] = review(f, 90422., profiles=ps) is None
    ps = deepcopy(f.profiles)
    for event in ps[90542.2]['events']:
        if event['index'] == 456:
            event['entry_context_only'] = True
    tests['foreign_LP_context_not_independent_edge_proof'] = review(f, 90422., profiles=ps) is None
    rs = deepcopy(f.records)
    rs[90542.2]['origin_evidence']['own_reactions'][0]['best']['stopping_context']['known_index'] = 461
    tests['context_after_credited_proof_invalidates_witness'] = review(f, 90422., records=rs) is None
    rs = deepcopy(f.records)
    rs[90542.2]['origin_evidence']['own_reactions'][0]['best']['known_index'] = len(f.bars)
    tests['unclosed_future_edge_proof_refused'] = review(f, 90422., records=rs) is None
    rs = deepcopy(f.records)
    rs[90542.2]['origin_evidence']['own_reactions'][0]['best']['quality'] = 0
    tests['zero_quality_edge_not_witness'] = review(f, 90422., records=rs) is None
    tests['no_channel_no_new_absolute_veto'] = review(f, 90422., channels=[]) is None
    tests['excluded_eligible_boundary_cannot_be_restored'] = review(f, 90422., eligible=f.eligible - {90542.2}) is None
    scores = dict(f.scores); scores[90542.2] = scores[90422.]
    tests['equal_same_side_does_not_prove_inferiority'] = review(f, 90422., scores=scores) is None
    controls = []
    for price in [81787., 74900., 117896.7, 88560.1, 85211.1, 71805.2, 104203.9, 62216.4, 67300.1, 94000., 97963.2, 114710., 100688.]:
        controls.append({'price': price, 'original_decision': f.records[price]['decision'], 'review': review(f, price)})
    tests['accepted_group_and_conditional_controls_preserved'] = all(r['review'] is None for r in controls)
    tests['physical_own_and_recorded_foreign_evidence_immutable'] = before == hashlib.sha256(json.dumps([f.records, f.profiles, f.scores, f.channels], sort_keys=True).encode()).hexdigest()
    previous_files = {p.relative_to(PREV / 'candidate').as_posix(): ev.sha(p) for p in (PREV / 'candidate').rglob('*.py')}
    current_files = {p.relative_to(STAGE / 'candidate').as_posix(): ev.sha(p) for p in (STAGE / 'candidate').rglob('*.py')}
    delta = {'added': sorted(current_files.keys() - previous_files.keys()), 'removed': sorted(previous_files.keys() - current_files.keys()),
             'changed': sorted(k for k in previous_files.keys() & current_files.keys() if previous_files[k] != current_files[k])}
    selector = (STAGE / 'candidate/engine/level_selection.py').read_text(encoding='utf-8-sig')
    checks = {
        'frozen_producer_checks_and_negatives_pass': all(evidence['checks'].values()) and all(evidence['negatives'].values()),
        'producer_source_bindings_valid': not ev.valid_hashes(evidence['source_bindings']),
        'source_boundary_review_bound': boundary['all_checks_passed'] and not ev.valid_hashes(boundary['source_hashes']),
        'helper_copy_exact_frozen_source': bindings['source_sha256'] == bindings['target_sha256'] == ev.sha(HELPER) == ev.sha(ROOT / bindings['target']),
        'only_reviewed_helper_and_selector_composition_changed': delta == {'added': ['engine/side_channel_quality.py'], 'removed': [], 'changed': ['engine/level_selection.py']},
        'integration_is_final_monotone_filter': selector.index('from .side_channel_quality import') > selector.index('selected=prune_enclosed_local_levels')
            and 'eligible_prices=pre_channel_eligible_prices' in selector and 'base_scores=base_scores' in selector,
        'independent_tests_pass': all(tests.values()),
    }
    paths = [Path(__file__), HELPER, RESULT, STAGE / 'reaction_review/check.py', STAGE / 'integration_binding.json',
        OUT / 'boundary_source_review.json', PREV / 'public_result/snapshot.json', PREV / 'public_result/preselection.json',
        MARKET, PREV / 'common.py', *[STAGE / 'candidate' / name for name in current_files]]
    report = {'schema': 'independent_same_side_channel_quality_review_v1', 'all_checks_passed': all(checks.values()),
        'checks': checks, 'tests': tests, 'source_hashes': {ev.rel(p): ev.sha(p) for p in paths},
        'reproduced_proof': found, 'controls': controls, 'candidate_code_delta': delta,
        'recommendation': 'The bounded current-quality hypothesis is valid for a full integrated trial. '
            'This review does not promote the candidate or authorize historical trades.',
        'source_semantics': 'The upper boundary is a computed independent witness, not an author-approved working level. '
            'Its group is distinct from the author-rejected90597 group; no rejection or approval is transferred by price proximity.',
        'limits': ['Full integrated selection and all eight semantic gates still required.',
            'Caller supplies internally consistent, closed OHLC profiles and record maps; this is not an untrusted-data parser.',
            'Existing pre-channel eligibility is reconstructed only for this bounded saved-profile test; integrated caller must use its actual frozen set.',
            'No universal strong-BSU/PN/single-bar veto inferred; existing independent-group exceptions remain.',
            'Current comparison is not causal ownership of the subject reaction by a later boundary.'],
        'engine_runs': 0, 'selector_replays': 0, 'PN_runs': 0, 'runtime_changed': False, 'active_pointer_changed': False}
    (OUT / 'mechanism_review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'all_checks_passed': report['all_checks_passed'], 'checks': len(checks), 'tests': len(tests),
                      'failed': [k for k, v in {**checks, **tests}.items() if not v]}))


if __name__ == '__main__':
    main()
