"""Bounded saved-profile reselection for a source-bound PN/LP breakout ledger.

No discovery/PN rerun or active code edit. The hook is an isolated adaptation of
the previous causal_replay.make_departures; native episode search still runs.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'weak_68839_continuation_20261020'
PREFS = STAGE / 'source_preferences_v28.json'
HASHES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path, expected=None):
    path = Path(path).resolve()
    digest = sha(path)
    if expected is not None and digest != expected:
        raise ValueError('source hash mismatch: ' + str(path))
    HASHES[path.relative_to(ROOT).as_posix()] = digest
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding='utf-8-sig'))


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def make_departures(selection, helper, full_bars, offset, ledger, raw_identities,
                    proximity, diagnostics, refusals):
    """Patch only positive path accounting, retaining native search/aggregation."""
    source = inspect.getsource(selection.ordinary_departures)
    needle = '        entry_gain = 0.0\n'
    assert source.count(needle) == 1
    source = source.replace(needle, needle + '        entry_gain_steps = {}\n')
    needle = '                entry_gain += max(0.0, step)\n'
    assert source.count(needle) == 1
    source = source.replace(needle, needle + '                entry_gain_steps[i] = max(0.0, step)\n')
    needle = '            ordinary_path = max(0.0, path-entry_gain)\n'
    assert source.count(needle) == 1
    source = source.replace(needle, needle +
        '            adjusted = adjust_path(event, context, price, i, atr, entry_gain_steps)\n'
        '            if adjusted is not None:\n'
        "                ordinary_displacement = adjusted['adjusted_displacement']\n"
        "                ordinary_path = adjusted['adjusted_path']\n"
        '                distance = ordinary_displacement/atr\n')
    lookup = {}
    for row in ledger:
        identity = (row['origin_index'], row['origin_price'], row['origin_kind'])
        lookup.setdefault(identity, []).append(row)

    def adjust_path(event, context, price, last, atr, excluded):
        contact = event['index'] + offset
        identity = (contact, price, event['kind'])
        rows = lookup.get(identity, [])
        if not rows:
            return None
        reason = None
        if identity not in raw_identities:
            reason = 'ledger_identity_not_current_raw_origin'
        elif not event.get('confirms_level') or event.get('entry_context_only'):
            reason = 'origin_not_native_ordinary_confirmation'
        elif event.get('known_index', event['index']) > event['index']:
            reason = 'origin_contact_not_yet_known_at_origin_close'
        elif not context or context.get('basis') != 'rejection_tail':
            reason = 'native_context_not_rejection_tail'
        elif context.get('known_index', event['index'] + 1) > event['index']:
            reason = 'stopping_context_not_known_at_origin_close'
        elif last + offset <= contact:
            reason = 'no_closed_next_bar'
        if reason:
            refusals[(identity, reason)] = dict(origin_index=contact, price=price,
                kind=event['kind'], reason=reason)
            return None
        candidates = []
        for row in rows:
            if row['chain_known_index'] > last + offset:
                refusals[(identity, 'chain_not_yet_closed')] = dict(origin_index=contact,
                    price=price, kind=event['kind'], reason='chain_not_yet_closed')
                continue
            observations = helper.observe_next_close_cross(
                full_bars[:last + offset + 1], contact, event['kind'], price, atr,
                [row['boundary']], proximity)
            valid = [o for o in observations if o['eligible_for_attribution_review']]
            if not valid:
                refusals[(identity, 'existing_boundary_contract_refused')] = dict(
                    origin_index=contact, price=price, kind=event['kind'],
                    reason='existing_boundary_contract_refused', observations=observations,
                    close_distance_atr=abs(full_bars[contact]['close']-row['boundary']['price'])/atr,
                    existing_close_near_atr=proximity)
                continue
            candidates.append((valid[0], row))
        if not candidates:
            return None
        observation, row = min(candidates, key=lambda pair: (
            pair[0]['distance_close_to_boundary_atr'], pair[1]['boundary']['price'],
            pair[1]['boundary']['origin_index']))
        result = helper.breakout_path_partition(
            full_bars, contact, last + offset, event['kind'], price, atr, observation,
            {i + offset: gain for i, gain in excluded.items()})
        if not result['applied']:
            return None
        diagnostics[(price, contact, event['kind'], last + offset)] = dict(
            price=price, origin_index=contact, origin_kind=event['kind'],
            evaluated_through_index=last+offset, source_chain=row,
            native_origin_event=deepcopy(event), native_stopping_context=deepcopy(context),
            native_context_index_offset=offset, observation=observation, partition=result)
        return result

    namespace = dict(selection.__dict__, adjust_path=adjust_path)
    exec(compile(source, '<isolated_source_bound_chain_departures>', 'exec'), namespace)
    return namespace['ordinary_departures'], source


def evaluate(snapshot_path, working_path, output):
    evaluator = T / 'remaining_strength_review_20261020/evaluate_working_targets.py'
    bind(evaluator)
    cmd = [sys.executable, '-X', 'utf8', '-B', str(evaluator),
        '--preferences', str(PREFS), '--preselection', str(OUT/'preselection.json'),
        '--snapshot', str(snapshot_path), '--working-selection', str(working_path),
        '--preselection-offset', '152', '--symbol', 'BTCUSDT', '--interval', '1d',
        '--output', str(output)]
    result = subprocess.run(cmd, cwd=ROOT, text=True, encoding='utf-8', capture_output=True)
    if result.returncode not in (0, 1) or not output.exists():
        raise RuntimeError(result.stdout + result.stderr)
    evaluated = read(output)
    for path, digest in evaluated['source_hashes'].items():
        bind(ROOT/path, digest)
    if result.returncode != (0 if evaluated['passes_all_author_constraints'] else 1):
        raise AssertionError('evaluator status mismatch')
    print(result.stdout.strip(), flush=True)
    return evaluated


def failed_constraints(evaluation):
    legacy = evaluation['legacy_evaluation']
    return [label for key in ('failed_unary_ids', 'failed_pair_ids',
        'failed_manual_target_ids', 'failed_scoped_selection_ids') for label in legacy.get(key, [])] + \
        evaluation['selection_overrides_evaluation']['failed_selection_override_ids']


def main():
    bind(Path(__file__))
    ledger_source = read(STAGE/'chain_observer/ledger.json')
    ledger_report = ledger_source
    if not ledger_report['all_checks_passed']:
        raise ValueError('chain observer checks failed')
    for path, digest in ledger_report['source_hashes'].items():
        bind(ROOT/path, digest)
    ledger = []
    for observation in ledger_source['observations']:
        row = deepcopy(observation)
        verification = row['boundary']['causal_verification']
        if verification['passed'] is not True or not row['prior_boundary_independent_of_origin']:
            raise ValueError('unproven chain cannot be supplied to strength accounting')
        row['origin_kind'] = row['kind']
        row['chain_known_index'] = row['observation_known_index']
        row['boundary']['attribution_mode'] = 'known_origin'
        ledger.append(row)
    candidate_hashes = {p.relative_to(ROOT).as_posix(): sha(p)
        for p in (BASE/'candidate').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    HASHES.update(candidate_hashes)
    runtime = read(STAGE/'runtime_before.json')
    fixture = module(T/'confirmed_limit_strength_20261019/mechanism_experiment.py', '_chain_native_fixture')
    prior_replay = module(T/'directional_reaction_resume_20261020/causal_replay/run_replay.py', '_chain_prior_replay')
    prior_replay.BASE = BASE
    source = inspect.getsource(fixture.fixture)
    needle = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle) == 1
    namespace = dict(fixture.__dict__, BASE=BASE, PREFS_PATH=PREFS)
    exec(compile(source.replace(needle, 'PREFS_PATH'), '<active_chain_fixture>', 'exec'), namespace)
    started = time.perf_counter()
    c = namespace['fixture'](BASE/'candidate')
    fixture_seconds = time.perf_counter()-started
    HASHES.update(c['bindings'])
    helper = module(T/'breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py', '_chain_path_helper')
    detector_source = (BASE/'candidate/engine/detector_prototype.py').read_text(encoding='utf-8')
    proximity = float(re.search(r'^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)', detector_source, re.M)[1])
    market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    full_bars = [b for b in market['bars'] if b['open_time_ms']+86400000 <= c['snap']['as_of_ms']]
    assert len(full_bars) == 701 and c['offset'] == 152
    assert all(b.open_time == full_bars[i+c['offset']]['open_time_ms'] for i,b in enumerate(c['bars']))
    raw_identities = {(r['bsu_index']+c['offset'], r['price'],
        'H' if abs(c['bars'][r['bsu_index']].high-r['price']) <= abs(c['bars'][r['bsu_index']].low-r['price']) else 'L')
        for r in c['rows']}
    for row in ledger:
        assert (row['origin_index'],row['origin_price'],row['origin_kind']) in raw_identities
        assert row['chain_known_index'] == row['origin_index']+1 < len(full_bars)
        assert row['boundary']['known_index'] < row['origin_index']-2
        assert row['boundary']['verification_known_index'] < row['origin_index']-2
        assert row['LP']['known_index'] == row['LP']['index'] == row['origin_index']-1
        assert row['LP']['role'] == 'false_breakout'
        assert row['boundary']['attribution_mode'] == 'known_origin'
    selection = c['selection']
    original = selection.ordinary_departures
    outcomes = {}
    hook_source = None
    for mode, supplied in (('empty_ledger', []), ('chain_ledger', ledger)):
        diagnostics, refusals = {}, {}
        hook, generated = make_departures(selection, helper, full_bars, c['offset'], supplied,
            raw_identities, proximity, diagnostics, refusals)
        if hook_source is None: hook_source = generated
        else: assert hook_source == generated
        selection.ordinary_departures = hook
        started = time.perf_counter()
        try:
            levels, selected, audit = fixture.replay(c, selection.select_working_levels)
        finally:
            selection.ordinary_departures = original
        outcomes[mode] = dict(levels=levels, selected=selected,
            audit=c['h'].rebase_bar_indices(audit,c['offset']),
            diagnostics=list(diagnostics.values()), refusals=list(refusals.values()),
            seconds=time.perf_counter()-started)
        if mode == 'empty_ledger':
            assert outcomes[mode]['audit'] == c['snap']['selection_audit'], 'baseline replay mismatch'
        print(json.dumps(dict(mode=mode, raw=len(audit), selected=len(selected),
            partitions=len(diagnostics), seconds=outcomes[mode]['seconds'])), flush=True)
    control, trial = outcomes['empty_ledger'], outcomes['chain_ledger']
    before, after = ({r['price']:r for r in item['audit']} for item in (control,trial))
    old_kept, new_kept = ({r.price for r in item['selected']} for item in (control,trial))
    changes = [dict(price=p, origin_index=before[p]['bsu_index'], origin_time=before[p]['bsu_time'],
        before_score=before[p]['strength_score'], after_score=after[p]['strength_score'],
        before_decision=before[p]['decision'], after_decision=after[p]['decision'],
        changed_fields=sorted(k for k in set(before[p])|set(after[p]) if before[p].get(k)!=after[p].get(k)),
        before=before[p], after=after[p]) for p in before if before[p]!=after[p]]
    shown = prior_replay.native_display(c, trial['selected'])
    snap = deepcopy(c['snap'])
    snap['selection_audit'] = trial['audit']
    snap['levels'] = c['h'].rebase_bar_indices([asdict(x) for x in shown], c['offset'])
    kept_ids = {(r['bsu_index'],r['price']) for r in trial['audit'] if r['decision']=='kept'}
    shown_ids = {(r['bsu_index'],r['price']) for r in snap['levels']}
    observation = snap['historical_mirror_observation']
    for group in (observation['eligibility'],observation['relation_refusals'],snap['historical_mirror_relations']):
        for row in group:
            identity=(row.get('origin_index',row.get('index')),row.get('quoted_price',row.get('price')))
            row['selected_in_working_snapshot']=identity in kept_ids
            row['returned_in_snapshot']=identity in shown_ids
    snap['bounded_reselection']=dict(method='source_bound_PN_LP_chain_breakout_path_partition',
        full_discovery_rerun=False, PN_graph_recomputed=False, all_saved598_reselected=True,
        general_promotion_allowed=False, production_promoted=False)
    working=dict(as_of_ms=snap['as_of_ms'],selection=sorted(
        [r for r in trial['audit'] if r['decision']=='kept'],key=lambda r:r['price']),
        selection_count=len(new_kept),production_promoted=False)
    write(OUT/'snapshot.json',snap)
    write(OUT/'working_selection.json',working)
    write(OUT/'audit_global.json',trial['audit'])
    # Preserve the raw export byte-for-byte: it is an input, not recomputed geometry.
    (OUT/'preselection.json').write_bytes((BASE/'result/preselection.json').read_bytes())
    write(OUT/'applied_paths.json',trial['diagnostics'])
    write(OUT/'skipped_paths.json',trial['refusals'])
    (OUT/'ordinary_departures_in_process.py').write_text(hook_source,encoding='utf-8')
    baseline_eval = evaluate(BASE/'result/snapshot.json',BASE/'result/working_selection.json',OUT/'baseline_author_evaluation.json')
    evaluated = evaluate(OUT/'snapshot.json',OUT/'working_selection.json',OUT/'author_evaluation.json')
    for path in ('audit_global.json','applied_paths.json','skipped_paths.json','ordinary_departures_in_process.py'):
        bind(OUT/path)
    prefs = read(PREFS)
    pairs = [dict(id=p['id'],preferred_selected=p['preferred']['reference_price'] in new_kept,
        disfavored_selected=p['disfavored']['reference_price'] in new_kept)
        for p in prefs['preferences'] if p.get('exact_origin_learning_eligible')]
    diagnostics = trial['diagnostics']
    checks=dict(
        baseline_all598_audits_exact=control['audit']==c['snap']['selection_audit'] and len(before)==len(after)==598,
        empty_ledger_no_partition=control['diagnostics']==[] and control['refusals']==[],
        raw_identities_preserved={(p,r['bsu_index']) for p,r in before.items()}=={(p,r['bsu_index']) for p,r in after.items()},
        raw_preselection_bytes_preserved=sha(OUT/'preselection.json')==sha(BASE/'result/preselection.json'),
        native_geometry_contact_roles_unchanged=all(a.structure==b.structure for a,b in zip(control['levels'],trial['levels'])),
        original_function_restored=selection.ordinary_departures is original,
        exact_origin_quote_kind_and_rejection_tail_only=all(
            (d['origin_index'],d['price'],d['origin_kind']) in raw_identities
            and d['source_chain']['origin_index']==d['origin_index']
            and d['source_chain']['origin_price']==d['price']
            and d['source_chain']['origin_kind']==d['origin_kind']
            and d['native_origin_event']['confirms_level'] is True
            and not d['native_origin_event'].get('entry_context_only')
            and d['native_stopping_context']['basis']=='rejection_tail' for d in diagnostics),
        existing_close_near_threshold_not_overridden=all(
            d['observation']['existing_close_near_atr']==proximity
            and d['observation']['distance_close_to_boundary_atr']<=proximity for d in diagnostics),
        foundation_known_before_PN_and_chain_closed_before_applied=all(
            d['source_chain']['boundary']['known_index']<d['origin_index']-2
            and d['source_chain']['chain_known_index']<=d['evaluated_through_index'] for d in diagnostics),
        no_double_LP_deduction_or_negative_step_removal=all(
            0<=step['breakout_excluded_positive_gain']<=max(0.,step['directional_step'])-step['already_excluded_positive_gain']+1e-9
            and (step['directional_step']>=0 or step['breakout_excluded_positive_gain']==0)
            for d in diagnostics for step in d['partition']['steps']),
        same_bar_wick_displacement_preserved=all(d['partition']['steps'][0]['breakout_excluded_positive_gain']==0 for d in diagnostics),
        snapshot_and_working_metadata_integrity=all(evaluated['legacy_evaluation']['integrity'].values())
            and all(evaluated['selection_overrides_evaluation']['integrity'].values()),
        both_author_evaluations_include_selection_overrides=all(
            len(e['selection_overrides_evaluation']['selection_override_reviews'])==len(prefs['selection_overrides'])
            for e in (baseline_eval,evaluated)),
        candidate_unchanged=all(sha(ROOT/p)==h for p,h in candidate_hashes.items()),
        runtime191_unchanged=len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items()),
        all_bound_sources_unchanged=all(sha(ROOT/p)==h for p,h in HASHES.items()))
    report=dict(schema='source_bound_PN_LP_chain_saved598_shadow_v1',
        scope=dict(BASE=BASE.relative_to(ROOT).as_posix(),preferences=PREFS.relative_to(ROOT).as_posix(),
            full_closed_bars=len(full_bars),local_offset=c['offset'],full_discovery_or_PN_rerun=False,
            native_episodes_origin_evidence_all598_recomputed=True,only_supplied_chain_ledger=True,
            other_unmatched_contexts_unchanged=True,temporary_in_process_hook_only=True,
            author_prices_and_dates_used_only_for_evaluation=True),
        existing_close_near_atr=proximity,expected_matching_observations=len(ledger),
        counts=dict(raw=len(after),baseline_working=len(old_kept),working=len(new_kept),displayed=len(shown),
            changed_audit_rows=len(changes),changed_scores=sum(before[p]['strength_score']!=after[p]['strength_score'] for p in before),
            ledger_rows=len(ledger),partitioned_origin_identities=len({(d['origin_index'],d['price'],d['origin_kind']) for d in diagnostics}),
            applied_path_evaluations=len(diagnostics),skipped_path_reasons=len(trial['refusals'])),
        selected_removed=sorted(old_kept-new_kept),selected_added=sorted(new_kept-old_kept),
        changes=changes,old10=pairs,old10_pass=len(pairs)==10 and all(p['preferred_selected'] and not p['disfavored_selected'] for p in pairs),
        quality=dict(baseline_failed_ids=failed_constraints(baseline_eval),trial_failed_ids=failed_constraints(evaluated),
            baseline_pass=baseline_eval['passes_all_author_constraints'],trial_pass=evaluated['passes_all_author_constraints'],
            all_author_role_strength_claims_evaluated=False),
        reviewed_cases={str(p):dict(before=before[p],after=after[p]) for p in
            (80092.3,81787.,83774.3,68839.,95700.1,107432.6,117896.7,90025.,85211.1,100688.,104203.9,120321.,119844.9)},
        elapsed_seconds=dict(fixture=fixture_seconds,empty_ledger=control['seconds'],chain_ledger=trial['seconds']),
        decision=dict(general_promotion_allowed=False,active_candidate_switch_allowed=False,production_allowed=False,
            complete_strength_fix_claimed=False,engineering_pattern_not_universal_author_rule=True,
            no_change_is_valid_skip_diagnostic=not bool(diagnostics)),
        checks=checks,all_checks_passed=all(checks.values()),source_hashes=HASHES)
    write(OUT/'replay_report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),
        failed=[k for k,v in checks.items() if not v],counts=report['counts'],
        removed=report['selected_removed'],added=report['selected_added'],quality=report['quality'])),flush=True)
    assert report['all_checks_passed']


if __name__=='__main__':
    main()
