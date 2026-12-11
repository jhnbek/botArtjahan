"""Create a new isolated PN1.8 fork from the SHA-bound immutable author engine.

Never run the old builder. Existing generated destinations are refused.
Only the three numerical PN callers and their PN descriptions/contracts change.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import json

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent.parent
OLD = T / 'general_chop_minute_audit_20261008/autonomous_candidate'
NAMES = ('level_discovery', 'level_structure', 'level_selection', 'level_origin_context',
         'level_evidence_strength', 'level_history', 'scn002_strict_kb_backtest', 'detector_prototype')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(('source_patch_anchor_mismatch', old, s.count(old)))
    return s.replace(old, new)


def replace_function(s, name, text):
    node = next(n for n in ast.parse(s).body if isinstance(n, ast.FunctionDef) and n.name == name)
    lines = s.splitlines(keepends=True)
    return ''.join(lines[:node.lineno - 1]) + text + '\n' + ''.join(lines[node.end_lineno:])


def build():
    targets = [OUT / 'engine' / (name + '.py') for name in NAMES]
    targets += [OUT / 'engine/__init__.py', OUT / 'author_scale.py', OUT / 'build_manifest.json', OUT / 'PN_migration.diff']
    if any(p.exists() for p in targets):
        raise FileExistsError('Refusing to overwrite an existing isolated build')
    proof = json.loads((OLD / 'build_manifest.json').read_text(encoding='utf-8'))
    source = {}; generated = {}; patches = []
    for name in NAMES:
        p = OLD / 'author_engine' / (name + '.py')
        expected = proof['copies']['author_engine/' + name + '.py']
        if sha(p) != expected:
            raise ValueError(('immutable_author_engine_hash_mismatch', name))
        source[p.relative_to(ROOT).as_posix()] = expected
        old = p.read_text(encoding='utf-8'); new = old
        if name == 'detector_prototype':
            new = replace_once(new, 'PARANORMAL_BODY_ATR = 1.6',
                'from ..pn import PARANORMAL_RANGE_ATR, is_paranormal_range, paranormal_observation')
            new = replace_function(new, 'is_paranormal_body',
                "def is_paranormal_body(*args, **kwargs):\n    raise ValueError('retired_body_PN_use_High_Low_author_ATR')")
            new = replace_once(new, 'paranormal_bar_to_level = is_paranormal_body(latest.open, latest.close, atr)',
                "pn = paranormal_observation(candles, len(candles)-1)\n    paranormal_bar_to_level = pn['confirmed'] is True")
            new = replace_once(new, '"paranormal_bar_to_level": paranormal_bar_to_level,',
                '"paranormal_bar_to_level": paranormal_bar_to_level,\n            "PN_observation": pn,')
        if name == 'level_structure':
            new = new.replace('from .detector_prototype import is_paranormal_body',
                              'from ..pn import paranormal_observation')
            new = replace_function(new, 'paranormal_bar',
                "def paranormal_bar(bars, index, atr, lookback=20):\n"
                "    # Legacy arguments remain compatible but cannot choose the PN scale.\n"
                "    observation = paranormal_observation(bars, index, interval_ms=86_400_000)\n"
                "    return observation['confirmed'] is True")
        if name == 'scn002_strict_kb_backtest':
            new = replace_once(new, 'from .detector_prototype import PARANORMAL_BODY_ATR, is_paranormal_body',
                               'from ..pn import PARANORMAL_RANGE_ATR, is_paranormal_range')
            new = replace_once(new, 'paranormal_atr_mult: float = PARANORMAL_BODY_ATR  # real body, excluding wicks',
                               'paranormal_atr_mult: float = PARANORMAL_RANGE_ATR  # fixed global full-range class')
            new = replace_once(new, '\n    trades: list[Trade] = []',
                "\n    if p.paranormal_atr_mult != PARANORMAL_RANGE_ATR:\n        raise ValueError('PN_class_fixed_at_range_1_8_author_ATR')\n    trades: list[Trade] = []")
            new = replace_once(new, 'is_paranormal_body(bar.open, bar.close, atr, p.paranormal_atr_mult)',
                               'is_paranormal_range(bar.high, bar.low, atr)')
        if name == 'level_discovery':
            new = replace_once(new,
                '"summary": "уровень по паранормальному бару: тело |Close − Open| не менее 1,6 ATR",',
                '"summary": "уровень по паранормальному бару: полный High–Low не менее 1,8 авторского prior closed ATR",')
            new = replace_once(new, '"source": "user clarification 2026-09-25: real body >= 1.6 ATR",',
                '"source": "global author correction 2026-10-08: High-Low >= 1.8 prior closed author ATR",')
            new = new.replace('incoming-move window (paranormal body uses ATR)',
                              'incoming-move window (PN class uses full range / prior author ATR)')
        ast.parse(new)
        generated[name + '.py'] = new
        patches.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                      fromfile='baseline/author_engine/' + name + '.py', tofile='candidate/engine/' + name + '.py'))
    (OUT / 'engine').mkdir()
    (OUT / 'engine/__init__.py').write_text('', encoding='utf-8')
    for name, text in generated.items():
        (OUT / 'engine' / name).write_text(text, encoding='utf-8', newline='\n')
    # The author's formula and exact0.03% adapter are copied byte-for-byte.
    (OUT / 'author_scale.py').write_bytes((OLD / 'author_scale.py').read_bytes())
    source[(OLD / 'author_scale.py').relative_to(ROOT).as_posix()] = sha(OLD / 'author_scale.py')
    (OUT / 'PN_migration.diff').write_text(''.join(patches), encoding='utf-8', newline='\n')
    dependencies = [ROOT / 'knowledge_bot' / name for name in
                    ('scenario_author_atr.py', 'scenario_author_piercing.py', 'paranormal_scale.py', 'detector_prototype.py')]
    source.update({p.relative_to(ROOT).as_posix(): sha(p) for p in dependencies})
    authority = T / 'paranormal_range18_20261008/author_instruction.json'
    source[authority.relative_to(ROOT).as_posix()] = sha(authority)
    manifest = dict(schema='isolated_level_PN_range18_fork_v1',
        semantic_change='PN class only: full High-Low>=1.8 prior closed author ATR, with explicit unknown warmup and retired body API.',
        baseline='general_chop_minute_audit_20261008/autonomous_candidate/author_engine',
        source_sha256=source, source_manifest_sha256=sha(OLD / 'build_manifest.json'),
        code_sha256={p.relative_to(OUT).as_posix(): sha(p) for p in OUT.rglob('*.py')},
        other_algorithmic_parameters_retuned=False, shared_current_PN_formula=True,
        legacy_risk_CLI_not_used_for_snapshot=True, active_runtime_changed=False)
    (OUT / 'build_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(created=len(generated), manifest_sha256=sha(OUT / 'build_manifest.json'))))


if __name__ == '__main__':
    build()
