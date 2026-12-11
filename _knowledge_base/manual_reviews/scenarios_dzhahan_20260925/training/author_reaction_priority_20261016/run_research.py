"""Recompute the full closed-history candidate after ordinary body-credit repair."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
import subprocess
import sys
from time import monotonic
from prepare import OUT, T, ROOT, BASE, PREVIOUS, Q, RAW, read, write, sha

sys.path[:0] = [str(ROOT), str(Q)]
NAME = '_author_reaction_priority_candidate'
spec = importlib.util.spec_from_file_location(NAME, OUT/'candidate/__init__.py',
    submodule_search_locations=[str(OUT/'candidate')])
module = importlib.util.module_from_spec(spec)
sys.modules[NAME] = module
spec.loader.exec_module(module)
snapshot = importlib.import_module(NAME+'.snapshot')
selection = importlib.import_module(NAME+'.engine.level_selection')
context = importlib.import_module(NAME+'.engine.historical_PN_context')


def assess(path, *args):
    proc = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(path), *map(str, args)],
                          cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if proc.returncode:
        raise RuntimeError(proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def main():
    started = monotonic()
    accepted = read(BASE/'candidate_checks/baseline_snapshot.json')
    previous = read(PREVIOUS/'mirror_result/snapshot.json')
    capture = {}
    build, select = context.build_historical_PN_context, selection.select_working_levels

    def capture_context(*args, **kwargs):
        result = build(*args, **kwargs)
        capture['context'] = deepcopy(result)
        return result

    def capture_selection(bars, levels, p, audit=None):
        capture['preselection'] = [asdict(x) for x in deepcopy(levels)]
        return select(bars, levels, p, audit=audit)

    context.build_historical_PN_context = capture_context
    selection.select_working_levels = capture_selection
    try:
        new = snapshot.discover_author_daily_levels(read(RAW)['bars'], accepted['as_of_ms'])
    finally:
        context.build_historical_PN_context = build
        selection.select_working_levels = select
    write('result/snapshot.json', new)
    write('result/preselection.json', capture['preselection'])
    write('result/historical_PN_context.json', capture['context'])
    pairs = assess(OUT/'evaluate_preferences.py', '--snapshot', OUT/'result/snapshot.json')
    roles = assess(BASE/'evaluate_roles.py', '--snapshot', OUT/'result/snapshot.json',
                   '--preselection', OUT/'result/preselection.json')
    write('result/author_pairs.json', pairs)
    write('result/author_roles.json', roles)
    accepted_rows, old, current = [{r['price']: r for r in s['selection_audit']}
                                  for s in [accepted, previous, new]]
    kept = lambda rows: {p for p, r in rows.items() if r['decision'] == 'kept'}
    a, b, c = [kept(rows) for rows in [accepted_rows, old, current]]
    changes = []
    for price, row in current.items():
        before = old.get(price, {})
        if before.get('strength_score') != row['strength_score'] or before.get('decision') != row['decision']:
            changes.append(dict(price=price, bsu_time=row['bsu_time'],
                score_before=before.get('strength_score'), score_after=row['strength_score'],
                decision_before=before.get('decision'), decision_after=row['decision'],
                reasons_after=row['reasons'],
                ordinary_admission_before=before.get('ordinary_strength_before_current_leg'),
                ordinary_admission_after=row.get('ordinary_strength_before_current_leg')))
    protected = [107432.6, 123742.2, 125849.7, 94000., 81787., 117896.7, 58042.6]
    preserved = {str(p): p in c and all(accepted_rows[p].get(k) == current[p].get(k)
        for k in ['bsu_time', 'bsu_index', 'confirmed_inflection']) for p in protected}
    exclusions = {str(p): p not in c for p in [119844.9, 120321., 117374.5, 116998., 76200.9, 108955.5]}
    geometry_same = capture['preselection'] == read(PREVIOUS/'mirror_result/preselection.json')
    # Compare the same persisted representation: live graph fields may contain
    # tuples, which JSON represents as lists without changing their meaning.
    history_same = read(OUT/'result/historical_PN_context.json') == read(PREVIOUS/'mirror_result/historical_PN_context.json')
    admissible = (all(preserved.values()) and all(exclusions.values())
                  and pairs['passes_author_selection_constraints'] and geometry_same and history_same)
    summary = dict(scope='Reviewed BTC research only; causal own-role strength consistency.',
        previous_candidates=len(old), current_candidates=len(current),
        selected_accepted=len(a), selected_previous=len(b), selected_current=len(c),
        added_vs_previous=sorted(c-b), removed_vs_previous=sorted(b-c),
        added_vs_accepted=sorted(c-a), removed_vs_accepted=sorted(a-c),
        full_preselection_geometry_unchanged=geometry_same, historical_PN_context_unchanged=history_same,
        protected_origins_preserved=preserved, rejected_neighbors_stay_rejected=exclusions,
        pair_count=len(pairs['comparisons']), selection_violations=pairs['selection_violations'],
        unresolved_preferred=pairs['unresolved_preferred'],
        all_exact_author_selection_constraints_pass=pairs['passes_author_selection_constraints'],
        Jan14_all_reviewed_roles_match=roles['matches_all_reviewed_roles'],
        eligible_for_bounded_research_selection=admissible,
        changes=changes,
        focus={str(p): {k: current.get(p, {}).get(k) for k in
                ['price', 'bsu_time', 'decision', 'reasons', 'strength_score', 'confirmed_inflection']}
               for p in [97963.2, 74900., 59081.4, 107432.6, 108955.5]},
        no_price_date_symbol_overrides=True, model_retrained=False, production_promoted=False,
        runtime_unchanged=all(sha(ROOT/p) == h for p, h in read(OUT/'runtime_before.json').items()),
        elapsed_seconds=monotonic()-started)
    write('result/summary.json', summary)
    write('result/working_selection.json', dict(schema='own_role_consistent_research_selection_v1',
        candidate='../candidate', as_of_ms=new['as_of_ms'], selection_count=len(c),
        selection=[r for r in new['selection_audit'] if r['decision'] == 'kept'],
        no_manual_price_veto=True, research_only=True,
        all_selected_origins_author_approved=False, model_retrained=False))
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
