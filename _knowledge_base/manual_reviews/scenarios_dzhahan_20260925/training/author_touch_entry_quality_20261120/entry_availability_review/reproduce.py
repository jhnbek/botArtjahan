"""Compare stored foundation clocks with LP patterns; no entry or score rule."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'own_reaction_quality_20261120'
DAY = 86400000
SUBJECTS = (86099.0, 85211.1, 114710.0, 116123.0)  # Requested diagnostic subjects only.
HASHES = {}


def bind(path):
    path = Path(path).resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    bind(path)
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    snap = read(BASE / 'public_result/snapshot.json')
    raw = read(BASE / 'public_result/preselection.json')
    frame = read(T / 'own_strength_selection_20261120/selector_input.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    old_geometry = read(T / 'breakout_strength_attribution_20261020/mechanism_review.json')
    certificate = read(T / 'level_quality_resume_20261030/source_review/temporal85211/certificate.json')['certificate']
    source_scope = read(OUT / 'source_review/report.json')
    contact_reply = read(T / 'contact_density_review_20261020/author_reply.json')
    lp_reply = read(OUT / 'lp_entry_confirmation.json')
    prefs = read(OUT / 'source_preferences_v41.json')
    read(OUT / 'author_answers.json')
    bind(ROOT / 'knowledge_bot/catalog_readiness.py')
    checks = {}

    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'), str(T / 'level_causal_lineage_20261014')]
    package_path = BASE / 'candidate'
    spec = importlib.util.spec_from_file_location('_entry_availability_geometry', package_path / '__init__.py', submodule_search_locations=[str(package_path)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    g = importlib.import_module(spec.name + '.engine.level_structure')
    d = importlib.import_module(spec.name + '.engine.level_discovery')
    mirror = importlib.import_module(spec.name + '.engine.independent_mirror_certificate')
    values = deepcopy(frame['params'])
    for name in ('excluded_level_prices', 'excluded_contacts', 'automatic_origin_exclusions'):
        values[name] = tuple(tuple(v) if isinstance(v, list) else v for v in values[name])
    for name in ('automatic_origin_events', 'research_PN_lineage_origins', 'own_current_leg_evidence'):
        values[name] = tuple(values[name])
    params = d.DiscoveryParams(**values)
    own_params = mirror.own_geometry_params(d.structure_params(params))
    # There are no manual contact coordinates needing offset conversion here.
    assert not own_params.excluded_contacts
    rows = [b for b in market['bars'] if b['open_time_ms'] + DAY <= snap['as_of_ms']]
    bars = [d.Bar(b['open_time_ms'], *(b[k] for k in ('open', 'high', 'low', 'close')), 0.) for b in rows]
    atrs = g.atr_series(bars, params.atr_period)
    offset = frame['working_offset']
    checks['701_closed_bars_and_152_offset'] = len(bars) == 701 and offset == 152
    checks['no_manual_constraints_dropped_for_full_coordinate_scan'] = not params.excluded_contacts and not own_params.excluded_contacts
    checks['contiguous_closed_daily_frame'] = all(b.open_time - a.open_time == DAY for a, b in zip(bars, bars[1:])) and bars[-1].open_time + DAY <= snap['as_of_ms']

    def pattern(event):
        return dict(index=event['index'], date=event['time'][:10], kind=event['kind'],
            role=event['role'], indices=event['indices'], known_index=event['known_index'],
            pattern_start_ms=bars[event['index']].open_time,
            known_at_ms=bars[event['known_index']].open_time + DAY)

    def patterns(events):
        return [pattern(e) for e in events if e['role'] in ('false_breakout', 'false_breakout_two_bar') and e.get('entry_context_only') is True]

    def counts(events, known):
        clock = bars[known].open_time + DAY
        after = [e for e in events if clock <= e['pattern_start_ms']]
        during = [e for e in events if e['pattern_start_ms'] < clock <= e['known_at_ms']]
        before = [e for e in events if e['known_at_ms'] < clock]
        return dict(total=len(events), after_foundation_before_pattern_start=len(after),
            foundation_completed_during_pattern=len(during), pattern_closed_before_foundation=len(before),
            after_dates=[e['date'] for e in after], during_dates=[e['date'] for e in during],
            before_dates=[e['date'] for e in before], tradable_entries_proved=None)

    subjects = {}
    for price in SUBJECTS:
        row = next(r for r in snap['selection_audit'] if r['price'] == price)
        own = row['independent_strength']
        p = own['profile']
        native = next(r for r in raw if r['price'] == price)['structure']
        original = own['origin_strength_evidence']
        # This is a quote-conditioned geometric audit. No discovery, PN pass,
        # selector, admission modification or new price is generated.
        full_profile = g.level_profile(bars, price, row['bsu_index'], p['kind'], own_params, atrs)
        full_events = full_profile['events']
        stored_lp, full_lp = patterns(p['events']), patterns(full_events)
        pair = full_profile['mirror_pair']
        pair_events = [e for e in full_events if e['index'] in pair and e.get('confirms_level') is True]
        full_known = max(e['known_index'] for e in pair_events)
        retained_pair = p['mirror_pair']
        retained_known = max(e['known_index'] for e in p['events'] if e['index'] in retained_pair and e.get('confirms_level'))
        prefix_events = g.level_events(bars[:full_known + 1], price, own_params, atrs[:full_known + 1])
        pair_keys = {(e['index'], e['kind'], e['role'], e['known_index']) for e in pair_events}
        prefix_keys = {(e['index'], e['kind'], e['role'], e['known_index']) for e in prefix_events if e.get('confirms_level')}
        checks[f'{price}_full_pair_members_available_in_closed_prefix'] = len(pair_events) == 2 and pair_keys <= prefix_keys
        # Do not compare reaction metadata or unrelated restored fields here.
        lp_identity = lambda e: (e['index'], tuple(e['indices']), e['kind'], e['known_index'])
        checks[f'{price}_full_scan_preserves_stored_LP_roles_and_clocks'] = set(map(lp_identity, stored_lp)) == {lp_identity(e) for e in full_lp if e['index'] >= offset}
        checks[f'{price}_native_and_own_retained_pair_coordinates_agree'] = [i + offset for i in native['mirror_pair']] == retained_pair
        checks[f'{price}_no_confirmed_own_PN_or_inflection_claim_in_fixture'] = not own['own_PN_lineage_evidence'] and not own['confirmed_inflection']
        checks[f'{price}_LP2_closed_only_after_return'] = all(e['known_index'] >= max(e['indices']) and (len(e['indices']) == 1 or e['indices'][1] == e['indices'][0] + 1) for e in full_lp)
        routes = [dict(
            route='retained_current_window_mirror', indices=retained_pair, known_index=retained_known,
            known_at_ms=bars[retained_known].open_time + DAY,
            observation='Stored native and own mirror geometry; not an earliest historical selection claim.',
            stored_window_LP_counts=counts(stored_lp, retained_known), full_history_LP_counts=counts(full_lp, retained_known)),
            dict(route='full_history_quote_conditioned_mirror', indices=pair, known_index=full_known,
                known_at_ms=bars[full_known].open_time + DAY,
                contacts=[dict(index=e['index'], date=e['time'][:10], kind=e['kind'], actual_wick=e['price'], role=e['role'], known_index=e['known_index']) for e in pair_events],
                actual_historical_candidate_availability_established=False,
                observation='Same existing own geometry at the current quote, with prefix-closed members. It does not establish historical discovery, quality, selection or entry readiness.',
                stored_window_LP_counts=counts(stored_lp, full_known), full_history_LP_counts=counts(full_lp, full_known))]
        held = own.get('independent_held_limit_basis')
        if held:
            routes.append(dict(route='retained_independent_held_limit', indices=held['indices'],
                known_index=held['known_index'], known_at_ms=bars[held['known_index']].open_time + DAY,
                observation='Existing held-group proof clock, distinct from earlier mirror existence and from the technical price coordinate.',
                stored_window_LP_counts=counts(stored_lp, held['known_index']), full_history_LP_counts=counts(full_lp, held['known_index'])))
        for route in routes:
            route['known_after_close_UTC'] = utc(route['known_at_ms'])
        subjects[str(price)] = dict(price=price, technical_origin_index=row['bsu_index'], technical_origin_time=row['bsu_time'],
            native_current_decision=row['decision'], own_original_foundation_valid=original['original_foundation_valid'],
            native_qualified_index=p['qualified_index'], qualified_is_not_earliest_existence_or_tradeability=True,
            fresh_prefix_witness=original.get('own_mirror_witness'), routes=routes,
            stored_window_patterns=stored_lp, full_history_patterns=full_lp,
            historical_entry_count=None, new_numeric_weight=None)

    old_85211 = next(r for case in old_geometry['full_prefix_retrospective_quote_geometry_for_target_cases']
        for r in case['registry'] if r['price'] == 85211.1)
    current_85211 = subjects['85211.1']['routes'][1]
    checks['85211_early_pair_matches_preserved_pre_November_evidence'] = old_85211['proof_indices'] == current_85211['indices'] == [129, 137] and old_85211['known_index'] == current_85211['known_index'] == 137
    checks['85211_old_proof_never_claimed_actual_historical_discovery'] = old_85211['actual_historical_candidate_availability_established'] is False
    checks['85211_closed_December_catalog_certificate_preserved'] = certificate['price'] == 85211.1 and certificate['known_index'] == 421 and certificate['known_at_ms'] == bars[421].open_time + DAY
    checks['author_85211_early_dates_have_no_assigned_unique_BSU'] = contact_reply['resolved']['85211']['exact_BSU_assigned'] is False and contact_reply['resolved']['85211']['author_confirmation_dates_UTC'][:2] == ['2025-02-28', '2025-03-08']
    checks['no_quote_is_assumed_formed_at_technical_origin'] = current_85211['known_index'] < subjects['85211.1']['technical_origin_index']
    # This contrast is why counts cannot be presented as a validated repair.
    checks['post_mirror_count_is_not_a_solution_to_116123_preference'] = subjects['116123.0']['routes'][1]['full_history_LP_counts']['after_foundation_before_pattern_start'] > subjects['114710.0']['routes'][1]['full_history_LP_counts']['after_foundation_before_pattern_start']
    primary = [source_scope['primary_evidence'][i] for i in (0, 1, 3)]
    for item in primary:
        path = ROOT / item['path']
        bind(path)
        text = path.read_text(encoding='utf-8-sig')
        checks['primary_' + path.parent.name[:8] + '_' + path.stem + '_quotes_exact'] = all(passage['quote'] in text for passage in item['passages'])
    for path in sorted(package_path.rglob('*.py')):
        bind(path)
    bind(T / 'level_chop_context_20261014/chop_context.py')
    bind(Path(__file__))
    checks['all_bound_sources_stable'] = all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest for path, digest in HASHES.items())
    report = dict(schema='historical_LP_foundation_availability_audit_v1',
        all_checks_passed=all(checks.values()), checks=checks, source_hashes=HASHES,
        scope='Four existing quotes, saved current native/own proofs and cheap own geometry over 701 closed bars. No PN/discovery/selector or trading replay.',
        index_coordinates='full_701_closed_bars', current_window_offset=offset,
        counting_contract='LP2 is one pattern. After-foundation means the proof was closed by the FIRST pattern bar open; a proof completed during LP is listed separately. These are diagnostic partitions, not a scoring filter.',
        subjects=subjects, preserved_85211_early_proof=old_85211,
        separate_85211_December_certificate=dict(price=certificate['price'], known_index=certificate['known_index'],
            known_at_ms=certificate['known_at_ms'], observation='Data-only held-group proof under foreign PN context; its later completion does not erase the earlier historical area.'),
        primary_evidence=primary,
        author_LP_quote=lp_reply['verbatim'],
        conclusions=[
            'The data proves geometric LP patterns and gives several structural proof clocks. It does not prove that every pattern was an executable entry at a historically selected, known level.',
            'The first retained mirror in the current window is not a universal earliest foundation: full history contains earlier contacts for both 85211.1 and 86099.',
            'Full-history geometry is quote-conditioned. A current quote or a late technical origin is neither a substitute for a causal discovery trace nor a reason to discard earlier observed foundations.',
            'Known formation is distinct from working quality and scenario readiness. The current author rejects 86099 and 116123; 114710 is optional local with exceptionally good entry conditions, not unrestricted entry permission.',
            'Even after the full-history mirror partition, 116123 has more LP patterns than 114710. A mandatory temporal cutoff or uniform count still has no evidence of solving their author preference.',
            'No counts are changed in the engine. No LP is reclassified as ordinary, and no late foundation is backdated.'
        ],
        missing_for_proved_historical_entry=[
            'A generic source-bound historical formation/quote-discovery record available before the pattern, including legitimate earlier area evidence.',
            'Working-quality and own-role context at that historical decision, separated from current retrospective selection.',
            'A typed entry-scenario evaluation with its required closed execution bars, actual trigger, stop and available room.',
            'A definition and validation of exceptionally good entry conditions for optional local levels. The author has supplied no universal numeric threshold.'
        ],
        proven_tradable_entry_count=None, new_filter_authorized=False, technical_BSU_cutoff_used=False,
        score_or_ranking_changed=False, new_author_question_required=False)
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(checks=len(checks), all_checks_passed=report['all_checks_passed'],
        failed_checks=[k for k,v in checks.items() if not v],
        report_sha256=hashlib.sha256((HERE / 'report.json').read_bytes()).hexdigest())))
    for price, subject in subjects.items():
        print(price, [(r['route'],r['known_index'],r['full_history_LP_counts']['after_foundation_before_pattern_start']) for r in subject['routes']])
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
