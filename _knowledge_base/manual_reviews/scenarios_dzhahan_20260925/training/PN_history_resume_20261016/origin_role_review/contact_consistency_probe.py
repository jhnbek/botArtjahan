"""Standalone read-only anchor ablation; not a runtime/discovery patch.

Only this directory receives output. The variant removes a redundant geometric
prefilter; actual historical contacts still require the shared contact predicate.
"""
from dataclasses import asdict
import difflib
import hashlib
import importlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = T.parents[3]
C = T / 'author_97963_roles_20261015/candidate'
sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014')]
SPEC = importlib.util.spec_from_file_location('_origin_role_probe', C / '__init__.py', submodule_search_locations=[str(C)])
PACKAGE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PACKAGE
SPEC.loader.exec_module(PACKAGE)
d = importlib.import_module(SPEC.name + '.engine.level_discovery')
history = importlib.import_module(SPEC.name + '.engine.level_history')
structure = importlib.import_module(SPEC.name + '.engine.level_structure')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def binding(path):
    return {'path': str(path.relative_to(ROOT)).replace('\\', '/'), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def shared_contact_historical_mirror(bars, i, kind, atr, p):
    """Diagnostic variant of the existing mirror helper, with shared tolerance.

    Keep the old historical separation, close-side and subsequent close-cross
    tests. Remove only the second, inconsistent origin-ATR distance test. A
    confirming_contact must be ordinary, causally available, and subject to all
    current shared exclusions. No author label or target identity is consulted.
    """
    price = bars[i].high if kind == 'H' else bars[i].low
    prefix = bars[:i]
    cp = d.structure_params(p)
    atrs = d.atr_series(prefix, p.atr_period)
    for j in range(i - p.paranormal_lookback - 1, -1, -1):
        if kind == 'H':
            eligible_side = bars[j].close > price
            crossed = any(b.close < price - p.post_chop_reaction_atr * atr for b in bars[j+1:i])
            contact_kind = 'L'
            value = bars[j].low
        else:
            eligible_side = bars[j].close < price
            crossed = any(b.close > price + p.post_chop_reaction_atr * atr for b in bars[j+1:i])
            contact_kind = 'H'
            value = bars[j].high
        if not eligible_side or not crossed:
            continue
        contact = d.confirming_contact(prefix, j, price, contact_kind, cp, atrs)
        if contact is None or contact['known_index'] >= i:
            continue
        return {'index': j, 'time': d.bar_time(bars[j]), 'price': value,
                'contact_rule': contact['contact_rule'],
                'contact_known_index': contact['known_index'],
                'contact_known_at_ms': bars[contact['known_index']].open_time + 86400000,
                'contact_atr': atrs[j],
                'contact_tolerance_source': 'shared_confirming_contact'}
    return {}


RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
ASOF = 1790143200000
full = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.)
        for r in read(RAW)['bars'] if r['open_time_ms'] + 86400000 <= ASOF]
bars, window = history.daily_level_history(full, interval='1d', as_of_ms=ASOF)
offset = window['start_index']
p = d.DiscoveryParams()
original = d.historical_mirror_confirmation


def key_row(key, evidence):
    i, kind = key
    known = evidence['confirmation_index']
    return {'local_index': i, 'global_index': i+offset, 'kind': kind,
            'date': d.bar_time(bars[i]), 'price': evidence['price'],
            'confirmation_local_index': known, 'confirmation_global_index': known+offset,
            'confirmation_date': d.bar_time(bars[known]),
            'available_after_close_ms': bars[known].open_time + 86400000,
            'status': evidence['status'], 'evidence': evidence}


def run(helper):
    d.historical_mirror_confirmation = helper
    trace = {}
    def tracer(frame, event, arg):
        if frame.f_code is d.inflection_anchors.__code__ and event == 'line':
            x = frame.f_locals
            i = x.get('i')
            if i in (297, 320, 358) and x.get('kind') == ('L' if i == 320 else 'H'):
                line = frame.f_lineno
                if line in (359, 363, 422, 429, 430):
                    row = {'line': line}
                    row.update({k: x.get(k) for k in ('price', 'atr', 'start', 'incoming', 'travel', 'efficiency', 'mirror', 'context')})
                    if line == 363:
                        row['leg_context'] = x.get('leg_context')
                    if line >= 422:
                        row.update({k: x.get(k) for k in ('confirmed', 'retests', 'reversal', 'effective_reversal', 'excluded_lp_gain')})
                    trace.setdefault(str(i), []).append(row)
        return tracer
    try:
        sys.settrace(tracer)
        anchors = d.inflection_anchors(bars, p)
    finally:
        sys.settrace(None)
        d.historical_mirror_confirmation = original
    return anchors, trace


baseline, baseline_trace = run(original)
variant, variant_trace = run(shared_contact_historical_mirror)
added = sorted(set(variant) - set(baseline))
removed = sorted(set(baseline) - set(variant))
changed = sorted(k for k in set(variant) & set(baseline) if variant[k] != baseline[k])
contacts = []
for day in ('2025-06-22', '2025-11-13'):
    j = next(i for i,b in enumerate(bars) if d.bar_time(b).startswith(day))
    target = 297
    atr = d.atr_at(bars, target, p.atr_period)
    contact = d.confirming_contact(bars[:target], j, bars[target].high, 'L', d.structure_params(p), d.atr_series(bars[:target],p.atr_period))
    contacts.append({'index': j, 'global_index': j+offset, 'date': day, 'bar': asdict(bars[j]),
        'subject_prior_atr': d.atr_at(bars,j,p.atr_period), 'Jan14_prior_atr': atr,
        'old_prefilter_tolerance': p.mirror_luft_atr*atr,
        'absolute_gap': abs(bars[j].low-bars[target].high),
        'old_prefilter_passed': abs(bars[j].low-bars[target].high)<=p.mirror_luft_atr*atr,
        'shared_contact': contact})

prefix_checks = []
d.historical_mirror_confirmation = shared_contact_historical_mirror
try:
    for n in (302,303,304,len(bars)):
        anchors = d.inflection_anchors(bars[:n],p)
        ev = anchors.get((297,'H'))
        prefix_checks.append({'closed_prefix_bars':n, 'last_closed_date':d.bar_time(bars[n-1]),
                              'Jan14': ev, 'Jan14_present':ev is not None})
finally:
    d.historical_mirror_confirmation = original

full_baseline = d.inflection_anchors(full, p)
d.historical_mirror_confirmation = shared_contact_historical_mirror
try:
    full_variant = d.inflection_anchors(full,p)
finally:
    d.historical_mirror_confirmation = original

def full_node(key, evidence):
    i, kind = key
    return {'global_index':i,'kind':kind,'date':d.bar_time(full[i]),
            'price':evidence['price'],'evidence':evidence}

full_impact = {
    'closed_bar_count':len(full), 'baseline_count':len(full_baseline), 'variant_count':len(full_variant),
    'all_baseline_nodes':[full_node(k,v) for k,v in full_baseline.items()],
    'all_variant_nodes':[full_node(k,v) for k,v in full_variant.items()],
    'added':[full_node(k,full_variant[k]) for k in sorted(set(full_variant)-set(full_baseline))],
    'removed':[full_node(k,full_baseline[k]) for k in sorted(set(full_baseline)-set(full_variant))],
    'changed':[{'before':full_node(k,full_baseline[k]),'after':full_node(k,full_variant[k])}
               for k in sorted(set(full_baseline)&set(full_variant)) if full_baseline[k]!=full_variant[k]],
}
ordinary_checks=[]
for i,end in ((297,303),(358,379)):
    prefix=bars[:end]
    atrs=d.atr_series(prefix,p.atr_period)
    cp=d.structure_params(p)
    ordinary_checks.append({'global_origin_index':i+offset,'local_origin_index':i,'price':bars[i].high,
        'prefix_length':end,'contact':d.confirming_contact(prefix,i,bars[i].high,'H',cp,atrs),
        'ordinary_departure':structure.ordinary_held_departure(prefix,i,bars[i].high,'H',cp,atrs),
        'engineering_reaction_bars':cp.reaction_bars,'engineering_reaction_ATR':cp.strong_reaction_atr,
        'foreign_constraints_not_injected':True})

write('contact_consistency_result.json', {
    'schema':'standalone_origin_contact_consistency_ablation_v1',
    'scope':'Native inflection_anchors only; no foreign origin constraints, candidate discovery, selection or production changes.',
    'window':window, 'params':asdict(p),
    'current_leg_reaction_mode':p.current_leg_reaction_mode,
    'baseline_count':len(baseline), 'variant_count':len(variant),
    'all_baseline_nodes':[key_row(k,v) for k,v in baseline.items()],
    'all_variant_nodes':[key_row(k,v) for k,v in variant.items()],
    'added':[key_row(k,variant[k]) for k in added],
    'removed':[key_row(k,baseline[k]) for k in removed],
    'changed':[{'before':key_row(k,baseline[k]),'after':key_row(k,variant[k])} for k in changed],
    'baseline_gate_trace':baseline_trace, 'variant_gate_trace':variant_trace,
    'contact_comparison':contacts,'closed_prefix_checks':prefix_checks,
    'full_history_anchor_impact':full_impact,'ordinary_departure_diagnostics':ordinary_checks,
    'source_bindings':[binding(RAW),binding(C/'engine/level_discovery.py'),binding(C/'engine/level_structure.py'),
                       binding(C/'engine/current_leg_context.py'),binding(C/'author_scale.py'),binding(Path(__file__))],
    'limits':['This is a hypothesis that removes one redundant prefilter, not author approval of every shared contact as a mirror.',
              'Shared contact accepts some underreach contacts more distant than the old fixed-origin ATR gate; all-node impact is mandatory.',
              'Foreign PN and other-origin exclusions are absent in this anchor-only experiment and remain unresolved elsewhere.',
              'An unchanged native path can still include LP gains in reversal distance; new isolated own-role use must validate ordinary departure.',
              'No result is a valid trading backtest or quality improvement claim.']})
diff=''.join(difflib.unified_diff(inspect.getsource(original).splitlines(True),inspect.getsource(shared_contact_historical_mirror).splitlines(True),fromfile='existing_historical_mirror_confirmation',tofile='standalone_shared_contact_historical_mirror'))
(OUT/'contact_consistency.diff').write_text(diff,encoding='utf-8')
print(json.dumps({'baseline_count':len(baseline),'variant_count':len(variant),
                  'added':[(i,k,variant[(i,k)]['price']) for i,k in added],
                  'removed':[(i,k,baseline[(i,k)]['price']) for i,k in removed],
                  'changed_count':len(changed),'contacts':contacts,
                  'prefix_Jan14':[(r['closed_prefix_bars'],r['Jan14_present']) for r in prefix_checks],
                  'full701':{'baseline':len(full_baseline),'variant':len(full_variant),
                      'added':[(k,full_variant[k]['price']) for k in sorted(set(full_variant)-set(full_baseline))],
                      'removed':[(k,full_baseline[k]['price']) for k in sorted(set(full_baseline)-set(full_variant))]},
                  'ordinary':ordinary_checks},ensure_ascii=False))
