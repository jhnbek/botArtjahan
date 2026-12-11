"""Independent bounded checks. No discovery, PN replay or frozen-file writes."""
from copy import deepcopy
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'held_PN_catalog_20261030'
BOUND = {}


def bind(path):
    BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def dump(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def function_node(path, name):
    return next(n for n in ast.walk(ast.parse(bind(path).read_text(encoding='utf-8-sig')))
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)


def tests():
    harness = bind(STAGE / 'mechanism_review/verify.py')
    spec = importlib.util.spec_from_file_location('_peer_late_fixtures', harness)
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    # setup only loads modules and saved inputs. controls uses small synthetic bars.
    m, snapshot, raw, full = fixture.setup()
    BOUND.update(fixture.BOUND)
    p = m['level_discovery'].DiscoveryParams()
    checks = {'inherited_' + k: v for k, v in fixture.controls(m, p).items()}
    candidate = STAGE / 'candidate'
    base_candidate = BASE / 'candidate'
    changes = []
    for path in candidate.rglob('*.py'):
        bind(path)
        old = base_candidate / path.relative_to(candidate)
        if not old.exists() or path.read_bytes() != old.read_bytes():
            changes.append(path.relative_to(candidate).as_posix())
    checks['candidate_change_scope_exact'] = set(changes) == {
        'engine/late_contact_attribution.py', 'engine/breakout_attribution.py',
        'engine/level_selection.py', 'engine/level_evidence_strength.py', 'engine/fresh_retest_context.py'}
    old_adjust = function_node(base_candidate / 'engine/breakout_attribution.py', 'adjust')
    new_adjust = function_node(candidate / 'engine/breakout_attribution.py', 'adjust')
    checks['old_PN_LP_adjust_AST_exact'] = ast.dump(old_adjust) == ast.dump(new_adjust)
    old = bind(base_candidate / 'engine/level_selection.py').read_text(encoding='utf-8')
    new = (candidate / 'engine/level_selection.py').read_text(encoding='utf-8')
    reversals = [
        ('role_events=None, subject_origin_index=None):', 'role_events=None):'),
        ("    if attribution is not None and hasattr(attribution, 'for_subject'):\n        attribution = attribution.for_subject(subject_origin_index, price)\n", ''),
        ("        if attribution is not None and hasattr(attribution, 'prepare'):\n            attribution.prepare(event, context, price)\n", ''),
        ("                if adjusted.get('terminate_old_episode'):\n                    break\n", ''),
        ('contexts=contexts,attribution=attribution,subject_origin_index=level.bsu_index)', 'contexts=contexts,attribution=attribution)')]
    for a, b in reversals:
        assert new.count(a) == 1, a
        new = new.replace(a, b)
    checks['selector_exact_except_documented_hooks'] = ast.dump(ast.parse(old)) == ast.dump(ast.parse(new))
    evidence_text = (candidate / 'engine/level_evidence_strength.py').read_text(encoding='utf-8')
    checks['same_subject_in_body_and_episode_consumer'] = (
        'role_events=profile[\'events\'], subject_origin_index=level.bsu_index)' in evidence_text
        and 'contexts=contexts,attribution=attribution,subject_origin_index=level.bsu_index)' in
        (candidate / 'engine/level_selection.py').read_text(encoding='utf-8'))

    late_module = m['late_contact_attribution']
    partition = sys.modules[late_module.__package__ + '.breakout_path'].breakout_path_partition
    for kind in ('L', 'H'):
        tr = (lambda x: x) if kind == 'L' else (lambda x: 200 - x)
        # Nonzero working offset: local contact3 means full contact5.
        closes = [99, 100, 101, 102, 103, 104, 111, 109, 104, 125]
        bars = [m['level_discovery'].Bar(i * 86400000, tr(c), tr(c) + 2, tr(c) - 2, tr(c), 0.)
                for i, c in enumerate(closes)]
        rows = [dict(open_time_ms=b.open_time, open=b.open, high=b.high, low=b.low, close=b.close) for b in bars]
        owner = SimpleNamespace(full=bars, rows=rows, offset=2, lookup={}, refused={})
        late = late_module.LateContactAttribution(owner, p)
        boundary = dict(price=tr(105), origin_index=1, known_index=4, proof_indices=[1, 4],
                        source_field='independent_closed_test_fixture', source_closed_count=5,
                        verification_known_index=4, evaluated_for_contact_index=5)
        observation = dict(boundary=boundary, existing_close_near_atr=.5,
                           eligible_for_attribution_review=True, breakout_known_index=6)
        late.observations[(5, 100., kind, 2.)] = observation
        event = dict(index=3, known_index=3, kind=kind, price=100., atr=2., role='near_touch',
                     contact_rule='close_wick', confirms_level=True, entry_context_only=False)
        context = dict(basis='rejection_tail', known_index=3)
        adapter = late.for_subject(0, 100.)
        before = deepcopy((event, context, bars))
        result = adapter.adjust(event, context, 100., 5, 2., {4: 2.})
        expected = partition(rows, 5, 7, kind, 100., 2., observation, {6: 2.})
        checks[kind + '_nonzero_offset_exact_partition'] = result == expected
        checks[kind + '_LP_overlap_deducted_once_negative_retained'] = (
            result['already_excluded_positive_gain'] == 2.
            and result['breakout_excluded_positive_gain'] == 4.
            and result['adjusted_displacement'] == 3.
            and result['adjusted_path'] == 7.)
        terminator = adapter.adjust(event, context, 100., 7, 2., {4: 2.})
        checks[kind + '_reclaim_uses_full_clock'] = terminator['reclaim_index'] == 8 and terminator['known_at_ms'] == 9 * 86400000
        checks[kind + '_subject_and_contact_metadata_full_indices'] = all(
            row['subject_origin_index'] == 2 and row['contact_index'] == 5 for row in late.applied.values())
        checks[kind + '_reader_does_not_mutate_roles_bars_context'] = before == (event, context, bars)
        same_quote_later_origin = late.for_subject(4, 100.)
        checks[kind + '_cached_observation_does_not_authorize_future_subject'] = same_quote_later_origin.adjust(event, context, 100., 5, 2., {}) is None
        checks[kind + '_mismatched_subject_price_refused'] = late.for_subject(0, 101.).adjust(event, context, 100., 5, 2., {}) is None
        malformed = list(bars)
        malformed[0] = m['level_discovery'].Bar(1, 100., 102., 99., 101., 0.)
        invalid_owner = SimpleNamespace(full=malformed, rows=rows, offset=2, lookup={}, refused={})
        invalid = late_module.LateContactAttribution(invalid_owner, p)
        invalid.observations[(5, 100., kind, 2.)] = observation
        checks[kind + '_invalid_D1_frame_refused_even_cached'] = invalid.for_subject(0, 100.).adjust(event, context, 100., 5, 2., {}) is None
    return checks, changes, full


def inspect_saved_result(checks, bars):
    result = STAGE / 'result'
    before = read(BASE / 'result/snapshot.json')
    after = read(result / 'snapshot.json')
    trial = read(STAGE / 'trial_report.json')
    collateral = read(STAGE / 'collateral_inventory.json')
    oldraw = read(BASE / 'result/preselection.json')
    newraw = read(result / 'preselection.json')
    working = read(result / 'working_selection.json')
    old_rows = {(r['price'], r['bsu_index']): r for r in before['selection_audit']}
    new_rows = {(r['price'], r['bsu_index']): r for r in after['selection_audit']}
    changed = {k for k in old_rows.keys() | new_rows.keys() if old_rows.get(k) != new_rows.get(k)}
    reported = {(r['price'], r['bsu_index']) for r in collateral['rows']}
    checks.update(
        full_raw687_exact=oldraw == newraw and len(newraw) == 687,
        exact_audit_identity_set=old_rows.keys() == new_rows.keys(),
        collateral_inventory_exhaustive=changed == reported,
        public_failure_reproduced_not_hidden=trial['all_required_trial_checks_passed'] is False and not all(trial['checks'].values()),
        working_metadata_and_kept_audit_exact=working['as_of_ms'] == after['as_of_ms'] and working['selection'] == [r for r in after['selection_audit'] if r['decision'] == 'kept'],
        full_PN_graph_exact=read(BASE / 'result/historical_PN_context.json') == read(result / 'historical_PN_context.json'),
        catalog_proofs_pending_exact=all(before['formation_catalog'][k] == after['formation_catalog'][k] for k in ('proved_formation_records', 'pending_candidates')),
        all_nonselection_nonmembership_fields_exact=all(after.get(k) == v for k, v in before.items() if k not in ('levels', 'selection_audit', 'breakout_attribution', 'formation_catalog', 'historical_mirror_observation')),
    )
    def strip_membership(obj):
        if isinstance(obj, dict):
            return {k: strip_membership(v) for k, v in obj.items() if k not in ('selected_in_working_snapshot', 'returned_in_snapshot')}
        return [strip_membership(v) for v in obj] if isinstance(obj, list) else obj
    checks['observer_delta_only_actual_selection_membership'] = strip_membership(before['historical_mirror_observation']) == strip_membership(after['historical_mirror_observation'])
    checks['all97_inventory_rows_exact_saved_audit'] = all(
        row['old_score'] == old_rows[(row['price'], row['bsu_index'])]['strength_score']
        and row['new_score'] == new_rows[(row['price'], row['bsu_index'])]['strength_score']
        and row['old_decision'] == old_rows[(row['price'], row['bsu_index'])]['decision']
        and row['new_decision'] == new_rows[(row['price'], row['bsu_index'])]['decision']
        and row['old_reaction_episodes'] == old_rows[(row['price'], row['bsu_index'])]['reaction_episodes']
        and row['new_reaction_episodes'] == new_rows[(row['price'], row['bsu_index'])]['reaction_episodes']
        and row['old_origin_evidence'] == old_rows[(row['price'], row['bsu_index'])]['origin_evidence']
        and row['new_origin_evidence'] == new_rows[(row['price'], row['bsu_index'])]['origin_evidence']
        and set(row['changed_fields']) == {field for field in old_rows[(row['price'], row['bsu_index'])].keys() | new_rows[(row['price'], row['bsu_index'])].keys()
            if old_rows[(row['price'], row['bsu_index'])].get(field) != new_rows[(row['price'], row['bsu_index'])].get(field)}
        for row in collateral['rows'])
    rows = [dict(open_time_ms=b.open_time, open=b.open, high=b.high, low=b.low, close=b.close) for b in bars]
    late = after['breakout_attribution']['late_ordinary_contacts']
    offset = after['breakout_attribution']['working_offset']
    raw_by = {(r['price'], r['bsu_index'] + offset): r for r in oldraw}
    penalty = sys.modules['_late_contact_bounded.engine.level_discovery'].DiscoveryParams().working_interaction_chop_penalty
    score_errors = []
    score_unavailable = []
    for label, records in (('before', old_rows), ('after', new_rows)):
        for identity, audit in records.items():
            native = raw_by[identity]
            profile = native['structure']
            if not profile:
                # Native selector builds these ten fallback profiles after raw
                # capture. Do not invent missing precision/round geometry here.
                score_unavailable.append(dict(version=label, identity=identity, reason='empty_raw_profile_built_only_inside_selector'))
                continue
            episodes = audit['reaction_episodes']
            quality = sorted((e['best']['quality'] for e in episodes), reverse=True)
            calculated = (sum(quality[:2]) + .4 * min(len(episodes), 4)
                + .35 * min(profile.get('precise_contact_count', 0), 4)
                + float(bool(profile.get('mirror_pair'))) + float(bool(profile.get('clean_limit_group')))
                + float(bool(profile.get('reinforced_round_origin'))) + (4. if audit['confirmed_inflection'] else 0.)
                + (.5 if profile.get('round_price_context') else 0.) + float(bool(native.get('higher_timeframe_confirmed')))
                + audit['origin_evidence']['strength_bonus'] + audit['type_confluence']['strength_bonus'])
            calculated = max(0., calculated - penalty * audit['interaction_chopping']['fraction'])
            if audit.get('channel_context'):
                calculated *= .75
            if abs(calculated - audit['strength_score']) > 1e-10:
                score_errors.append(dict(version=label, identity=identity, calculated=calculated, saved=audit['strength_score']))
    checks['all_saved_nonempty_profile_scores_recomputed'] = not score_errors
    checks['all97_changed_rows_have_recomputed_score_components'] = not any(tuple(r['identity']) in changed for r in score_unavailable)
    checks['empty_raw_profile_audits_unchanged'] = all(old_rows[tuple(r['identity'])] == new_rows[tuple(r['identity'])] for r in score_unavailable)
    path_checks = []
    contact_checks = []
    for entry in late['applied_paths']:
        b, part = entry['boundary'], entry['partition']
        start, end, sign = entry['contact_index'], entry['evaluated_through_index'], 1 if entry['kind'] == 'L' else -1
        previous = entry['subject_price']
        raw_path = already = extra = 0.
        steps_valid = [s['index'] for s in part['steps']] == list(range(start, end + 1))
        for step in part['steps']:
            i = step['index']
            actual = sign * (rows[i]['close'] - previous)
            deduction = step['already_excluded_positive_gain']
            steps_valid = steps_valid and abs(actual - step['directional_step']) <= 1e-8 and 0 <= deduction <= max(0., actual)
            proposed = 0. if i == start else (max(0., sign * (rows[i]['close'] - b['price'])) if i == start + 1 else max(0., actual))
            extra += max(0., min(max(0., actual), proposed) - deduction)
            already += deduction
            raw_path += abs(actual)
            previous = rows[i]['close']
        net = sign * (rows[end]['close'] - entry['subject_price'])
        same = lambda a, v: abs(a - v) <= 1e-8
        path_checks.append(steps_valid and b['known_index'] < start and b['verification_known_index'] == start - 1
            and all(i < start for i in b['proof_indices']) and entry['subject_origin_index'] < start
            and not any(sign * (rows[i]['close'] - b['price']) < 0 for i in range(start + 2, end + 1))
            and same(part['adjusted_displacement'], max(0., net - already - extra))
            and same(part['adjusted_path'], max(0., raw_path - already - extra)))
        key = (entry['subject_price'], entry['subject_origin_index'])
        source = raw_by[key]
        contact = next((e for e in source['structure']['events'] if e['index'] + offset == start and e['kind'] == entry['kind']), {})
        context = next((e for e in old_rows[key]['stopping_contacts'] if e['index'] == start and e['kind'] == entry['kind']), {})
        contact_checks.append(contact.get('confirms_level') is True and not contact.get('entry_context_only')
            and contact.get('role') in ('touch', 'near_touch') and contact.get('contact_rule') == 'close_wick'
            and contact.get('known_index', -1) + offset == start
            and context.get('basis') == 'rejection_tail' and context.get('known_index') == start)
    checks['all_saved_paths_independent_closed_arithmetic'] = bool(path_checks) and all(path_checks)
    checks['all_saved_paths_native_late_ordinary_contacts'] = bool(contact_checks) and all(contact_checks)
    checks['all_reclaims_first_opposite_close'] = all(
        entry['reclaim_index'] == next(i for i in range(entry['contact_index'] + 2, entry['evaluated_through_index'] + 1)
            if (1 if entry['kind'] == 'L' else -1) * (rows[i]['close'] - entry['boundary']['price']) < 0)
        for entry in late['reclaim_terminations'])
    # Public runner hashes attest actual code/data; verify them independently.
    checks['public_source_bindings_current'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in trial['source_hashes'].items())
    checks['mechanism_source_bindings_current'] = all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in read(STAGE / 'mechanism_review/report.json')['source_hashes'].items())
    evaluation = read(result / 'author_evaluation.json')
    coverage = read(STAGE / 'catalog_coverage.json')
    roles = read(STAGE / 'role_evaluation/report.json')
    causal_gate = read(STAGE / 'causal_credit_acceptance.json')
    failures = [v['id'] for v in evaluation['selection_overrides_evaluation']['selection_override_reviews'] if not v['passes']]
    checks['explicit119844_failure_not_hidden_by_April_pass'] = failures == ['A20261015_REMOVE119844'] and causal_gate['all_checks_passed'] is True
    checks['group_role_and_area_gaps_reported'] = roles['checks']['native71805_group_roles_pass'] is False and coverage['missing_catalog_area_ids'] == ['M05', 'M06', 'M07', 'M16']
    removed_details, added_details = [], []
    for key, old_row in old_rows.items():
        new_row = new_rows[key]
        if old_row['decision'] == 'kept' and new_row['decision'] != 'kept':
            seen = {}
            for path in late['applied_paths']:
                if path['subject_price'] == key[0] and path['subject_origin_index'] == key[1]:
                    boundary = path['boundary']
                    identity = (path['contact_index'], boundary['price'], boundary['origin_index'])
                    seen[identity] = dict(contact_index=path['contact_index'], contact_time=rows[path['contact_index']]['open_time_ms'],
                        boundary={k: boundary[k] for k in ('price', 'origin_index', 'known_index', 'proof_indices', 'verification_known_index', 'currently_chopped', 'working_selection_proved')})
            removed_details.append(dict(price=key[0], origin_index=key[1], origin_time=old_row['bsu_time'],
                before_score=old_row['strength_score'], after_score=new_row['strength_score'], reasons=new_row['reasons'],
                before_episodes=[dict(contact=e['best']['index'], known=e['best']['known_index'], distance_ATR=e['best']['distance_atr']) for e in old_row['reaction_episodes']],
                after_episodes=[dict(contact=e['best']['index'], known=e['best']['known_index'], distance_ATR=e['best']['distance_atr']) for e in new_row['reaction_episodes']],
                original_foundation_valid=old_row['origin_evidence']['original_foundation_valid'],
                confirmed_PN_route=old_row['origin_evidence']['confirmed_PN_research_route'], attribution_boundaries=list(seen.values())))
        if old_row['decision'] != 'kept' and new_row['decision'] == 'kept':
            added_details.append(dict(price=key[0], origin_index=key[1], origin_time=new_row['bsu_time'],
                own_score_unchanged=old_row['strength_score'] == new_row['strength_score'], previous_reasons=old_row['reasons'],
                former_representative=old_row.get('representative_price'), former_local_chop_parent=(old_row.get('local_chop_neighbor') or {}).get('parent_price')))
    preferences = read(T / 'author_88560_choice_20261029/source_preferences_v38.json')
    pair = next(p for p in preferences['preferences'] if p['id'] == 'P117_AUG23')
    author_instruction = read(T / 'prior_wick_stop_20261014/author_instruction.json')
    mirror_instruction = read(T / 'author_71805_mirror_20261023/author_reply.json')
    read(T / 'neighbor_spacing_20261015/author_question_resolution.json')
    read(T / 'origin_channel_role_20261015/author_instruction.json')
    checks['competing116998_source_preference_bound'] = pair['preferred']['reference_price'] == 117896.7 and pair['disfavored']['reference_price'] == 116998.0 and pair['status'] == 'explicit'
    checks['promotion_explicitly_refused'] = trial['active_candidate_promoted'] is False and not evaluation['passes_all_author_constraints']
    alias = raw_by[(67276., 601)]
    alias_members = [{k: e.get(k) for k in ('time', 'kind', 'price', 'role', 'confirms_level', 'entry_context_only')}
                     | {'full_index': e['index'] + offset} for e in alias['structure']['events']
                     if e['index'] + offset in (473, 482, 498, 516, 522, 601)]
    return dict(changed_rows=collateral['changed_row_count'], added_working=collateral['added_working'],
                removed_working=collateral['removed_working'], old_working_count=collateral['old_working_count'],
                new_working_count=collateral['new_working_count'], independently_reproduced_paths=len(path_checks),
                reclaim_terminations=len(late['reclaim_terminations']),
                changed_scores=sum(r['old_score'] != r['new_score'] for r in collateral['rows']),
                score_component_checks=2 * len(raw_by) - len(score_unavailable), score_component_errors=score_errors,
                score_component_unavailable=score_unavailable,
                changed_reaction_episode_rows=sum(r['old_reaction_episodes'] != r['new_reaction_episodes'] for r in collateral['rows']),
                increased_scores=[dict(price=r['price'], before=r['old_score'], after=r['new_score'],
                    reason='Existing channel penalty changes downstream of reaction/eligibility changes; not an invented positive reaction.') for r in collateral['rows'] if r['old_score'] < r['new_score']],
                removed_working_explanations=removed_details, added_working_explanations=added_details,
                source_priority_conflict=dict(pair_id=pair['id'], source_ids=pair['author_source_ids'],
                    preferred=pair['preferred']['reference_price'], disfavored_attribution_boundary=pair['disfavored']['reference_price'],
                    direct_instruction=author_instruction,
                    conclusion='An ordinary-mirror certificate of a locally rejected boundary cannot establish that its causal/working priority outranks the independently accepted PN foundation. No numeric retuning or price blacklist is justified.'),
                M06_source_author_reply=mirror_instruction,
                coverage_gaps=dict(reported=coverage['missing_catalog_area_ids'],
                    source_mappings=[r for r in coverage['rows'] if r['id'] in coverage['missing_catalog_area_ids']],
                    M05_alias_caveat='67276 Jun15 is a named participant of the accepted region, so fixed-Feb7 mapping failure alone is not proof that the author area vanished. Automatic joint source-role remapping was not established in this review.',
                    M05_replacement_native_named_members=alias_members,
                    M11_caveat='90025 was superseded as a mandatory author target; its removal is unapproved collateral, not a current mandatory-positive failure.'),
                failed_public_checks=[k for k,v in trial['checks'].items() if not v],
                failed_author_override_ids=failures,
                changed_matrix=[dict(price=r['price'], bsu_index=r['bsu_index'], old_decision=r['old_decision'], new_decision=r['new_decision'],
                    old_score=r['old_score'], new_score=r['new_score'], changed_fields=sorted(r['changed_fields'])) for r in collateral['rows']])


def main():
    checks, changes, full = tests()
    controls_only = '--controls-only' in sys.argv
    summary = None if controls_only else inspect_saved_result(checks, full)
    target_evidence = read(STAGE / 'mechanism_review/target_evidence.json')
    december = target_evidence['Dec1_collateral']
    scope_findings = [dict(
        case='December1 late ordinary contact of the already reviewed weak April origin',
        exact_new_author_label=False,
        source_marks_author_zero_credit_label=december['author_zero_credit_label'],
        boundary_observations=[dict(price=o['boundary']['price'], origin_index=o['boundary']['origin_index'],
            known_index=o['boundary']['known_index'], currently_chopped=o['boundary']['currently_chopped'],
            working_selection_proved=o['boundary']['working_selection_proved']) for o in december['observations']],
        before_episode_count=len(december['baseline']), after_episode_count=len(december['trial']),
        interpretation='Clock-valid structural mirror is not proof of causal/working priority; this collateral zero credit remains an engineering inference, not an author instruction.')]
    bind(Path(__file__))
    report = dict(schema='late_contact_independent_review_v1', all_checks_passed=all(checks.values()), checks=checks,
                  source_hashes=BOUND, candidate_changed_files=changes, public_result_review=summary,
                  semantic_scope_findings=scope_findings, universal_attribution_validity_established=False,
                  promote_candidate=False, source_priority_blocked=not controls_only,
                  review_decision='REJECT_BROAD_TRIAL' if not controls_only else 'CONTROL_ONLY_NOT_PROMOTION',
                  scope=dict(full_PN_or_selector_rerun=False, frozen_reports_modified=False, independent_synthetic_controls=True,
                             current_D1_saved_result_review=not controls_only),
                  limitations=[
                      'Precontact native mirror proof is structural evidence, not an author working label or full historical selected level.',
                      'Nearest qualified boundary attribution and terminating the old reaction on a closed reclaim remain a bounded engineering hypothesis.',
                      'A full saved current run plus these controls do not establish universal causal attribution or all-history/other-symbol correctness.',
                      'Known entry permissions, native contacts, LP roles, detector thresholds and catalog formation permissions are not broadened.'
                  ])
    dump('controls.json' if controls_only else 'report.json', report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], check_count=len(checks), failed=[k for k,v in checks.items() if not v],
        public_result=None if summary is None else {k:summary[k] for k in ('changed_rows','added_working','removed_working','independently_reproduced_paths')},
        promote_candidate=False), ensure_ascii=False))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
