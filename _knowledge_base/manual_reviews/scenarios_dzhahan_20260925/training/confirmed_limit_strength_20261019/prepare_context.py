"""Verify the full-history LP witness and preserve the author's reviewed scope."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
BASE = T / 'author_90025_review_20261019'
PREVIOUS = T / 'weak_local_selection_20261019'
RAW = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
DAY = 86_400_000


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name, data):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=True)
    for source in [ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json']:
        if not (checkpoint / source.name).exists():
            shutil.copyfile(source, checkpoint / source.name)
    runtime = read(PREVIOUS / 'runtime_before.json')
    assert all(sha(ROOT / p) == h for p,h in runtime.items())
    write('runtime_before.json', runtime)
    snapshot = read(BASE / 'result/snapshot.json')
    rows = [r for r in read(RAW)['bars'] if r['open_time_ms'] + DAY <= snapshot['as_of_ms']]
    lineage = read(BASE / 'result/historical_PN_context.json')
    full = lineage['full_history_resolution']
    offset = len(rows) - lineage['diagnostics']['working_window_count']
    target = next(i for i,r in enumerate(rows) if r['open_time'][:10] == '2025-12-01')
    bar, prior = rows[target], rows[target-1]
    foreign = [e for e in full['events'] if e['index'] == target and e['kind'] == 'L'
               and e['role'] == 'false_breakout']
    witnesses = []
    for event in foreign:
        price = event['origin_price']
        witnesses.append(dict(
            parent_price=price, parent_origin_index=event['origin_index'],
            parent_origin_UTC=event['origin_time'], parent_known_index=event['origin_known_index'],
            parent_known_at_ms=event['origin_known_at_ms'], event_known_at_ms=event['known_at_ms'],
            parent_known_before_subject_open=event['origin_known_at_ms'] <= bar['open_time_ms'],
            parent_outside_local_window=event['origin_index'] < offset,
            previous_bar_fully_above_parent=prior['low'] > price,
            subject_opens_and_closes_above_parent=bar['open'] > price and bar['close'] > price,
            subject_piercing_percent=(price-bar['low']) / price * 100,
            complete_foreign_event=event,
        ))
    period = [(i,r) for i,r in enumerate(rows) if '2025-02-26' <= r['open_time'][:10] <= '2025-04-21']
    price = 84244.
    intersections = [i for i,r in period if r['low'] <= price <= r['high']]
    runs = []
    for i in intersections:
        if runs and runs[-1][-1] + 1 == i:
            runs[-1].append(i)
        else:
            runs.append([i])
    named = [r for r in rows if r['open_time'][:10] in ['2025-11-24','2025-12-16','2025-12-17']]
    raw = read(BASE / 'result/preselection.json')
    held = next(r for r in raw if r['price'] == 85211.1)
    record = next(r for r in snapshot['selection_audit'] if r['price'] == 85211.1)
    checks = {
        'closed_full_history_701': len(rows) == 701,
        'window_offset_152': offset == 152,
        'two_independent_preknown_parent_witnesses': len(witnesses) == 2 and all(
            w['parent_known_before_subject_open'] and w['parent_outside_local_window']
            and w['previous_bar_fully_above_parent'] and w['subject_opens_and_closes_above_parent']
            and w['subject_piercing_percent'] >= .03 for w in witnesses),
        'event_available_only_after_subject_close': all(w['event_known_at_ms'] == bar['open_time_ms'] + DAY for w in witnesses),
        'held_author_dates_present': len(named) == 3,
        'prewindow_author_period_present': any(i < offset for i,_ in period),
        'raw_profiles_and_runtime_untouched': all(sha(ROOT / p) == h for p,h in runtime.items()),
    }
    assert all(checks.values())
    sources = [RAW, BASE / 'result/preselection.json', BASE / 'result/snapshot.json',
               BASE / 'result/historical_PN_context.json', OUT / 'author_reply.json', Path(__file__)]
    write('full_history_context.json', dict(
        schema='author_Dec1_LP_and_Apr5_history_scope_v1', checks=checks, all_checks_passed=True,
        full_closed_bar_count=len(rows), window_offset=offset, subject_global_index=target,
        subject_OHLC=bar, previous_OHLC=prior, historical_LP_witnesses=witnesses,
        author_Apr5_period=dict(start='2025-02-26',end='2025-04-21',bar_count=len(period),
            prewindow_bar_count=sum(i < offset for i,_ in period), price=price,
            geometric_range_intersection_count=len(intersections),
            geometric_range_intersection_runs=[v for v in runs if len(v) > 1],
            geometry_is_not_automatic_LP_or_strength_classification=True,
            author_classification='weak_persistent_chop_without_clear_rebounds'),
        author_limit_witnesses=named,
        current_85211_native_evidence=dict(price=held['price'], raw_origin=held['bsu_time'],
            author_fixed_BSU_assigned=False, dense_group=record['origin_evidence']['dense_group'],
            independent_held_limit_basis=record.get('independent_held_limit_basis'),
            channels=held['structure'].get('channels',[]),
            local_channel_indices_require_offset=offset),
        scope='Frozen full PN lineage verified against actual closed OHLC; no new graph or raw candidates.',
        limits=['Parents85007.7/86055.5 prove the historical LP without backdating the later85211 held group.',
                '85211 local dense group and laterchannel availability are not assigned to Dec1.',
                'No unconditional foreignLP veto or quantitative new strength rule is implied.',
                'Author interval geometry is retrospective context, not an algorithmic date filter.'],
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in sources}))
    questions = read(PREVIOUS / 'questions.json')
    ids = {'BTC_84244_April5_origin_quality','BTC_Dec1_late_reaction_attribution'}
    resolved = [{**q,'status':'answered','answer_source':OUT.name + '/author_reply.json'}
                for q in questions['pending'] if q['id'] in ids]
    write('questions.json', dict(updated_utc=datetime.now(timezone.utc).isoformat(),
        resolved=questions['resolved'] + resolved,
        pending=[q for q in questions['pending'] if q['id'] not in ids], new_questions_sent=0))
    print({'checks':len(checks),'historical_LP_parents':len(witnesses),
           'author_period_bars':len(period),'geometric_intersections':len(intersections)})


if __name__ == '__main__':
    main()
