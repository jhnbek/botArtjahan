"""Source review of J0218's exact dated group despite changed event roles.

This is a frozen-corpus promotion guard, not a runtime detector or new labels.
It preserves the earlier strict ordinary-core result as a separate result.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

OUT = Path(__file__).resolve().parent
TRIAL = OUT.parent
T = TRIAL.parent
ROOT = next(p for p in T.parents if (p / 'AGENTS.md').is_file())
STRICT = T / 'representative_priority_20261124/collateral_review/evaluate_j0218.py'
JOURNAL = ROOT / '_knowledge_base/user_level_feedback.jsonl'
BENCHMARK = T / 'level_revision_20261013/history/benchmark.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def signature(event):
    return (event['time'][:10], event['kind'], event['price'])


def evaluate(audit_path):
    strict = runpy.run_path(str(STRICT))['evaluate'](audit_path)
    journal = [json.loads(line) for line in JOURNAL.read_text(encoding='utf-8-sig').splitlines()]
    source = journal[217]
    source_core = {signature(marker) for marker in source['chart_markers']}
    source_origin = (source['bsu']['time'][:10], 'L', source['price'])
    benchmark = next(r for r in read(BENCHMARK)['records'] if r['id'] == 'LEVEL-J0218')
    assert benchmark['status'] == 'active' and not benchmark['superseded_by']
    assert benchmark['kind'] == 'negative_robot_origin' and benchmark['scope'] == 'line_origin'
    bars = read(MARKET)['bars']
    identities = {(i, kind): (bar['open_time'][:10], kind, bar[wick])
                  for i, bar in enumerate(bars) for kind, wick in [('L', 'low'), ('H', 'high')]}
    audit = read(audit_path)
    reviewed = []
    for row in audit:
        profile = row['independent_strength']['profile']
        origin = (row['bsu_time'][:10], profile['kind'], row['price'])
        if origin not in source_core:
            continue
        events = profile['events']
        ordinary_events = [e for e in events if e.get('confirms_level')
                           and not e.get('entry_context_only') and e['role'] in ('touch', 'near_touch')]
        ordinary = {signature(e) for e in ordinary_events}
        all_events = {signature(e) for e in events}
        mirror_indices = (profile.get('precise_mirror') or {}).get('indices', [])
        mirror = [signature(e) for e in ordinary_events if e['index'] in mirror_indices]
        source_mirror = (len(mirror_indices) == 2 and len(mirror) == 2
                         and {m[1] for m in mirror} == {'H', 'L'} and set(mirror) <= source_core)
        # Require the complete saved group, an exact source origin, a mirror
        # made from that group, and no new ordinary source of formation credit.
        # A role change stays visible; it is never silently turned into a touch.
        same_reviewed_evidence = (source_core <= all_events and ordinary
                                  and ordinary <= source_core and source_mirror)
        contact_review = []
        for marker in source['chart_markers']:
            key = signature(marker)
            matches = [e for e in events if signature(e) == key]
            for event in matches:
                assert identities[(event['index'], event['kind'])] == key
            contact_review.append(dict(identity=key,source_roles=marker['roles'],
                current_events=[{k:e.get(k) for k in ('index','role','confirms_level','entry_context_only',
                    'known_index','reaction_atr','reaction_confirmed_index')} for e in matches],
                still_ordinary=key in ordinary))
        reviewed.append(dict(identity=origin,decision=row['decision'],reasons=row['reasons'],
            representative_price=row.get('representative_price'),own_score=row['strength_score'],
            native_score=row.get('native_admission_strength_score'),exact_source_origin=origin==source_origin,
            complete_source_core_present_across_roles=source_core <= all_events,
            ordinary_core_unchanged=ordinary==source_core,
            new_ordinary_wicks=sorted(ordinary-source_core),
            source_wicks_no_longer_ordinary=sorted(source_core-ordinary),
            mirror_uses_exact_source_wicks=source_mirror,dated_mirror=mirror,
            same_reviewed_evidence_with_role_changes=bool(same_reviewed_evidence),
            all_seven_source_contacts=contact_review))
    conflicts = [r for r in reviewed if r['decision']=='kept' and
                 (r['exact_source_origin'] or r['same_reviewed_evidence_with_role_changes'])]
    later = []
    source_date_prices = {(x[0],x[2]) for x in source_core}
    for i,row in enumerate(journal):
        if i>217 and (row.get('bsu',{}).get('time','')[:10],row.get('price')) in source_date_prices:
            later.append(dict(journal_line=i+1,action=row['action'],price=row['price'],
                bsu_time=row['bsu']['time'],review_mode=row.get('review_mode'),note=row.get('note')))
    return dict(schema='J0218_exact_dated_source_role_bridge_review_v1',
        status='FAIL_SOURCE_REVIEW' if conflicts else 'PASS',audited_count=len(audit),
        audit_path=audit_path.relative_to(ROOT).as_posix(),
        source=dict(journal_line=218,scope=benchmark['scope'],scope_reason=benchmark['scope_reason'],
            kind=benchmark['kind'],status=benchmark['status'],superseded_by=benchmark['superseded_by'],
            note=source['note'],reason_labels=source['reason_labels'],origin=source_origin,
            exact_dated_core=sorted(source_core),later_exact_contact_origin_entries=later),
        strict_ordinary_core_guard_status=strict['status'],strict_guard=strict,
        reviewed_source_origin_rows=reviewed,selected_source_conflicts=conflicts,
        interpretation=dict(
            scope='Whole reviewed candidate usefulness against 65770, not type-only and not a permanent local-level ban.',
            role_change='A source contact reclassified as entry/chop context is reported in its actual role; no positive credit is restored.',
            promotion_constraint='Do not treat a new representative of this preserved dated source group as independent author approval.',
            new_author_negative_labels_created=False,runtime_detector_modified=False,
            date_or_price_blacklist_created=False,price_radius_used=False,
            different_or_later_formation_automatically_rejected=False,
            scope_limit='Saved current corpus only; differing evidence remains a separate unresolved source comparison.'),
        source_hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__),STRICT,JOURNAL,BENCHMARK,MARKET,audit_path)})


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--audit',required=True)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    result=evaluate((ROOT/args.audit).resolve())
    output=(ROOT/args.out).resolve()
    if output.parent != OUT:
        raise ValueError('Output must remain in this catalogue_review directory')
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],strict_status=result['strict_ordinary_core_guard_status'],
        conflicts=[r['identity'] for r in result['selected_source_conflicts']],output=str(output)),ensure_ascii=False))
