"""Fresh closed-OHLC replay, source assessment and full baseline comparison."""
import hashlib
import importlib
import importlib.util
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'foundation_roles_resume_20261023'
RESULT = OUT/'result'
BOUND = {}


def bind(p):
    BOUND[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(p):
    return json.loads(bind(p).read_text(encoding='utf-8-sig'))


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def module(name, path, package=False):
    spec = importlib.util.spec_from_file_location(name, bind(path),
        submodule_search_locations=[str(path.parent)] if package else None)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    started = time.perf_counter()
    before = read(BASE/'clock_experiment/result/snapshot.json')
    before_raw = read(BASE/'clock_experiment/result/preselection.json')
    before_PN = read(BASE/'clock_experiment/result/historical_PN_context.json')
    market = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    for p in sorted((OUT/'candidate').rglob('*.py')):
        bind(p)
    bind(Path(__file__))
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    name = '_limit_quality_public'
    module(name, OUT/'candidate/__init__.py', True)
    api = importlib.import_module(name+'.snapshot')
    selection = importlib.import_module(name+'.engine.level_selection')
    historical = importlib.import_module(name+'.engine.historical_PN_context')
    original, original_PN = selection.select_working_levels, historical.build_historical_PN_context
    captured = {}
    def capture(bars, levels, params, audit=None, **kwargs):
        captured['raw'] = [asdict(level) for level in levels]
        captured['local_count'] = len(bars)
        return original(bars, levels, params, audit=audit, **kwargs)
    def capture_PN(full, local, history, params):
        value = original_PN(full, local, history, params)
        if len(full) == before['closed_D1_count'] and len(local) == 549:
            assert 'PN' not in captured
            captured['PN'] = value
        return value
    selection.select_working_levels = capture
    historical.build_historical_PN_context = capture_PN
    try:
        after = api.discover_author_daily_levels(market, before['as_of_ms'])
    finally:
        selection.select_working_levels = original
        historical.build_historical_PN_context = original_PN
    save(RESULT/'snapshot.json', after)
    save(RESULT/'preselection.json', captured['raw'])
    save(RESULT/'historical_PN_context.json', captured['PN'])
    kept = [r for r in after['selection_audit'] if r['decision']=='kept']
    save(RESULT/'working_selection.json', dict(as_of_ms=after['as_of_ms'],selection=kept,selection_count=len(kept)))
    evaluator = module('_limit_quality_evaluator', T/'sept20_breakout_attribution_20261021/shadow/run_replay.py')
    evaluator.PREFS = T/'author_mar2_noise_20261023/source_preferences_v32.json'
    bind(evaluator.PREFS)
    evaluator.OUT = RESULT
    evaluation = evaluator.evaluate(RESULT/'snapshot.json', RESULT/'working_selection.json', RESULT/'author_evaluation.json')
    a = {r['price']:r for r in before['selection_audit']}
    b = {r['price']:r for r in after['selection_audit']}
    raw = {r['price']:r for r in captured['raw']}
    changed = [p for p in a if a[p]!=b[p]]
    oldkept = {p for p in a if a[p]['decision']=='kept'}
    newkept = {p for p in b if b[p]['decision']=='kept'}
    permitted = {p for p in raw if raw[p]['structure'].get('independent_limit_clock_audit',{}).get('permitted')}
    changes = [dict(price=p, before=a[p], after=b[p]) for p in changed]
    save(OUT/'all_changes.json', changes)
    checks = dict(
        all687_raw_profiles_exact=captured['raw']==before_raw and len(raw)==687,
        closed701_and_local549=after['closed_D1_count']==701 and captured['local_count']==549,
        fresh_PN_context_exact=json.loads(json.dumps(captured['PN']))==before_PN,
        unchanged_native_attribution=after['breakout_attribution']==before['breakout_attribution'],
        all687_scores_exact=all(a[p]['strength_score']==b[p]['strength_score'] for p in a),
        only_current_independent_limit_audits_changed=bool(changed) and set(changed).issubset(permitted),
        all_previous_working_kept=oldkept.issubset(newkept),
        added_working_have_current_independent_limit_proof=(newkept-oldkept).issubset(permitted),
        no_changed_profile_rejected_for_weak_channel=all('weak_channel_interior' not in b[p]['reasons'] for p in changed),
        group_evidence_available_after_complete_proof=all(
            b[p]['independent_limit_group_reinforcement']['known_index'] >=
            b[p]['independent_limit_foundation']['known_index'] for p in changed),
        all_author_v32_constraints=evaluation['passes_all_author_constraints'],
        known71805_and97963_audits_exact=all(a[p]==b[p] for p in (71805.2,97963.2)),
        prior8_plus2_negative_controls_preserved=all(b[p]['decision']=='rejected' and a[p]==b[p]
            for p in (84288,93538.4,103437.4,105442.9,93544.9,65666,67679,64250,80607.9,74221.4)),
        bound_inputs_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in BOUND.items()))
    for p in [*sorted(RESULT.glob('*.json')),OUT/'all_changes.json']:
        bind(p)
    report = dict(schema='independent_limit_group_quality_public_replay_v1',
        checks=checks,all_checks_passed=all(checks.values()),source_hashes=BOUND,
        raw_before=len(before_raw),raw_after=len(raw),working_before=len(oldkept),working_after=len(newkept),
        changed_audits=changed,added_working=sorted(newkept-oldkept),removed_working=sorted(oldkept-newkept),
        all_scores_unchanged=checks['all687_scores_exact'],seconds=round(time.perf_counter()-started,2),
        full_PN_recomputed=True,prefix_PN_recomputed=True,saved_PN_used_by_algorithm=False,
        read_only_instrumentation=['preselection capture','fresh top-level PN result capture'],
        no_author_prices_in_algorithm=True,production_promoted=False,overall_goal_complete=False)
    save(OUT/'public_report.json',report)
    print(json.dumps({k:report[k] for k in ('checks','working_after','changed_audits','added_working','seconds')},ensure_ascii=False),flush=True)
    assert report['all_checks_passed'], checks


if __name__=='__main__':
    main()
