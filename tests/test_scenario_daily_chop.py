import unittest

from knowledge_bot.prepare_market_training import DAY, HOUR
from knowledge_bot.scenario_daily_chop import apply_daily_chop_guard, unresolved_daily_chop


def bars(*rows):
    return [dict(open_time_ms=i*DAY, close_time_ms=(i+1)*DAY,
                 open=o, high=h, low=l, close=c) for i,(o,h,l,c) in enumerate(rows)]


class DailyChopTimeframeTests(unittest.TestCase):
    def test_second_day_requires_its_close_even_with_observed_contacts(self):
        data = bars((94,98,92,97), (97,102,95,98), (98,104,97,99))
        for mirror in (False, True):
            if mirror:
                data = bars(*((200-b['open'],200-b['low'],200-b['high'],200-b['close']) for b in data))
            for cutoff in (2*DAY, 2*DAY+HOUR, 3*DAY-1):
                contact = dict(low=99., high=101., open_time_ms=2*DAY, close_time_ms=2*DAY+HOUR)
                self.assertIsNone(unresolved_daily_chop(data, 100., cutoff, hourly=[contact],
                    minutes=[dict(contact, close_time_ms=2*DAY+60_000)],
                    price_event={'price':100., 'observed_at_ms':cutoff}))
            self.assertEqual(unresolved_daily_chop(data,100.,3*DAY)['pair_known_at_ms'],3*DAY)

    def test_touch_only_second_day_persists_until_a_whole_daily_bar_is_clear(self):
        data = bars((95,99,92,98), (98,103,96,99), (99,100,95,98),
                    (98,100,94,99), (98,99,94,97))
        for n in (3,4):
            self.assertEqual(unresolved_daily_chop(data,100.,n*DAY)['crossing_bar_opens_ms'], [DAY,2*DAY])
        self.assertIsNone(unresolved_daily_chop(data,100.,5*DAY))

    def test_local_and_working_levels_wait_for_the_same_daily_close(self):
        daily = bars((95,99,92,98), (98,103,96,99), (99,102,96,98))
        base = dict(action='long', selected_setup='post_chop_full_bar_confirmation',
                    reason='closed_full_H1_ended_chop', execution_signal=True)
        for local in (True, False):
            for cutoff in (2*DAY, 2*DAY+HOUR, 3*DAY-1):
                event = dict(observed_at_ms=cutoff, price=100)
                self.assertIs(apply_daily_chop_guard(base, daily, 100., cutoff,
                    conditional_local_level=local, price_event=event), base)
            blocked = apply_daily_chop_guard(base,daily,100.,3*DAY,conditional_local_level=local)
            self.assertEqual(blocked['action'], 'wait')
            self.assertEqual(blocked['daily_chop_guard']['pair_known_at_ms'], 3*DAY)

    def test_independent_breakouts_preserve_chop_and_direction_on_both_sides(self):
        examples = (
            ('post_chop_full_bar_confirmation', 'full_closed_H1_ending_chop',
             ((96,99,94,97),(97,104,96,98),(98,103,97,100.1)), 4*DAY-HOUR,
             'failed_D1_rejection_then_near_close_beyond_level'),
            ('daily_breakout_continuation', 'full_closed_H1',
             ((95,101,93,97),(97,102,96,99),(99,104,98,103)), 3*DAY,
             'compressed_D1_breakout_in_chop'),
        )
        for setup, trigger, candles, cutoff, expected in examples:
            for side in ('long', 'short'):
                data = bars(*candles) if side == 'long' else bars(*(
                    (200-o, 200-l, 200-h, 200-c) for o,h,l,c in candles))
                ledger = dict(context_known_at_ms=3*DAY,
                    daily_body_breakout=dict(confirmed=True, direction=side),
                    near_level_close=dict(distance_prior_ATR=0.1),
                    compression={'sides': {side: dict(confirmed=True, terminal_body_breakout=True)}})
                base = dict(action=side, selected_setup=setup, execution_signal=True, reason=setup,
                    daily_prerequisite_ledger=ledger, execution_condition=dict(
                        trigger=trigger, confirmation_known_at_ms=cutoff))
                with self.subTest(setup=setup, side=side):
                    result = apply_daily_chop_guard(base,data,100.,cutoff)
                    self.assertEqual((result['action'], result['reason']), (side, expected))
                    self.assertTrue(result['daily_chop_guard']['active'])
                    self.assertEqual(result['execution_condition']['trigger'], 'full_closed_H1')
                    self.assertEqual(apply_daily_chop_guard(base, data, 100., cutoff+HOUR)['action'], 'wait')
                    self.assertEqual(apply_daily_chop_guard(dict(base, execution_signal=False, action='wait'),
                                                           data, 100., cutoff)['action'], 'wait')
                    ledger['daily_body_breakout']['direction'] = 'short' if side=='long' else 'long'
                    self.assertEqual(apply_daily_chop_guard(base, data, 100., cutoff)['action'], 'wait')

    def test_price_return_uses_the_same_still_active_hourly_confirmation(self):
        permission = 3*DAY
        daily_rows = [(96,99,94,97), (97,104,96,98), (98,103,97,100.1)]
        hour_rows = [(99,99.5,98.5,99)]*12 + [
            (99,101,98.9,100.2), (100.2,100.8,99.9,100.5), (100.5,101,100.4,100.8),
            (100.8,101.4,100.6,101.2), (101.2,101.3,99.7,99.9)]
        for side in ('long','short'):
            def orient(rows):
                return rows if side == 'long' else [(200-o,200-l,200-h,200-c) for o,h,l,c in rows]
            daily = bars(*orient(daily_rows))
            hourly = [dict(open_time_ms=permission+(i-12)*HOUR, close_time_ms=permission+(i-11)*HOUR,
                           open=o, high=h, low=l, close=c) for i,(o,h,l,c) in enumerate(orient(hour_rows))]
            cutoff = permission+4*HOUR
            condition = dict(trigger_met=True, status='observed_price_in_entry_zone',
                             confirmation_known_at_ms=permission+3*HOUR, observed_at_ms=cutoff+60_000,
                             observed_price=100.25 if side=='long' else 99.75)
            ledger = dict(context_known_at_ms=permission, daily_body_breakout=dict(confirmed=True,direction=side),
                          near_level_close=dict(distance_prior_ATR=0.1))
            base = dict(action=side, reason='causal_full_bar_beyond_level', selected_setup='full_bar_confirmation',
                        execution_signal=True, execution_condition=condition, daily_prerequisite_ledger=ledger)
            with self.subTest(side=side):
                result = apply_daily_chop_guard(base,daily,100.,cutoff,hourly=hourly)
                self.assertEqual(result['execution_condition']['trigger'],'observed_return_after_full_H1')
                self.assertEqual(result['action'],side)
                self.assertTrue(result['daily_chop_guard']['active'])
                self.assertEqual(result['execution_condition']['confirmation_known_at_ms'],permission+3*HOUR)
                other_bar = dict(base,execution_condition=dict(condition,confirmation_known_at_ms=permission+2*HOUR))
                self.assertEqual(apply_daily_chop_guard(other_bar,daily,100.,cutoff,hourly=hourly)['action'],'wait')
                new_contact = apply_daily_chop_guard(base,daily,100.,cutoff+HOUR,hourly=hourly)
                self.assertEqual(new_contact['action'],'wait')

    def test_exact_wick_contact_keeps_chop_on_either_side(self):
        crossings = ((96, 99, 94, 97), (97, 102, 96, 98), (98, 101, 96, 99))
        for side, contact, clear in (
            ('above', (101, 103, 100, 102), (101, 103, 100.01, 102)),
            ('below', (99, 100, 97, 98), (99, 99.99, 97, 98)),
        ):
            with self.subTest(side=side):
                data = bars(*crossings, contact, clear)
                self.assertIsNotNone(unresolved_daily_chop(data, 100, 4*DAY))
                self.assertIsNotNone(unresolved_daily_chop(data, 100, 5*DAY-1))
                self.assertIsNone(unresolved_daily_chop(data, 100, 5*DAY))

    def test_only_a_whole_closed_daily_bar_ends_a_confirmed_run(self):
        data = bars((96,99,94,97), (97,102,96,98), (98,101,96,99),
                    (99,100,95,98), (98,99,94,95))
        for side in ('long','short'):
            base = dict(action=side, execution_signal=True, predicts_entry=True, setup_ready=True,
                        selected_setup='post_chop_full_bar_confirmation', reason='closed_full_H1_ended_chop',
                        execution_condition={'trigger':'full_closed_H1_ending_chop'}, setup_cycle='source')
            for cutoff in (3*DAY,3*DAY+HOUR,4*DAY,5*DAY-1):
                result = apply_daily_chop_guard(base,data,100.,cutoff)
                self.assertEqual(result['action'],'wait')
                self.assertFalse(result['execution_condition']['execution_signal'])
                self.assertEqual(result['daily_chop_guard']['crossing_bar_opens_ms'],[DAY,2*DAY])
                self.assertEqual(result['setup_cycle'],base['setup_cycle'])
            self.assertIs(apply_daily_chop_guard(base,data,100.,5*DAY),base)
            waiting = dict(base, action='wait', execution_signal=False)
            self.assertIs(apply_daily_chop_guard(waiting,data,100.,5*DAY),waiting)

    def test_isolated_two_bar_false_breakout_and_ordinary_touch_are_distinct(self):
        false_breakout = bars((97,99,96,98), (98,103,97,102), (102,104,97,98))
        self.assertIsNone(unresolved_daily_chop(false_breakout,100.,3*DAY))
        self.assertIsNone(unresolved_daily_chop(bars((97,100,95,99),(99,103,96,98)),100.,2*DAY))
        self.assertIsNone(unresolved_daily_chop(bars((97,100.025,95,99),(99,103,96,98)),100.,2*DAY))
        mirrored = bars((104,106,101,103),(103,104,98,102),(102,104,99,101))
        self.assertIsNotNone(unresolved_daily_chop(mirrored,100.,3*DAY))

    def test_open_daily_ohlc_cannot_release_chop(self):
        data = bars((94,97,92,95),(95,102,94,97),(97,104,95,99),(99,103,98,101))
        cutoff = 3*DAY+2*HOUR
        expected = unresolved_daily_chop(data[:3],100.,cutoff)
        self.assertIsNotNone(expected)
        for o,h,l,c in [(4,5,3,4),(150,170,140,165)]:
            data[-1].update(open=o,high=h,low=l,close=c)
            self.assertEqual(unresolved_daily_chop(data,100.,cutoff),expected)

    def test_hourly_bar_in_daily_input_cannot_release_chop(self):
        data = bars((95,102,94,97),(97,104,95,99),(102,105,101,103))
        data[-1]['close_time_ms'] = 2*DAY+HOUR
        with self.assertRaisesRegex(ValueError,'invalid_daily_chop_history'):
            unresolved_daily_chop(data,100.,2*DAY+HOUR)
