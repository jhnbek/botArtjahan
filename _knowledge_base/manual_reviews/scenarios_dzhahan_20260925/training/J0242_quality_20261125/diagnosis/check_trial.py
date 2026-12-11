"""Independent saved-profile controls; no discovery, selector replay or code edits."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
T = STAGE.parent
BASE = T / 'chop_contact_reinforcement_20261124'
spec = importlib.util.spec_from_file_location('_J0242_review_common', T / 'author_88560_group_20261124/common.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
read, sha, rel = c.read, c.sha, c.rel
DAY = c.DAY


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def quality_view(record):
    view = record.get('channel_standalone_stop_quality')
    if view:
        return dict(record, reaction_episodes=view['reaction_episodes'],
                    origin_evidence=view['filtered_origin_evidence'], stopping_contacts=view['stopping_contacts'])
    return record


def main():
    mods = c.package(STAGE / 'candidate', '_J0242_review_trial')
    c.package(BASE / 'candidate', '_J0242_review_base')
    trial = importlib.import_module('_J0242_review_trial.engine.side_channel_quality')
    legacy = importlib.import_module('_J0242_review_base.engine.side_channel_quality')
    hm = importlib.import_module('_J0242_review_trial.engine.historical_second_crossing')
    d = mods['engine.level_discovery']
    bindings = {c.MARKET, STAGE / 'candidate/engine/side_channel_quality.py',
                BASE / 'candidate/engine/side_channel_quality.py', HERE / 'check_trial.py'}
    first_stage = {'no_confirmed_structural_basis', 'explicit_user_rejection', 'no_fast_strong_reaction',
                   'weak_price_origin', 'insufficient_clean_confirmations', 'unresolved_chop'}

    def fixture(date):
        ap = BASE / 'replays' / date / 'selection_audit.json'
        sp = BASE / 'replays' / date / 'snapshot.json'
        pp = T / 'author_88560_group_20261124/prefixes' / date / 'preselection.json'
        cp = pp.parent / 'selection_params.json'
        bindings.update((ap, sp, pp, cp))
        snapshot = read(sp)
        rows = [r for r in read(c.MARKET)['bars'] if r['open_time_ms'] + DAY <= snapshot['as_of_ms']]
        bars = [d.Bar(r['open_time_ms'], *(r[k] for k in ('open', 'high', 'low', 'close')), 0.) for r in rows]
        records = {r['price']: r for r in read(ap)}
        offset = read(cp)['working_offset']
        profiles = {r['price']: hm._rebase(r.get('structure') or {}, offset) for r in read(pp)}
        eligible = {p for p, r in records.items() if not first_stage.intersection(r['reasons'])}
        base = {p: r.get('channel_standalone_stop_quality', {}).get('native_admission_score',
                r.get('ordinary_strength_before_current_leg', r.get('ordinary_strength_before_channel_role',
                r['native_admission_strength_score']))) for p, r in records.items()}
        channels, seen = [], set()
        for pd in profiles.values():
            for ch in pd.get('channels', []):
                key = json.dumps(ch, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    channels.append(ch)
        return dict(bars=bars, records=records, profiles=profiles, eligible_prices=eligible,
                    base_scores=base, channels=channels, offset=offset)

    jan, current = fixture('2026-01-14'), fixture('current')
    def run(f, price=115749., *, helper=trial, pd=None, rd=None, ch=None, rs=None, ps=None, bs=None, es=None, bb=None):
        profile = f['profiles'][price] if pd is None else pd
        record = quality_view(f['records'][price]) if rd is None else rd
        return helper.review_side_channel_quality(f['bars'] if bb is None else bb,
            SimpleNamespace(price=price, bsu_index=profile.get('bsu_index')), profile, record,
            channels=f['channels'] if ch is None else ch, records=f['records'] if rs is None else rs,
            profiles=f['profiles'] if ps is None else ps, base_scores=f['base_scores'] if bs is None else bs,
            eligible_prices=f['eligible_prices'] if es is None else es)

    original = digest([jan['records'], jan['profiles'], current['records'], current['profiles']])
    original_files = {rel(p): sha(p) for p in bindings}
    primary = run(jan)
    checks = {}
    checks['real_january_target_legacy_none_trial_review'] = run(jan, helper=legacy) is None and primary is not None
    assert primary is not None, 'Real January fixture did not reach trial route'
    checks['real_january_563_native_profiles_449_closed_bars'] = len(jan['records']) == len(jan['profiles']) == 563 and len(jan['bars']) == 449
    checks['real_target_origin_and_episode'] = primary['contact_index'] == 369 and primary['physical_reaction']['end_index'] == 378
    checks['real_independent_upper_origin_295_to_301'] = primary['same_side_native_witness']['origin_index'] == 295 and primary['same_side_native_witness']['reaction']['end_index'] == 301
    checks['real_channel_uses_existing_eligible_edges'] = primary['same_side_boundary_price'] == 123742.2 and primary['opposite_boundary_price'] == 111950. and {123742.2, 111950.}.issubset(jan['eligible_prices'])
    checks['multibar_schema_and_reason'] = primary['schema'] == 'current_multibar_same_side_channel_quality_review_v1' and primary['reason'] == 'single_multibar_local_rejection_below_independent_same_side_boundary'
    checks['own_physical_oct26_nov4_intact'] = primary['physical_reaction'] == quality_view(jan['records'][115749.])['reaction_episodes'][0]
    checks['quality_clock_uses_full_departure_close'] = primary['quality_evidence_known_at_ms'] == jan['bars'][378].open_time + DAY
    checks['geometry_may_end_before_physical_reaction_without_truncation'] = primary['channel']['end_index'] == 371 < primary['physical_reaction']['end_index']
    checks['proof_is_current_not_historical_or_causal_transfer'] = not primary['earliest_historical_admission_or_trade_claimed'] and not primary['reaction_causally_allocated_to_boundary'] and not primary['historical_boundary_at_subject_contact_claimed']

    negatives = {}
    def neg(label, **kw):
        negatives[label] = run(jan, **kw) is None
    pd0, rd0 = jan['profiles'][115749.], quality_view(jan['records'][115749.])
    def record_change(label, fn):
        rd = deepcopy(rd0)
        fn(rd)
        neg(label, rd=rd)
    neg('no_recorded_channel', ch=[])
    ch = deepcopy(jan['channels'])
    for v in ch:
        v['known_time'] = '2030-01-01T00:00:00+00:00'
    neg('future_channel_not_available', ch=ch)
    record_change('confirmed_inflection_preserved', lambda r: r.update(confirmed_inflection=True))
    record_change('independent_held_limit_basis_preserved', lambda r: r.update(independent_held_limit_basis={'verified_existing_proof': True}))
    record_change('two_independent_episodes_outside_route', lambda r: r['reaction_episodes'].append(deepcopy(r['reaction_episodes'][0])))
    for label, key, value in [('future_known', 'known_index', len(jan['bars'])),
                              ('known_before_end', 'known_index', 377),
                              ('bool_known_invalid', 'known_index', True),
                              ('explicit_end_mismatch', 'reaction_end_index', 377)]:
        record_change(label, lambda r, k=key, v=value: r['reaction_episodes'][0]['best'].__setitem__(k, v))
    for label, end in [('end_before_start', 368), ('future_end', len(jan['bars'])), ('bool_end_invalid', True)]:
        record_change(label, lambda r, v=end: r['reaction_episodes'][0].__setitem__('end_index', v))
    for basis in ('incoming_stop', 'clean_hold', ''):
        record_change('basis_' + (basis or 'missing') + '_outside_route',
                      lambda r, v=basis: r['reaction_episodes'][0]['best']['stopping_context'].__setitem__('basis', v))
    record_change('context_delayed_outside_route', lambda r: r['reaction_episodes'][0]['best']['stopping_context'].__setitem__('known_index', 370))
    record_change('formation_chop_not_ordinary_standalone', lambda r: r['reaction_episodes'][0]['best']['stopping_context'].__setitem__('formation_chop', [369]))
    for label, values in [('own_LP_not_ordinary', dict(role='false_breakout', confirms_level=False, entry_context_only=True)),
                          ('delayed_contact_not_ordinary_ready_at_start', dict(known_index=370)),
                          ('wrong_actual_contact_wick', dict(price=jan['bars'][369].high + 1)),
                          ('wrong_contact_timestamp', dict(time='2025-10-27T00:00:00+00:00'))]:
        pd = deepcopy(pd0)
        next(e for e in pd['events'] if e['index'] == 369 and e['kind'] == 'H').update(values)
        neg(label, pd=pd)
    pd = deepcopy(pd0)
    pd['channels'] = [dict(primary['channel'], upper=115749., visits=[{'index': 369, 'side': 'H'}])]
    neg('recorded_own_boundary_wave_preserved', pd=pd)
    bs = dict(jan['base_scores']); bs[123742.2] = bs[115749.]
    neg('equal_same_side_strength_no_rejection', bs=bs)
    bs = dict(jan['base_scores']); bs[111950.] = bs[123742.2]; bs[123742.2] = 0
    neg('stronger_opposite_cannot_replace_same_side', bs=bs)
    neg('boundary_must_be_initially_eligible', es=jan['eligible_prices'] - {123742.2})
    neg('subject_must_be_initially_eligible', es=jan['eligible_prices'] - {115749.})
    ps = deepcopy(jan['profiles']); ps[123742.2]['strong'] = False
    neg('geometrically_unqualified_edge_not_used', ps=ps)
    ps = deepcopy(jan['profiles']); ps[123742.2]['price'] += 1
    neg('edge_exact_origin_identity_required', ps=ps)
    rs = deepcopy(jan['records']); rs[123742.2]['origin_evidence']['own_reactions'] = []
    neg('edge_requires_own_native_reaction', rs=rs)
    rs = deepcopy(jan['records']); rs[123742.2]['origin_evidence']['own_reactions'] = deepcopy(rd0['reaction_episodes'])
    neg('subject_reaction_not_independent_edge_proof', rs=rs)
    rs = deepcopy(jan['records'])
    for ep in rs[123742.2]['origin_evidence']['own_reactions']:
        ep['best']['known_index'] = len(jan['bars'])
    neg('future_boundary_witness_unavailable', rs=rs)
    neg('prefix_before_subject_reaction_close', bb=jan['bars'][:378])
    checks['prefix_at_subject_reaction_close_available'] = run(jan, bb=jan['bars'][:379]) is not None
    rd = deepcopy(rd0); rd['reaction_episodes'][0]['best']['known_index'] = 390
    delayed = run(jan, rd=rd)
    checks['later_known_clock_never_backdated'] = delayed is not None and delayed['quality_evidence_known_at_ms'] == jan['bars'][390].open_time + DAY
    neg('prefix_before_delayed_known_unavailable', rd=rd, bb=jan['bars'][:390])

    # Real PN contract exercised directly, not merely a monkeypatched result.
    # A synthetic earlier origin is intentional: the actual target's origin is
    # inside the channel and must NOT be granted a PN exception from a tag alone.
    rd = deepcopy(rd0); pd = deepcopy(pd0)
    rd['origin_evidence'].update(confirmed_PN_research_route=True, PN_route_known_index=280)
    checks['PN_tag_with_late_origin_does_not_bypass'] = run(jan, rd=rd) is not None
    rd['bsu_index'] = pd['bsu_index'] = 270
    neg('verified_prior_PN_foundation_preserved', rd=rd, pd=pd)
    rd['origin_evidence']['PN_route_known_index'] = 369
    checks['PN_known_at_contact_not_prior_does_not_bypass'] = run(jan, rd=rd, pd=pd) is not None

    hook_controls = {}
    for module, function in [('mirror_group_admission', 'mirror_group_reinforcement'),
                             ('limit_group_admission', 'limit_group_reinforcement')]:
        m = importlib.import_module('_J0242_review_trial.engine.' + module)
        previous = getattr(m, function)
        setattr(m, function, lambda *a, **kw: {'verified_existing_route': True})
        try:
            hook_controls[function + '_consumer_preserved'] = run(jan) is None
        finally:
            setattr(m, function, previous)

    # Stronger overlap proof than the old same-bar check: a boundary starting
    # inside, at either endpoint, or crossing the subject interval is shared.
    intervals = {}
    for start, end, expected in [(375, 377, False), (375, 385, False), (360, 370, False),
                                 (378, 380, False), (369, 371, False), (360, 368, True), (379, 381, True)]:
        p = dict(price=jan['bars'][start].high, bsu_index=start, kind='H', events=[dict(index=start,
                 kind='H', role='touch', confirms_level=True, known_index=start)])
        e = dict(index=start, end_index=end, best=dict(index=start, kind='H', known_index=end,
                 reaction_end_index=end, quality=1., distance_atr=1., stopping_context=dict(basis='rejection_tail', known_index=start)))
        r = dict(origin_evidence=dict(own_reactions=[e]))
        actual = trial._side_witness(jan['bars'], p, r, 'H', 369, 378)
        intervals[f'{start}_{end}'] = dict(expected_independent=expected, is_independent=actual is not None,
                                          passed=(actual is not None) == expected)
        if start == 375 and end == 377:
            checks['interior_overlap_regression_exposes_old_point_only_contract'] = legacy._side_witness(jan['bars'], p, r, 'H', 369) is not None and actual is None
        checks[f'optional_subject_end_backcompat_{start}_{end}'] = trial._side_witness(jan['bars'], p, r, 'H', 369) == legacy._side_witness(jan['bars'], p, r, 'H', 369)

    # Reflect the real fixture, without changing chronology, strength or clocks.
    center = 300000.
    def flip(value):
        if isinstance(value, list):
            return [flip(v) for v in value]
        if not isinstance(value, dict):
            return 'L' if value == 'H' else 'H' if value == 'L' else value
        out = {}
        for key, v in value.items():
            if key == 'lower': out['upper'] = center - v
            elif key == 'upper': out['lower'] = center - v
            elif key in ('price', 'selected_price', 'origin_price', 'displaced_price', 'representative_price') and isinstance(v, (int, float)):
                out[key] = center - v
            else: out[key] = flip(v)
        return out
    reflected = dict(bars=[d.Bar(b.open_time, center-b.open, center-b.low, center-b.high, center-b.close, 0.) for b in jan['bars']],
        records={center-p: flip(r) for p, r in jan['records'].items()},
        profiles={center-p: flip(pv) for p, pv in jan['profiles'].items()}, channels=flip(jan['channels']),
        base_scores={center-p: s for p, s in jan['base_scores'].items()},
        eligible_prices={center-p for p in jan['eligible_prices']})
    reflection = run(reflected, center-115749.)
    checks['real_fixture_mirror_symmetric'] = reflection is not None and reflection['kind'] == 'L' and reflection['same_side_boundary_price'] == center-primary['same_side_boundary_price'] and reflection['physical_reaction']['end_index'] == 378 and reflection['quality_evidence_known_at_ms'] == primary['quality_evidence_known_at_ms']

    # This older source is the actual same-bar positive example for the existing
    # policy. Check entire returned proof equality against accepted baseline.
    old = T / 'author_91227_rejection_20261123/public_result'
    oldsp, oldpp = old / 'snapshot.json', old / 'preselection.json'
    bindings.update((oldsp, oldpp))
    snapshot = read(oldsp)
    oldf = dict(current)
    oldf['records'] = {r['price']: r for r in snapshot['selection_audit']}
    oldf['profiles'] = {r['price']: hm._rebase(r.get('structure') or {}, 152) for r in read(oldpp)}
    oldf['eligible_prices'] = {p for p, r in oldf['records'].items() if not first_stage.intersection(r['reasons'])}
    oldf['base_scores'] = {p: r.get('channel_standalone_stop_quality', {}).get('native_admission_score', r.get('ordinary_strength_before_current_leg', r.get('ordinary_strength_before_channel_role', r['native_admission_strength_score']))) for p, r in oldf['records'].items()}
    oldf['channels'] = list({json.dumps(ch, sort_keys=True): ch for pd in oldf['profiles'].values() for ch in pd.get('channels', [])}.values())
    oldproof, newoldproof = run(oldf, 90422., helper=legacy), run(oldf, 90422.)
    checks['old_samebar_positive_entire_proof_unchanged'] = oldproof is not None and newoldproof == oldproof
    checks['old_samebar_schema_preserved'] = newoldproof is not None and newoldproof['schema'] == 'current_same_side_channel_quality_review_v1'

    # Observational helper scan is not integrated selection: it includes already
    # rejected profiles and never restores a representative after pruning.
    observations, actual_exceptions = {}, {}
    for date, f in [('2026-01-14', jan), ('current', current)]:
        observed = []
        proofs = {'mirror': [], 'limit': [], 'prior_PN': []}
        for price, record in f['records'].items():
            result = run(f, price)
            oldresult = run(f, price, helper=legacy)
            if result is not None:
                observed.append(dict(price=price, saved_decision=record['decision'], saved_reasons=record['reasons'],
                    legacy_also_rejects=oldresult is not None, review=result))
            pd, rd = f['profiles'][price], quality_view(record)
            if not pd: continue
            for key, module, fn in [('mirror', 'mirror_group_admission', 'mirror_group_reinforcement'),
                                    ('limit', 'limit_group_admission', 'limit_group_reinforcement')]:
                m = importlib.import_module('_J0242_review_trial.engine.' + module)
                proof = getattr(m, fn)(f['bars'], pd, rd)
                if proof is not None:
                    proofs[key].append(dict(price=price, proof=proof, review_is_none=result is None))
            level = SimpleNamespace(price=price, bsu_index=pd['bsu_index'])
            for channel in f['channels']:
                if mods['engine.level_selection'].prior_confirmed_PN_foundation(level, rd, channel):
                    proofs['prior_PN'].append(dict(price=price, channel=channel,
                        PN_route_known_index=rd['origin_evidence']['PN_route_known_index'], review_is_none=result is None))
                    break
        observations[date], actual_exceptions[date] = observed, proofs
    checks['actual_existing_exception_proofs_preserved'] = all(p['review_is_none'] for bykind in actual_exceptions.values() for seq in bykind.values() for p in seq)
    checks['input_profiles_own_physical_ordinary_LP_native_unchanged'] = original == digest([jan['records'], jan['profiles'], current['records'], current['profiles']])
    checks['source_files_unchanged'] = all(sha(c.ROOT / path) == value for path, value in original_files.items())
    changed = []
    for p in sorted((STAGE / 'candidate').rglob('*.py')):
        counterpart = BASE / 'candidate' / p.relative_to(STAGE / 'candidate')
        if not counterpart.exists() or sha(p) != sha(counterpart): changed.append(p.relative_to(STAGE / 'candidate').as_posix())
    checks['only_side_channel_quality_python_changed'] = changed == ['engine/side_channel_quality.py']
    checks['negative_controls_pass'] = all(negatives.values())
    checks['existing_exception_consumer_hooks_preserved'] = all(hook_controls.values())
    checks['full_interval_independence_controls_pass'] = all(v['passed'] for v in intervals.values())
    result = dict(schema='J0242_independent_saved_profile_trial_controls_v1', checks=checks, negatives=negatives,
        hook_controls=hook_controls, synthetic_witness_intervals=intervals, primary=primary, reflection=reflection,
        old_samebar_proof=newoldproof, observations=observations, actual_exception_proofs=actual_exceptions,
        source_bindings={rel(p): sha(p) for p in sorted(bindings)},
        all_checks_passed=all(checks.values()),
        limits=['Saved initial reason reconstruction approximates pre-channel eligibility; integrated replay must bind actual eligibility.',
                'Observational helper scan is not selector output; already rejected alternatives are not restored.',
                'Synthetic interval fixtures isolate disjointness, not price geometry discovery or proof production.',
                'Existing mirror/limit hook checks test consumers; actual existing source proofs are separately recorded.',
                'No general historical attribution, trade entry, own score replacement or universal local-level exclusion is claimed.'],
        discovery_reruns=0, PN_reruns=0, selector_replays=0, candidate_or_runtime_edits=False)
    (HERE / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=result['all_checks_passed'], checks=checks, negatives=negatives,
        observational_kept_hits={k: [r['price'] for r in seq if r['saved_decision'] == 'kept'] for k, seq in observations.items()},
        actual_exception_counts={date: {k: len(v) for k, v in bykind.items()} for date, bykind in actual_exceptions.items()},
        helper_sha256=sha(STAGE / 'candidate/engine/side_channel_quality.py')), ensure_ascii=False))
    assert all(checks.values()), [k for k, value in checks.items() if not value]


if __name__ == '__main__':
    main()
