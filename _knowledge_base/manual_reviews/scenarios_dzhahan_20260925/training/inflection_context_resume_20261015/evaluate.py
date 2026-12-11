"""Full discovery comparison; do not infer success from the target alone."""
from copy import deepcopy
from dataclasses import asdict
import json
import time
import importlib
import importlib.util
import sys
from probe_anchors import discovery, snapshot, selector
from prepare import OUT, T, ROOT, BASE, read, write, sha


def main():
    global discovery, snapshot, selector
    variant = sys.argv[1] if len(sys.argv) > 1 else 'broad'
    if variant == 'own':
        name = '_current_leg_own_only'
        spec = importlib.util.spec_from_file_location(name, OUT/'candidate_own/__init__.py',
            submodule_search_locations=[str(OUT/'candidate_own')])
        package = importlib.util.module_from_spec(spec); sys.modules[name] = package; spec.loader.exec_module(package)
        discovery = importlib.import_module(name+'.engine.level_discovery')
        snapshot = importlib.import_module(name+'.snapshot')
        selector = importlib.import_module(name+'.engine.level_selection')
        (OUT/'own_origin').mkdir(exist_ok=True)
    emit = lambda name, value: write(('own_origin/' if variant == 'own' else '')+name, value)
    started = time.monotonic()
    old_snapshot = read(BASE/'snapshot.json')
    raw = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    saved = {}
    original = selector.select_working_levels
    def capture(bars, levels, p, audit=None):
        saved.update(preselection=deepcopy(levels), bars=bars)
        return original(bars, levels, p, audit=audit)
    selector.select_working_levels = capture
    try:
        actual = snapshot.discover_author_daily_levels(raw, old_snapshot['as_of_ms'])
    finally:
        selector.select_working_levels = original
    old = {r['price']:r for r in old_snapshot['selection_audit']}
    new = {r['price']:r for r in actual['selection_audit']}
    selected = lambda rows: {p for p,r in rows.items() if r['decision']=='kept'}
    changes = [{'price':p, 'before':old.get(p), 'after':new.get(p)} for p in sorted(set(old)|set(new)) if old.get(p)!=new.get(p)]
    decisions = [{'price':p, 'before':old.get(p,{}).get('decision'), 'after':new.get(p,{}).get('decision'),
                  'reasons':new.get(p,{}).get('reasons')} for p in sorted(set(old)|set(new))
                 if old.get(p,{}).get('decision')!=new.get(p,{}).get('decision')]
    pairs = []
    for pair in read(T/'close_based_inflection_20261015/source_preferences_v10.json')['preferences']:
        if not pair['exact_origin_learning_eligible']:
            continue
        entry = {'id':pair['id']}
        for side in ['preferred','disfavored']:
            identity=pair[side]['observed_OHLC_identity']; price=identity['observed_wick_price']
            row=new.get(price)
            entry[side]={'price':price,'exact_candidate_present':bool(row and row['bsu_time'][:10]==identity['bar_open_UTC'][:10]),
                         'decision':row['decision'] if row else None}
        pairs.append(entry)
    runtime_ok = all(sha(ROOT/p)==h for p,h in read(OUT/'runtime_before.json').items())
    assert runtime_ok
    result = {'candidate_count_before':len(old),'candidate_count_after':len(new),
        'selected_before':len(selected(old)),'selected_after':len(selected(new)),
        'selected_removed':sorted(selected(old)-selected(new)), 'selected_added':sorted(selected(new)-selected(old)),
        'protected_preserved':{str(p):p in selected(new) for p in [123742.2,125849.7,94000.,81787.,117896.7,58042.6]},
        'rejected_neighbors_stay_rejected':{str(p):p not in selected(new) for p in [119844.9,120321.,117374.5,116998.]},
        'target':{str(p):{k:new.get(p,{}).get(k) for k in ['decision','reasons','strength_score','confirmed_inflection','representative_price']}
                  for p in [107432.6,107134.3]},
        'runtime_unchanged':runtime_ok,'elapsed_seconds':time.monotonic()-started,'production_promoted':False}
    original_preselection=read(BASE/'preselection.json')
    before_scoring=[asdict(v) for v in saved['preselection']]
    result['all_preselection_geometry_identical_to_baseline'] = (
        [{k:v for k,v in r.items() if k!='selection'} for r in before_scoring] ==
        [{k:v for k,v in r.items() if k!='selection'} for r in original_preselection])
    emit('snapshot.json',actual)
    emit('preselection.json',before_scoring)
    emit('all_changed_records.json',changes)
    emit('changed_decisions.json',decisions)
    emit('exact_pair_evaluation.json',pairs)
    emit('result.json',result)
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
