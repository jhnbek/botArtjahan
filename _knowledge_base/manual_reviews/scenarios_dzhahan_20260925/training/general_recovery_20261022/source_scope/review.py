"""Read-only parent alternatives in two previously observed reaction paths.

No PN/discovery/full selector replay. Prices and dates select evaluation cases,
never historical boundary seeds. Imports the frozen observers without edits.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
OLD = T / 'same_bar_recovery_20261021'
BASE = T / 'native_breakout_attribution_20261021'
HASHES = {}


def bind(path, expected=None):
    path = Path(path).resolve()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if expected is not None:
        assert digest == expected, str(path)
    HASHES[path.relative_to(ROOT).as_posix()] = digest
    return path


def read(path):
    return json.loads(bind(path).read_text('utf-8-sig'))


def module(name, path, package=False):
    path = bind(path)
    spec = importlib.util.spec_from_file_location(name, path,
        submodule_search_locations=[str(path.parent)] if package else None)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def main():
    bind(__file__)
    source = read(OLD / 'source_scope/review.json')
    primary = []
    for context in source['primary_contexts']:
        p = bind(ROOT / context['path'], source['source_hashes'][context['path']])
        lines = p.read_text('utf-8-sig').splitlines()
        actual = '\n'.join(lines[context['start_line'] - 1:context['end_line']])
        assert actual == context['exact_context'], context['id']
        primary.append({k: context[k] for k in ('id', 'path', 'start_line', 'end_line',
                                               'supports', 'does_not_establish')})
    for item in source['direct_author_sources'].values():
        bind(ROOT / item['path'], source['source_hashes'][item['path']])
    read(T / 'sept20_breakout_attribution_20261021/source_preferences_v28.json')
    inventory = read(OLD / 'prefix_boundaries/certificates.json')
    prefix_report = read(OLD / 'prefix_boundaries/report.json')
    assert prefix_report['all_checks_passed']
    saved_paths = read(OLD / 'experiment/partitions.json')
    old_report = read(OLD / 'experiment/report.json')
    old_protected = read(OLD / 'experiment/protected_subjects.json')
    bind(OLD / 'run_experiment.py')
    bind(OLD / 'prefix_boundaries/summarize.py')
    snapshot = read(BASE / 'result/snapshot.json')
    raw = read(BASE / 'result/preselection.json')
    market = read(T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full = [b for b in market['bars'] if b['open_time_ms'] + 86400000 <= snapshot['as_of_ms']]
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                    str(T / 'level_causal_lineage_20261014')]
    module('_general_recovery_review', BASE / 'candidate/__init__.py', True)
    d = importlib.import_module('_general_recovery_review.engine.level_discovery')
    h = importlib.import_module('_general_recovery_review.engine.level_history')
    selection = importlib.import_module('_general_recovery_review.engine.level_selection')
    detector = importlib.import_module('_general_recovery_review.engine.detector_prototype')
    recovery = module('_general_recovery_old_observer', OLD / 'proposal/recovery_observer.py')
    breakout = module('_general_recovery_old_path', BASE / 'candidate/engine/breakout_path.py')
    bar_objects = [d.Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in full]
    bars, history = h.daily_level_history(bar_objects, interval='1d', as_of_ms=snapshot['as_of_ms'])
    offset = history['start_index']
    row = next(r for r in raw if r['price'] == 83774.3)
    audit = next(r for r in snapshot['selection_audit'] if r['price'] == row['price'])
    contexts = {(x['index'], x['kind']): {k: v for k, v in x.items() if k not in ('index', 'kind')}
                for x in h.rebase_bar_indices(audit['stopping_contacts'], -offset)}
    params = d.DiscoveryParams()
    events = row['structure']['events']
    atr = {x['index'] + offset: x['atr'] for x in events if x.get('confirms_level')}
    near = detector.BREAKOUT_CLOSE_NEAR_LEVEL_ATR

    def options(index, end, catalog):
        result = [('same_bar_LP_recovery', o) for o in recovery.observe_recovery(
            full[:end + 1], index, 'L', row['price'], atr[index], catalog, near)
            if o['eligible_for_attribution_review']]
        if end > index:
            result += [('next_close_breakout', o) for o in breakout.observe_next_close_cross(
                full[:end + 1], index, 'L', row['price'], atr[index], catalog, near)
                if o['eligible_for_attribution_review']]
        return sorted(result, key=lambda pair: (
            pair[1].get('distance_close_to_boundary_ATR', pair[1].get('distance_close_to_boundary_atr')),
            pair[1]['boundary']['price']))

    def partition(index, end, option, excluded=None):
        method, observation = option
        fn = recovery.partition_after_recovery if method == 'same_bar_LP_recovery' else breakout.breakout_path_partition
        return fn(full, index, end, 'L', row['price'], atr[index], observation, excluded)

    summaries = []
    alternatives = []
    reproduced = 0
    order_stable = True
    for index in (180, 405):
        prefix = read(OLD / f'prefix_boundaries/prefix_{index}/structural_certificates.json')
        prefix_audit = read(OLD / f'prefix_boundaries/prefix_{index}/snapshot.json')['selection_audit']
        by_price = {x['price']: x for x in prefix_audit}
        catalog = inventory[str(index)]
        paths = [x for x in saved_paths if x['price'] == row['price'] and x['contact_index'] == index]
        opts = options(index, index + 2, catalog)
        parents = []
        for method, observation in opts:
            certificate = observation['boundary']
            parent_audit = by_price[certificate['price']]
            p = partition(index, index + 2, (method, observation))
            parents.append(dict(method=method, certificate=certificate,
                origin_UTC=datetime.fromtimestamp(full[certificate['origin_index']]['open_time_ms']/1000, timezone.utc).isoformat(),
                known_after_close_UTC=datetime.fromtimestamp((full[certificate['known_index']]['open_time_ms']+86400000)/1000, timezone.utc).isoformat(),
                close_distance_ATR=observation.get('distance_close_to_boundary_ATR', observation.get('distance_close_to_boundary_atr')),
                best_saved_path_retained_ATR=p['adjusted_displacement']/atr[index],
                parent_chopping=parent_audit['interaction_chopping'],
                parent_neighbor_context={k: parent_audit[k] for k in ('stronger_price', 'representative_price') if k in parent_audit}))
        for saved in paths:
            end = saved['last_index']
            observed = options(index, end, catalog)
            reverse = options(index, end, list(reversed(catalog)))
            order_stable &= observed == reverse
            excluded = {x['index']: x['already_excluded_positive_gain'] for x in saved['partition']['steps']
                        if x['already_excluded_positive_gain']}
            assert observed[0][0] == saved['method'] and observed[0][1] == saved['observation']
            assert partition(index, end, observed[0], excluded) == saved['partition']
            reproduced += 1
            for option in observed:
                p = partition(index, end, option, excluded)
                alternatives.append(dict(contact_index=index, last_index=end, method=option[0],
                    parent_price=option[1]['boundary']['price'], partition=p))
        nearby_noncertified = []
        for r in prefix['all_candidates']:
            if abs(full[index]['close']-r['price'])/atr[index] <= near and not any(
                    c['price']==r['price'] for c in catalog):
                nearby_noncertified.append({k: r.get(k) for k in ('price', 'origin_index', 'kind', 'decision',
                    'reasons', 'strength_score', 'mirror_pair', 'spacing_or_representative_context')})
        summaries.append(dict(contact_index=index, contact_UTC=datetime.fromtimestamp(full[index]['open_time_ms']/1000, timezone.utc).isoformat(),
            subject_price=row['price'], subject_ATR=atr[index], eligible_parent_count=len(parents), parents=parents,
            exact_nearest_distance_tie=len({p['close_distance_ATR'] for p in parents}) != len(parents),
            eligible_working_selected_parent_count=sum(x['certificate']['quality_certificate']['working_selected'] for x in parents),
            nearby_mirror_or_other_candidates_without_exported_independent_certificate=nearby_noncertified))

    # One saved subject profile, the original episode calculator, three fixed
    # December alternatives. This does not rescore or reselect any level.
    baseline_episodes = selection.ordinary_departures(bars, row['price'], events, params, contexts=contexts)
    assert h.rebase_bar_indices(baseline_episodes, offset) == audit['reaction_episodes']
    profile_alternatives = []
    for dec_parent in summaries[1]['parents']:
        choice = {180: summaries[0]['parents'][0]['certificate']['price'],
                  405: dec_parent['certificate']['price']}
        class Attribution:
            def adjust(self, event, context, price, last, scale, excluded):
                index = event['index'] + offset
                if index not in choice or not context or context.get('basis') != 'rejection_tail':
                    return None
                candidates = [o for o in options(index, last + offset, inventory[str(index)])
                              if o[1]['boundary']['price'] == choice[index]]
                if not candidates:
                    return None
                p = partition(index, last + offset, candidates[0], {i+offset: v for i,v in excluded.items()})
                return p if p['applied'] else None
        episodes = selection.ordinary_departures(bars, row['price'], events, params,
                                                 contexts=contexts, attribution=Attribution())
        profile_alternatives.append(dict(fixed_parents=choice, reaction_episodes=h.rebase_bar_indices(episodes, offset)))
    sep = [x for x in inventory['331'] if x['price']==117896.7]
    assert len(sep)==1 and 'confirmed_own_PN' in sep[0]['quality_certificate']['types']
    dec_paths = [x for x in alternatives if x['contact_index']==405]
    dec_equal = all(len({json.dumps(x['partition'], sort_keys=True) for x in dec_paths if x['last_index']==end})==1
                    for end in {x['last_index'] for x in dec_paths})
    checks = dict(primary_nine_contexts_exact=len(primary)==9,
        prior_source_review_passed=source['all_checks_passed'], prior_full_prefix_review_passed=prefix_report['all_checks_passed'],
        closed_full_history701_and_local_offset152=len(full)==701 and offset==152,
        all_twenty_saved_target_partitions_exact=reproduced==20,
        forty_alternative_partitions=len(alternatives)==40,
        catalog_order_does_not_change_nearest=order_stable,
        actual_nearest_distance_ties_absent=not any(x['exact_nearest_distance_tie'] for x in summaries),
        Apr_one_and_Dec_three_parents=[x['eligible_parent_count'] for x in summaries]==[1,3],
        all_parent_clocks_before_disputed_contact=all(p['certificate']['known_index']<s['contact_index'] and
            p['certificate']['verification_known_index']<s['contact_index'] for s in summaries for p in s['parents']),
        exact_HL_quotes_verified=all(full[p['certificate']['origin_index']]['high' if p['certificate']['kind']=='H' else 'low']==p['certificate']['price']
            for s in summaries for p in s['parents']),
        December_all_alternative_path_partitions_identical=dec_equal,
        one_profile_baseline_two_episodes_exact=len(baseline_episodes)==2,
        all_three_fixed_parent_variants_leave_no_ordinary_episode=all(not x['reaction_episodes'] for x in profile_alternatives),
        Sep18_own_PN_known_before_contact=sep[0]['known_index']==291 and sep[0]['known_index']<331,
        Sep18_old_experiment_protected=any(x['price']==117896.7 and x['contact_index']==331 for x in old_protected),
        all_eligible_parents_not_historical_working_selected=all(s['eligible_working_selected_parent_count']==0 for s in summaries))
    for m in list(sys.modules.values()):
        file = getattr(m, '__file__', None)
        if file and Path(file).resolve().is_relative_to(BASE/'candidate'):
            bind(file)
    checks['all_bound_sources_unchanged'] = all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in HASHES.items())
    report = dict(schema='general_recovery_two_case_parent_alternatives_v1',
        scope=dict(no_PN_or_discovery_or_full_selector_replay=True, one_saved_profile_episode_recalculations=4,
            old_saved_paths_reproduced=reproduced, alternate_paths=len(alternatives), no_new_labels=True,
            author_prices_not_boundary_seeds=True, parent_catalog_scope='three previously frozen public prefix inventories; not all possible market boundaries',
            actual_first_historical_availability_claimed=False, intrabar_orderflow_known=False),
        cases=summaries, alternative_partitions=alternatives, one_profile_alternatives=profile_alternatives,
        source_contracts=dict(primary_contexts=primary, direct_author_sources=source['direct_author_sources'],
            strong_own_control=dict(certificate=sep[0], consequence='Do not erase ordinary Sep18 confirmation by foreign LP or close proximity alone.'),
            mirror_scope='Known mirror is admissible geometry. No universal weak-mirror rule or PN-over-mirror ordering follows; additional independent holding/stop/inflection/PN can protect an own line.',
            parent_scope='Closed own reaction establishes a historical structural certificate, not present working quality or exclusive ownership. Rejection for chop is not nonexistence; spacing rejection is not intrinsic weakness.',
            no_new_author_rule='Nearest price, categorical foundation precedence and removal of all later positive steps remain engineering hypotheses.'),
        conclusion=dict(December_numeric_partition_robust_to_all_three_eligible_parents=True,
            April_single_eligible_parent_no_alternative_robustness_proof=True,
            actual_tie_break_does_not_drive_either_result=True,
            exclusive_parent_identity_not_established=True,
            depends_on_accepting_non_working_structural_parents=True,
            general_quality_or_full_selection_robustness_claimed=False,
            next_step='Keep all eligible parent identities and refusal reasons in the general inventory. Compare own and foreign independent certificates without collapsing neighbor rejection into weakness. Refuse an exclusive-owner claim when certificates compete; report the range of path partitions. No quality threshold or strength transfer is established by this two-case equality.',
            new_author_question_needed_now=False,
            author_question_reason='The Apr6/Apr20/Dec1/Sep18 decisions are already answered. Parent86113.6 has no new author label in these bound sources; technical uncertainty about causal ownership should not be disguised as a request to repeat those answers.'),
        prior_experiment_counts=old_report['counts'], checks=checks, all_checks_passed=all(checks.values()),
        source_hashes=HASHES, strength_change_authorized=False, active_candidate_switch_allowed=False, production_allowed=False)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(checks), bindings=len(HASHES),
        saved_paths=reproduced, alternative_paths=len(alternatives), report_SHA256=hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()), ensure_ascii=False))
    assert report['all_checks_passed']


if __name__ == '__main__':
    main()
