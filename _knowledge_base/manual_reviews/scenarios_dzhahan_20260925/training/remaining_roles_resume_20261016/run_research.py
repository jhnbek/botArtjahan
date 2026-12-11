"""Full isolated replay of the separately eligible own channel-origin role."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import importlib.util
import json
import subprocess
import sys
from time import monotonic
from prepare import OUT, ROOT, BASE, ROLES, Q, RAW, read, write, sha

sys.path[:0] = [str(ROOT), str(Q)]
C = OUT/'candidate_march'
NAME = '_remaining_roles_replay'
spec = importlib.util.spec_from_file_location(NAME, C/'__init__.py', submodule_search_locations=[str(C)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
snapshot = importlib.import_module(NAME+'.snapshot')
selection = importlib.import_module(NAME+'.engine.level_selection')
context = importlib.import_module(NAME+'.engine.historical_PN_context')


def assess(path, *args):
    proc = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(path), *map(str,args)],
                          cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    if proc.returncode:
        raise RuntimeError(proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def main():
    started = monotonic()
    previous = read(BASE/'result/snapshot.json')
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
        new = snapshot.discover_author_daily_levels(read(RAW)['bars'], previous['as_of_ms'])
    finally:
        context.build_historical_PN_context = build
        selection.select_working_levels = select
    write('result/snapshot.json', new)
    write('result/preselection.json', capture['preselection'])
    write('result/historical_PN_context.json', capture['context'])
    pairs = assess(BASE/'evaluate_preferences.py', '--snapshot', OUT/'result/snapshot.json')
    roles = assess(ROLES/'evaluate_roles.py', '--snapshot', OUT/'result/snapshot.json',
                   '--preselection', OUT/'result/preselection.json')
    write('result/author_pairs.json', pairs)
    write('result/author_roles.json', roles)
    old, current = [{r['price']: r for r in s['selection_audit']} for s in [previous,new]]
    kept = lambda rows: {p for p,r in rows.items() if r['decision']=='kept'}
    b,c = kept(old),kept(current)
    changed = [dict(price=price,before=old.get(price),after=row)
               for price,row in current.items() if old.get(price)!=row]
    protected = [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
    preserved = {str(p):p in c and all(old[p].get(k)==current[p].get(k)
                 for k in ['bsu_time','bsu_index','confirmed_inflection']) for p in protected}
    excluded = {str(p):p not in c for p in [119844.9,120321.,117374.5,116998.,76200.9,108955.5]}
    geometry_same = capture['preselection']==read(BASE/'result/preselection.json')
    history_same = sha(OUT/'result/historical_PN_context.json')==sha(BASE/'result/historical_PN_context.json')
    summary = dict(scope='BTC research: additional own inflection at independently eligible channel boundary',
        current_candidates=len(current), selected_previous=len(b), selected_current=len(c),
        added=sorted(c-b),removed=sorted(b-c),changed_audit_prices=[r['price'] for r in changed],
        full_preselection_geometry_unchanged=geometry_same,historical_PN_context_unchanged=history_same,
        protected_origins_preserved=preserved,rejected_neighbors_stay_rejected=excluded,
        pair_count=len(pairs['comparisons']),selection_violations=pairs['selection_violations'],
        unresolved_preferred=pairs['unresolved_preferred'],
        all_exact_author_selection_constraints_pass=pairs['passes_author_selection_constraints'],
        Jan14_all_reviewed_roles_match=roles['matches_all_reviewed_roles'],
        March16_own_role_confirmed=current.get(74900.,{}).get('confirmed_inflection',False),
        March16_selected=74900. in c,
        eligible_for_bounded_research_selection=(all(preserved.values()) and all(excluded.values())
            and pairs['passes_author_selection_constraints'] and geometry_same and history_same),
        model_retrained=False,production_promoted=False,
        runtime_unchanged=all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items()),
        elapsed_seconds=monotonic()-started)
    write('result/audit_changes.json',changed)
    write('result/summary.json',summary)
    write('result/working_selection.json',dict(schema='channel_own_role_research_selection_v1',
        candidate='../candidate_march',as_of_ms=new['as_of_ms'],selection_count=len(c),
        selection=[r for r in new['selection_audit'] if r['decision']=='kept'],
        research_only=True,no_manual_price_veto=True,all_selected_origins_author_approved=False,
        model_retrained=False))
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
