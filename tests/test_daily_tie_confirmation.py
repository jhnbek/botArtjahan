from copy import deepcopy
import json
import unittest

from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_tie_confirmation import apply_daily_tie_confirmation
from knowledge_bot.scenario_prerequisite_majority import count_prerequisites


class DailyTieConfirmationTests(unittest.TestCase):
    """Unit-test H1 tie routing with explicitly synthetic daily assessments.

    Market examples supply only H1 geometry, levels and timestamps. Their
    current D1 premise counts are deliberately not asserted here: the full
    corpus evaluation owns that integration check. In particular, excluding
    near-level closes on a D1 false breakout changed the real example 264;
    the synthetic tie below makes no claim that its actual entry is blocked.
    """

    @staticmethod
    def synthetic_daily_tie(known):
        facts = [dict(prerequisite_id='test_only_independent_'+side,
                      direction=side, confirmed=True, known_at_ms=known)
                 for side in ('long', 'short')]
        ledger = dict(facts=facts, author_daily_direction_review=None,
                      fixture_scope='synthetic_D1_tie_not_actual_market_premises')
        return ledger, count_prerequisites(facts, known)

    @staticmethod
    def synthetic_base(known, at, *, side='long', trigger=None):
        emits = trigger is not None
        condition = dict(execution_signal=emits, trigger=trigger)
        if trigger == 'full_closed_H1':
            condition['full_H1_known_at_ms'] = at
        return dict(action=side if emits else 'wait', predicted_direction=side,
            execution_signal=emits, predicts_entry=emits,
            reason='synthetic_entry_gate_passed' if emits else 'waiting_for_H1',
            observed_at_ms=at, decision_time_ms=at, execution_condition=condition,
            setup_cycle=dict(synthetic_fixture=True, started_at_ms=known, direction=side),
            setup_expiry=dict(expired=False, deadline_ms=known+30*HOUR))

    @classmethod
    def setUpClass(cls):
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        training = COLLECTION / 'training'
        cases, _, _ = load_prepared_cases(COLLECTION)
        states = [json.loads(line) for line in
            (training / 'confirmation_distance_20261002/training_states.jsonl').read_text(
                encoding='utf-8').splitlines()]
        cls.examples = {}
        for sid in (146, 272):
            case = next(c for c in cases if c['scenario_id'] == sid)
            histories = dict(hourly=load_case_history(COLLECTION, case, 'hourly'))
            opening = case['signal_d1_open_time_ms']
            known = opening + DAY
            ledger, assessment = cls.synthetic_daily_tie(known)
            bases, bounds = {}, {}
            for at in (known, known+HOUR):
                state = next(s for s in states if s['scenario_id'] == sid and s['cutoff_ms'] == at)
                bounds[at] = state['snapshot']['sides']['long']['confirmation']['level_bounds']
                # The synthetic 272 entry is not itself a full-H1 trigger;
                # its independently observed fresh H1 LP must resolve the tie.
                trigger = (None if at == known else
                           'full_closed_H1' if sid == 146 else 'synthetic_other_entry_trigger')
                bases[at] = cls.synthetic_base(known, at, trigger=trigger)
            cls.examples[sid] = dict(case=case, histories=histories, ledger=ledger,
                assessment=assessment, opening=opening, known=known, bases=bases, bounds=bounds)
        case = next(c for c in cases if c['scenario_id'] == 264)
        histories = dict(hourly=load_case_history(COLLECTION, case, 'hourly'))
        opening = case['signal_d1_open_time_ms']
        known, at = opening+DAY, opening+DAY+2*HOUR
        state = next(s for s in states if s['scenario_id'] == 264 and s['cutoff_ms'] == at)
        bounds = state['snapshot']['sides']['long']['confirmation']['level_bounds']
        ledger, assessment = cls.synthetic_daily_tie(known)
        base = cls.synthetic_base(known, at, side='short', trigger='observed_level_proximity')
        cls.proximity_geometry_264 = dict(case=case, histories=histories, opening=opening,
            known=known, at=at, bounds=bounds, ledger=ledger, base=base,
            assessment=assessment)

    def apply(self, sid, *, at=None, base=None, assessment=None, hourly=None):
        x = self.examples[sid]
        at = x['known']+HOUR if at is None else at
        return apply_daily_tie_confirmation(
            x['bases'][x['known']+HOUR] if base is None else base,
            x['ledger'], x['assessment'] if assessment is None else assessment,
            x['histories']['hourly'] if hourly is None else hourly,
            x['case']['level'], at, x['opening'], level_bounds=x['bounds'][x['known']+HOUR])

    def test_synthetic_positive_ties_resolve_using_full_H1_and_LP_geometry(self):
        for sid, kind in ((146, 'closed_full_H1_beyond_level'), (272, 'closed_H1_false_breakout')):
            with self.subTest(sid=sid):
                x = self.examples[sid]
                original = x['bases'][x['known']+HOUR]
                self.assertEqual(original['action'], 'long')
                self.assertEqual(x['assessment']['counts'], {'long': 1, 'short': 1})
                result = self.apply(sid)
                self.assertEqual(result['action'], 'long')
                self.assertEqual(result['chosen_direction'], 'long')
                evidence = result['daily_tie_H1_confirmation']
                self.assertTrue(evidence['applied'])
                self.assertEqual(evidence['kind'], kind)
                self.assertEqual(evidence['known_at_ms'], x['known']+HOUR)
                self.assertFalse(evidence['explicit_author_supervision'])
                self.assertFalse(evidence['entry_created_from_WAIT'])
                self.assertEqual(result['prerequisite_majority']['counts'], {'long': 1, 'short': 1})
                for field in ('setup_cycle', 'setup_expiry', 'execution_condition'):
                    self.assertEqual(result[field], original[field])

    def test_daily_midnight_waits_and_cannot_use_a_future_H1_confirmation(self):
        for sid, x in self.examples.items():
            with self.subTest(sid=sid):
                result = self.apply(sid, at=x['known'], base=x['bases'][x['known']])
                self.assertEqual(result['action'], 'wait')
                # Even an erroneous premature baseline emission cannot borrow
                # the following, not-yet-closed H1 evidence.
                premature = deepcopy(x['bases'][x['known']+HOUR])
                premature.update(observed_at_ms=x['known'], decision_time_ms=x['known'])
                result = self.apply(sid, at=x['known'], base=premature)
                self.assertEqual(result['action'], 'wait')
                self.assertNotIn('daily_tie_H1_confirmation', result)

    def test_no_evidence_or_strict_opposing_majority_cannot_use_H1_override(self):
        for sid, x in self.examples.items():
            zero = count_prerequisites([], x['known'])
            opposing = count_prerequisites(x['ledger']['facts'] + [dict(
                prerequisite_id='additional_independent_short', direction='short',
                confirmed=True, known_at_ms=x['known'])], x['known'])
            for assessment in (zero, opposing):
                with self.subTest(sid=sid, counts=assessment['counts']):
                    result = self.apply(sid, assessment=assessment)
                    self.assertEqual(result['action'], 'wait')
                    self.assertNotIn('daily_tie_H1_confirmation', result)

    def test_expiry_WAIT_and_other_existing_WAIT_gates_are_preserved(self):
        for sid, x in self.examples.items():
            for reason, elapsed in (('scenario_expired', 30*HOUR), ('outside_entry_zone', HOUR)):
                with self.subTest(sid=sid, reason=reason):
                    at = x['known'] + elapsed
                    base = deepcopy(x['bases'][x['known']+HOUR])
                    base.update(action='wait', execution_signal=False, predicts_entry=False,
                        reason=reason, observed_at_ms=at, decision_time_ms=at)
                    base['execution_condition'] = dict(execution_signal=False, trigger=None)
                    base['setup_expiry'] = dict(expired=reason=='scenario_expired',
                        deadline_ms=x['known']+30*HOUR)
                    result = self.apply(sid, base=base, hourly=[], at=at)
                    self.assertEqual(result['action'], 'wait')
                    self.assertEqual(result['reason'], reason)
                    self.assertEqual(result['setup_expiry'], base['setup_expiry'])
                    self.assertNotIn('daily_tie_H1_confirmation', result)

    def test_future_invalid_H1_prices_cannot_change_either_confirmation(self):
        for sid, x in self.examples.items():
            with self.subTest(sid=sid):
                history = deepcopy(x['histories']['hourly'])
                for bar in history:
                    if bar['close_time_ms'] > x['known']+HOUR:
                        bar.update(open=float('nan'), high=-1., low=100., close=float('nan'))
                self.assertEqual(self.apply(sid), self.apply(sid, hourly=history))

    def test_full_bar_without_selected_fresh_fixation_cannot_resolve_tie(self):
        x = self.examples[146]
        at = x['known']+HOUR
        self.assertEqual(self.apply(146)['action'], 'long')
        for condition in (
                dict(trigger='observed_quote_near_level', full_H1_known_at_ms=at),
                dict(trigger='full_closed_H1', full_H1_known_at_ms=at-HOUR),
                dict(trigger='closed_h1_confirmation', confirmation_known_at_ms=at-HOUR),
                dict(trigger='full_closed_H1_ending_chop', confirmation_known_at_ms=at-HOUR),
                dict(trigger='full_closed_H1_ending_pre_D1_chop', confirmation_known_at_ms=at-HOUR),
                dict(trigger='full_closed_H1')):
            with self.subTest(condition=condition):
                base = deepcopy(x['bases'][at])
                base['execution_condition'] = {**condition, 'execution_signal': True}
                result = self.apply(146, base=base)
                self.assertEqual(result['action'], 'wait')
                self.assertNotIn('daily_tie_H1_confirmation', result)

    def test_fresh_full_H1_ending_chop_triggers_can_resolve_synthetic_tie(self):
        x = self.examples[146]
        at = x['known']+HOUR
        for trigger in ('full_closed_H1_ending_chop', 'full_closed_H1_ending_pre_D1_chop'):
            with self.subTest(trigger=trigger):
                base = deepcopy(x['bases'][at])
                base['execution_condition'] = dict(trigger=trigger,
                    confirmation_known_at_ms=at, execution_signal=True)
                result = self.apply(146, base=base)
                self.assertEqual(result['action'], 'long')
                self.assertEqual(result['daily_tie_H1_confirmation']['kind'],
                                 'closed_full_H1_beyond_level')
                self.assertEqual(result['daily_tie_H1_confirmation']['known_at_ms'], at)
                for field in ('setup_cycle', 'setup_expiry', 'execution_condition'):
                    self.assertEqual(result[field], base[field])

    def test_distant_full_bar_can_resolve_same_tie_at_observed_return(self):
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        from tests.corpus_fixture import load_prepared_cases

        case = next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id']==71)
        hourly = load_case_history(COLLECTION,case,'hourly')
        level = case['level']
        opening = case['signal_d1_open_time_ms']
        permission = opening + DAY
        confirmation, cutoff = permission+2*HOUR, permission+15*HOUR
        ledger, assessment = self.synthetic_daily_tie(permission)
        condition = dict(policy='wait_for_level_proximity', status='observed_price_in_entry_zone',
                         observed_at_ms=cutoff+11*60_000, observed_price=92.5,
                         confirmation_known_at_ms=confirmation, trigger_met=True, setup_confirmed=True)
        base = dict(self.synthetic_base(permission, cutoff, trigger='synthetic'), selected_setup='full_bar_confirmation',
                    execution_condition=condition)
        result = apply_daily_tie_confirmation(base,ledger,assessment,hourly,level,cutoff,opening)
        proof = result['daily_tie_H1_confirmation']
        self.assertEqual((result['action'], proof['known_at_ms'], proof['observed_at_ms']),
                         ('long', confirmation, condition['observed_at_ms']))
        self.assertEqual(proof['kind'], 'observed_return_after_distant_full_H1')
        touched = [dict(b, low=level) if b['close_time_ms']==cutoff-HOUR else b for b in hourly]
        self.assertEqual(apply_daily_tie_confirmation(base,ledger,assessment,touched,level,cutoff,opening)['action'], 'wait')
        for changes in (dict(confirmation_known_at_ms=confirmation+HOUR), dict(observed_price=92.7),
                        dict(observed_price=92.0), dict(trigger_met=False)):
            other = dict(base, execution_condition={**condition,**changes})
            self.assertEqual(apply_daily_tie_confirmation(other,ledger,assessment,hourly,level,cutoff,opening)['action'], 'wait')

    def test_synthetic_tie_proximity_SHORT_needs_fresh_confirmation_with_264_H1_geometry(self):
        # This guards the tie resolver, not the current actual 264 D1 votes.
        x = self.proximity_geometry_264
        self.assertEqual(x['base']['action'], 'short')
        self.assertEqual(x['assessment']['counts'], {'long': 1, 'short': 1})
        last = next(b for b in x['histories']['hourly'] if b['close_time_ms'] == x['at'])
        self.assertLess(last['high'], x['bounds'][0])
        self.assertNotIn(x['base']['execution_condition']['trigger'],
                         ('full_closed_H1', 'closed_h1_confirmation'))
        result = apply_daily_tie_confirmation(x['base'], x['ledger'], x['assessment'],
            x['histories']['hourly'], x['case']['level'], x['at'], x['opening'], level_bounds=x['bounds'])
        self.assertEqual(result['action'], 'wait')
        self.assertFalse(result['execution_signal'])
        self.assertNotIn('daily_tie_H1_confirmation', result)
        self.assertEqual(result['setup_cycle'], x['base']['setup_cycle'])
        self.assertEqual(result['setup_expiry'], x['base']['setup_expiry'])

    def test_short_mirror_of_full_H1_and_LP_confirmation(self):
        for sid, x in self.examples.items():
            with self.subTest(sid=sid):
                hourly = [b for b in x['histories']['hourly']
                          if b['close_time_ms'] <= x['known']+HOUR][-80:]
                centre = max(b['high'] for b in hourly)+100.
                mirrored = [{**b, 'open': centre-b['open'], 'high': centre-b['low'],
                             'low': centre-b['high'], 'close': centre-b['close']} for b in hourly]
                facts = [{**f, 'direction': 'short' if f['direction']=='long' else 'long'}
                         for f in x['ledger']['facts']]
                assessment = count_prerequisites(facts, x['known'])
                base = deepcopy(x['bases'][x['known']+HOUR])
                base.update(action='short', predicted_direction='short')
                low, high = x['bounds'][x['known']+HOUR]
                result = apply_daily_tie_confirmation(base, x['ledger'], assessment, mirrored,
                    centre-x['case']['level'], x['known']+HOUR, x['opening'],
                    level_bounds=(centre-high, centre-low))
                self.assertEqual(result['action'], 'short')
                self.assertEqual(result['chosen_direction'], 'short')
                self.assertEqual(result['daily_tie_H1_confirmation']['direction'], 'short')
                self.assertEqual(result['daily_tie_H1_confirmation']['kind'],
                                 self.apply(sid)['daily_tie_H1_confirmation']['kind'])


if __name__ == '__main__':
    unittest.main()
