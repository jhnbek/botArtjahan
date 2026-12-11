"""Diagnostic re-selection from saved profiles; no discovery or PN recomputation.

Only writes bounded_retest_experiment.json beside this file. The candidate is
loaded under an isolated name; the experimental hook is process-local only.
The rule has no target-price/date or author-label input.
"""
from copy import deepcopy
from dataclasses import fields
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
C = T / 'mirror_availability_20261016'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
bindings = {}
def read(p):
    bindings[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text(encoding='utf-8-sig'))
def bind(p):
    bindings[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
def utc(ms):
    return datetime.fromtimestamp(ms/1000, timezone.utc).isoformat()

def main():
    rows = read(C / 'result/preselection.json')
    snap = read(C / 'result/snapshot.json')
    market = read(RAW)['bars']
    lineage = read(C / 'result/historical_PN_context.json')
    prefs = read(T / 'author_reaction_priority_20261016/source_preferences_v13.json')
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    name = '_bounded_90025_retest'
    spec = importlib.util.spec_from_file_location(name, C/'candidate/__init__.py',
        submodule_search_locations=[str(C/'candidate')])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    d = importlib.import_module(name+'.engine.level_discovery')
    s = importlib.import_module(name+'.engine.level_structure')
    h = importlib.import_module(name+'.engine.level_history')
    selection = importlib.import_module(name+'.engine.level_selection')
    full = [d.Bar(x['open_time_ms'],x['open'],x['high'],x['low'],x['close'],0.)
            for x in market if x['open_time_ms']+86400000 <= snap['as_of_ms']]
    bars, history = h.daily_level_history(full, interval='1d', as_of_ms=snap['as_of_ms'])
    offset = history['start_index']
    captured = {}
    class Captured(Exception): pass
    def capture(bars, preferred, params):
        captured['params'] = sys._getframe(1).f_locals['p']
        raise Captured()
    original = d.discover_strong_levels
    d.discover_strong_levels = capture
    try:
        d._discover_levels_in_window(bars,d.DiscoveryParams(),historical_PN_context=lineage)
    except Captured:
        pass
    finally:
        d.discover_strong_levels = original
    params = captured['params']
    level_fields = {f.name for f in fields(d.Level)}
    def replay():
        levels = [d.Level(**{k:deepcopy(v) for k,v in r.items() if k in level_fields}) for r in rows]
        audit = []
        selected = selection.select_working_levels(bars, levels, params, audit=audit)
        return selected, audit
    baseline_levels, baseline = replay()
    baseline_by_price = {a['price']:a for a in baseline}
    profiles = {r['price']:r['structure'] for r in rows}
    raw_by_price = {r['price']:r for r in rows}
    actual = {a['price']:a for a in snap['selection_audit']}
    baseline_rebased = {a['price']:a for a in h.rebase_bar_indices(baseline,offset)}
    baseline_exact = all(baseline_rebased[p] == a for p,a in actual.items())
    if not baseline_exact:
        raise AssertionError('bounded baseline does not exactly reproduce saved audit')

    helper_path = OUT/'proposal/fresh_retest_context.py'
    helper_spec = importlib.util.spec_from_file_location(name+'.engine.fresh_retest_context', helper_path)
    helper = importlib.util.module_from_spec(helper_spec)
    sys.modules[helper_spec.name] = helper
    helper_spec.loader.exec_module(helper)
    atrs=s.atr_series(bars,params.atr_period)
    changes=[]
    original_contexts=selection.stopping_contexts
    def fresh_contexts(bars,price,events,p,runs=(),*,origin_index=None):
        contexts=original_contexts(bars,price,events,p,runs,origin_index=origin_index)
        row=raw_by_price[price]
        level=d.Level(**{k:deepcopy(v) for k,v in row.items() if k in level_fields})
        kind='H' if abs(bars[level.bsu_index].high-price)<=abs(bars[level.bsu_index].low-price) else 'L'
        profile=level.structure or s.level_profile(bars,price,level.bsu_index,kind,d.structure_params(p),atrs)
        result, changed=helper.recover_fresh_retests(bars,level,profile,contexts,p,runs)
        changes.extend(changed)
        return result
    selection.stopping_contexts=fresh_contexts
    try:
        experiment_levels,experiment=replay()
    finally:
        selection.stopping_contexts=original_contexts
    after={a['price']:a for a in experiment}
    oldselected={l.price for l in baseline_levels}
    newselected={l.price for l in experiment_levels}
    def compact(a):
        return {k:deepcopy(a[k]) for k in ('price','bsu_index','bsu_time','decision','reasons',
            'strength_score','representative_price','stronger_price','reaction_episodes','origin_evidence') if k in a}
    changed=[{'price':p,'before':compact(baseline_by_price[p]),'after':compact(after[p])}
             for p in after if after[p]!=baseline_by_price[p]]
    comparisons=[]
    for p in prefs['preferences']:
        if not p.get('exact_origin_learning_eligible'):
            continue
        preferred=p['preferred']['reference_price']; other=p['disfavored']['reference_price']
        a,b=after.get(preferred),after.get(other)
        comparisons.append({'id':p['id'],'preferred_price':preferred,'other_price':other,
            'preferred_raw_present':a is not None,'other_raw_present':b is not None,
            'preferred_selected':preferred in newselected,'other_selected':other in newselected,
            'preferred_score':a['strength_score'] if a else None,'other_score':b['strength_score'] if b else None,
            'entire_audit_unchanged':a==baseline_by_price.get(preferred) and b==baseline_by_price.get(other)})
    for p in (Path(__file__),helper_path,C/'candidate/engine/level_selection.py',C/'candidate/engine/level_structure.py',
              C/'candidate/engine/level_evidence_strength.py',C/'candidate/engine/level_discovery.py'):
        bind(p)
    for relative in (
        '83a8e3f4243c508cee12c083f8a7aa508c4d4938b520b97991a9b745f3cd9a37/source_unit-0003.md',
        '1650b5e63e59bd818a8ce3e8d83297c4ad6d5685f8a143cd8008aaa9823d399e/source_unit-0001.md',
        '70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md'):
        bind(ROOT/'knowledge/catalog/lectures'/relative)
    checks=[{'name':'exact598baseline_audit_reproduced','passed':baseline_exact and len(rows)==598},
        {'name':'all10exact_origin_constraints_entire_audit_unchanged',
         'passed':len(comparisons)==10 and all(x['entire_audit_unchanged'] for x in comparisons)},
        {'name':'only_working_replacement_is_90599_to_90025',
         'passed':oldselected-newselected=={90599.9} and newselected-oldselected=={90025.}},
        {'name':'all_foundation_proofs_known_strictly_before_retest',
         'passed':all(p['known_index']<x['contact_index'] for x in changes
                      for p in x['context']['fresh_retest_after_chop']['prior_own_foundations'])},
        {'name':'full_separator_known_before_retest',
         'passed':all(all(x['context']['fresh_retest_after_chop']['last_chop_index']<j<x['contact_index']
                         for j in x['context']['fresh_retest_after_chop']['full_separation_indices']) for x in changes)},
        {'name':'three_required_controls_entire_audit_unchanged',
         'passed':all(after.get(p)==baseline_by_price.get(p) for p in (97963.2,117896.7,59081.4))},
        {'name':'all_bound_inputs_remain_unchanged',
         'passed':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest for p,digest in bindings.items())}]
    assert all(x['passed'] for x in checks)
    report={'schema':'bounded_fresh_retest_after_chop_diagnostic_v1',
        'scope':'Saved598profiles; exact baseline re-selection then process-local generic hook. No discovery/PN graph run.',
        'baseline_reproduced_exactly':baseline_exact,'raw_count':len(rows),'offset':offset,
        'counts':{'baseline_selected':len(oldselected),'experiment_selected':len(newselected),
                  'stopping_contexts_changed':len(changes),'audit_rows_changed':len(changed)},
        'selected_removed':sorted(oldselected-newselected),'selected_added':sorted(newselected-oldselected),
        'context_changes_local_indices':changes,'audit_changes_local_indices':changed,
        'v13_exact_constraints':comparisons,
        'Apr6_author_negative_satisfied':83774.3 not in newselected,
        'Apr6_raw_origin_preserved':83774.3 in after,
        'target':{'before':compact(baseline_by_price[90025.]),'after':compact(after[90025.])},
        'controls':{str(p):{'raw_present':p in after,'full_audit_unchanged':after.get(p)==baseline_by_price.get(p),
                          'selected':p in newselected} for p in (97963.2,117896.7,59081.4)},
        'causality':'Every proof known before contact; at least one completed intervening full bar; ordinary contact and existing departure timing preserved. Final saved raw presence is not first actual prefix discovery.',
        'limitations':['No price/date or label enters hook. Existing thresholds unchanged.',
            'Positive 90025 selection does not solve separate Apr6 negative constraint.',
            'Experimental rule is an engineering interpretation; no candidate promotion or runtime edit.',
            'Inputs include full-cutoff saved profiles; full causal-prefix discovery was not rerun.'],
        'source_interpretation':'Daily83a8/unit3:245 permits reconsideration after a nonpiercing separating bar and return; H1 1650/unit1:79-91 supports both sides. Ownfoundation AND held-path AND current tail threshold are conservative engineering restrictions, not an author formula.',
        'checks':checks,'all_technical_checks_passed':all(x['passed'] for x in checks),
        'all_current_author_constraints_satisfied':False,
        'promotion_allowed':False,'source_hashes':bindings}
    (OUT/'bounded_retest_experiment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('baseline_reproduced_exactly','counts','selected_removed','selected_added','Apr6_author_negative_satisfied')},ensure_ascii=False))
    return locals()

if __name__=='__main__':
    main()
