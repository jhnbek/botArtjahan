"""Reproduce the dated catalog-neighbor experiment from saved exchange bars."""
from pathlib import Path
import hashlib
import json
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p / 'knowledge_bot').is_dir())
ENGINE = T / 'author_Aug29_neighbor_20261127'
sys.path[:0] = list(map(str, (ROOT, ENGINE, T/'level_chop_context_20261014', T/'level_causal_lineage_20261014')))
from candidate.engine.level_discovery import Bar, DiscoveryParams
from compare_catalog import compare_catalog, within_atr


def main():
    sources = {}
    def read(path):
        data = path.read_bytes()
        sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
        return json.loads(data)
    history = read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    history = [Bar(b['open_time_ms'], b['open'], b['high'], b['low'], b['close'], 0.) for b in history]
    early = T/'held_PN_catalog_20261030/prefix_replay'
    later = T/'J0242_quality_20261125/replays'
    dec = T/'Dec25_replay_20261127/selection/trial'
    suffix = ENGINE/'validation_plan'
    result = {}
    for day, directory, audit_file in [
            ('2025-12-17', early/'dec17', suffix/'final_2025-12-17/selection_audit.json'),
            ('2025-12-18', early/'dec18', None),
            ('2025-12-25', dec, dec/'selection_audit.json'),
            ('2026-01-14', later/'2026-01-14', suffix/'final_2026-01-14/selection_audit.json'),
            ('2026-09-23', later/'current', suffix/'final_current/selection_audit.json')]:
        snapshot = read(directory/'snapshot.json')
        audit = read(audit_file) if audit_file else snapshot['selection_audit']
        bars = [b for b in history if b.open_time + 86400000 <= snapshot['as_of_ms']]
        # Explicit manual exceptions are empty on these automatic frames.
        params = DiscoveryParams(**read(dec/'selection_params.json')['params']) if directory == dec else DiscoveryParams()
        frame = compare_catalog(bars, snapshot, audit, params)
        frame['catalog_source'] = (directory/'snapshot.json').relative_to(ROOT).as_posix()
        frame['working_audit_source'] = (audit_file or directory/'snapshot.json').relative_to(ROOT).as_posix()
        result[day] = frame
    historical = result['2025-12-25']
    target = next(g for g in historical['groups'] if g['price'] == 85211.1)
    january = result['2026-01-14']
    checks = dict(
        four_author_spring_dates_recovered=set([129,137,145,178]) <= set(target['earlier_contacts']),
        December_pair_prefers_group=any(r['other']==86113.6 and r['prefer_group_in_pair'] for r in target['comparisons']),
        December_second_conflict_retained=target['result']=='other_neighbor_unresolved' and
            any(r['other']==82055.6 and r['other_confirmed_turn'] for r in target['comparisons']),
        December_full_set_unchanged=historical['native_working']==historical['experimental_working'],
        January_only_direct_pair_changes=(set(january['native_working'])-set(january['experimental_working'])=={86113.6}
            and set(january['experimental_working'])-set(january['native_working'])=={85211.1}),
        late_current_all_19_preserved=(len(result['2026-09-23']['native_working'])==19 and
            result['2026-09-23']['native_working']==result['2026-09-23']['experimental_working']),
        other_held_group_not_promoted=all(109453.4 not in f['experimental_working'] for f in result.values()),
        proof_unavailable_Dec17=all(g['price']!=85211.1 for g in result['2025-12-17']['groups']),
        proof_available_Dec18=any(g['price']==85211.1 for g in result['2025-12-18']['groups']),
        exactly_one_ATR_exempt=not within_atr(100,101,1))
    report = dict(frames=result, checks=checks, sources=sources, scope='closed-frame post-selection experiment',
                  native_algorithm_modified=False, author_quality_across_all_dates_verified=False)
    (OUT/'frames.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(checks))
    if not all(checks.values()):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
