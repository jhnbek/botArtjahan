"""Closed-snapshot structural experiment with no labels supplied to inference."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N = OUT.parent/'level_revision_20261013'
sys.path[:0] = [str(OUT), str(ROOT), str(N/'history')]
import importlib
VARIANT = sys.argv[1]
assert VARIANT in ("admission_only", "admission_score")
PACKAGE = VARIANT + "_candidate"
discover_author_daily_levels = importlib.import_module(PACKAGE + ".snapshot").discover_author_daily_levels
level_selection = importlib.import_module(PACKAGE + ".engine.level_selection")
import snapshot_evaluator


def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    if p.exists(): raise FileExistsError(p)
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')


def main():
    dest = OUT/(VARIANT + '_experiment'); dest.mkdir(exist_ok=False)
    before_path = N/'qualified_experiment/snapshot.json'
    before = read(before_path)
    source = OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    source_rows = read(source)['bars']
    observed = []
    select = level_selection.select_working_levels
    def capture(bars, levels, params, audit=None):
        observed.extend(asdict(v) for v in levels)
        return select(bars, levels, params, audit=audit)
    level_selection.select_working_levels = capture
    start = time.perf_counter()
    try: after = discover_author_daily_levels(source_rows, before['as_of_ms'])
    finally: level_selection.select_working_levels = select
    write(dest/'snapshot.json', after)
    write(dest/'preselection.json', observed)
    old = {r['price']:r for r in before['selection_audit']}
    assert {(r['price'],r['bsu_time']) for r in after['selection_audit']} == {(r['price'],r['bsu_time']) for r in old.values()}
    comparison = snapshot_evaluator.evaluate(
        snapshot_evaluator.with_details(before, N/'qualified_experiment/preselection.json'),
        snapshot_evaluator.with_details(after, dest/'preselection.json'))
    write(dest/'history_evaluation.json', comparison)
    changes = [dict(price=r['price'], date=r['bsu_time'][:10], before=old[r['price']]['decision'],
                    after=r['decision'], reasons=r['reasons'],
                    representative_price=r.get('representative_price'), stronger_price=r.get('stronger_price'))
               for r in after['selection_audit'] if r['decision'] != old[r['price']]['decision']
                   or r['reasons'] != old[r['price']]['reasons']]
    report = dict(seconds=time.perf_counter()-start, before=comparison['before']['summary'],
                  after=comparison['after']['summary'], changes=changes,
                  critical_review_findings=comparison['critical_review_findings'],
                  generated_origin_identities_unchanged=True, no_author_inputs_at_inference=True,
                  no_binary_learned_spacing_score=True, production_promoted=False,
                  independent_market_validation=False,
                  historical_foundations=sum(bool(r['origin_evidence']['historical_arrival_foundation']) for r in after['selection_audit']),
                  newly_admitted_foundations=sum(bool(r['origin_evidence']['historical_arrival_foundation'])
                      and not r['origin_evidence']['independent_original_foundation_valid'] for r in after['selection_audit']),
                  source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [source, before_path, Path(__file__)]})
    write(dest/'comparison.json', report)
    write(dest/'code_binding.json', {p.relative_to(OUT).as_posix():sha(p) for p in (OUT/PACKAGE).rglob('*.py')})
    print(json.dumps({k:v for k,v in report.items() if k not in ['changes','critical_review_findings','source_sha256']}))
    print(json.dumps(changes))


if __name__ == '__main__': main()
