"""Generate isolated, mechanically patched copies; never mutate active code."""
from pathlib import Path
import ast
import hashlib
import json
import re

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
NAMES = ('level_discovery','level_structure','level_selection','level_origin_context',
         'level_evidence_strength','level_history','scn002_strict_kb_backtest','detector_prototype')


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def replace_once(s, old, new):
    assert s.count(old) == 1, (old, s.count(old))
    return s.replace(old,new)


def replace_function(s, name, body):
    node=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name)
    lines=s.splitlines(keepends=True)
    return ''.join(lines[:node.lineno-1])+body+'\n'+''.join(lines[node.end_lineno:])


def build():
    manifest={'schema':'isolated_author_level_candidate_v1','original_sha256':{},'copies':{},
              'semantic_scope':'Author ATR / 0.03% piercing only, plus explicit unavailable-warmup guard. No threshold fitting, no teacher inputs, no runtime activation.'}
    for package in ('historical_engine','author_engine'):
        directory=OUT/package;directory.mkdir(exist_ok=True)
        (directory/'__init__.py').write_text('',encoding='utf-8')
        for name in NAMES:
            origin=ROOT/'knowledge_bot'/f'{name}.py';s=origin.read_text('utf-8')
            manifest['original_sha256'][origin.relative_to(ROOT).as_posix()]=sha(origin)
            # Explicit relative imports isolate both copies and their nested imports.
            for dep in NAMES:
                s=re.sub(r'(?m)^(\s*)from '+dep+r' import ',r'\1from .'+dep+' import ',s)
            if package=='author_engine':
                if name in ('level_structure','scn002_strict_kb_backtest','level_discovery'):
                    anchor='from dataclasses import '
                    at=s.index(anchor)
                    s=s[:at]+'from ..author_scale import author_atr_at, author_atr_series, piercing\n'+s[at:]
                if name=='scn002_strict_kb_backtest':
                    s=replace_function(s,'atr_at','def atr_at(bars, idx, period=14):\n    return author_atr_at(bars, idx)')
                if name=='level_structure':
                    s=replace_function(s,'atr_series','def atr_series(bars, period):\n    return author_atr_series(bars)')
                    s=replace_function(s,'wick_is_piercing',"def wick_is_piercing(bars, index, price, kind, atr, p, atrs):\n    value = bars[index].high if kind == 'H' else bars[index].low\n    return piercing(price, value, 'long' if kind == 'H' else 'short')")
                    s=replace_once(s,"sign*(bars[j].close-price) > p.penetration_atr*second['atr']",
                        "piercing(price, bars[j].close, 'long' if sign == 1 else 'short')")
                if name=='level_origin_context':
                    s=replace_once(s,'time_of, repeated_wick_sweeps)','time_of, repeated_wick_sweeps, wick_is_piercing)')
                    s=replace_once(s,'sign*(wick-price) > penetration_limit(\n                      bars, current, price, kind, local_atr, p, atrs)',
                        'wick_is_piercing(bars, current, price, kind, local_atr, p, atrs)')
                if name=='level_discovery':
                    s=replace_once(s,'[value or atr for value in atr_series(prefix,p.atr_period)]','atr_series(prefix,p.atr_period)')
                    s=replace_once(s,'penetration > StructureParams().penetration_atr*local_atr',
                        "piercing(price, value, 'long' if upper else 'short')")
                    s=replace_once(s,'b.high > price + tol',"piercing(price, b.high, 'long')")
                    s=replace_once(s,'b.low < price - tol',"piercing(price, b.low, 'short')")
                    # Missing prior history is unknown, never borrow today's ATR for BSU.
                    s=replace_once(s,'for idx, kind in pivots:\n        price',
                        'for idx, kind in pivots:\n        if structural_atrs[idx] is None:\n            continue\n        price')
                    s=replace_once(s,'atr_at_bsu = atr_at(bars, bsu_idx, p.atr_period) or last_atr',
                        'atr_at_bsu = atr_at(bars, bsu_idx, p.atr_period)\n        if atr_at_bsu is None:\n            continue')
            ast.parse(s)
            target=directory/f'{name}.py';target.write_text(s,encoding='utf-8')
            manifest['copies'][target.relative_to(OUT).as_posix()]=sha(target)
    (OUT/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__': build()
