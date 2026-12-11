"""Read-only sensitivity of the existing compression observation window.

Only this diagnostic's output is written. No window is selected as a rule,
and no runtime module, model, label, review or historical result is changed.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent
COLLECTION = T.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY, closed_prefix
from knowledge_bot.scenario_author_compression import analyze_author_compression
from knowledge_bot.scenario_daily_prerequisite_ledger import (
    build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE,
)
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites

WINDOWS = (2, 3, 4, 5, 6)
CRITICAL = (145, 215, 260, 262, 264, 307)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat()


def compact_assessment(value):
    return {k: value[k] for k in ('counts', 'chosen_direction', 'status')}


def replace_compression(facts, observation, known):
    # Reproduce the ledger's one-concept vote and ambiguous-side handling.
    candidate = deepcopy([f for f in facts if f['prerequisite_id'] != 'D1.compression'])
    added = [dict(prerequisite_id='D1.compression', direction=side,
                  confirmed=True, known_at_ms=known, timeframe='D1', evidence=value)
             for side, value in observation['sides'].items() if value['confirmed']]
    if len(added) > 1:
        for fact in added:
            fact.update(confirmed=None, ambiguous_both_directions=True)
    return candidate + added


def terminal_diagnostic(daily, level, side):
    n = len(daily)
    full = analyze_author_compression(daily, level, observation_window=n)['sides'][side]
    run = 1
    stop = None
    for pair in reversed(full['pairs']):
        if pair['status'] != 'confirmed':
            stop = dict(pair)
            stop['bar_open_utc'] = [utc(daily[i]['open_time_ms']) for i in pair['bar_indices']]
            break
        run += 1
    # The maximal pair sequence and its approach-side context are distinct.
    valid = [w for w in range(2, run + 1)
             if analyze_author_compression(daily, level, observation_window=w)['sides'][side]['confirmed']]
    contextual = max(valid, default=0)
    return dict(
        pair_valid_terminal_run_bars=run,
        pair_valid_terminal_run_dates=[utc(b['open_time_ms']) for b in daily[-run:]],
        preceding_pair_that_stops_run=stop,
        maximum_context_confirmed_terminal_run_bars=contextual,
        context_confirmed_dates=[utc(b['open_time_ms']) for b in daily[-contextual:]] if contextual else [],
        run_at_history_limit=run == n,
        one_bar_is_description_not_compression_vote=run == 1,
        scan_history_limit_bars=n,
    )


def main():
    sources = {}

    def record(path):
        path = Path(path).resolve()
        sources[path.relative_to(ROOT).as_posix()] = sha(path)
        return path

    state_path = record(T / 'TRAINING_STATE.json')
    state = json.loads(state_path.read_text(encoding='utf-8'))
    review_paths = {k: T / v for k, v in state['current_context_review_inputs'].items()}
    all_reviews = {k: json.loads(record(p).read_text(encoding='utf-8')) for k, p in review_paths.items()}
    reviews = {k: v for k, v in all_reviews.items() if k in (
        'intraday_accumulation_review', 'direction_prerequisite_review', 'no_reaction_review')}
    cases, _, provenance = load_prepared_cases(COLLECTION)
    assert len(cases) == 404
    for name in ('market_v2/cases.jsonl', 'market_v2/preparation_report.json',
                 'author_prerequisite_majority_compression_20261002.json'):
        record(T / name)
    for group in ('source_sha256', 'review_sources_sha256'):
        for name, expected in provenance[group].items():
            assert sha(record(COLLECTION / name)) == expected
    code = {Path(m.__file__).resolve().relative_to(ROOT).as_posix(): sha(m.__file__)
            for m in tuple(sys.modules.values())
            if getattr(m, '__file__', None) and Path(m.__file__).suffix == '.py'
            and Path(m.__file__).resolve().is_relative_to(ROOT / 'knowledge_bot')}
    code[Path(__file__).relative_to(ROOT).as_posix()] = sha(__file__)
    stats = {str(w): dict(compression_confirmed=Counter(),
                         compression_votes_effective=Counter(), majority=Counter(),
                         transitions_from_window4=Counter(), changed_vote_ids=[],
                         changed_majority_ids=[], added_votes=Counter(), removed_votes=Counter())
             for w in WINDOWS}
    rows = []
    for position, case in enumerate(sorted(cases, key=lambda c: c['scenario_id'])):
        sid, level = case['scenario_id'], case['level']
        known = case['signal_d1_open_time_ms'] + DAY
        history = load_case_history(COLLECTION, case, 'daily')
        assert sha(record(COLLECTION / case['source_daily_cache'])) == case['source_daily_cache_sha256']
        daily = closed_prefix(history, known, DAY)
        context = {k: v.get(str(sid)) for k, v in reviews.items()}
        ledger = build_daily_prerequisite_ledger(
            history, level, known, case['signal_d1_open_time_ms'],
            market_symbol=case['market_symbol'], market_category=case['market_category'],
            daily_scale_method=AUTHOR_DAILY_SCALE, **context)
        baseline = count_prerequisites(ledger['facts'], known)
        baseline_votes = {f['direction'] for f in baseline['votes']
                          if f['prerequisite_id'] == 'D1.compression'}
        outcomes, observations = {}, {}
        for window in WINDOWS:
            result = analyze_author_compression(daily, level, observation_window=window)
            # Future OHLC poison is deliberately invalid and must not be parsed.
            assert analyze_author_compression(daily + [dict(future_poison=True)], level,
                decision_index=len(daily)-1, observation_window=window) == result
            facts = replace_compression(ledger['facts'], result, known)
            assessment = count_prerequisites(facts, known)
            if window == 4:
                assert result == ledger['compression']
                assert assessment == baseline
            votes = {f['direction'] for f in assessment['votes']
                     if f['prerequisite_id'] == 'D1.compression'}
            raw = [side for side, value in result['sides'].items() if value['confirmed']]
            item = dict(compression_confirmed=raw, effective_compression_votes=sorted(votes),
                        **compact_assessment(assessment),
                        statuses={side: value['status'] for side, value in result['sides'].items()})
            outcomes[str(window)] = item
            observations[str(window)] = result
            stat = stats[str(window)]
            stat['compression_confirmed'].update(raw)
            stat['compression_votes_effective'].update(votes)
            majority = assessment['chosen_direction'] or assessment['status']
            previous = baseline['chosen_direction'] or baseline['status']
            stat['majority'][majority] += 1
            stat['transitions_from_window4'][previous + ' -> ' + majority] += 1
            stat['added_votes'].update(votes - baseline_votes)
            stat['removed_votes'].update(baseline_votes - votes)
            if votes != baseline_votes:
                stat['changed_vote_ids'].append(sid)
            if assessment['chosen_direction'] != baseline['chosen_direction']:
                stat['changed_majority_ids'].append(sid)
        terminal = {side: terminal_diagnostic(daily, level, side) for side in ('long', 'short')}
        row = dict(scenario_id=sid, symbol=case['market_symbol'], split=case['split'],
            level=level, signal_D1_open_utc=utc(case['signal_d1_open_time_ms']),
            known_at_utc=utc(known), author_prior_closed_D1_ATR=ledger['scale_value'],
            review_keys_applied=[k for k, v in context.items() if v is not None],
            baseline_window4=compact_assessment(baseline), windows=outcomes,
            terminal_runs=terminal)
        if sid in CRITICAL:
            row.update(last_six_source_bars=daily[-6:], window_observations=observations,
                       baseline_facts=ledger['facts'])
        rows.append(row)
        if (position+1) % 100 == 0:
            print('Checked ' + str(position+1) + '/404', flush=True)
    for stat in stats.values():
        stat['changed_vote_cases'] = len(stat['changed_vote_ids'])
        stat['changed_majority_cases'] = len(stat['changed_majority_ids'])
    assert all(sha(ROOT / name) == expected for name, expected in code.items()), 'code changed during diagnostic'
    assert all(sha(ROOT / name) == expected for name, expected in sources.items()), 'source changed during diagnostic'
    report = dict(schema='compression_observation_window_sensitivity_v1', cases=404,
        actual_runtime_window=4, hypothetical_windows=list(WINDOWS), selected_new_window=None,
        purpose='Sensitivity diagnostic only; preserve author pair rule and frozen signal-D1 context.',
        daily_ATR_method=AUTHOR_DAILY_SCALE,
        thresholds_or_minimum_bars_authorized_by_this_diagnostic=False,
        registry_complete=False, trading_entries_replayed=False, profitability_measured=False,
        source_sha256=sources, code_sha256=code, prepared_provenance=provenance,
        review_input_paths={k: p.relative_to(ROOT).as_posix() for k, p in review_paths.items()},
        H1_only_reviews_not_used_to_add_D1_votes=['reverse_lp_atr_review','h1_false_breakout_review'],
        aggregation=stats, critical_scenarios={str(r['scenario_id']): r for r in rows if r['scenario_id'] in CRITICAL},
        rows=rows,
        verification=dict(window4_exact_current_ledger_matches=404,
            future_poison_observation_checks=404*len(WINDOWS),
            all_inputs_closed_at_signal_D1=True, code_and_sources_unchanged=True,
            production_modules_changed=False, models_retrained=False, labels_changed=False),
        limitations=[
            'Replacing the window in a partial ledger changes diagnostic votes, not executed entry permissions.',
            'A 0:0 subset is unknown context, not proof of neutral market direction.',
            'Maximal terminal runs use the same incoming-side context and pair statuses; one bar supplies no compression vote.',
            'Terminal runs are bounded by the same maximum80 closed D1 source prefix used by the runtime ledger.',
            'This does not choose two bars or any other length as an author-approved universal minimum.',
            'Historical annotation agreement is not a blind quality or profitability evaluation.',
        ])
    target = OUT / 'compression_window_diagnostic.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'output':str(target),'sha256':sha(target),'summary':stats},ensure_ascii=False),flush=True)


if __name__ == '__main__':
    main()
