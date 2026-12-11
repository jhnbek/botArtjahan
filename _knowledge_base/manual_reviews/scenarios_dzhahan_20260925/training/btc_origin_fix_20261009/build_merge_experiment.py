"""Isolated experiment B: defer strong-profile merging until working selection."""
from pathlib import Path
import difflib
import hashlib
import json

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p / 'knowledge_bot').is_dir())
SOURCE = STAGE.parent / 'btc_levels_resume_20261009/candidate'
DEST = STAGE / 'merge_candidate'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def main():
    if DEST.exists():
        raise FileExistsError(DEST)
    verification = json.loads((SOURCE / 'verification.json').read_text('utf-8'))
    assert verification['all_checks_passed'] is True
    files = [SOURCE / name for name in ('__init__.py', 'author_scale.py', 'pn.py', 'snapshot.py')]
    files += sorted((SOURCE / 'engine').glob('*.py'))
    for file in files:
        expected = verification['code_sha256'].get(rel(file))
        if expected is not None:
            assert sha(file) == expected, rel(file)
    baseline = SOURCE / 'PN_snapshot.json'
    assert sha(baseline) == verification['artifacts_sha256'][baseline.name]
    source_hashes = {rel(p): sha(p) for p in files + [baseline, SOURCE / 'verification.json']}
    DEST.mkdir()
    for source in files:
        target = DEST / source.relative_to(SOURCE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    target = DEST / 'engine/level_structure.py'
    old = target.read_text('utf-8')
    before = '''    # Most repeated EXACT wick price wins over a later inflection or near touch.
    # A tied vote first prefers a clean consecutive limit group, then mirror evidence.
    # Each candle has at most one vote; all seeds are found chronologically.
    profiles.sort(key=profile_priority)
    selected=[]
    for candidate in profiles:
        if any(same_price_zone(candidate,old,p) for old in selected):
            continue
        selected.append(candidate)
'''
    after = '''    # EXPERIMENT B: preserve every independently strong profile until working
    # quality/spacing selection. Exact-price priority only orders this list.
    # No reaction, origin-context, strength, or spacing threshold is changed.
    profiles.sort(key=profile_priority)
    selected=list(profiles)
'''
    assert old.count(before) == 1
    new = old.replace(before, after).replace(
        "'rule':'exact_majority_then_reinforced_round_origin_then_clean_limit_group',",
        "'rule':'experimental_all_strong_profiles_deferred_to_working_quality',")
    assert new != old
    target.write_text(new, encoding='utf-8', newline='\n')
    diff = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile=rel(SOURCE / 'engine/level_structure.py'), tofile=rel(target)))
    (DEST / 'merge_defer.diff').write_text(diff, encoding='utf-8')
    for source in files:
        copied = DEST / source.relative_to(SOURCE)
        if source.name != 'level_structure.py':
            assert copied.read_bytes() == source.read_bytes()
    protected = {rel(p): sha(p) for p in sorted((ROOT / 'knowledge_bot').glob('*.py'))}
    protected.update({rel(p): sha(p) for p in (STAGE / 'candidate').rglob('*.py')})
    manifest = dict(schema='isolated_deferred_merge_experiment_v1',
        basis='Frozen btc_levels_resume_20261009/candidate, NOT local-origin experiment A',
        source_sha256=source_hashes, protected_sha256=protected,
        candidate_sha256={rel(p): sha(p) for p in DEST.rglob('*.py')},
        baseline_snapshot=rel(baseline), baseline_sha256=sha(baseline),
        changed_only='discover_strong_levels retains all strong profiles and attaches channels to all',
        original_level_discovery_unchanged=True, original_60bar_context_unchanged=True,
        thresholds_changed=False, teacher_prices_supplied=False,
        active_runtime_changed=False, production_promoted=False)
    (DEST / 'build_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', 'utf-8')
    print(json.dumps(dict(copied_modules=len(files), modified_modules=1,
        changed_source_sha256=sha(target), diff=rel(DEST / 'merge_defer.diff'))))


if __name__ == '__main__':
    main()
