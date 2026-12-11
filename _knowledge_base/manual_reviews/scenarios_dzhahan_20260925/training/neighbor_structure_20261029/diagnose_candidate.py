"""Evaluate the proposed general relation on every current selected level."""
import importlib.util
from types import SimpleNamespace
from common import OUT, BASE, MARKET, read, save, sha, rel


def fixtures():
    snapshot = read(BASE / 'result/snapshot.json')
    cutoff = snapshot['as_of_ms']
    rows = [r for r in read(MARKET)['bars'] if r['open_time_ms'] + 86400000 <= cutoff]
    bars = [SimpleNamespace(open_time=r['open_time_ms'], **{k:r[k] for k in ['open','high','low','close']}) for r in rows]
    records = {r['price']:r for r in snapshot['selection_audit']}
    # Final snapshot levels have additionally passed the downstream KB filter.
    # The working selector's complete set must be reconstructed from all raw
    # profiles, rebased using the exact BSU timestamp rather than a guessed offset.
    history_path = OUT/'candidate/engine/level_history.py'
    spec = importlib.util.spec_from_file_location('_enclosed_history_diagnostic',history_path)
    history = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(history)
    raw = read(BASE/'result/preselection.json')
    offsets = {records[r['price']]['bsu_index']-r['bsu_index'] for r in raw}
    assert len(offsets)==1
    offset = offsets.pop()
    rows_by_price = {r['price']:history.rebase_bar_indices(r,offset) for r in raw}
    levels = [SimpleNamespace(**rows_by_price[price]) for price,r in records.items() if r['decision']=='kept']
    assert len(levels) == 19
    path = OUT / 'candidate/engine/enclosed_local_selection.py'
    spec = importlib.util.spec_from_file_location('_enclosed_relation_diagnostic', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, bars, levels, records


def main():
    module, bars, levels, records = fixtures()
    ordered = sorted(levels,key=lambda v:v.price)
    relations = []
    for i in range(1,len(ordered)-1):
        value = module.enclosed_local_relation(bars,ordered[i],ordered[i-1],ordered[i+1],records)
        relations.append(dict(price=ordered[i].price,lower=ordered[i-1].price,upper=ordered[i+1].price,relation=value))
    after = module.prune_enclosed_local_levels(bars,levels,records)
    removed = sorted({v.price for v in levels}-{v.price for v in after})
    save(OUT/'relation_diagnostic.json',dict(
        removed=removed,before_count=len(levels),after_count=len(after),relations=relations,
        source_hashes={rel(p):sha(p) for p in [BASE/'result/snapshot.json',BASE/'result/preselection.json',MARKET,
            OUT/'candidate/engine/level_history.py',
            OUT/'candidate/engine/enclosed_local_selection.py',OUT/'diagnose_candidate.py']},
        diagnostic_only=True,full_public_replay_performed=False))
    print('Bounded relation removals:',removed)


if __name__=='__main__':
    main()
