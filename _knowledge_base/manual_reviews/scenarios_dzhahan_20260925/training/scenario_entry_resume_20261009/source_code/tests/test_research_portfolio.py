import unittest

from knowledge_bot.research_portfolio import MINUTE, simulate_portfolio


START = 1_785_542_400_000  # 2026-08-01 UTC


def bar(i, opening=100., high=101., low=99., close=100.):
    return dict(open_time_ms=START+i*MINUTE, close_time_ms=START+(i+1)*MINUTE,
                open=opening, high=high, low=low, close=close)


def signal(symbol='A', i=0, entry=100., stop=90., side='long'):
    return dict(symbol=symbol, observed_at_ms=START+i*MINUTE, entry=entry,
                stop=stop, direction=side, source_refs=['verified/history.json#quote'])


class PortfolioTests(unittest.TestCase):
    def run_book(self, signals, histories, **kwargs):
        end = max(rows[-1]['close_time_ms'] for rows in histories.values())
        return simulate_portfolio(signals, histories, start_ms=START, end_ms=end, **kwargs)

    def test_entry_minute_range_can_stop_and_fixed_risk_not_deposit_fraction(self):
        result = self.run_book([signal()], {'A': [bar(0, high=105, low=89)]})
        self.assertEqual(result['trades'][0]['net_pnl'], -100)
        self.assertEqual(result['ending_marked_equity'], 9900)
        self.assertEqual(result['net_win_rate'], 0)
        self.assertEqual(result['funding_status'], 'missing')
        self.assertFalse(result['net_costs_complete'])

    def test_same_minute_other_asset_profit_cannot_fund_new_entry(self):
        result = self.run_book([signal('A', stop=99), signal('B', stop=99)],
            {'A': [bar(0, high=103.5, low=100)], 'B': [bar(0)]})
        self.assertEqual(result['trades'][0]['quantity'], 100)
        self.assertEqual(result['rejected_signals'][0]['reason'], 'fixed_risk_exceeds_available_gross_cap')
        self.assertEqual(result['ending_marked_equity'], 10300)

    def test_next_minute_profit_known_and_fixed_money_risk_remains_100(self):
        rows = [bar(0, high=131, low=99, close=130),
                bar(1, opening=130, high=131, low=119, close=125)]
        result = self.run_book([signal(), signal(i=1, entry=130, stop=120)], {'A': rows})
        self.assertEqual(len(result['trades']), 2)
        self.assertEqual(result['trades'][1]['entry_equity'], 10300)
        self.assertEqual(result['trades'][1]['initial_price_risk_money'], 100)
        self.assertEqual(result['ending_marked_equity'], 10200)

    def test_unrealized_loss_on_other_asset_reduces_entry_capacity(self):
        result = self.run_book([signal('A', stop=80), signal('B', i=1, stop=99)],
            {'A': [bar(0, high=101, low=89, close=90),
                   bar(1, opening=90, high=91, low=89, close=90)],
             'B': [bar(0), bar(1, low=100)]})
        self.assertEqual(len(result['open_positions']), 1)
        rejected = result['rejected_signals'][0]
        self.assertEqual(rejected['symbol'], 'B')
        self.assertEqual(rejected['available_quantity'], 95)
        self.assertEqual(rejected['reason'], 'fixed_risk_exceeds_available_gross_cap')

    def test_stop_gap_fills_at_worse_open(self):
        rows = [bar(0), bar(1, opening=85, high=87, low=82, close=86)]
        result = self.run_book([signal()], {'A': rows})
        trade = result['trades'][0]
        self.assertEqual(trade['exit_reason'], 'gap_stop')
        self.assertEqual(trade['exit'], 85)
        self.assertEqual(trade['net_pnl'], -150)
        self.assertTrue(trade['exact_exit_time_known'])

    def test_both_targets_and_stop_are_ambiguous_stop_first(self):
        result = self.run_book([signal()], {'A': [bar(0, high=131, low=89)]})
        self.assertEqual(result['ambiguous_stop_target_minutes'], 1)
        self.assertEqual(result['trades'][0]['net_pnl'], -100)
        self.assertFalse(result['trades'][0]['exact_exit_time_known'])

    def test_short_symmetry_and_four_r_target(self):
        result = self.run_book([signal(stop=110, side='short')],
                               {'A': [bar(0, high=101, low=59, close=65)]}, target_r=4)
        self.assertEqual(result['trades'][0]['target'], 60)
        self.assertEqual(result['trades'][0]['net_pnl'], 400)

    def test_fees_and_adverse_slippage_are_charged_both_sides(self):
        result = self.run_book([signal()], {'A': [bar(0, high=105, low=80)]},
                               fee_rate=.001, slippage_fraction=.01)
        t = result['trades'][0]
        self.assertEqual(t['entry'], 101)
        self.assertEqual(t['exit'], 89.1)
        expected = (89.1-101)*t['quantity'] - .001*(101+89.1)*t['quantity']
        self.assertAlmostEqual(t['net_pnl'], expected)
        self.assertAlmostEqual(result['ending_balance'], 10000+expected)

    def test_open_position_marked_and_not_counted_as_win(self):
        result = self.run_book([signal()], {'A': [bar(0, high=106, low=99, close=105)]})
        self.assertEqual(result['closed_trades'], 0)
        self.assertIsNone(result['net_win_rate'])
        self.assertEqual(result['ending_balance'], 10000)
        self.assertEqual(result['ending_marked_equity'], 10050)
        self.assertEqual(result['monthly'][0]['cash_pnl'], 0)
        self.assertEqual(result['monthly'][0]['marked_pnl'], 50)

    def test_funding_applies_to_carried_position_not_new_entry(self):
        events = [dict(symbol='A', observed_at_ms=START, rate=.01, source_refs=['funding#0']),
                  dict(symbol='A', observed_at_ms=START+MINUTE, rate=.01, source_refs=['funding#1'])]
        result = self.run_book([signal()], {'A': [bar(0), bar(1)]},
                               funding_events=events, funding_coverage_complete=True)
        self.assertEqual(result['estimated_funding_cashflow'], -10)
        self.assertEqual(result['ending_balance'], 9990)
        self.assertTrue(result['net_costs_complete'])

    def test_funding_supports_observed_mark_proxy_and_rejects_future_price(self):
        event = dict(symbol='A', observed_at_ms=START+MINUTE, rate=.01,
                     price=101., price_source='mark_1h_open_proxy', source_refs=['verified/mark.json'])
        result = self.run_book([signal()], {'A': [bar(0), bar(1)]}, funding_events=[event])
        self.assertAlmostEqual(result['estimated_funding_cashflow'], -10.1)
        evidence = next(e for e in result['cash_events'] if e['kind'] == 'funding_estimate')
        self.assertEqual(evidence['price_source'], 'mark_1h_open_proxy')
        self.assertFalse(evidence['exact_exchange_mark_price_used'])
        with self.assertRaises(ValueError):
            self.run_book([signal()], {'A': [bar(0), bar(1)]},
                          funding_events=[{**event, 'price_observed_at_ms': START+2*MINUTE}])

    def test_source_and_quote_validation_and_one_position(self):
        with self.assertRaises(ValueError):
            self.run_book([{**signal(), 'source_refs': []}], {'A': [bar(0)]})
        with self.assertRaises(ValueError):
            self.run_book([signal(stop=101)], {'A': [bar(0)]})
        result = self.run_book([signal(), signal(i=1), signal('B', entry=102)],
            {'A': [bar(0), bar(1)], 'B': [bar(0), bar(1)]})
        self.assertEqual({r['reason'] for r in result['rejected_signals']},
                         {'position_already_open_for_symbol', 'signal_quote_not_minute_open'})

    def test_missing_minutes_rejected_and_incomplete_end_coverage_disclosed(self):
        with self.assertRaises(ValueError):
            self.run_book([], {'A': [bar(0), bar(2)]})
        result = simulate_portfolio([signal()], {'A': [bar(0)]},
                                    start_ms=START, end_ms=START+2*MINUTE)
        self.assertFalse(result['all_market_coverage_complete'])
        self.assertEqual(result['open_positions'][0]['mark_time_ms'], START+MINUTE)

    def test_entry_fee_can_reject_risk_size_at_equity_cap(self):
        result = self.run_book([signal(stop=99)], {'A': [bar(0, low=100)]}, fee_rate=.001)
        self.assertEqual(len(result['open_positions']), 0)
        self.assertEqual(result['rejected_signals'][0]['reason'], 'fixed_risk_exceeds_available_gross_cap')

    def test_three_x_cap_reserves_fee_and_immediate_slippage_loss(self):
        # Exactly $30k gross before fees/slippage marking; it cannot pass the
        # post-entry equity cap even though the requested naked notional fits.
        result = self.run_book([signal(stop=100.01-1/3)], {'A': [bar(0, high=100.05, low=100)]},
            fee_rate=.00055, slippage_fraction=.0001, max_gross_leverage=3.)
        self.assertEqual(len(result['open_positions']), 0)
        self.assertEqual(result['rejected_signals'][0]['reason'], 'fixed_risk_exceeds_available_gross_cap')

    def test_shared_account_reconciles_closed_open_fees_and_signed_funding(self):
        funding = [dict(symbol='B', observed_at_ms=START+MINUTE, rate=.01, source_refs=['funding'])]
        result = self.run_book([signal('A'), signal('B', stop=110, side='short')],
            {'A': [bar(0), bar(1, high=131, low=99, close=130)],
             'B': [bar(0), bar(1, opening=100, high=101, low=94, close=95)]},
            fee_rate=.001, funding_events=funding)
        self.assertEqual(result['estimated_funding_cashflow'], 10)
        conserved = (10000 + sum(t['net_pnl'] for t in result['trades'])
                     + sum(t['marked_net_pnl'] for t in result['open_positions']))
        self.assertAlmostEqual(conserved, result['ending_marked_equity'])

    def test_lot_rounding_reduces_risk_only_to_executable_step(self):
        specs = {'A': dict(lotSizeFilter=dict(qtyStep='0.3', minOrderQty='0.3', minNotionalValue='5'),
                           priceFilter=dict(tickSize='0.1'))}
        result = self.run_book([signal(stop=93)], {'A': [bar(0)]}, instrument_specs=specs)
        p = result['open_positions'][0]
        self.assertEqual(p['quantity'], 14.1)
        self.assertAlmostEqual(p['initial_price_risk_money'], 98.7)
        self.assertFalse(p['size_reduced_by_gross_cap'])
        self.assertTrue(p['quantity_rounding_reduced_risk'])

    def test_minimum_notional_and_tick_constraints(self):
        specs = {'A': dict(qtyStep='1', minOrderQty='1', minNotionalValue='5000', tickSize='0.1')}
        result = self.run_book([signal()], {'A': [bar(0)]}, instrument_specs=specs)
        self.assertEqual(result['rejected_signals'][0]['reason'], 'notional_below_instrument_minimum')
        result = self.run_book([signal(stop=90.05)], {'A': [bar(0)]}, instrument_specs=specs)
        self.assertEqual(result['rejected_signals'][0]['reason'], 'stop_not_on_instrument_tick')

    def test_monthly_accounting_reconciles_and_boundary_exit_belongs_to_prior_minute(self):
        boundary = 1_788_220_800_000  # 2026-09-01 UTC
        offset = boundary-START-MINUTE
        before = {k: v+offset if k.endswith('_ms') else v for k,v in bar(0, high=131, low=99, close=130).items()}
        after = {k: v+offset if k.endswith('_ms') else v for k,v in bar(1, opening=130, high=131, low=129, close=130).items()}
        s = {**signal(), 'observed_at_ms': boundary-MINUTE}
        result = simulate_portfolio([s], {'A': [before, after]},
            start_ms=boundary-MINUTE, end_ms=boundary+MINUTE, fee_rate=.001)
        self.assertEqual([r['month'] for r in result['monthly']], ['2026-08', '2026-09'])
        self.assertEqual(result['monthly'][0]['closed_trades'], 1)
        self.assertEqual(result['monthly'][1]['closed_trades'], 0)
        self.assertAlmostEqual(sum(r['marked_pnl'] for r in result['monthly']), result['marked_pnl'])
        self.assertAlmostEqual(sum(r['cash_pnl'] for r in result['monthly']), result['ending_balance']-10000)


if __name__ == '__main__':
    unittest.main()
