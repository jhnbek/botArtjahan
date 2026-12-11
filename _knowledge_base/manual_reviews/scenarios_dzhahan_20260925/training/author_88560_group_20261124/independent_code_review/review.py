"""Independent bounded review of delayed own-mirror admission; no engine run."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
import argparse
import ast
import hashlib
import importlib
import importlib.util
import json
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_90422_rejection_20261123/candidate'
CANDIDATE = OUT / 'candidate'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFIX = T / 'J0234_january_admission_20261124/prefixes/2026-01-14'
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(folder, name):
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    spec = importlib.util.spec_from_file_location(name, folder / '__init__.py',
        submodule_search_locations=[str(folder)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return {s: importlib.import_module(name + '.engine.' + s) for s in
        ('level_structure', 'level_discovery', 'independent_mirror_certificate',
         'mirror_group_admission')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--expected-helper-sha256', required=True)
    args = parser.parse_args()
    helper = CANDIDATE / 'engine/delayed_mirror_lp2.py'
    if sha(helper) != args.expected_helper_sha256:
        raise RuntimeError('Candidate helper differs from the announced frozen version')
    paths = set(BASE.rglob('*.py')) | set(CANDIDATE.rglob('*.py'))
    paths.update((MARKET, PREFIX / 'selection_params.json', PREFIX / 'snapshot.json',
                  OUT / 'author_reply.json', OUT / 'source_preferences_v46.json', Path(__file__),
                  OUT / 'source_review/report.json', OUT / 'implementation_review/check.py',
                  OUT / 'implementation_review/report.json', OUT / 'implementation_review/code_changes.json',
                  Path(__file__).with_name('fixture_correction.json')))
    before = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in paths}
    candidate = package(CANDIDATE, '_independent_delayed_lp2_review')
    base = package(BASE, '_independent_delayed_lp2_base')
    g = candidate['level_structure']; d = candidate['level_discovery']
    m = candidate['independent_mirror_certificate']; f = candidate['mirror_group_admission']
    x = importlib.import_module('_independent_delayed_lp2_review.engine.delayed_mirror_lp2')
    rows = read(MARKET)['bars']; cutoff = read(PREFIX / 'snapshot.json')['as_of_ms']
    bars = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
            for r in rows if r['open_time_ms'] + DAY <= cutoff]
    config = read(PREFIX / 'selection_params.json')['params']
    params = d.structure_params(d.DiscoveryParams(**config))
    atrs = g.atr_series(bars, params.atr_period)
    checks = []

    def check(name, ok, **evidence):
        checks.append(dict(name=name, passed=bool(ok), **evidence))

    implementation = read(OUT / 'implementation_review/report.json')
    implementation_bindings_valid = all(sha(ROOT / p) == h for p, h in implementation['sources'].items())
    check('implementer_73_checks_bound_to_current_frozen_sources',
          implementation['passed'] == 73 and implementation['failed'] == 0
          and implementation_bindings_valid)
    source_audit = read(OUT / 'source_review/report.json')
    check('primary_KB_and_author_evidence_bindings_are_current',
          all(sha(ROOT / p) == h for p, h in source_audit['source_hashes'].items()))
    numeric_constants = {node.value for node in ast.walk(ast.parse(helper.read_text(encoding='utf-8')))
                         if isinstance(node, ast.Constant) and type(node.value) in (int, float)}
    check('new_helper_has_no_market_specific_numeric_constants',
          numeric_constants <= {0, 1, 2, DAY}, constants=sorted(numeric_constants))

    cert, reason = x.delayed_certificate_for_seed(bars, 162, 'H', params, atrs, geometry=g)
    check('real_delayed_pair_has_exact_later_witness_and_closed_clock', cert is not None
          and cert['formation_group']['known_index'] == 393
          and [(e['index'], e['kind']) for e in cert['formation_group']['contacts']] == [(162, 'H'), (393, 'L')], reason=reason)
    if cert is None:
        raise RuntimeError('Positive fixture unexpectedly refused; bounded review cannot proceed')
    price = cert['price']; ready = cert['formation_group']['known_index']
    scoped = f.pair_params(params, cert, bars)
    sources = cert['foreign_context_evidence']
    lp2 = next(s for s in sources if s['role'] == 'false_breakout_two_bar')
    check('original_foreign_events_and_constraints_are_preserved',
          scoped.automatic_origin_events == params.automatic_origin_events
          and scoped.automatic_origin_exclusions == params.automatic_origin_exclusions
          and scoped.independent_confirmed_PN_origins == params.independent_confirmed_PN_origins)
    check('ordinary_legacy_route_still_refuses_foreign_LP2',
          m.certificate_for_seed(bars, 162, 'H', params, atrs, geometry=g, other_index=393)[0] is None)
    check('formation_cannot_be_seen_before_witness_closes',
          x.delayed_certificate_for_seed(bars[:ready], 162, 'H', params, atrs[:ready], geometry=g)[0] is None
          and not f.pair_params(params, cert, bars[:ready]).delayed_mirror_endpoint_scopes)
    check('old_opposite_pair_does_not_license_new_tail',
          x.delayed_certificate_for_seed(bars, 162, 'H', params, atrs, geometry=g, other_index=26)[0] is None)
    check('LP2_first_endpoint_is_not_promoted',
          x.delayed_certificate_for_seed(bars, 161, 'H', params, atrs, geometry=g)[0] is None
          and not x.scoped_endpoint(bars, price, 161, 'H', lp2, scoped, atrs))
    check('projection_is_own_quote_only',
          x.scoped_endpoint(bars, price, 162, 'H', lp2, scoped, atrs)
          and not x.scoped_endpoint(bars, price + 0.1, 162, 'H', lp2, scoped, atrs)
          and not x.scoped_source(bars, bars[161].high, lp2, scoped, atrs))

    native = g.level_profile(bars, price, 162, 'H', scoped, atrs)
    events = native['events']
    event_at = lambda i: [e for e in events if i in e.get('indices', [e['index']])]
    check('proved_endpoints_are_ordinary_in_native_fixed_quote', all(any(e.get('confirms_level')
          and not e.get('entry_context_only') and e['kind'] == kind for e in event_at(i))
          for i, kind in [(162, 'H'), (393, 'L')]))
    check('December_own_LP_stays_entry_context_only', all(any(e['role'] == 'false_breakout'
          and e.get('entry_context_only') and not e.get('confirms_level') for e in event_at(i))
          for i in (409, 411)))
    more = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in rows[:459]]
    more_atrs = g.atr_series(more, params.atr_period)
    more_profile = g.level_profile(more, price, 162, 'H', f.pair_params(params, cert, more), more_atrs)
    check('January_own_chop_is_not_freed_by_historical_pair', all(any(
        i in e.get('indices', [e['index']]) and e['role'] == 'chop' and not e.get('confirms_level')
        for e in more_profile['events']) for i in (457, 458)))

    own = g.level_profile(bars, price, 162, 'H', m.own_geometry_params(params), atrs)
    inventory = dict(certificates=[cert], profiles_by_price={str(price): own})
    with patch.object(f, 'discover_independent_mirrors', return_value=inventory):
        integrated = f.discover_mirror_groups(bars, params, atrs, existing_prices=[])[0]
    check('integrated_ordinary_and_qualification_clocks_are_not_backdated',
          integrated['existence_known_index'] == ready
          and integrated['qualified_index'] >= ready
          and all(e['known_index'] >= ready for e in integrated['events'] if e.get('confirms_level')))
    check('integrated_subproof_clocks_are_not_backdated', all(
        not isinstance(integrated.get(k), dict) or not isinstance(integrated[k].get('known_index'), int)
        or integrated[k]['known_index'] >= ready
        for k in ('clean_limit_group', 'precise_mirror', 'reinforced_round_origin')))
    check('no_working_selection_or_new_strength_bonus_in_certificate',
          cert.get('working_selection_authorized') is not True
          and cert.get('strength_bonus_added') is not True
          and cert['delayed_scope_contract']['own_LP_or_chop_promoted'] is False)

    # Independent mutation checks target the installed scope, not merely its constructor.
    manual = replace(scoped, excluded_contacts=tuple(scoped.excluded_contacts) + ((bars[162].open_time, 'H', price),))
    check('manual_exclusion_invalidates_installed_scope',
          not x.scoped_endpoint(bars, price, 162, 'H', lp2, manual, atrs)
          and g.confirmation_contact_is_excluded(bars, 162, price, 'H', manual, atrs))
    new_owner = deepcopy(lp2); new_owner['review_mutation'] = 'independent_unknown_owner'
    multiple = replace(scoped, automatic_origin_events=tuple(scoped.automatic_origin_events) + (new_owner,))
    check('all_current_owners_must_be_proved',
          not x.scoped_endpoint(bars, price, 162, 'H', lp2, multiple, atrs)
          and not x.scoped_source(bars, price, lp2, multiple, atrs))
    first_key = next((c['timestamp'], c['kind'], c['price']) for c in lp2['suppressed_contacts'] if c['index'] == 161)
    one_constraint = replace(scoped, automatic_origin_exclusions=tuple(c for c in scoped.automatic_origin_exclusions if tuple(c) != first_key))
    check('installed_scope_requires_both_original_LP2_constraints',
          not x.scoped_endpoint(bars, price, 162, 'H', lp2, one_constraint, atrs))
    no_parent = replace(scoped, independent_confirmed_PN_origins=tuple(a for a in scoped.independent_confirmed_PN_origins
        if not (a['index'] == lp2['origin_index'] and a['kind'] == lp2['origin_kind'])))
    check('installed_scope_requires_retained_owner_evidence',
          not x.scoped_endpoint(bars, price, 162, 'H', lp2, no_parent, atrs))
    changed_source = deepcopy(lp2); changed_source['known_index'] -= 1
    mutated_params = replace(params, automatic_origin_events=tuple(changed_source if s == lp2 else s for s in params.automatic_origin_events))
    check('incorrect_LP2_source_clock_refused',
          x.foreign_sources(bars, 162, price, 'H', mutated_params, atrs, g)[0] is None)
    changed_source = deepcopy(lp2); changed_source['suppressed_contacts'] = changed_source['suppressed_contacts'][1:]
    mutated_params = replace(params, automatic_origin_events=tuple(changed_source if s == lp2 else s for s in params.automatic_origin_events))
    check('partial_LP2_source_is_not_sufficient_provenance',
          x.foreign_sources(bars, 162, price, 'H', mutated_params, atrs, g)[0] is None)
    changed_bars = list(bars)
    changed_bars[160] = replace(bars[160], high=max(bars[160].high, lp2['origin_price'] * 1.001),
                              low=min(bars[160].low, lp2['origin_price'] * 0.999))
    check('LP2_requires_a_separated_prebar',
          x.foreign_sources(changed_bars, 162, price, 'H', params, atrs, g)[0] is None)
    check('changed_OHLC_invalidates_installed_scope',
          not x.scoped_endpoint(changed_bars, price, 162, 'H', lp2, scoped, atrs))

    # Same geometry on the opposite side, using only exact owner identities from the proof.
    ceiling = 200000.0
    def invert(value, key=None):
        if isinstance(value, dict):
            return {k: invert(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [invert(v) for v in value]
        if key in ('kind', 'origin_kind') and value in ('H', 'L'):
            return 'L' if value == 'H' else 'H'
        if key in ('price', 'origin_price') and isinstance(value, (int, float)):
            return ceiling - value
        return value
    mirrored_bars = [replace(b, open=ceiling-b.open, high=ceiling-b.low,
        low=ceiling-b.high, close=ceiling-b.close) for b in bars]
    mirrored_sources = tuple(invert(s) for s in sources)
    mirrored_constraints = tuple((c['timestamp'], c['kind'], c['price'])
        for s in mirrored_sources for c in s['suppressed_contacts'])
    mirrored_params = replace(params, automatic_origin_events=mirrored_sources,
        automatic_origin_exclusions=mirrored_constraints,
        independent_confirmed_PN_origins=tuple(invert(a) for a in params.independent_confirmed_PN_origins))
    mirrored_atrs = g.atr_series(mirrored_bars, mirrored_params.atr_period)
    mirrored_cert, mirrored_reason = x.delayed_certificate_for_seed(mirrored_bars, 162, 'L',
        mirrored_params, mirrored_atrs, geometry=g, other_index=393)
    check('same_contract_works_for_mirrored_Low', mirrored_cert is not None
          and mirrored_cert['technical_price_endpoint']['kind'] == 'L'
          and mirrored_cert['formation_group']['known_index'] == ready, reason=mirrored_reason)

    bg = base['level_structure']; bd = base['level_discovery']; bm = base['independent_mirror_certificate']
    bp = bd.structure_params(bd.DiscoveryParams(**config))
    bb = [bd.Bar(b.open_time, b.open, b.high, b.low, b.close, 0.) for b in bars]
    ba = bg.atr_series(bb, bp.atr_period)
    check('unscoped_native_profile_identical_to_BASE',
          g.level_profile(bars, price, 162, 'H', params, atrs) == bg.level_profile(bb, price, 162, 'H', bp, ba))
    check('independent_own_geometry_identical_to_BASE',
          own == bg.level_profile(bb, price, 162, 'H', bm.own_geometry_params(bp), ba))
    changes = [str(p.relative_to(CANDIDATE)).replace('\\', '/') for p in sorted(CANDIDATE.rglob('*.py'))
               if not (BASE / p.relative_to(CANDIDATE)).exists() or sha(p) != sha(BASE / p.relative_to(CANDIDATE))]
    declared = read(OUT / 'implementation_review/code_changes.json')
    check('candidate_diff_exactly_matches_four_declared_files', len(changes) == 4
          and sorted(changes) == sorted(row['path'].removeprefix('candidate/') for row in declared)
          and all(sha(OUT / row['path']) == row['sha256'] for row in declared))
    after = {p: sha(ROOT / p) for p in before}
    check('all_reviewed_inputs_unchanged', before == after)
    imported = {}
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if path and Path(path).is_file() and Path(path).suffix == '.py':
            try:
                relative = Path(path).resolve().relative_to(ROOT).as_posix()
            except ValueError:
                continue
            imported[relative] = sha(Path(path))
    report = dict(schema='independent_delayed_mirror_LP2_code_review_v1',
        all_checks_passed=all(c['passed'] for c in checks), checks=checks,
        changed_candidate_files=changes, source_hashes=before, imported_source_hashes=imported,
        actual_pair=cert['formation_group'], selected_foreign_LP2=lp2,
        source_audit='source_review/report.json',
        primary_KB=source_audit['primary_KB'],
        fixture_correction='fixture_correction.json; first_fixture_report.json preserved',
        static_review=dict(blocking_defects_found=[],
            LP2_requires_separated_prebar=True, both_original_endpoint_constraints_required=True,
            source_geometry_and_retained_parent_preserved=True,
            every_matching_current_owner_requires_proof=True,
            scope_is_exact_quote_and_partial_source_consumption_is_guarded=True,
            old_singleton_route_default_unchanged=True,
            first_LP2_endpoint_route_intentionally_unsupported=True,
            new_weights_or_author_price_blacklist=False),
        scope=dict(full_engine_run=False, selector_run=False, PN_rerun=False,
                   fixed_quote_native_profile=True, mocked_inventory_only_for_clock_consumer=True,
                   current_18_retention_verified=False, all_historical_quality_verified=False,
                   LP_profitability_or_strength_weight_implemented=False),
        restrictions=['This is an existence/admission consumer after a closed later opposite contact.',
          'Own LP/chop stays distinct; the user January observations need typed qualitative reinforcement.',
          'A full prefix run and existing semantic evaluators remain necessary before research promotion.'])
    target = Path(__file__).with_name('report.json')
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], count=len(checks),
        failures=[c['name'] for c in checks if not c['passed']], output=str(target)), ensure_ascii=False))


if __name__ == '__main__':
    main()
