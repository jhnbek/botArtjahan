"""Compare next-session spacing A/B on the same closed BTC bars and native evidence."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
BASE = T / 'author_Aug29_neighbor_20261127'
ROOT = next(p for p in T.parents if (p / 'knowledge_bot').is_dir())
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PLAN = BASE / 'validation_plan'
DEC25 = T / 'Dec25_replay_20261127/selection/trial'
DAY = 86400000
PUBLIC = {'2025-12-18': T/'held_PN_catalog_20261030/prefix_replay/dec18',
          '2025-12-25': DEC25}
SUFFIX = {'2025-12-17': '2025-12-17', '2026-01-14': '2026-01-14', '2026-09-23': 'current'}


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    payload = json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return hashlib.sha256(payload).hexdigest()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(day, version):
    stage = {'before': BASE, 'after': OUT, 'spacing_last': OUT/'spacing_last'}[version]
    sys.path[:0] = list(map(str, (stage, ROOT, T/'level_chop_context_20261014',
                                  T/'level_causal_lineage_20261014')))
    from candidate.snapshot import discover_author_daily_levels
    from candidate.engine.level_discovery import Bar, DiscoveryParams
    from knowledge_bot.scenario_author_atr import closed_author_atr
    catalog_stage = T/'catalog_neighbor_contrasts_20261130' if version == 'before' else OUT
    compare = load_module('dated_catalog_comparison', catalog_stage/'compare_catalog.py').compare_catalog
    case = None
    sources = [MARKET, catalog_stage/'compare_catalog.py', *sorted((stage/'candidate').rglob('*.py'))]
    if version == 'spacing_last':
        sources.extend(sorted((OUT/'candidate').rglob('*.py')))
    if day in PUBLIC:
        reference_path = PUBLIC[day]/'snapshot.json'
    else:
        case_file = PLAN/'case_inputs_and_PN_coverage.json'
        case = read(case_file)[SUFFIX[day]]
        reference_path = ROOT/case['frozen_output']/'snapshot.json'
        sources += [case_file, PLAN/'run_suffix.py', ROOT/case['raw'], ROOT/case['params'],
                    ROOT/case['frozen_output']/'selection_audit.json']
    reference = read(reference_path)
    cutoff = reference['as_of_ms']
    rows = [row for row in read(MARKET)['bars'] if row['open_time_ms'] + DAY <= cutoff]
    bars = [Bar(r['open_time_ms'], r['open'], r['high'], r['low'], r['close'], 0.) for r in rows]
    assert len(rows) == reference['closed_D1_count']
    if case is None:
        snap = discover_author_daily_levels(rows, cutoff)
        audit = snap['selection_audit']
        selected = [row for row in audit if row['decision'] == 'kept']
        exact = None
        if day == '2025-12-25' and version == 'before':
            exact = audit == reference['selection_audit'] and snap['levels'] == reference['levels']
            assert exact, 'Previous public replay did not reproduce exactly'
        mode = 'full_public_discovery'
    else:
        engine = load_module('bounded_replay', PLAN/'run_suffix.py')
        for field in ('raw', 'params'):
            assert hashlib.sha256((ROOT/case[field]).read_bytes()).hexdigest() == case[field+'_sha256']
        result = engine.frozen_suffix(stage/'candidate', case, {})
        audit, selected = result['audit'], result['selected']
        snap = reference
        mode = 'native_selector_suffix_on_saved_upstream_evidence'
        exact = None
        if version == 'before':
            directory = PLAN/('final_'+SUFFIX[day])
            exact = (audit == read(directory/'selection_audit.json') and
                     selected == read(directory/'selected_levels.json'))
            assert exact, 'Previous selector replay did not reproduce exactly'
            sources += [directory/'selection_audit.json', directory/'selected_levels.json']
    catalog = compare(bars, snap, audit, DiscoveryParams())
    latest = rows[-1]['open_time_ms'] + (0 if version == 'before' else DAY)
    # Legacy archive stores the D1 open time in its close-time column.
    # The public API derives close time from UTC open and fixed daily duration.
    normalized_rows = [dict(r, close_time_ms=r['open_time_ms'] + DAY) for r in rows]
    atr = closed_author_atr(normalized_rows, latest, interval_ms=DAY)['value']
    assert abs(catalog['atr'] - atr) < 1e-9
    last_used = len(rows) - (2 if version == 'before' else 1)
    checks = [r['neighbor_ATR_postfilter'] for r in audit if 'neighbor_ATR_postfilter' in r]
    assert checks and all(abs(c['author_ATR']-atr) < 1e-9 and c['ATR_known_at_ms'] == latest
                          and c['ATR_latest_input_close_ms'] == latest
                          and c['ATR_latest_input_index'] == last_used for c in checks)
    assert set(r['price'] for r in selected) == set(catalog['native_working'])
    assert snap['no_teacher_inputs'] and latest <= cutoff
    # Admission evidence, reactions and independent strength should match across both versions.
    identities = [(r['price'],r['bsu_time'],r['bsu_index']) for r in audit]
    evidence = [(r['price'],r['origin_evidence'],r['reaction_episodes'],r['independent_strength'])
                for r in audit]
    sources.append(reference_path)
    output = dict(date=day, version=version, mode=mode, as_of_ms=cutoff, closed_D1=len(rows),
                  raw_count=len(audit), archived_baseline_exact=exact, atr=atr, atr_known_at_ms=latest,
                  atr_latest_input_index=last_used, native_clock_rows_verified=len(checks),
                  raw_identity_hash=digest(identities), own_evidence_hash=digest(evidence),
                  catalog_hash=digest(snap['formation_catalog']), catalog=catalog,
                  decisions=[dict(price=r['price'], origin=r['bsu_time'], decision=r['decision'],
                                  reasons=r['reasons'], stronger_price=r.get('stronger_price'),
                                  gap_ATR=r.get('neighbor_ATR_postfilter',{}).get('gap_ATR'))
                             for r in audit if 'neighbor_ATR_postfilter' in r or r['decision']=='kept'],
                  sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sources})
    dest = OUT / f'{day}_{version}.json'
    dest.write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(day, version, mode, len(audit), len(selected), atr, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('date', choices=sorted(PUBLIC | SUFFIX))
    parser.add_argument('version', choices=('before','after','spacing_last'))
    args = parser.parse_args()
    run(args.date, args.version)
