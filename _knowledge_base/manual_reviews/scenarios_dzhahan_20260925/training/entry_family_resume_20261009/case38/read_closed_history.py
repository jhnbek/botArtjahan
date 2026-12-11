"""Bounded read-only evidence audit of case38's two retained M1 signals.

Uses the published minute result and a frozen module snapshot. Does not run
or modify the active model, labels, setup reviews, or production code.
"""
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import math
import sys

OUT = Path(__file__).resolve().parent
V = OUT.parent
T = V.parent
S = T / 'scenario_entry_resume_20261009'
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
SOURCES = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path, expected=None):
    actual = sha(path)
    if expected is not None:
        assert actual == expected, (str(path), actual, expected)
    SOURCES[path.relative_to(ROOT).as_posix()] = actual
    return path


def read(path, expected=None):
    return json.loads(record(path, expected).read_text(encoding='utf-8'))


def lines(path, start, end):
    content = record(path).read_text(encoding='utf-8').splitlines()
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path),
                lines=[start, end], exact_text='\n'.join(content[start-1:end]))


def write(name, value):
    with (OUT / name).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def main():
    package = V / 'source_code/knowledge_bot'
    spec = importlib.util.spec_from_file_location('case38_frozen', package / '__init__.py',
                                                 submodule_search_locations=[str(package)])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    helper = importlib.import_module('case38_frozen.scenario_automatic_chop_atr')
    atr = importlib.import_module('case38_frozen.scenario_author_atr')
    lp = importlib.import_module('case38_frozen.scenario_hourly_false_breakout')
    HOUR, DAY = helper.HOUR, helper.DAY
    proof = read(S / 'approach38/minute_verification.json')
    assert proof['all_checks_passed']
    report = read(S / 'approach38/minute_report.json', proof['artifacts_sha256']['minute_report.json'])
    record(S / 'approach38/minute_quotes.jsonl.gz', report['quote_sha256'])
    authority = read(S / 'author_reconciled_counts38.json')
    assert authority['confirmed_counts'] == dict(long=2, short=2)
    record(S / 'approach38/direction_review_inputs.json')
    cases = record(T / 'market_v2/cases.jsonl')
    case = next(json.loads(line) for line in cases.read_text(encoding='utf-8').splitlines()
                if json.loads(line)['scenario_id'] == 38)
    hourly = read(T.parent / case['source_hourly_cache'], case['source_hourly_cache_sha256'])['bars']
    daily = read(T.parent / case['source_daily_cache'], case['source_daily_cache_sha256'])['bars']
    for p, digest in case['source_images_sha256'].items():
        record(T.parent / p, digest)
    start = case['signal_d1_open_time_ms'] + DAY
    level = case['level']
    signals = {x['action']: x for x in report['signals']}
    assert set(signals) == {'long', 'short'}
    bounds = signals['short']['decision']['daily_tie_H1_confirmation']['level_bounds']
    measured_bars = []
    for bar in hourly:
        if not start-4*HOUR <= bar['open_time_ms'] < start+8*HOUR:
            continue
        before = atr.closed_author_atr(hourly, bar['open_time_ms'], interval_ms=HOUR)
        after = atr.closed_author_atr(hourly, bar['close_time_ms'], interval_ms=HOUR)
        b = {k: bar[k] for k in ['open_time_ms', 'close_time_ms', 'open_time', 'close_time', 'open', 'high', 'low', 'close']}
        b.update(body=abs(bar['close']-bar['open']), upper_wick=bar['high']-max(bar['open'], bar['close']),
                 lower_wick=min(bar['open'], bar['close'])-bar['low'],
                 prior_H1_author_ATR=before['value'], current_closed_H1_author_ATR=after['value'],
                 close_signed_distance_ATR=(bar['close']-level)/after['value'],
                 high_piercing_percent=max(0, bar['high']-level)/level*100,
                 full_above_band=bar['low'] > bounds[1], full_below_band=bar['high'] < bounds[0],
                 body_range_crosses_level=bar['low'] <= level <= bar['high'])
        measured_bars.append(b)
    observations = []
    for hour in range(9):
        cutoff = start+hour*HOUR
        sides = {}
        for side in ('long', 'short'):
            observed = helper._observe_directional_chop(hourly, level, cutoff,
                case['signal_d1_open_time_ms'], side, level_bounds=bounds)
            closed_lp = lp.assess_closed_hourly_false_breakout(hourly, level, cutoff, side,
                start, level_bounds=bounds, daily_scale_method='author_prior_closed_D1_ATR5')
            sides[side] = dict(chop=observed, closed_H1_false_breakout=closed_lp)
        observations.append(dict(cutoff_ms=cutoff, hours_after_D1=hour, sides=sides))
    short, long = signals['short'], signals['long']
    s_dec, l_dec = short['decision'], long['decision']
    assert short['at_ms'] == start+3*HOUR and short['price'] == 2782.75
    assert long['at_ms'] == start+7*HOUR+9*60000 and long['price'] == 2810.88
    short_atr = observations[3]['sides']['short']['chop']['current_closed_H1_author_ATR']['value']
    long_atr = observations[7]['sides']['long']['chop']['current_closed_H1_author_ATR']['value']
    assert math.isclose(short_atr, 22.136) and math.isclose(long_atr, 19.26)
    assert s_dec['selected_setup'] == 'daily_false_breakout'
    assert s_dec['reason'] == 'daily_LP_near_level_entry'
    assert s_dec['daily_tie_H1_confirmation']['kind'] == 'closed_H1_false_breakout'
    assert not observations[3]['sides']['long']['chop']['chop_latched_within_original_D1_lifetime']
    assert observations[4]['sides']['long']['chop']['first_post_D1_chop_known_at_ms'] == start+4*HOUR
    assert observations[7]['sides']['long']['chop']['prior_ATR_chop']['applies'] is False
    assert l_dec['selected_setup'] == 'automatic_tied_D1_chop_ATR'
    for x in (short, long):
        assert x['decision']['prerequisite_majority']['counts'] == dict(long=2, short=2)
    general = read(T / 'automatic_reaction_context_20261008/author_general_chop_rule.json')
    general_scope = read(T / 'automatic_reaction_context_20261008/general_scope_application.json')
    tie_source = read(T / 'direction_readiness_resume_20261008/author_D1_tie_clarification.json')
    original_tie = read(T / 'author_145_direction_tie_20261002.json')
    old_lp_permission = read(T / 'author_entry_family_followup_20261001.json')
    read(T / 'general_chop_minute_audit_20261008/author_accumulation38_resolution.json')
    lectures = ROOT / 'knowledge/catalog/lectures'
    primary = [
        lines(lectures / '86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md', 413, 469),
        lines(lectures / '20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md', 401, 429),
        lines(lectures / '44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md', 7, 21),
    ]
    runtime_evidence = [
        lines(package / 'scenario_daily_tie_confirmation.py', 1, 66),
        lines(package / 'scenario_hourly_false_breakout.py', 1, 84),
        lines(package / 'scenario_automatic_chop_atr.py', 1, 83),
    ]
    for name, mod in list(sys.modules.items()):
        if name.startswith('case38_frozen') and getattr(mod, '__file__', None):
            path = Path(mod.__file__)
            record(path)
            old = proof['code_sha256'].get('knowledge_bot/'+path.name)
            if old is not None:
                assert sha(path) == old, ('frozen_module_differs_from_stored_replay', path)
    record(Path(__file__))
    write('closed_H1_evidence.json', dict(schema='case38_closed_H1_execution_evidence_v1',
        level=level, level_bounds=bounds, D1_signal=next(b for b in daily if b['open_time_ms']==case['signal_d1_open_time_ms']),
        original_D1_known_at_ms=start, original_deadline_ms=start+30*HOUR,
        original_source_marker=dict(authored_marker_ms=case['authored_daily_close_marker_time_ms'],
            offset_hours=case['marker_offset_from_UTC_daily_close_hours'],
            distinction='Image marker alignment is not substituted for the UTC exchange D1 close.'),
        bars=measured_bars, directional_hourly_observations=observations,
        short_event=dict(utc=short['utc'], price=short['price'], closed_H1_author_ATR=short_atr,
            level_distance_ATR=(level-short['price'])/short_atr,
            level_distance_percent=(level-short['price'])/level*100,
            one_ATR_threshold_price=level-short_atr, stored_decision=s_dec),
        long_event=dict(utc=long['utc'], price=long['price'], closed_H1_author_ATR=long_atr,
            level_distance_ATR=(long['price']-level)/long_atr,
            level_distance_percent=(long['price']-level)/level*100,
            one_ATR_threshold_price=level+long_atr, stored_decision=l_dec),
        stored_result_is_verified_full_1800_M1_replay=True,
        this_audit_is_diagnostic_only_not_new_public_replay=True,
        no_future_chop_inferred_at_0300=True, old_WAIT_labels_not_rewritten=True,
        original_minutes_are_observed_M1_opens_not_fills=True,
        authority=authority, tie_author_quote=tie_source['author_quote'],
        general_question=general['author_question'], general_answer=general['author_answer_verbatim'],
        general_scope=general_scope['interpretation'], source145=original_tie,
        source145_earlier_author_quote=old_lp_permission['answers']['145'],
        primary_KB=primary, runtime_evidence=runtime_evidence,
        source_sha256=SOURCES, all_numeric_and_hash_checks_passed=True))
    print(json.dumps(dict(short_distance_ATR=(level-short['price'])/short_atr,
                         long_distance_ATR=(long['price']-level)/long_atr,
                         evidence_sha256=sha(OUT/'closed_H1_evidence.json'), checks_passed=True)))


if __name__ == '__main__':
    main()
