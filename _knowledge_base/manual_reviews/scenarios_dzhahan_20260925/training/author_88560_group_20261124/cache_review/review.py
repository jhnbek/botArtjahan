"""Bounded PN-guard cache equivalence; never reuses raw levels or selection."""
from pathlib import Path
from dataclasses import asdict
from types import SimpleNamespace
import hashlib
import importlib
import importlib.util
import inspect
import json
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'author_90422_rejection_20261123'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
CACHE = BASE / 'public_result/guarded_frames.json'


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(x): return json.loads(json.dumps(x, sort_keys=True))
def digest(x): return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def load(folder, name):
    sys.path[:0] = [str(ROOT), str(T / 'level_chop_context_20261014'),
                   str(T / 'level_causal_lineage_20261014')]
    s = importlib.util.spec_from_file_location(name, folder / '__init__.py', submodule_search_locations=[str(folder)])
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    names = ('level_discovery', 'level_structure', 'late_contact_attribution',
             'independent_mirror_certificate', 'mirror_group_admission')
    return {n: importlib.import_module(name + '.engine.' + n) for n in names}


def main():
    checks = []
    def check(name, ok, **detail): checks.append(dict(name=name, passed=bool(ok), **detail))
    paths = [Path(__file__), CACHE, MARKET, BASE / 'run_public.py', BASE / 'params_adapter.py',
             OUT / 'implementation_review/code_changes.json']
    paths += list((BASE / 'candidate').rglob('*.py')) + list((OUT / 'candidate').rglob('*.py'))
    bindings = {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}
    saved = read(CACHE); frames = {f['closed_count']: f['params'] for f in saved['frames']}
    check('cache_bound_to_exact_market', saved['source_market_sha256'] == sha(MARKET))
    old = load(BASE / 'candidate', '_PN_cache_BASE')
    new = load(OUT / 'candidate', '_PN_cache_candidate')
    spec = importlib.util.spec_from_file_location('_PN_cache_adapter', BASE / 'params_adapter.py')
    adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(adapter)
    params_for = adapter.params_from_dict
    clean_old = old['late_contact_attribution'].clean_params
    clean_new = new['late_contact_attribution'].clean_params
    oldp = clean_old(params_for(old['level_discovery'], frames[180]))
    newp = clean_new(params_for(new['level_discovery'], frames[180]))
    check('clean_discovery_configuration_old_new_exact', asdict(oldp) == asdict(newp))
    check('all_136_cached_frames_share_exact_clean_configuration', len(frames) == 136 and all(
        asdict(clean_new(params_for(new['level_discovery'], f))) == asdict(newp) for f in frames.values()))
    check('guarded_prefix_and_clean_params_source_exact',
          inspect.getsource(old['late_contact_attribution'].LateContactAttribution.guarded_prefix)
          == inspect.getsource(new['late_contact_attribution'].LateContactAttribution.guarded_prefix)
          and inspect.getsource(clean_old) == inspect.getsource(clean_new))
    exact_files = ['level_discovery.py', 'historical_PN_context.py', 'historical_PN_lineage.py',
                   'late_contact_attribution.py', 'breakout_attribution.py']
    check('PN_guard_producer_files_unchanged', all(
        sha(BASE / 'candidate/engine' / p) == sha(OUT / 'candidate/engine' / p) for p in exact_files), files=exact_files)
    x = importlib.import_module('_PN_cache_candidate.engine.delayed_mirror_lp2')
    calls = dict(delayed_certificate=0, mirror_discovery=0, group_discovery=0,
                 scoped_endpoint=0, scoped_source=0, nonempty_scope=0)
    def wrap(module, name, key, scope_position=None):
        original = getattr(module, name)
        def counted(*args, **kwargs):
            calls[key] += 1
            if scope_position is not None and args[scope_position].delayed_mirror_endpoint_scopes:
                calls['nonempty_scope'] += 1
            return original(*args, **kwargs)
        setattr(module, name, counted)
    wrap(x, 'delayed_certificate_for_seed', 'delayed_certificate')
    wrap(new['independent_mirror_certificate'], 'discover_independent_mirrors', 'mirror_discovery')
    wrap(new['mirror_group_admission'], 'discover_mirror_groups', 'group_discovery')
    wrap(x, 'scoped_endpoint', 'scoped_endpoint', 5)
    wrap(x, 'scoped_source', 'scoped_source', 3)
    rows = read(MARKET)['bars']
    results = []
    for count in (180, 394):
        pair = {}
        for label, modules, params in (('old', old, oldp), ('new', new, newp)):
            d = modules['level_discovery']; late = modules['late_contact_attribution']
            bars = [d.Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in rows]
            owner = late.LateContactAttribution(SimpleNamespace(full=bars, offset=152), params)
            started = time.perf_counter()
            result = owner.guarded_prefix(count)
            elapsed = time.perf_counter() - started
            if result is None: raise RuntimeError(f'{label} closed count {count} refused: {owner.refused}')
            structure, atrs = result
            value = canonical(asdict(owner.guarded_discovery_params[count]))
            structure_value = canonical(asdict(structure))
            new_scope = structure_value.pop('delayed_mirror_endpoint_scopes', [])
            pair[label] = dict(params=value, structure=structure_value, atrs=atrs,
                               new_scopes=new_scope, seconds=elapsed)
            print(json.dumps(dict(closed_count=count, label=label, seconds=round(elapsed, 3)), ensure_ascii=False), flush=True)
        same = all(pair['old'][k] == pair['new'][k] for k in ('params', 'structure', 'atrs'))
        check(f'fresh_old_new_guarded_frame_{count}_exact', same and pair['new']['new_scopes'] == [])
        check(f'fresh_guarded_frame_{count}_matches_saved_BASE_cache', pair['new']['params'] == frames[count])
        check(f'frame_{count}_clocks_are_closed', all(
            type(e['known_index']) is int and e['known_index'] < count for e in pair['new']['params']['automatic_origin_events'])
            and all(a['known_index'] < count for a in pair['new']['params']['research_PN_lineage_origins']))
        results.append(dict(closed_count=count, available_at_ms=rows[count-1]['open_time_ms']+86400000,
            old_seconds=pair['old']['seconds'], new_seconds=pair['new']['seconds'],
            old_discovery_params_sha256=digest(pair['old']['params']), new_discovery_params_sha256=digest(pair['new']['params']),
            cached_discovery_params_sha256=digest(frames[count]),
            constraints=len(pair['new']['params']['automatic_origin_exclusions']),
            events=len(pair['new']['params']['automatic_origin_events']),
            retained_PN=len(pair['new']['params']['research_PN_lineage_origins'])))
    check('guard_producer_does_not_consume_new_mirror_admission',
          all(calls[k] == 0 for k in ('delayed_certificate', 'mirror_discovery', 'group_discovery', 'nonempty_scope')), calls=calls)
    check('all_bound_inputs_unchanged', all(sha(ROOT / p) == h for p, h in bindings.items()))
    imported = {}
    for mod in list(sys.modules.values()):
        p = getattr(mod, '__file__', None)
        if p and Path(p).is_file() and Path(p).suffix == '.py':
            try: relative = Path(p).resolve().relative_to(ROOT).as_posix()
            except ValueError: continue
            imported[relative] = sha(Path(p))
    report = dict(schema='guarded_PN_frames_reuse_independent_review_v1',
        all_checks_passed=all(c['passed'] for c in checks), checks=checks, representative_frames=results,
        source_hashes=bindings, imported_source_hashes=imported,
        reuse_recommended=all(c['passed'] for c in checks),
        scope='Existing closed PN/pending-origin/prior-LP DiscoveryParams frames only',
        cached_count=len(frames), new_ADMISSION_scope_used_in_cache=False,
        restrictions=['Require exact market hash, exact clean configuration and candidate/producer source binding.',
          'Reuse only guarded_discovery_params and derived StructureParams/causal ATR for the same closed_count.',
          'Do not reuse level profiles, mirror certificates, qualifications, raw levels, scores, selection or audits.',
          'Unknown closed_count must be freshly computed; two representatives are a smoke comparison, not 136 reruns.',
          'The static call path and empty-scope proof cover the unchanged producer; changed consumer outputs still require fresh evaluation.'])
    target = Path(__file__).with_name('report.json')
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], reuse_recommended=report['reuse_recommended'],
        failures=[c['name'] for c in checks if not c['passed']]), ensure_ascii=False), flush=True)


if __name__ == '__main__': main()
