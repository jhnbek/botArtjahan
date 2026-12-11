"""Chronological, offline portfolio accounting for externally supplied entries.

This module does not discover levels, choose stops, or place orders. Signals
must be source-linked quotes at a minute open. Completed minute ranges resolve
outcomes only at the next boundary, before subsequent entries are considered.
"""
from __future__ import annotations

import heapq
import math
from bisect import bisect_left
from datetime import datetime, timezone
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING

MINUTE = 60_000


def _number(value, name, *, positive=False, nonnegative=False):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or (positive and value <= 0)
            or (nonnegative and value < 0)):
        raise ValueError('invalid_' + name)
    return float(value)


def _time(value, name):
    if type(value) is not int or value < 0 or value % MINUTE:
        raise ValueError('invalid_' + name)
    return value


def _refs(value):
    if (not isinstance(value, list) or not value
            or not all(isinstance(x, str) and x.strip() for x in value)):
        raise ValueError('source_refs_require_nonempty_string_list')
    return list(value)


def _month(at):
    return datetime.fromtimestamp(at / 1000, timezone.utc).strftime('%Y-%m')


def simulate_portfolio(signals, bars_by_symbol, *, end_ms, start_ms=None,
                       initial_equity=10_000., fixed_risk_money=100., target_r=3.,
                       fee_rate=0., slippage_fraction=0., max_gross_leverage=1.,
                       funding_events=None, funding_coverage_complete=False,
                       instrument_specs=None):
    """Replay a shared collateral account; return JSON-serializable evidence.

    signals: dictionaries with symbol, observed_at_ms, entry, stop, direction,
    source_refs (nonempty list of strings), and optional unique signal_id.
    bars_by_symbol: chronological, contiguous 1m dictionaries with timestamp
    fields open_time_ms/close_time_ms and OHLC. Entry must equal the minute open.
    funding_events: optional symbol/observed_at_ms/rate/source_refs records;
    optional price/price_source/price_observed_at_ms supply a settlement proxy.

    Risk is fixed money before fees. Quantity may round down to the instrument
    lot step, but insufficient gross capacity rejects the trade, never silently
    reduces its risk budget. Leverage is an admission cap, not a liquidation model.
    Targets are market triggers; all simulated fills have adverse slippage.
    If both barriers occur in one minute the stop wins, with ambiguity recorded.
    An open position is marked, never counted as a closed win or loss.
    """
    end_ms = _time(end_ms, 'end_ms')
    initial_equity = _number(initial_equity, 'initial_equity', positive=True)
    fixed_risk_money = _number(fixed_risk_money, 'fixed_risk_money', positive=True)
    target_r = _number(target_r, 'target_r', positive=True)
    fee_rate = _number(fee_rate, 'fee_rate', nonnegative=True)
    slippage_fraction = _number(slippage_fraction, 'slippage_fraction', nonnegative=True)
    max_gross_leverage = _number(max_gross_leverage, 'max_gross_leverage', positive=True)
    if fee_rate >= 1 or slippage_fraction >= 1 or type(funding_coverage_complete) is not bool:
        raise ValueError('invalid_cost_or_funding_policy')
    if funding_events is None and funding_coverage_complete:
        raise ValueError('missing_funding_cannot_be_complete')
    if not isinstance(bars_by_symbol, dict) or not bars_by_symbol:
        raise ValueError('minute_history_required')
    specs = {}
    if instrument_specs is not None:
        if not isinstance(instrument_specs, dict):
            raise ValueError('invalid_instrument_specs')
        for symbol in bars_by_symbol:
            raw = instrument_specs[symbol]
            lot, price = raw.get('lotSizeFilter', raw), raw.get('priceFilter', raw)
            def spec_number(value, name, positive=False):
                if isinstance(value, bool):
                    raise ValueError('invalid_instrument_' + name)
                return _number(float(value), 'instrument_' + name, positive=positive, nonnegative=True)
            specs[symbol] = dict(
                qty_step=spec_number(lot['qtyStep'], 'qtyStep', True),
                min_qty=spec_number(lot.get('minOrderQty', 0), 'minOrderQty'),
                min_notional=spec_number(lot.get('minNotionalValue', 0), 'minNotionalValue'),
                max_qty=spec_number(lot.get('maxMktOrderQty', 0), 'maxMktOrderQty'),
                tick=spec_number(price['tickSize'], 'tickSize', True))
    histories = {}
    for symbol, original in bars_by_symbol.items():
        if not isinstance(symbol, str) or not symbol:
            raise ValueError('invalid_symbol')
        rows = []
        for b in original:
            opening = _time(b['open_time_ms'], 'bar_open')
            closing = _time(b['close_time_ms'], 'bar_close')
            if closing != opening + MINUTE:
                raise ValueError('minute_duration_required')
            if rows and opening != rows[-1]['close_time_ms']:
                raise ValueError('minute_history_gap_or_reordering')
            prices = {k: _number(b[k], 'bar_' + k, positive=True)
                      for k in ('open', 'high', 'low', 'close')}
            if prices['low'] > min(prices['open'], prices['close']) or prices['high'] < max(prices['open'], prices['close']):
                raise ValueError('invalid_bar_OHLC')
            rows.append({'open_time_ms': opening, 'close_time_ms': closing, **prices})
        if not rows:
            raise ValueError('empty_minute_history')
        histories[symbol] = rows
    if start_ms is None:
        start_ms = min(rows[0]['open_time_ms'] for rows in histories.values())
    start_ms = _time(start_ms, 'start_ms')
    if start_ms >= end_ms:
        raise ValueError('empty_portfolio_period')

    prepared = []
    ids = set()
    for index, signal in enumerate(signals):
        s = dict(signal)
        symbol = s['symbol']
        at = _time(s['observed_at_ms'], 'signal_time')
        if symbol not in histories or not start_ms <= at < end_ms:
            raise ValueError('signal_outside_history_or_period')
        if s['direction'] not in ('long', 'short'):
            raise ValueError('invalid_signal_direction')
        entry = _number(s['entry'], 'signal_entry', positive=True)
        stop = _number(s['stop'], 'signal_stop', positive=True)
        if (entry - stop) * (1 if s['direction'] == 'long' else -1) <= 0:
            raise ValueError('stop_must_be_adverse')
        identity = s.get('signal_id', f'{symbol}:{at}:{s["direction"]}:{index}')
        if not isinstance(identity, str) or not identity or identity in ids:
            raise ValueError('signal_id_must_be_unique')
        ids.add(identity)
        prepared.append({**s, 'entry': entry, 'stop': stop, 'signal_id': identity,
                         'source_refs': _refs(s['source_refs'])})
    # Simultaneous capital contention is deterministic, never outcome selected.
    prepared.sort(key=lambda s: (s['observed_at_ms'], s['symbol'], s['signal_id']))
    funding = []
    funding_ids = set()
    for original in funding_events or []:
        f = dict(original)
        at = _time(f['observed_at_ms'], 'funding_time')
        symbol = f['symbol']
        if symbol not in histories or (symbol, at) in funding_ids:
            raise ValueError('unknown_or_duplicate_funding')
        funding_ids.add((symbol, at))
        f.update(rate=_number(f['rate'], 'funding_rate'), source_refs=_refs(f['source_refs']))
        if 'price' in f:
            f['price'] = _number(f['price'], 'funding_price', positive=True)
            f['price_observed_at_ms'] = _time(f.get('price_observed_at_ms', at), 'funding_price_time')
            if f['price_observed_at_ms'] > at:
                raise ValueError('future_funding_price')
            if not isinstance(f.get('price_source'), str) or not f['price_source'].strip():
                raise ValueError('funding_price_source_required')
        if start_ms <= at < end_ms:
            funding.append(f)
    funding.sort(key=lambda f: (f['observed_at_ms'], f['symbol']))

    # At most two pending market events per symbol; do not expand all bars into
    # a giant event dictionary. Phases: completed ranges, current opens, funding,
    # new entries. The group is processed together across every instrument.
    heap = []
    market_coverage = {}
    for symbol, rows in histories.items():
        index = bisect_left(rows, start_ms, key=lambda b: b['open_time_ms'])
        market_coverage[symbol] = dict(
            first_open_ms=rows[0]['open_time_ms'], last_close_ms=rows[-1]['close_time_ms'],
            complete=rows[0]['open_time_ms'] <= start_ms and rows[-1]['close_time_ms'] >= end_ms)
        if index < len(rows) and rows[index]['open_time_ms'] < end_ms:
            heapq.heappush(heap, (rows[index]['open_time_ms'], 1, symbol, index))
    for i, s in enumerate(prepared):
        heapq.heappush(heap, (s['observed_at_ms'], 3, s['symbol'], i))
    for i, f in enumerate(funding):
        heapq.heappush(heap, (f['observed_at_ms'], 2, f['symbol'], i))

    balance = initial_equity
    positions, marks, mark_times = {}, {}, {}
    trades, rejected, cash_events, curve = [], [], [], []
    monthly = {}
    peak_equity = initial_equity
    max_drawdown_money = max_drawdown_fraction = 0.
    ambiguous_minutes = 0
    fees_paid = funding_cashflow = 0.

    def equity():
        return balance + sum(p['sign'] * p['quantity'] * (marks[p['symbol']] - p['entry'])
                             for p in positions.values())

    def month_row(at):
        key = _month(at)
        if key not in monthly:
            previous = monthly[max(monthly)]['end_equity'] if monthly else initial_equity
            monthly[key] = dict(month=key, start_equity=previous, end_equity=previous,
                cash_pnl=0., entry_fees=0., exit_fees=0., funding_cashflow=0.,
                closed_trades=0, closed_trade_net_pnl=0.)
        return monthly[key]

    def cash_change(amount, kind, at, symbol, identity, *, economic_at=None):
        nonlocal balance
        balance += amount
        row = month_row(at if economic_at is None else economic_at)
        row['cash_pnl'] += amount
        cash_events.append(dict(observed_at_ms=at, economic_interval_month=row['month'],
            kind=kind, symbol=symbol, signal_id=identity, cash_change=amount, balance=balance))

    def snapshot(at, *, economic_at=None, record=False):
        nonlocal peak_equity, max_drawdown_money, max_drawdown_fraction
        value = equity()
        peak_equity = max(peak_equity, value)
        drawdown = peak_equity - value
        max_drawdown_money = max(max_drawdown_money, drawdown)
        max_drawdown_fraction = max(max_drawdown_fraction, drawdown / peak_equity)
        month_row(at if economic_at is None else economic_at)['end_equity'] = value
        if record:
            curve.append(dict(observed_at_ms=at, equity=value, balance=balance,
                              open_positions=len(positions)))

    def close_position(symbol, base_price, at, reason, *, interval_start=None, ambiguous=False):
        nonlocal fees_paid, ambiguous_minutes
        p = positions.pop(symbol)
        price = base_price * (1 - p['sign'] * slippage_fraction)
        fee = p['quantity'] * price * fee_rate
        gross = p['sign'] * p['quantity'] * (price - p['entry'])
        economic = at if interval_start is None else interval_start
        cash_change(gross - fee, 'exit', at, symbol, p['signal_id'], economic_at=economic)
        fees_paid += fee
        ambiguous_minutes += int(ambiguous)
        net = gross - p['entry_fee'] - fee + p['funding_cashflow']
        trade = {k: v for k, v in p.items() if k != 'sign'}
        trade.update(status='closed', exit=price, exit_time_ms=at, exit_reason=reason,
                     exit_fee=fee, gross_pnl=gross, net_pnl=net,
                     net_r=net / p['initial_price_risk_money'],
                     ambiguous_stop_and_target=ambiguous,
                     exit_interval_start_ms=interval_start,
                     exact_exit_time_known=interval_start is None)
        trades.append(trade)
        row = month_row(economic)
        row['exit_fees'] += fee
        row['closed_trades'] += 1
        row['closed_trade_net_pnl'] += net

    month_row(start_ms)
    while heap:
        at = heap[0][0]
        if at > end_ms:
            break
        group = []
        while heap and heap[0][0] == at:
            group.append(heapq.heappop(heap))
        closing = [e for e in group if e[1] == 0]
        opening = [e for e in group if e[1] == 1]
        changed = False
        for _, _, symbol, i in closing:
            b = histories[symbol][i]
            marks[symbol], mark_times[symbol] = b['close'], at
        for _, _, symbol, i in closing:
            b = histories[symbol][i]
            p = positions.get(symbol)
            if p is not None and p['entry_time_ms'] <= b['open_time_ms']:
                stop_hit = b['low'] <= p['stop'] if p['sign'] == 1 else b['high'] >= p['stop']
                target_hit = b['high'] >= p['target'] if p['sign'] == 1 else b['low'] <= p['target']
                if stop_hit or target_hit:
                    close_position(symbol, p['stop'] if stop_hit else p['target'], at,
                        'stop' if stop_hit else 'target', interval_start=b['open_time_ms'],
                        ambiguous=stop_hit and target_hit)
                    changed = True
        if closing:
            snapshot(at, economic_at=at-1, record=changed or at == end_ms or at % 86_400_000 == 0)
        if at == end_ms:
            continue
        opened = {}
        for _, _, symbol, i in opening:
            b = histories[symbol][i]
            opened[symbol] = b
            marks[symbol], mark_times[symbol] = b['open'], at
            if b['close_time_ms'] <= end_ms:
                heapq.heappush(heap, (b['close_time_ms'], 0, symbol, i))
            if i+1 < len(histories[symbol]) and histories[symbol][i+1]['open_time_ms'] < end_ms:
                heapq.heappush(heap, (histories[symbol][i+1]['open_time_ms'], 1, symbol, i+1))
        # Funding belongs to positions carried into this timestamp, before
        # exits or new entries at the same opening quote. Exchange sequencing
        # and exact mark price are not inferred from OHLC.
        for _, phase, symbol, index in group:
            if phase != 2 or symbol not in positions:
                continue
            p, f = positions[symbol], funding[index]
            funding_price = f.get('price', marks[symbol])
            amount = -p['sign'] * p['quantity'] * funding_price * f['rate']
            cash_change(amount, 'funding_estimate', at, symbol, p['signal_id'])
            cash_events[-1].update(rate=f['rate'], price=funding_price,
                price_source=f.get('price_source', 'last_observed_trade_OHLC_price'),
                price_observed_at_ms=f.get('price_observed_at_ms', mark_times[symbol]), source_refs=f['source_refs'],
                exact_exchange_mark_price_used=False)
            p['funding_cashflow'] += amount
            funding_cashflow += amount
            month_row(at)['funding_cashflow'] += amount
            changed = True
        for symbol, b in opened.items():
            p = positions.get(symbol)
            if p is None:
                continue
            stop_hit = p['sign'] * (b['open'] - p['stop']) <= 0
            target_hit = p['sign'] * (b['open'] - p['target']) >= 0
            if stop_hit or target_hit:
                # Adverse gaps fill at the available open. A favorable target
                # gap receives only the target price, then adverse slippage.
                close_position(symbol, b['open'] if stop_hit else p['target'], at,
                               'gap_stop' if stop_hit else 'gap_target')
                changed = True
        for _, phase, symbol, index in group:
            if phase != 3:
                continue
            s = prepared[index]
            b = opened.get(symbol)
            reason = None
            if b is None:
                reason = 'missing_entry_minute'
            elif not math.isclose(b['open'], s['entry'], rel_tol=1e-12, abs_tol=0.):
                reason = 'signal_quote_not_minute_open'
            elif symbol in positions:
                reason = 'position_already_open_for_symbol'
            value = equity()
            if reason is None and value <= 0:
                reason = 'nonpositive_equity'
            if reason is not None:
                rejected.append(dict(signal_id=s['signal_id'], symbol=symbol,
                                     observed_at_ms=at, reason=reason))
                continue
            sign = 1 if s['direction'] == 'long' else -1
            fill = s['entry'] * (1 + sign * slippage_fraction)
            distance = sign * (fill - s['stop'])
            target = fill + sign * target_r * distance
            spec = specs.get(symbol)
            if spec:
                tick = Decimal(str(spec['tick']))
                stop_ticks = Decimal(str(s['stop']))/tick
                if abs(stop_ticks-stop_ticks.to_integral_value()) > Decimal('0.000001'):
                    rejected.append(dict(signal_id=s['signal_id'], symbol=symbol,
                        observed_at_ms=at, reason='stop_not_on_instrument_tick'))
                    continue
                target = float((Decimal(str(target))/tick).to_integral_value(
                    rounding=ROUND_CEILING if sign == 1 else ROUND_FLOOR)*tick)
            if target <= 0:
                rejected.append(dict(signal_id=s['signal_id'], symbol=symbol,
                    observed_at_ms=at, reason='nonpositive_target'))
                continue
            wanted = fixed_risk_money / distance
            units = wanted
            if spec:
                step = Decimal(str(spec['qty_step']))
                units = float((Decimal(str(wanted))/step).to_integral_value(rounding=ROUND_FLOOR)*step)
                reason = ('quantity_below_instrument_minimum' if units < spec['min_qty'] or units <= 0 else
                          'notional_below_instrument_minimum' if units*fill < spec['min_notional'] else
                          'quantity_above_market_order_maximum' if spec['max_qty'] and units > spec['max_qty'] else None)
                if reason:
                    rejected.append(dict(signal_id=s['signal_id'], symbol=symbol,
                        observed_at_ms=at, reason=reason, rounded_quantity=units))
                    continue
            gross = sum(p['quantity'] * marks[p['symbol']] for p in positions.values())
            capacity = max(0., value * max_gross_leverage - gross)
            # Mark the new position at the available quote, reserving both its
            # entry fee and the immediate adverse-slippage mark-to-market loss.
            unit_cost = fill * fee_rate + abs(fill-s['entry'])
            cap_units = capacity / (s['entry'] + max_gross_leverage * unit_cost)
            if units > cap_units * (1+1e-12) or units <= 0:
                rejected.append(dict(signal_id=s['signal_id'], symbol=symbol,
                    observed_at_ms=at, reason='fixed_risk_exceeds_available_gross_cap',
                    requested_quantity=units, available_quantity=cap_units))
                continue
            fee = units * fill * fee_rate
            cash_change(-fee, 'entry_fee', at, symbol, s['signal_id'])
            fees_paid += fee
            month_row(at)['entry_fees'] += fee
            positions[symbol] = dict(signal_id=s['signal_id'], symbol=symbol,
                direction=s['direction'], sign=sign, entry_time_ms=at,
                quoted_entry=s['entry'], entry=fill, stop=s['stop'], target=target,
                quantity=units, requested_risk_money=fixed_risk_money,
                initial_price_risk_money=units*distance, entry_equity=value,
                entry_fee=fee, funding_cashflow=0., source_refs=s['source_refs'],
                instrument_constraints_applied=spec is not None,
                quantity_step=None if spec is None else spec['qty_step'],
                quantity_rounding_reduced_risk=units < wanted * (1-1e-12),
                actual_target_r=sign*(target-fill)/distance,
                size_reduced_by_gross_cap=False)
            changed = True
        if opening or changed:
            snapshot(at, record=changed)

    snapshot(end_ms, economic_at=end_ms-1, record=not curve or curve[-1]['observed_at_ms'] != end_ms)
    open_positions = []
    for p in positions.values():
        mark = marks[p['symbol']]
        gross = p['sign'] * p['quantity'] * (mark - p['entry'])
        record = {k: v for k, v in p.items() if k != 'sign'}
        record.update(status='open', mark=mark, mark_time_ms=mark_times[p['symbol']],
            gross_unrealized_pnl=gross, marked_net_pnl=gross-p['entry_fee']+p['funding_cashflow'],
            future_exit_fee_excluded=True)
        open_positions.append(record)
    for row in monthly.values():
        row['marked_pnl'] = row['end_equity'] - row['start_equity']
        row['unrealized_change'] = row['marked_pnl'] - row['cash_pnl']
    wins = sum(t['net_pnl'] > 1e-10 for t in trades)
    losses = sum(t['net_pnl'] < -1e-10 for t in trades)
    return dict(schema='provided_signal_chronological_portfolio_v1', research_only=True,
        automatic_order_execution_allowed=False, start_ms=start_ms, end_ms=end_ms,
        initial_equity=initial_equity, ending_balance=balance, ending_marked_equity=equity(),
        marked_pnl=equity()-initial_equity, closed_trades=len(trades),
        profitable_closed_trades=wins, losing_closed_trades=losses,
        net_win_rate=wins/len(trades) if trades else None,
        ambiguous_stop_target_minutes=ambiguous_minutes,
        total_fees=fees_paid, estimated_funding_cashflow=funding_cashflow,
        funding_status=('missing' if funding_events is None else
                        'provided_complete_estimated_from_observed_price' if funding_coverage_complete else
                        'provided_partial_or_coverage_unverified'),
        net_costs_complete=funding_events is not None and funding_coverage_complete,
        market_coverage=market_coverage,
        all_market_coverage_complete=all(x['complete'] for x in market_coverage.values()),
        max_observed_drawdown_money=max_drawdown_money,
        max_observed_drawdown_fraction=max_drawdown_fraction,
        drawdown_observations='minute boundaries and booked events; intraminute equity extrema unknown',
        policy=dict(fixed_risk_money=fixed_risk_money, risk_compounded=False,
            commissions_additional_to_price_stop_risk=True, target_r=target_r,
            fee_rate=fee_rate, slippage_fraction=slippage_fraction,
            max_gross_leverage=max_gross_leverage, leverage_enforced='entry only; no liquidation simulation',
            insufficient_gross_capacity='reject fixed-risk trade; do not size down',
            instrument_constraints=('not supplied' if instrument_specs is None else
                                    'current supplied lot/tick rules; historical equality assumed'),
            same_timestamp_priority='symbol then signal_id',
            maximum_positions_per_symbol=1, ambiguous_bar='stop first',
            funding_price='source-linked supplied proxy or last observed OHLC; not exact settlement mark',
            funding_tie_rule='carried positions before same-time exits and entries',
            structural_stops='caller supplied; no structural validation',
            exact_intrabar_fill_or_path_proven=False),
        trades=trades, open_positions=open_positions, rejected_signals=rejected,
        monthly=[monthly[key] for key in sorted(monthly)], cash_events=cash_events,
        equity_curve=curve)
