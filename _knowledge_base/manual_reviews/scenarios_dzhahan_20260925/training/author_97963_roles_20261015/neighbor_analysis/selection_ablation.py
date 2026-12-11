"""Spacing-only sensitivity on frozen candidates; no discovery or promotion.

Replay the existing 1.5% final-spacing + local-chop pruning exactly, then vary
only spacing to 2% as an engineering hypothesis. Geometry, origin admission,
same-area representatives, scores and causal context are frozen. Full raw bars
are used only to supply timestamps to the unchanged post-spacing relation;
all evidence indices are rebased from the original local 549-bar window.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
CANDIDATE = T/'inflection_context_resume_20261015/candidate_own'
sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014')]
NAME = '_neighbor_current_frozen'
spec = importlib.util.spec_from_file_location(NAME, CANDIDATE/'__init__.py',
    submodule_search_locations=[str(CANDIDATE)])
package = importlib.util.module_from_spec(spec)
sys.modules[NAME] = package
spec.loader.exec_module(package)
selector = importlib.import_module(NAME+'.engine.level_selection')
history = importlib.import_module(NAME+'.engine.level_history')

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(name, data):
    (OUT/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

RAW = T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREFS = T/'inflection_context_resume_20261015/source_preferences_v11.json'
FACTS = T/'level_origin_learning_20261014/label_eligibility.json'
EXACT = T/'inflection_context_resume_20261015/own_origin/exact_pair_evaluation.json'
raw = read(RAW)['bars']
cutoff = 1790143200000
bars = [SimpleNamespace(**{**r, 'open_time':r['open_time_ms']}) for r in raw
        if r['open_time_ms']+86400000 <= cutoff]
prefs = {p['id']:p for p in read(PREFS)['preferences']}
pair_ids = [p['id'] for p in read(EXACT)]
facts = read(FACTS)['facts']
protected = [107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
checks = []

def check(name, ok, **detail):
    checks.append(dict(name=name, passed=bool(ok), **detail))
    if not ok:
        raise AssertionError(name)

def identity(row):
    bar = raw[row['bsu_index']]
    kind = 'H' if abs(bar['high']-row['price']) <= abs(bar['low']-row['price']) else 'L'
    return (row['price'],bar['open_time'][:10],kind)

def compact(row):
    return {k:deepcopy(row[k]) for k in ('price','bsu_index','bsu_time','decision','reasons',
            'strength_score','stronger_price','gap_percent','representative_price',
            'confirmed_inflection') if k in row}

def metrics(records):
    kept = {identity(r) for r in records.values() if r['decision']=='kept'}
    positive = [f['identity'] for f in facts if f['label']==1 and
                (f['identity']['wick_price'],f['identity']['origin_date'],f['identity']['wick_kind']) in kept]
    negative = [f['identity'] for f in facts if f['label']==0 and
                (f['identity']['wick_price'],f['identity']['origin_date'],f['identity']['wick_kind']) in kept]
    return dict(selected=len(kept), frozen_positive_selected=len(positive),
                frozen_negative_selected=len(negative), positives=positive, negatives=negative,
                unknown_selected=len(kept)-len(positive)-len(negative),
                note='75 facts are incomplete labels of exact origins, not truth of unknowns or native-type proof.')

def pairs(records):
    results=[]
    for pid in pair_ids:
        p=prefs[pid]
        endpoints={}
        for side in ('preferred','disfavored'):
            e=p[side]; ident=e['observed_OHLC_identity']; r=records.get(e['reference_price'])
            exact=bool(r and raw[r['bsu_index']]['open_time_ms']==ident['open_time_ms']
                       and raw[r['bsu_index']][ident['wick']]==r['price'])
            endpoints[side]=dict(price=e['reference_price'],exact_origin_present=exact,
                selected=bool(exact and r['decision']=='kept'),
                record=compact(r) if r else None)
        a,b=endpoints['preferred'],endpoints['disfavored']
        status=('preferred_missing_or_origin_mismatch' if not a['exact_origin_present'] else
                'preferred_not_selected' if not a['selected'] else
                'both_selected' if b['selected'] else
                'consistent_both_origins_present' if b['exact_origin_present'] else
                'preferred_selected_other_origin_absent')
        results.append(dict(id=pid,**endpoints,status=status,
            caveat='P580 weaker 59081.4 is author-kept, not an absolute negative.' if pid=='P580_59081' else None))
    return results

def replay(name, folder):
    snap=read(folder/'snapshot.json'); pre=read(folder/'preselection.json')
    original={r['price']:r for r in snap['selection_audit']}
    check(name+'_same_prices',set(original)=={v['price'] for v in pre})
    offsets={original[v['price']]['bsu_index']-v['bsu_index'] for v in pre}
    check(name+'_single_local_offset', offsets=={152})
    levels={v['price']:SimpleNamespace(**history.rebase_bar_indices(v,152)) for v in pre}
    eligible=[levels[p] for p,r in original.items() if r['decision']=='kept' or
              r['reasons'] in (['too_close_to_stronger_level'],['local_chop_neighbor_of_stronger_PN'])]
    score={p:r['strength_score'] for p,r in original.items()}
    def run(fraction):
        records=deepcopy(original)
        for lv in eligible:
            r=records[lv.price]
            for field in ('stronger_price','gap_percent','local_chop_neighbor'):
                r.pop(field,None)
            r.update(decision='eligible',reasons=[])
        selected,spacing=selector.enforce_minimum_spacing(eligible,fraction,score)
        for row in spacing: records[row['price']].update(row)
        selected=selector.prune_local_chop_neighbors(bars,selected,records)
        return records
    baseline=run(.015)
    check(name+'_exact_baseline_all_records',baseline==original)
    changed=run(.02)
    check(name+'_geometry_scores_origins_frozen',all(
        {k:v for k,v in original[p].items() if k not in ('decision','reasons','stronger_price','gap_percent','local_chop_neighbor')} ==
        {k:v for k,v in changed[p].items() if k not in ('decision','reasons','stronger_price','gap_percent','local_chop_neighbor')}
        for p in original))
    old_kept={p for p,r in original.items() if r['decision']=='kept'}
    new_kept={p for p,r in changed.items() if r['decision']=='kept'}
    changes=[dict(price=p,before=compact(original[p]),after=compact(changed[p]))
             for p in original if compact(original[p])!=compact(changed[p])]
    result=dict(dataset=name,candidates=len(original),spacing_input_count=len(eligible),
        source_folder=folder.relative_to(ROOT).as_posix(),
        baseline_metrics=metrics(original),hypothesis_metrics=metrics(changed),
        removed_selected=sorted(old_kept-new_kept), added_selected=sorted(new_kept-old_kept),
        decision_changes=changes,all_candidate_decisions=[dict(price=p,before=compact(original[p]),after=compact(changed[p])) for p in original],
        exact_pairs_baseline=pairs(original),exact_pairs_hypothesis=pairs(changed),
        protected_exact_origins=[dict(price=p,identity=identity(original[p]),
            baseline=original[p]['decision'],hypothesis=changed[p]['decision'],
            native_inflection_before=original[p]['confirmed_inflection'],
            native_inflection_after=changed[p]['confirmed_inflection']) for p in protected],
        explicitly_rejected_examples=[dict(price=p,before=compact(original[p]) if p in original else None,
              after=compact(changed[p]) if p in changed else None)
              for p in [76200.9,107134.3,119844.9,120321.,117374.5,116998.]])
    write(name+'_spacing_result.json',result)
    return result,[folder/'snapshot.json',folder/'preselection.json']

def main():
    results=[]; files=[RAW,PREFS,FACTS,EXACT,Path(__file__),
        CANDIDATE/'engine/level_selection.py',CANDIDATE/'engine/local_chop_selection.py',
        CANDIDATE/'engine/level_history.py']
    for name,folder in [('baseline546',T/'inflection_context_resume_20261015/own_origin'),
                        ('shadow641',T/'remaining_BTC_origins_20261015/shadow_removal')]:
        result,sources=replay(name,folder); results.append(result); files+=sources
    summary=dict(scope='Spacing-only 2% engineering hypothesis, not universal author threshold.',
        runtime_changed=False,discovery_rerun=False,foundation_changed=False,
        shadow_remains_incomplete_graph_diagnostic=True,
        files=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in files],
        checks=checks,results=[{k:r[k] for k in ('dataset','candidates','spacing_input_count','baseline_metrics',
            'hypothesis_metrics','removed_selected','added_selected','protected_exact_origins')} for r in results],
        verdict='Do not promote global 2% automatically: reconcile any lost co-selected author line separately from foundation validity.')
    write('result.json',summary)
    print(json.dumps({r['dataset']:{'candidates':r['candidates'],'eligible':r['spacing_input_count'],
        'before':r['baseline_metrics']['selected'],'after':r['hypothesis_metrics']['selected'],
        'removed':r['removed_selected'],'added':r['added_selected']} for r in results},ensure_ascii=False))

if __name__=='__main__':main()
