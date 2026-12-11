"""Reorder the fixed train review pool using the author's full-bar geometry.

No decision threshold, direction vote, entry, outcome or new label is inferred.
The exact old windows are reused to make review-queue changes comparable.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import gzip
import hashlib
import json

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_adhesion_full_range import describe_adhesion_full_range
from knowledge_bot.scenario_adhesion_retrieval import adhesion_vector, rank_adhesion

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
T = OUT.parent
OLD = T / 'adhesion_candidate_20261007'
HOUR = 3_600_000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8'))


def key(row):
    return row['scenario_id'], row['start_ms'], row['known_at_ms']


def describe_saved(d):
    return describe_adhesion_full_range(d['prior24_bars'] + d['selected_bars'],
        d['level'], d['start_ms'], d['known_at_ms'])


def diverse_queue(rows, limit=12):
    queue, seen = [], set()
    for row in rows:
        if row['symbol'] not in seen:
            queue.append(row)
            seen.add(row['symbol'])
        if len(queue) == limit:
            break
    return queue


def run():
    before = read(OUT / 'previous_checkpoint/TRAINING_STATE.json')
    for name, checksum in before['artifacts_sha256'].items():
        path = OUT / 'previous_checkpoint/NEXT_MODEL_TASKS.json' if name == 'NEXT_MODEL_TASKS.json' else T / name
        assert sha(path) == checksum, name
    for name, checksum in before['latest_continuation_code_sha256'].items():
        assert sha(ROOT / name) == checksum, name
    sources = {}
    source_files = [OLD / name for name in ('reference_features.json','ranked_windows.jsonl.gz','shortlist.json',
                                            'ETH_boundary_comparison.json','contrast_review.json')]
    source_files += [T / 'adhesion_full_range_20261007/author_rule.json', T / 'market_v2/cases.jsonl',
                     T / 'market_v2/preparation_report.json', T / 'unified_setup_candidate/model.json']
    for path in source_files:
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
    references = [dict(id=a['id'], author_label=a['label'], description=describe_saved(a['description']))
                  for a in read(OLD / 'reference_features.json')]
    assert len(references) == 5 and all(a['author_label'] is True for a in references)
    references_for_rank = [dict(id=a['id'], description=adhesion_vector(a['description'])) for a in references]
    write(OUT / 'references.json', references)
    with gzip.open(OLD / 'ranked_windows.jsonl.gz', 'rt', encoding='utf-8') as stream:
        previous = [json.loads(line) for line in stream]
    assert len(previous) == len({key(row) for row in previous}) == 28294
    old_ranks = {key(row): i + 1 for i, row in enumerate(previous)}
    old_rows = {key(row): row for row in previous}
    cases, preparation, provenance = load_prepared_cases(COLLECTION)
    cases = {c['scenario_id']:c for c in cases}
    hist, histories, rows, skipped, current = None, {}, [], [], None
    for index, old in enumerate(sorted(previous, key=key)):
        sid = old['scenario_id']
        case = cases[sid]
        assert old['split'] == case['split'] == 'train' and old['label'] is None
        origin = case['signal_d1_open_time_ms'] + 24 * HOUR
        assert origin <= old['start_ms'] < old['known_at_ms'] < origin + 30 * HOUR
        assert 2 <= old['bar_count'] <= 5
        if current != sid:
            hist = load_case_history(COLLECTION, case, 'hourly')
            histories[sid] = hist
            path = COLLECTION / case['source_hourly_cache']
            sources[path.relative_to(ROOT).as_posix()] = case['source_hourly_cache_sha256']
            current = sid
        d = describe_adhesion_full_range(hist, case['level'], old['start_ms'], old['known_at_ms'])
        vector = adhesion_vector(d)
        ranking = rank_adhesion(vector, references_for_rank)
        if ranking['distance'] is None:
            skipped.append(dict(scenario_id=sid, start_ms=old['start_ms'], known_at_ms=old['known_at_ms'],
                                reason='missing_full_range_features', details=ranking))
            continue
        record = {k:old[k] for k in ('scenario_id','split','symbol','level','start_ms','known_at_ms',
                                     'start_utc','end_utc','bar_count')}
        record.update(label=None, adhesion_confirmed=None, probability=None,
            distance=ranking['distance'], nearest_reference_id=ranking['nearest_reference_id'],
            reference_distances=ranking['reference_distances'], groups=vector['groups'],
            previous_rank=old_ranks[key(old)])
        rows.append(record)
        if index and index % 5000 == 0:
            print(json.dumps(dict(described=index,total=len(previous))), flush=True)
    rows.sort(key=lambda r:(r['distance'],r['scenario_id'],r['known_at_ms'],r['bar_count']))
    for rank, row in enumerate(rows, 1):
        row['rank'] = rank
        row['rank_improvement'] = row['previous_rank'] - rank
    with (OUT / 'ranked_windows.jsonl.gz').open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8'))
    queue = diverse_queue(rows)
    write(OUT / 'shortlist.json', queue)
    new_by_key = {key(row):row for row in rows}
    previous_queue = read(OLD / 'shortlist.json')
    new_queue_keys = {key(row) for row in queue}
    comparison = [dict(scenario_id=r['scenario_id'],symbol=r['symbol'],start_utc=r['start_utc'],end_utc=r['end_utc'],
        previous_rank=old_ranks[key(r)],new_rank=new_by_key[key(r)]['rank'],
        retained_in_new_diverse_queue=key(r) in new_queue_keys,
        new_nearest_reference=new_by_key[key(r)]['nearest_reference_id']) for r in previous_queue]
    write(OUT / 'queue_comparison.json', comparison)
    # No source review labels are assigned by the distance function.
    comparison_windows = [(a['id'],a['description'],a['label']) for a in read(OLD/'ETH_boundary_comparison.json')]
    comparison_windows += [(a['id'],a['description'],a['label']) for a in read(OLD/'contrast_review.json')['panels'] if a['id']!='reference']
    comparison_results = [dict(id=name,author_label=label,description=describe_saved(d),
        ranking=rank_adhesion(describe_saved(d),references_for_rank)) for name,d,label in comparison_windows]
    write(OUT / 'ETH_and_contrasts.json',comparison_results)
    # Feature inputs end at each window close, regardless of the later source history.
    checks=[]
    for row in queue:
        bars=histories[row['scenario_id']]
        cutoff=row['known_at_ms']
        prefix=[b for b in bars if b['close_time_ms']<=cutoff]
        expected=rank_adhesion(describe_adhesion_full_range(prefix,row['level'],row['start_ms'],cutoff),references_for_rank)
        poisoned=deepcopy(bars)
        for b in poisoned:
            if b['close_time_ms']>cutoff:
                b.update(open=float('nan'),high=float('nan'),low=float('nan'),close=float('nan'))
        actual=rank_adhesion(describe_adhesion_full_range(poisoned,row['level'],row['start_ms'],cutoff),references_for_rank)
        assert actual==expected
        checks.append(dict(scenario_id=row['scenario_id'],start_ms=row['start_ms'],known_at_ms=cutoff,
                           prefix_and_future_poison_invariant=True))
    write(OUT / 'skipped_windows.json',skipped)
    for name,checksum in sources.items():
        assert sha(ROOT/name)==checksum,name
    code={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__).resolve(),
        ROOT/'knowledge_bot/scenario_adhesion_features.py',ROOT/'knowledge_bot/scenario_adhesion_full_range.py',
        ROOT/'knowledge_bot/scenario_adhesion_retrieval.py')}
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sources,code_sha256=code,
        previous_windows=len(previous),new_windows=len(rows),skipped_windows=len(skipped),
        train_cases=len({row['scenario_id'] for row in rows}),validation_windows=0,test_windows=0,
        fixed_positive_references=5,classification_threshold=None,
        old_diverse_queue_size=len(previous_queue),new_diverse_queue_size=len(queue),
        retained_old_exact_windows=sum(r['retained_in_new_diverse_queue'] for r in comparison),
        old_top100_retained_in_new_top100=len({key(r) for r in previous[:100]}&{key(r) for r in rows[:100]}),
        new_reference_assignment_counts=Counter(r['nearest_reference_id'] for r in rows),
        metric='max_of_size_and_proximity_group_mean_distances_after_x_over_1_plus_x',
        contexts_used_together=[3,5,8,12,24],touch_required=False,
        core_uses_bodies_or_close_only_distance=False,reference_weights_fitted=False,
        no_unlabelled_windows_inferred_positive_or_negative=True,
        source_levels_retrospective_not_proven_autonomous=True,
        queue_change_is_not_excluded_trades_or_detection_accuracy=True,
        profit_replayed=False,trading_runtime_changed=False,overall_goal_complete=False,
        causality_checks=checks,corpus_provenance=provenance)
    write(OUT/'report.json',report)
    print(json.dumps({k:report[k] for k in ('new_windows','skipped_windows','train_cases',
        'retained_old_exact_windows','old_top100_retained_in_new_top100')},indent=2),flush=True)


if __name__=='__main__':
    run()
