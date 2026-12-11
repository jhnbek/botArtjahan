"""Independent full public-API replay of the reviewed chop-family revision.

Only the active hash-bound author-ATR model is used. No cached feature/executor
shortcut, label change, fit, model selection or profitability calculation.
Previous R actions and saved Q quote identities form the comparison baseline.
"""
from collections import Counter
from datetime import datetime, timezone
import argparse
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
R = T / 'author_atr_active_20261008'
Q = T / 'd1_tie260_quarantine_20261008'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from knowledge_bot.active_scenario_model import load_active_model, predict_active_scenario
from knowledge_bot.align_scenario_market import COLLECTION, digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.evaluate_observed_entry_candidate import verify_minutes
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_entry_execution import consume_once
from knowledge_bot.train_market_scenario_models import load_prepared_cases

MODEL_SHA = 'f25776cc4013b8bda642b6c601bf712f889c175c7a4725654c1fea1ee4662bd5'
DECISION_KEYS = ('action', 'predicted_direction', 'chosen_direction', 'selected_setup',
                 'reason', 'execution_signal', 'setup_cycle', 'setup_expiry')


def utc(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).isoformat()


def describe(result):
    return {key: result.get(key) for key in DECISION_KEYS}


def execution_changed(a, b):
    return (a['action'], a['execution_signal']) != (b['action'], b['execution_signal'])


def write(name, value):
    assert name.startswith('chop_')
    with (OUT / name).open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def score(rows, method):
    result = {split: Counter() for split in ('train', 'validation', 'test')}
    for row in rows:
        value, label, counts = row[method], row['label'], result[row['split']]
        counts['states'] += 1
        if label in ('long', 'short'):
            counts['positive_states'] += 1
            counts['correct'] += value['action'] == label
            counts['opposite'] += value['action'] not in ('wait', label)
        elif label == 'wait':
            counts['wait_targets'] += 1
            counts['signals_on_wait'] += bool(value['execution_signal'])
        else:
            counts['unknown_not_scored'] += 1
    return result


def signal_identity(signal):
    return signal['utc'], signal['price'], signal['decision']['action']


class Replay:
    def __init__(self):
        self.sources, self.historical = {}, {}
        self.code = {p.relative_to(ROOT).as_posix(): digest(p)
                     for p in (ROOT / 'knowledge_bot').glob('*.py')}
        self.code[Path(__file__).relative_to(ROOT).as_posix()] = digest(Path(__file__))
        self.checkpoint = self.read(OUT / 'source_checkpoint/TRAINING_STATE.json')
        # Root verified all checkpoint artifacts before integration. Independently
        # bind them again, using the copied NEXT_MODEL_TASKS for the old hash.
        for name, expected in self.checkpoint['artifacts_sha256'].items():
            path = OUT / 'source_checkpoint' / name if name == 'NEXT_MODEL_TASKS.json' else T / name
            self.record(path, expected)
        for name, expected in self.checkpoint['latest_continuation_code_sha256'].items():
            self.old_code(name, expected)
        previous = self.read(R / 'verification.json')
        assert previous['all_checks_passed']
        for name, expected in previous['outputs_sha256'].items():
            self.record(R / name, expected)
        for group in ('source_sha256', 'code_sha256'):
            for name, expected in previous[group].items():
                self.old_code(name, expected)
        self.record(T / 'ACTIVE_SCENARIO_MODEL.json')
        assert self.record(Q / 'model.json', MODEL_SHA)
        self.model = load_active_model()
        assert self.model['feature_schema'] == 'joint_closed_context_author_ATR_003percent_v2'
        assert 260 not in self.model['fitted_scenario_ids'] and self.model['fitting_states'] == 427
        label_view = self.checkpoint['latest_training_label_view']['path']
        self.states = [json.loads(line) for line in self.record(T / label_view).read_bytes().splitlines()]
        assert len(self.states) == 2433
        assert sum(row['scenario_id'] == 260 for row in self.states) == 15
        assert all(row['label'] == 'unlabelled' for row in self.states if row['scenario_id'] == 260)
        cases, _, _ = load_prepared_cases(COLLECTION)
        self.cases = {c['scenario_id']: c for c in cases}
        assert len(self.cases) == 404
        self.record(T / 'market_v2/cases.jsonl')
        self.record(T / 'market_v2/preparation_report.json')
        self.reviews = {key: self.read(T / name)
                        for key, name in self.checkpoint['current_context_review_inputs'].items()}
        assert set(self.reviews['daily_direction_review']) == {'307'}
        replacement = self.read(OUT / 'review_inputs.json')
        assert set(replacement) == {'185', '307'}
        assert all(x['schema'] == 'author_reviewed_chop_ATR_family_v2' for x in replacement.values())
        self.reviews['reverse_lp_atr_review'] = replacement
        for values in self.reviews.values():
            for review in values.values():
                if review.get('source_ref'):
                    source = ROOT / review['source_ref']
                    if not source.is_file():
                        source = COLLECTION / review['source_ref']
                    self.record(source, review['source_sha256'])
        self.bounds, self.hist, self.calls = {}, {}, Counter()
        for state in self.states:
            value = state['snapshot']['sides']['long']['confirmation']['level_bounds']
            assert self.bounds.setdefault(state['scenario_id'], value) == value
        self.previous = {(r['scenario_id'], r['cutoff_ms']): r
                         for r in self.read(R / 'boundary_predictions.json')}
        assert set(self.previous) == {(s['scenario_id'], s['cutoff_ms']) for s in self.states}

    def record(self, path, expected=None):
        path = Path(path).resolve()
        assert path.is_relative_to(ROOT)
        value = digest(path)
        assert expected is None or value == expected, (str(path), value, expected)
        self.sources[path.relative_to(ROOT).as_posix()] = value
        return path

    def read(self, path):
        return json.loads(self.record(path).read_text(encoding='utf8'))

    def old_code(self, name, expected):
        path = ROOT / name
        if path.is_file() and digest(path) == expected:
            return self.record(path, expected)
        for archive in (OUT / 'source_checkpoint' / Path(name).name,
                        OUT / 'source_checkpoint' / name, R / 'source_code' / name):
            if archive.is_file() and digest(archive) == expected:
                self.historical[name] = archive.relative_to(ROOT).as_posix()
                return self.record(archive, expected)
        raise AssertionError(('historical_source_unresolved', name, expected))

    def ensure(self, sid):
        if sid not in self.hist:
            c = self.cases[sid]
            self.hist[sid] = {tf: load_case_history(COLLECTION, c, tf) for tf in ('daily', 'hourly')}
            for tf in self.hist[sid]:
                self.record(COLLECTION / c[f'source_{tf}_cache'], c[f'source_{tf}_cache_sha256'])
        return self.hist[sid]

    def context(self, sid):
        c = self.cases[sid]
        return dict(market_symbol=c['market_symbol'], market_category=c['market_category'],
                    **{key: values.get(str(sid)) for key, values in self.reviews.items()})

    def predict(self, sid, cutoff, event, *, group, history=None):
        c, h = self.cases[sid], self.ensure(sid) if history is None else history
        result = predict_active_scenario(h['daily'], h['hourly'], c['level'], cutoff,
            c['signal_d1_open_time_ms'], level_bounds=self.bounds[sid], price_event=event,
            **self.context(sid))
        self.calls[group] += 1
        assert result['active_model']['model_sha256'] == MODEL_SHA
        assert result['active_model']['legacy_fallback_used'] is False
        assert result['research_only'] is True and result['automatic_order_execution_allowed'] is False
        expiry = result['setup_expiry']
        permission = c['signal_d1_open_time_ms'] + DAY
        assert expiry['setup_known_at_ms'] == permission and expiry['deadline_ms'] == permission + 30 * HOUR
        assert not expiry['confirmation_or_zone_resets_clock']
        if event['observed_at_ms'] >= permission + 30 * HOUR:
            assert result['action'] == 'wait' and not result['execution_signal'] and expiry['expired']
        if sid == 307:
            assert result['action'] != 'short'
        return result


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    if not args.run:
        parser.error('--run is required after runtime integration is frozen')
    replay = Replay(); rows = []; actual_changes = []; diagnostics = []
    for i, state in enumerate(sorted(replay.states, key=lambda x: (x['scenario_id'], x['cutoff_ms']))):
        sid, at = state['scenario_id'], state['cutoff_ms']
        old = replay.previous[sid, at]
        assert (old['label'], old['split']) == (state['label'], state['split'])
        event = dict(price=state['snapshot']['last_closed_price'], observed_at_ms=at)
        raw = replay.predict(sid, at, event, group='boundary')
        row = dict(scenario_id=sid, cutoff_ms=at, utc=utc(at), label=state['label'], split=state['split'],
                   previous=old['decisions']['author_refit'], current=describe(raw))
        rows.append(row)
        if execution_changed(row['previous'], row['current']): actual_changes.append(row)
        elif row['previous'] != row['current']: diagnostics.append(row)
        if (i+1) % 100 == 0: print(f'Public boundary {i+1}/2433', flush=True)
    assert {r['scenario_id'] for r in actual_changes}.issubset({185, 307})
    write('chop_boundary_predictions.json', rows)
    write('chop_boundary_report.json', dict(states=len(rows), diagnostic_cases=404, evaluated_cases=403,
        excluded_supervision_ids=[260], scores={m: score(rows, m) for m in ('previous', 'current')},
        action_or_emission_changes=actual_changes, diagnostic_only_changes=diagnostics,
        source_bound_changed_family_ids=[185, 307], fresh_independent_test=False,
        point_labels_mix_readiness_proxies_and_entry_conditions=True, profitability_evaluated=False))
    continuous = []
    for original in replay.read(R / 'continuous_30h.json'):
        sid = original['scenario_id']; c, h = replay.cases[sid], replay.ensure(sid)
        memory = None; signals = []; observations = []
        assert len(original['observations']) == 31
        for index, point in enumerate(original['observations']):
            at = c['signal_d1_open_time_ms'] + DAY + index * HOUR
            price = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == at)
            assert point['utc'] == utc(at) and point['price'] == price
            event = dict(price=price, observed_at_ms=at)
            raw = replay.predict(sid, at, event, group='continuous_H1')
            emitted, memory = consume_once(raw, memory); desc = describe(emitted)
            if emitted['execution_signal']: signals.append(dict(utc=utc(at), price=price, decision=desc))
            observations.append(dict(utc=utc(at), price=price, previous=point['current'], current=desc))
        previous_signals = original['signals']
        changes = sum(execution_changed(v['previous'], v['current']) for v in observations)
        if sid not in (185, 307): assert changes == 0
        continuous.append(dict(scenario_id=sid, signals=signals, previous_signals=previous_signals,
            signal_identity_changed=list(map(signal_identity, signals)) != list(map(signal_identity, previous_signals)),
            action_or_emission_changes=changes, observations=observations))
        print(f'Public H1 sequences {len(continuous)}/40', flush=True)
    write('chop_continuous_30h.json', continuous)
    old_minutes = {r['scenario_id']: r for r in replay.read(R / 'minute_replay.json')['results']}
    quote_windows = replay.read(Q / 'minute_replay.json')['results']; minutes = []
    for original in quote_windows:
        sid = original['scenario_id']; c, h = replay.cases[sid], replay.ensure(sid)
        source = verify_minutes(replay.record(T / original['source_manifest']), c, h['hourly'])
        replay.record(source['cache_path'])
        old = old_minutes[sid]; assert len(old['observations']) == len(original['decisions'])
        start, end = original['decisions'][0]['observed_at_ms'], original['decisions'][-1]['observed_at_ms']
        bars = [b for b in source['bars'] if start <= b['open_time_ms'] and b['close_time_ms'] <= end]
        quotes = sorted([(b['open_time_ms'], 1, b['open']) for b in bars]
                        + [(b['close_time_ms'], 0, b['close']) for b in bars])
        expected = [(r['observed_at_ms'], 0 if r['quote_kind']=='historical_M1_close' else 1, r['price'])
                    for r in original['decisions']]
        assert quotes == expected
        prior_price = next(b['close'] for b in h['hourly'] if b['close_time_ms'] == start)
        memory = None; signals = []; observations = []
        for (at, order, price), baseline in zip(quotes, old['observations']):
            assert baseline['utc'] == utc(at) and baseline['price'] == price
            cutoff = at // HOUR * HOUR
            event = dict(price=price, previous_price=prior_price, observed_at_ms=at)
            raw = replay.predict(sid, cutoff, event, group='actual_M1')
            emitted, memory = consume_once(raw, memory); desc = describe(emitted)
            quote_kind = 'historical_M1_close' if order == 0 else 'historical_M1_open'
            if emitted['execution_signal']:
                signals.append(dict(utc=utc(at), price=price, quote_kind=quote_kind, decision=desc))
            observations.append(dict(utc=utc(at), observed_at_ms=at, quote_kind=quote_kind,
                price=price, previous=baseline['current'], current=desc))
            prior_price = price
        changes = sum(execution_changed(v['previous'], v['current']) for v in observations)
        if sid not in (185, 307): assert changes == 0
        minutes.append(dict(scenario_id=sid, source_manifest=original['source_manifest'],
            signals=signals, previous_signals=old['signals'], observations=observations,
            signal_identity_changed=list(map(signal_identity, signals)) != list(map(signal_identity, old['signals'])),
            action_or_emission_changes=changes, first_signal_is_only_first_in_saved_slice=True,
            consume_once_scope='per-side original D1/level cycle; empty at window start'))
        print(f'Public M1 {sid}: {len(observations)} observations, {len(signals)} signals', flush=True)
    write('chop_minute_replay.json', dict(results=minutes,
        observations=sum(len(x['observations']) for x in minutes), signal_is_not_fill=True,
        scope='Same five saved M1 open/close windows; no entire-day/intraminute/position claim.'))
    targeted = []
    for sid in (185, 307):
        c, h = replay.cases[sid], replay.ensure(sid); permission = c['signal_d1_open_time_ms'] + DAY
        for hour in (0, 3, 6, 30):
            at = permission + hour*HOUR
            event = dict(price=next(b['close'] for b in h['hourly'] if b['close_time_ms']==at), observed_at_ms=at)
            exact = replay.predict(sid, at, event, group='future_baseline')
            poisoned = {tf: bars + [dict(close_time_ms=at+2*DAY)] for tf, bars in h.items()}
            assert exact == replay.predict(sid, at, event, group='future_poison', history=poisoned)
            targeted.append(dict(scenario_id=sid, cutoff_ms=at, future_poison_exact_public_parity=True))
    # The unrelated195 zone uses the unmodified old wrapper as an exact control.
    spec = importlib.util.spec_from_file_location('knowledge_bot._chop_prior_author_wrapper',
        replay.record(OUT / 'source_checkpoint/scenario_author_daily_atr.py'))
    frozen = importlib.util.module_from_spec(spec); spec.loader.exec_module(frozen)
    sid=195; c,h=replay.cases[sid],replay.ensure(sid)
    source=verify_minutes(replay.record(T/'confirmation_distance_20261002/minutes/195.json'),c,h['hourly'])
    replay.record(source['cache_path']);permission=c['signal_d1_open_time_ms']+DAY
    at=permission+HOUR+14*60_000; price=next(b['close'] for b in source['bars'] if b['close_time_ms']==at)
    for observed_at,observed_price in [(permission+HOUR,next(b['close'] for b in h['hourly'] if b['close_time_ms']==permission+HOUR)),(at,price)]:
        cutoff=observed_at//HOUR*HOUR;event=dict(price=observed_price,observed_at_ms=observed_at)
        actual=replay.predict(sid,cutoff,event,group='zone195_control')
        control=frozen.predict_with_author_daily_atr(h['daily'],h['hourly'],c['level'],cutoff,
            c['signal_d1_open_time_ms'],replay.model,level_bounds=replay.bounds[sid],price_event=event,**replay.context(sid))
        assert {k:v for k,v in actual.items() if k!='active_model'}==control
        if observed_at==at:assert actual['execution_signal'] and actual['action']=='long'
        targeted.append(dict(scenario_id=sid, observed_at_ms=observed_at, price=observed_price,
            previous_public_wrapper_equal=True, decision=describe(actual)))
    write('chop_targeted_verification.json',targeted)
    for name, expected in {**replay.sources, **replay.code}.items(): assert digest(ROOT/name)==expected,name
    output_names=['chop_boundary_predictions.json','chop_boundary_report.json','chop_continuous_30h.json',
                  'chop_minute_replay.json','chop_targeted_verification.json']
    write('chop_verification.json',dict(all_checks_passed=True, model_sha256=MODEL_SHA,
        evaluator='actual predict_active_scenario for every prediction; no P.fast or cached-feature shortcut',
        public_calls=dict(replay.calls), source_sha256=replay.sources, code_sha256=replay.code,
        historical_code_resolutions=replay.historical,
        outputs_sha256={name:digest(OUT/name) for name in output_names},
        states=2433,diagnostic_cases=404,evaluated_cases=403,supervision_excluded_ids=[260],
        active_daily_direction_review_ids=[307],reviewed_family_revision_ids=[185,307],
        boundary_action_or_emission_changes=len(actual_changes),boundary_diagnostic_only_changes=len(diagnostics),
        continuous_H1_observations=sum(len(v['observations']) for v in continuous),
        continuous_changed_signal_ids=[v['scenario_id'] for v in continuous if v['signal_identity_changed']],
        minute_observations=sum(len(v['observations']) for v in minutes),
        minute_changed_signal_ids=[v['scenario_id'] for v in minutes if v['signal_identity_changed']],
        outside_reviewed185_307_actions_unchanged=True,case195_zone_preserved=True,
        original30h_expiry_preserved=True,case307_SHORT_forbidden=True,
        model_labels_or_training_modified=False,fresh_independent_test=False,profitability_evaluated=False))
    print('Independent public chop-family verification completed.',flush=True)


if __name__ == '__main__':
    main()
