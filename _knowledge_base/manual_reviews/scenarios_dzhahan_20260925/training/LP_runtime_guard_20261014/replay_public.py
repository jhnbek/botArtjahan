"""Replay the active LP-prebar model and current reviews on frozen supervision.

The historical baseline is a source-verified serialized actual-API result.
Labels, cases, prices, reviews and groups are not rebuilt from predictions.
Changes are reported, never assumed to be zero or converted into new labels.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
OLD = T / 'h1_direction38_resume_20261009'
W = T / 'paranormal_range18_20261008'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

EXPECTED_SCHEMA = 'joint_closed_context_author_ATR_LP_prebar_v3'
HOUR = 3_600_000
DAY = 24 * HOUR
KEYS = ('action', 'predicted_direction', 'chosen_direction', 'selected_setup',
        'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')
FACT_KEYS = ('prerequisite_id', 'direction', 'confirmed')
SOURCES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path, expected=None):
    path = path.resolve()
    assert path.is_relative_to(ROOT.resolve()), ('outside_repository', str(path))
    actual = sha(path)
    assert expected is None or actual == expected, ('source_hash_mismatch', str(path))
    SOURCES[path.relative_to(ROOT).as_posix()] = actual
    return path


def read(path, expected=None):
    return json.loads(record(path, expected).read_text('utf8'))


def save(name, value):
    with (OUT / name).open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')


def review_sources(value):
    if isinstance(value, list):
        for item in value:
            review_sources(item)
    elif isinstance(value, dict):
        relative = value.get('source_ref')
        if isinstance(relative, str) and value.get('source_sha256'):
            path = ROOT / relative
            if not path.is_file():
                path = T.parent / relative
            record(path, value['source_sha256'])
        for item in value.values():
            if isinstance(item, (list, dict)):
                review_sources(item)


def facts_key(facts):
    return sorted(tuple(f.get(k) for k in FACT_KEYS) for f in facts)


def score(counter, value, label):
    counter['states'] += 1
    counter['signals'] += bool(value['execution_signal'])
    counter['wait_actions'] += value['action'] == 'wait'
    if label in ('long', 'short'):
        counter['positive_states'] += 1
        counter['correct'] += value['action'] == label
        counter['opposite'] += value['action'] not in ('wait', label)
        counter['missed_positive'] += value['action'] == 'wait'
    elif label == 'wait':
        counter['wait_targets'] += 1
        counter['signals_on_wait'] += bool(value['execution_signal'])
        counter['correct_waits'] += value['action'] == 'wait'
    else:
        counter['unknown_not_scored'] += 1


def check_expiry(value, case, at):
    expiry = value['setup_expiry']
    known = case['signal_d1_open_time_ms'] + DAY
    deadline = known + 30 * HOUR
    expected = dict(rule_version='scenario_entry_expires_after_30h_v2',
        setup_known_at_ms=known, deadline_ms=deadline, observed_at_ms=at,
        lifetime_ms=30*HOUR, expired=at >= deadline, active=known <= at < deadline,
        remaining_ms=max(0, deadline-at), confirmation_or_zone_resets_clock=False,
        existing_positions_closed=False)
    assert {k:expiry.get(k) for k in expected} == expected, ('expiry_contract', case['scenario_id'], at)
    assert expiry.get('setup_cycle') == value.get('setup_cycle')
    if not expiry['active']:
        assert value['action'] == 'wait' and value['execution_signal'] is False
    return expected


def main():
    started = time.monotonic()
    for name in ('public_predictions.json', 'public_report.json', 'public_verification.json'):
        assert not (OUT / name).exists(), ('preserve_existing_output', name)
    activation = read(OUT / 'activation_final.json')
    manifest_path = T / 'ACTIVE_SCENARIO_MODEL.json'
    manifest = read(manifest_path, activation['active_manifest_sha256'])
    assert manifest['feature_schema'] == EXPECTED_SCHEMA, 'New LP-prebar runtime must be activated first'
    assert (ROOT / manifest['model_path']).resolve() == (OUT / 'model.json').resolve()
    record(ROOT / manifest['model_path'], manifest['model_sha256'])
    assert manifest['automatic_order_execution_allowed'] is False
    code = {p.relative_to(ROOT).as_posix(): sha(p) for p in (ROOT / 'knowledge_bot').rglob('*.py')}
    for path, digest in activation['runtime_sha256'].items():
        assert code[path] == digest, ('changed_since_activation', path)
    record(Path(__file__))
    checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    label_view = checkpoint['latest_training_label_view']
    label_path = T / label_view['path']
    record(label_path, checkpoint['artifacts_sha256'][label_view['path']])
    states = sorted((json.loads(line) for line in label_path.read_bytes().splitlines()),
                    key=lambda s: (s['scenario_id'], s['cutoff_ms']))
    assert len(states) == 2433 and len({s['scenario_id'] for s in states}) == 404
    excluded = [s for s in states if s['scenario_id'] == 260]
    assert label_view['supervision_excluded_ids'] == [260]
    assert len(excluded) == 15 and all(s['label'] == 'unlabelled' for s in excluded)
    proof = read(OLD / 'boundary_verification.json')
    old_rows = read(OLD / 'boundary_predictions.json', proof['outputs_sha256']['boundary_predictions.json'])
    previous = {(r['scenario_id'], r['cutoff_ms']): r for r in old_rows}
    assert set(previous) == {(s['scenario_id'], s['cutoff_ms']) for s in states}
    reviews = {key:read(T/path, checkpoint['artifacts_sha256'].get(path))
               for key,path in checkpoint['current_context_review_inputs'].items()}
    review_sources(reviews)

    # Import only after verifying that the explicitly requested new active bundle exists.
    from knowledge_bot.active_scenario_model import predict_active_scenario
    from knowledge_bot.align_scenario_market import COLLECTION
    from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
    from knowledge_bot.train_market_scenario_models import load_prepared_cases

    prepared, _, prepared_provenance = load_prepared_cases(
        COLLECTION, feature_code_root=W / 'source_code/knowledge_bot')
    cases = {c['scenario_id']:c for c in prepared}
    assert len(cases) == 404
    record(T / 'market_v2/cases.jsonl')
    record(T / 'market_v2/preparation_report.json')
    for name, digest in prepared_provenance['feature_code_sha256'].items():
        record(W / 'source_code/knowledge_bot' / name, digest)
    record(W / 'source_code/knowledge_bot/prepare_market_training.py', prepared_provenance['preparation_sha256'])
    histories = {}
    rows, action_changes, emission_changes, daily_changes, metadata_changes = [], [], [], [], []
    scores = {name:Counter() for name in ('previous', 'current')}
    split_scores = {name:defaultdict(Counter) for name in scores}
    action_transitions, signal_transitions = Counter(), Counter()
    expired_states = 0
    excluded_changes = []
    with (OUT / 'public_progress.jsonl').open('x', encoding='utf8', newline='\n') as progress:
        for index, state in enumerate(states):
            sid, at = state['scenario_id'], state['cutoff_ms']
            case, old = cases[sid], previous[sid, at]
            assert (old['label'], old['split']) == (state['label'], state['split'])
            if sid not in histories:
                histories[sid] = {tf:load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
                for tf in histories[sid]:
                    record(COLLECTION/case[f'source_{tf}_cache'], case[f'source_{tf}_cache_sha256'])
            hist = histories[sid]
            known_h1 = [b for b in hist['hourly'] if b['close_time_ms'] <= at]
            assert known_h1[-1]['close_time_ms'] == at
            price = state['snapshot']['last_closed_price']
            assert price == known_h1[-1]['close'], ('state_quote_mismatch', sid, at)
            raw = predict_active_scenario(hist['daily'], hist['hourly'], case['level'], at,
                case['signal_d1_open_time_ms'], manifest_path=manifest_path,
                level_bounds=state['snapshot']['sides']['long']['confirmation']['level_bounds'],
                price_event=dict(price=price, observed_at_ms=at),
                market_symbol=case['market_symbol'], market_category=case['market_category'],
                **{key:mapping.get(str(sid)) for key,mapping in reviews.items()})
            assert raw['active_model']['model_sha256'] == manifest['model_sha256']
            assert raw['active_model']['feature_schema'] == EXPECTED_SCHEMA
            assert raw['active_model']['legacy_fallback_used'] is False
            assert raw['automatic_order_execution_allowed'] is False and raw['research_only'] is True
            current = {k:raw.get(k) for k in KEYS}
            check_expiry(current, case, at)
            check_expiry(old['current'], case, at)
            expired_states += current['setup_expiry']['expired']
            ledger = raw['daily_prerequisite_ledger']
            facts = [{k:f.get(k) for k in FACT_KEYS} for f in ledger['facts']]
            row = dict(scenario_id=sid, cutoff_ms=at, label=state['label'], split=state['split'],
                price_event=dict(price=price, observed_at_ms=at), previous=old['current'], current=current,
                previous_daily_facts=old['daily_facts'], daily_facts=facts,
                previous_daily_counts=old['daily_counts'], daily_counts=raw['prerequisite_majority']['counts'],
                supervision_excluded=sid == 260)
            row['action_changed'] = current['action'] != old['current']['action']
            row['emission_changed'] = current['execution_signal'] != old['current']['execution_signal']
            row['daily_votes_changed'] = (facts_key(facts) != facts_key(old['daily_facts'])
                or row['daily_counts'] != old['daily_counts'])
            if row['action_changed']: action_changes.append(row)
            if row['emission_changed']: emission_changes.append(row)
            if row['daily_votes_changed']: daily_changes.append(row)
            if current != old['current'] and not (row['action_changed'] or row['emission_changed']):
                metadata_changes.append(row)
            if sid == 260 and (row['action_changed'] or row['emission_changed'] or row['daily_votes_changed']):
                excluded_changes.append(row)
            action_transitions[old['current']['action']+'->'+current['action']] += 1
            signal_transitions[str(old['current']['execution_signal'])+'->'+str(current['execution_signal'])] += 1
            rows.append(row)
            for name in scores:
                score(scores[name], row[name], state['label'])
                score(split_scores[name][state['split']], row[name], state['label'])
            if (index+1) % 100 == 0 or index+1 == len(states):
                status = dict(completed=index+1, total=len(states), cases=len(histories),
                    elapsed_seconds=round(time.monotonic()-started, 2),
                    action_changes=len(action_changes), emission_changes=len(emission_changes),
                    daily_vote_changes=len(daily_changes))
                progress.write(json.dumps(status)+'\n'); progress.flush()
                print(json.dumps(status), flush=True)
    for path, digest in {**SOURCES, **code}.items():
        assert sha(ROOT/path) == digest, ('source_changed_during_replay', path)
    assert len(histories) == 404
    ids = lambda changed: sorted({r['scenario_id'] for r in changed})
    save('public_predictions.json', rows)
    save('public_report.json', dict(states=len(rows), cases=len(histories), public_calls=len(rows),
        scores=scores, scores_by_split=split_scores,
        action_transitions=action_transitions, emission_transitions=signal_transitions,
        action_changed_states=len(action_changes), action_changed_scenario_ids=ids(action_changes),
        emission_changed_states=len(emission_changes), emission_changed_scenario_ids=ids(emission_changes),
        daily_vote_changed_states=len(daily_changes), daily_vote_changed_scenario_ids=ids(daily_changes),
        metadata_only_changed_states=len(metadata_changes), metadata_only_changed_scenario_ids=ids(metadata_changes),
        action_changes=action_changes, emission_changes=emission_changes, daily_vote_changes=daily_changes,
        exclusion260=dict(states=15, all_unlabelled=True, scoring_excluded=True,
            runtime_case_filter_added=False, diagnostic_changes=excluded_changes),
        expiry=dict(checked_states=len(rows), original_D1_anchor_verified=True, lifetime_hours=30,
            expired_states=expired_states, no_execution_after_expiry=True, cycle_side_changes_not_clock_resets=True),
        review_inputs=checkpoint['current_context_review_inputs'], labels_changed=False, splits_changed=False,
        source_bound_reviews_unchanged=True, model_refitted=True, feature_schema=EXPECTED_SCHEMA,
        baseline_path=(OLD/'boundary_predictions.json').relative_to(ROOT).as_posix(),
        model_path=manifest['model_path'], model_sha256=manifest['model_sha256'],
        scores_are_not_winrate=True, orders_fills_or_PnL_computed=False,
        claims=['All comparisons use the frozen author supervision, including historical WAIT labels.',
                'Unknown states, including260, are diagnostics and do not score label agreement.',
                'Changed predictions are reported for review; no labels were corrected from model output.',
                'Source-reviewed cases are not a blind trading or profitability evaluation.']))
    save('public_verification.json', dict(all_checks_passed=True,
        completed_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic()-started, 2),
        public_calls=len(rows), cases=len(histories), labels_unchanged=True,
        exclusion260_preserved=True, expiry_checks_passed=True,
        active_manifest_path=manifest_path.relative_to(ROOT).as_posix(),
        code_sha256=code, source_sha256=SOURCES, prepared_case_provenance=prepared_provenance,
        outputs_sha256={name:sha(OUT/name) for name in ('public_predictions.json','public_report.json','public_progress.jsonl')}))
    print(json.dumps(dict(completed=True, scores=scores, action_changed_cases=ids(action_changes),
        emission_changed_cases=ids(emission_changes), daily_vote_changed_cases=ids(daily_changes))), flush=True)


if __name__ == '__main__':
    main()
