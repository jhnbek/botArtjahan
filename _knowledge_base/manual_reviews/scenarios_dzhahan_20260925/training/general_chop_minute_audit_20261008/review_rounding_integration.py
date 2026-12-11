"""Bounded independent installed-ledger and source-mapping checks, no replay."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = OUT.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.active_scenario_model import predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_daily_prerequisite_ledger import build_daily_prerequisite_ledger, AUTHOR_DAILY_SCALE
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites
from knowledge_bot.scenario_rounding_review import reviewed_rounding_fact

sources = {}


def record(path):
    sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(record(path).read_text(encoding='utf-8'))


def compact(ledger):
    return [{k: f[k] for k in ('prerequisite_id', 'direction', 'confirmed')} for f in ledger['facts']]


checkpoint = read(OUT / 'source_checkpoint/TRAINING_STATE.json')
baseline = {key: read(T / path) for key, path in checkpoint['current_context_review_inputs'].items()}
updated = deepcopy(baseline)
updated['direction_prerequisite_review'] = read(OUT / 'direction_review_inputs.json')
updated['intraday_accumulation_review'] = read(OUT / 'accumulation_review_inputs.json')
checks = {}
for key in ('direction_prerequisite_review', 'intraday_accumulation_review'):
    assert set(updated[key]) - set(baseline[key]) == {'38'}
    assert {k: v for k, v in updated[key].items() if k != '38'} == baseline[key]
checks['only38_added_to_each_mapping_existing215_262_145_273_exactly_preserved'] = True

for mapping in updated.values():
    for review in mapping.values():
        if review.get('source_ref'):
            path = ROOT / review['source_ref']
            if not path.is_file():
                path = COLLECTION / review['source_ref']
            assert hashlib.sha256(record(path).read_bytes()).hexdigest() == review['source_sha256']
checks['all_top_level_mapping_source_SHA256_match'] = True
answer = read(OUT / 'author_accumulation38_resolution.json')
rounding_source = read(OUT / 'author_rounding38_context.json')
assert updated['direction_prerequisite_review']['38']['source_quote'] == rounding_source['original_image']['quote']
interpretation = answer['interpretation_separate_from_quote']
assert interpretation['PN_expected_pullback_SHORT_premise_applicable'] is False
assert interpretation['PN_class_retracted'] is False
assert interpretation['numeric_PN_threshold_changed'] is False
checks['rounding_quote_original_and_PN_pullback_exception_not_PN_class_retraction'] = True

oldpath = record(OUT / 'source_checkpoint/scenario_daily_prerequisite_ledger.py')
spec = importlib.util.spec_from_file_location('knowledge_bot._independent_pre_rounding_ledger', oldpath)
oldmodule = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oldmodule)
runtime_paths = ['scenario_daily_prerequisite_ledger.py', 'scenario_rounding_review.py',
                 'scenario_close_at_extreme.py', 'scenario_author_daily_atr.py',
                 'scenario_author_daily_geometry.py', 'scenario_prerequisite_majority.py',
                 'scenario_compression_review.py', 'scenario_reviewed_approach.py',
                 'scenario_intraday_accumulation.py']
for name in runtime_paths:
    path = ROOT / 'knowledge_bot' / name
    if path.exists():
        record(path)
assert (ROOT / 'knowledge_bot/scenario_rounding_review.py').read_bytes() == (OUT / 'pending_implementation/scenario_rounding_review.py').read_bytes()
checks['installed_helper_equals_independently_reviewed_staged_bytes'] = True
cases = {c['scenario_id']: c for c in load_prepared_cases(COLLECTION)[0]}
record(T / 'market_v2/cases.jsonl')
histories = {}
ledger_rows = []
for sid in (38, 215, 262, 145, 273):
    case = cases[sid]
    histories[sid] = {tf: load_case_history(COLLECTION, case, tf) for tf in ('daily', 'hourly')}
    for tf in histories[sid]:
        path = COLLECTION / case[f'source_{tf}_cache']
        assert hashlib.sha256(record(path).read_bytes()).hexdigest() == case[f'source_{tf}_cache_sha256']
    known = case['signal_d1_open_time_ms'] + 86_400_000
    base_args = dict(daily=histories[sid]['daily'], level=case['level'], cutoff=known,
                     signal_daily_open=case['signal_d1_open_time_ms'],
                     daily_scale_method=AUTHOR_DAILY_SCALE,
                     market_symbol=case['market_symbol'], market_category=case['market_category'])
    old_args = {key: baseline[key].get(str(sid)) for key in
                ('intraday_accumulation_review', 'direction_prerequisite_review', 'no_reaction_review')}
    new_args = {key: updated[key].get(str(sid)) for key in old_args}
    # Both old and new installed ledgers receive the same no-review or old-review inputs.
    assert oldmodule.build_daily_prerequisite_ledger(**base_args) == build_daily_prerequisite_ledger(**base_args)
    old = oldmodule.build_daily_prerequisite_ledger(**base_args, **old_args)
    assert old == build_daily_prerequisite_ledger(**base_args, **old_args)
    new = build_daily_prerequisite_ledger(**base_args, **new_args)
    if sid != 38:
        assert old == new
    else:
        assert count_prerequisites(new['facts'], known)['counts'] == {'long': 2, 'short': 1}
        assert new['facts'] == old['facts'][:1] + [new['author_rounding_review']['fact']] + old['facts'][1:]
        assert new['close_at_extreme']['confirmed'] is False
        assert new['close_at_extreme']['reason'] == 'directional_wick_exceeds_ten_percent_body'
        assert new['close_at_extreme']['intraday_accumulation_confirmed'] is True
        assert not any(f['prerequisite_id'] == 'D1.close_at_extreme' for f in new['facts'])
        assert not new['author_rounding_review']['automatic_detector_implemented']
        assert not new['complete_author_checklist']
        assert old['close_at_extreme']['paranormal'] == new['close_at_extreme']['paranormal']
        checks['38_exactly_one_rounding_fact_no_other_fact_or_PN_classifier_change'] = True
        checks['38_accumulation_does_not_bypass_ten_percent_wick'] = True
    ledger_rows.append(dict(scenario_id=sid, old=compact(old), current=compact(new),
                            old_counts=count_prerequisites(old['facts'], known)['counts'],
                            current_counts=count_prerequisites(new['facts'], known)['counts']))
checks['five_case_no_review_exact_parity_and_existing_review_parity'] = True

# Three meaningful public checks; no full boundary/minute replay.
case = cases[38]
hist = histories[38]
known = case['signal_d1_open_time_ms'] + 86_400_000
review_kwargs = {key: mapping.get('38') for key, mapping in updated.items()}
public_rows = []
for hour, quote, quote_minutes in [(0, 2768.01, 0), (3, None, 0), (7, 2810.88, 9)]:
    cutoff = known + hour * 3_600_000
    if quote is None:
        quote = next(b['close'] for b in hist['hourly'] if b['open_time_ms'] == cutoff - 3_600_000)
    current = predict_active_scenario(hist['daily'], hist['hourly'], case['level'], cutoff,
        case['signal_d1_open_time_ms'], price_event=dict(price=quote, observed_at_ms=cutoff + quote_minutes * 60_000),
        market_symbol=case['market_symbol'], market_category=case['market_category'], **review_kwargs)
    assert current['action'] != 'short'
    assert count_prerequisites(current['daily_prerequisite_ledger']['facts'], cutoff)['counts'] == {'long': 2, 'short': 1}
    assert not current['daily_prerequisite_ledger']['close_at_extreme']['confirmed']
    public_rows.append(dict(cutoff_ms=cutoff, price=quote,
        observed_at_ms=cutoff + quote_minutes * 60_000, action=current['action'],
        chosen_direction=current.get('chosen_direction'),
        execution_signal=current.get('execution_signal')))
checks['three_fresh_public38_checks_preserve_wick_and_no_opposite_SHORT'] = True

review = updated['direction_prerequisite_review']['38']
args = dict(review=review, bars=review['binding_daily_bars'], level=review['level'],
            signal_daily_open=review['signal_daily_bar']['open_time_ms'], cutoff=review['known_at_ms'],
            market_symbol=review['market_symbol'], market_category=review['market_category'])
for mutation in ('future_known', 'wrong_market', 'wrong_level', 'corrupt_old_bar'):
    wrong = deepcopy(args)
    if mutation == 'future_known':
        wrong['review']['known_at_ms'] += 3_600_000
    elif mutation == 'wrong_market':
        wrong['market_symbol'] = 'OTHERUSDT'
    elif mutation == 'wrong_level':
        wrong['level'] += .001
    else:
        wrong['bars'] = deepcopy(wrong['bars'])
        wrong['bars'][0]['high'] += .001
    try:
        reviewed_rounding_fact(**wrong)
    except ValueError:
        pass
    else:
        raise AssertionError(mutation)
checks['future_market_level_and_historical_OHLC_mismatch_fail_closed'] = True
record(Path(__file__))
record(T / 'ACTIVE_SCENARIO_MODEL.json')
record(T / checkpoint['current_model'])
assert all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == value for path, value in sources.items())
report = dict(schema='independent_installed_rounding_integration_review_v1',
    all_checks_passed=all(checks.values()), blocking_findings=[], checks=checks,
    ledger_observations=ledger_rows, public_observations=public_rows,
    findings=[
        'Only38 is added to the two context maps;215/262 and145/273 are exact preserved records and produce exact old-ledger output.',
        'No-review output remains byte-equivalent as JSON values on all five sampled real histories. New rounding schema bypasses only the incompatible approach-review validator.',
        'The 2:1 result adds the independently numbered original rounding LONG premise; it does not remove an existing PN fact or change PN classification.',
        'Current author accumulation removes the historical PN expected-pullback premise semantically. The ledger has no generic PN-approach detector; it must not be described as a newly automated accumulation detector.',
        'Strict upper-wick10% is still applied:17.7% yields no close-at-high vote even with accumulation_present=true.',
        'Twenty historical bars provide review identity, not a numerical detection window; source bytes and exact source quote were checked here, outside the review helper as documented.',
        'All runtime and source digests stayed unchanged during this bounded review. Full-corpus and complete minute results belong to the separate root/agent replays.'
    ], source_sha256=sources, runtime_changed=False, labels_changed=False,
    automatic_order_execution_allowed=False)
output = OUT / 'independent_rounding_integration_review.json'
with output.open('x', encoding='utf-8', newline='\n') as f:
    json.dump(report, f, ensure_ascii=False, indent=2, allow_nan=False)
    f.write('\n')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'], checks=len(checks),
                     sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                     public_observations=public_rows), ensure_ascii=False))
