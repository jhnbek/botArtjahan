"""Independent read-only review of daily ATR integration; writes only this report."""
from __future__ import annotations

import ast
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class RemoveScaleForwarding(ast.NodeTransformer):
    """Remove just the new optional keyword to compare unchanged wrapper bodies."""
    def visit_arguments(self, node):
        pairs = [(a, d) for a, d in zip(node.kwonlyargs, node.kw_defaults)
                 if a.arg != 'daily_scale_method']
        node.kwonlyargs = [a for a, _ in pairs]
        node.kw_defaults = [d for _, d in pairs]
        return self.generic_visit(node)

    def visit_Call(self, node):
        node.keywords = [k for k in node.keywords if k.arg != 'daily_scale_method']
        return self.generic_visit(node)


def main():
    integration = module('independent_integration_helpers', OUT / 'evaluate_revision.py')
    p = integration.p
    from knowledge_bot.scenario_author_atr import closed_author_atr
    from knowledge_bot.scenario_author_daily_geometry import analyze_prerequisites_with_author_atr
    from knowledge_bot.scenario_daily_prerequisite_ledger import (
        AUTHOR_DAILY_SCALE, build_daily_prerequisite_ledger)
    from knowledge_bot.prepare_market_training import closed_prefix, DAY

    sources = {}
    def record(path):
        sources[path.relative_to(ROOT).as_posix()] = digest(path)

    wrappers = ['scenario_automatic_confirmation_zone.py', 'scenario_full_h1_zone_tie.py',
                'scenario_retained_chop_breakout.py', 'scenario_reviewed_h1_lp_veto.py',
                'scenario_reviewed_reverse_lp_atr.py']
    wrapper_checks = []
    for name in wrappers:
        previous = OUT / 'source_checkpoint' / name
        current = ROOT / 'knowledge_bot' / name
        old_ast = ast.parse(previous.read_text(encoding='utf-8'))
        new_ast = RemoveScaleForwarding().visit(ast.parse(current.read_text(encoding='utf-8')))
        assert ast.dump(old_ast) == ast.dump(new_ast), name
        record(previous); record(current)
        wrapper_checks.append(dict(module=name, only_optional_scale_keyword_and_forwarding=True))
    frozen = ROOT / 'knowledge_bot/scenario_prerequisites.py'
    assert frozen.read_bytes() == (OUT / 'source_checkpoint/scenario_prerequisites.py').read_bytes()
    record(frozen); record(OUT / 'source_checkpoint/scenario_prerequisites.py')
    for name in ['scenario_daily_prerequisite_ledger.py', 'scenario_author_daily_geometry.py',
                 'scenario_author_daily_atr.py', 'scenario_author_atr.py']:
        record(ROOT / 'knowledge_bot' / name)
    record(OUT / 'source_checkpoint/scenario_daily_prerequisite_ledger.py')
    record(OUT / 'source_scope_review.json')
    record(OUT / 'evaluate_revision.py')

    baseline = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
    reviews = {k: read(OUT.parent / v) for k, v in baseline['current_context_review_inputs'].items()}
    for path in baseline['current_context_review_inputs'].values():
        record(OUT.parent / path)
    cases = p.load_prepared_cases(p.COLLECTION)[0]
    parity_count = prior_count = event_count = series_count = 0
    focused = []
    for c in sorted(cases, key=lambda row: row['scenario_id']):
        sid = c['scenario_id']
        daily = p.load_case_history(p.COLLECTION, c, 'daily')
        record(p.COLLECTION / c['source_daily_cache'])
        permission = c['signal_d1_open_time_ms'] + DAY
        kwargs = dict(market_symbol=c['market_symbol'], market_category=c['market_category'],
                      **{k: v.get(str(sid)) for k, v in reviews.items()
                         if k not in ('reverse_lp_atr_review', 'h1_false_breakout_review')})
        args = (daily, c['level'], permission, c['signal_d1_open_time_ms'])
        old = integration.old.build_daily_prerequisite_ledger(*args, **kwargs)
        legacy = build_daily_prerequisite_ledger(*args, **kwargs)
        assert old == legacy, (sid, 'legacy ledger mismatch')
        parity_count += 1
        author = build_daily_prerequisite_ledger(*args, **kwargs, daily_scale_method=AUTHOR_DAILY_SCALE)
        prefix = closed_prefix(daily, permission, DAY)
        geo = analyze_prerequisites_with_author_atr(prefix, c['level'])
        expected = closed_author_atr(prefix[-11:-1], prefix[-1]['open_time_ms'], interval_ms=DAY)
        assert geo['scale_evidence'] == dict(subject_bar_open_time_ms=prefix[-1]['open_time_ms'], **expected)
        assert author['scale_value'] == expected['value']
        prior_count += 1
        for scale in geo['scale_series_evidence']:
            start = scale['subject_bar_open_time_ms']
            assert scale['as_of_close_time_ms'] == start
            assert max(scale['source_history_open_times_ms']) == start - DAY
            assert all(slot['selected_bar_close_time_ms'] <= start for slot in scale['slots'])
            series_count += 1
        for events in geo['evidence'].values():
            for event in events:
                source = event['source_event']
                assert event['known_at_ms'] == permission
                assert source['known_at_ms'] == permission
                assert source['time_and_known_time_are_bar_open_times'] is True
                assert source['known_time'] == datetime.fromtimestamp(prefix[-1]['open_time_ms']/1000, timezone.utc).isoformat()
                assert source['time'] == datetime.fromtimestamp(prefix[source['index']]['open_time_ms']/1000, timezone.utc).isoformat()
                event_count += 1
        if sid in (145, 262, 264, 273):
            focused.append(dict(scenario_id=sid, daily_ATR=author['scale_value'],
                paranormal=author['close_at_extreme']['paranormal'],
                extreme_confirmed=author['close_at_extreme']['confirmed'],
                accumulation=author['close_at_extreme']['intraday_accumulation_confirmed'],
                facts=[dict(prerequisite_id=f['prerequisite_id'], direction=f['direction'], confirmed=f['confirmed']) for f in author['facts']]))

    # Explicit subject mutation proves the scale excludes the assessed D1.
    original = deepcopy(prefix)
    changed = deepcopy(prefix)
    last = changed[-1]
    last.update(open=last['open']*2, close=last['close']*2,
                high=last['high']*3, low=last['low']*.5)
    assert analyze_prerequisites_with_author_atr(changed, c['level'])['scale_evidence'] == geo['scale_evidence']
    assert prefix == original
    poison = prefix + [dict(close_time_ms=permission+DAY)]
    assert analyze_prerequisites_with_author_atr(poison, c['level'], decision_index=len(prefix)-1) == geo

    boundary = read(OUT / 'boundary_report.json')
    record(OUT / 'boundary_report.json'); record(OUT / 'verification.json')
    changed_actions = [r for r in boundary['changes'] if r['decisions']['legacy']['action'] != r['decisions']['author']['action']]
    changed_signals = [r for r in boundary['changes'] if r['decisions']['legacy']['execution_signal'] != r['decisions']['author']['execution_signal']]
    verification = read(OUT / 'verification.json')
    result = dict(
        review='independent_daily_author_ATR_integration_review_v1',
        reviewer='/root/audit_all_levels', runtime_modified_by_reviewer=False,
        status='no_open_integration_defects_found_within_review_scope',
        source_sha256=sources, script_sha256=digest(Path(__file__)),
        wrapper_checks=wrapper_checks, frozen_feature_extractor_byte_identical=True,
        dynamic_checks=dict(legacy_complete_ledger_equal_cases=parity_count,
            author_daily_geometry_prior_cutoff_cases=prior_count,
            all_prior_series_source_cutoffs_checked=series_count,
            actual_calendar_false_breakout_events_checked=event_count,
            subject_mutation_does_not_change_frozen_scale=True,
            input_prefix_not_mutated=True, future_OHLC_not_read_with_explicit_decision_index=True),
        findings=[dict(id='ATR-REVIEW-01', severity='medium', status='fixed_by_parent_and_independently_verified',
            original_problem='New geometry exported synthetic 1970 source-event timestamps inherited from frozen _closed_prefix.',
            fix='New geometry overwrites temporary observed.open_time with actual D1 open; exports real known_at_ms as close and explicitly marks helper time/known_time as bar-open times.',
            trading_action_affected=False,
            source=dict(path='knowledge_bot/scenario_author_daily_geometry.py', lines=[18, 40]))],
        corpus_report_interpretation=dict(boundary_states=boundary['states'],
            described_decision_records_changed=len(boundary['changes']),
            action_changed=len(changed_actions), execution_signal_changed=len(changed_signals),
            actual_action_change_scenario_ids=sorted({r['scenario_id'] for r in changed_actions}),
            note='The 53 changed describe records are metadata differences while waiting; they are not changed entries. Parent verification now reports metadata, actions and signals separately.'),
        parent_validation_read=dict(legacy_boundary_decisions_equal=verification['legacy_boundary_decisions_equal'],
            public_parity_checks=verification['public_parity_checks'],
            candidate_errors=verification['author_scale_candidate_errors']),
        focused_author_cases=focused,
        rule_scope=dict(formula='author Pine defaults, previous closed D1',
            freeze_timing='Existing prior/exclude-subject project convention, not a newly quoted author rule.',
            unchanged_thresholds=['PN body >=1.6 prior ATR', 'directional wick <=10% real body', 'near close <0.5 prior ATR'],
            unchanged_author_constraints=['PN264 withdrawn', '145 no accumulation', '273 accumulation confirmed',
                '262 no invented rounding of 1.996369 to >=2; no universal three-red detector added'],
            model_features='Frozen numerical features remain legacy; only versioned rule ledger changes.',
            automatic_rerun='Both initial at_confirmation and after_full_H1_zone re-execution receive the same daily_scale_method keyword.'),
        limitations=['No profitability or live-trading claim.', f"Independent check covers all 404 prepared D1 cases; full 2433-state execution replay and {verification['public_parity_checks']} public parity checks were run by parent and read here.",
            'Core Pine port was reviewed independently in the earlier source scope / ATR review; this task focuses on its integration.',
            'Existing project-defined thresholds and source-bound author labels were not redesigned.'])
    (OUT / 'independent_code_review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=result['status'], checks=result['dynamic_checks'], corpus=result['corpus_report_interpretation']), ensure_ascii=False))


if __name__ == '__main__':
    main()
