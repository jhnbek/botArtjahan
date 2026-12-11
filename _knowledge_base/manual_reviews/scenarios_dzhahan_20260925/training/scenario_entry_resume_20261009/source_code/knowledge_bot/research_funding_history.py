"""Read-only public Bybit funding history for an explicit half-open UTC range.

The optional price joined to an event is a saved minute trade-price open. It
is an estimate of notional at settlement, not an exact settlement mark price.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .scenario_bybit_history import BybitHistoryClient, HistoryError

API_PATH = "/v5/market/funding/history"
API_DOCUMENTATION = "https://bybit-exchange.github.io/docs/v5/market/history-fund-rate"


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False).encode("utf-8")).hexdigest()


class FundingHistoryClient(BybitHistoryClient):
    """Use the existing public client retry and rate-limit handling."""

    def _http(self, params: dict[str, Any]) -> dict[str, Any]:
        url = self.base_url + API_PATH + "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={"User-Agent": "research-funding-readonly/1.0"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def fetch_funding(self, symbol: str, start_ms: int, end_ms: int, *,
                      category: str = "linear", page_limit: int = 200) -> dict[str, Any]:
        symbol = str(symbol).strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{2,32}", symbol) or category not in {"linear", "inverse"}:
            raise ValueError("invalid symbol/category")
        if any(isinstance(x, bool) or not isinstance(x, int) for x in (start_ms, end_ms, page_limit)):
            raise ValueError("timestamps and page_limit must be integers")
        if start_ms < 0 or end_ms <= start_ms or not 1 <= page_limit <= 200:
            raise ValueError("invalid range/page_limit")
        cursor = end_ms - 1
        events: dict[int, dict[str, Any]] = {}
        pages = []
        snapshots = []
        completed = False
        while cursor >= start_ms:
            params = dict(category=category, symbol=symbol, startTime=start_ms,
                          endTime=cursor, limit=page_limit)
            payload = self._request(params)
            result = payload.get("result")
            if not isinstance(result, dict) or result.get("category") != category:
                raise HistoryError("funding API returned wrong category")
            rows = result.get("list")
            snapshot = payload.get("time")
            if not isinstance(rows, list) or len(rows) > page_limit:
                raise HistoryError("malformed funding page")
            if isinstance(snapshot, bool) or not isinstance(snapshot, int) or snapshot <= 0:
                raise HistoryError("missing funding snapshot")
            snapshots.append(snapshot)
            pages.append(dict(request=params, exchange_snapshot_ms=snapshot,
                              rows=len(rows), response_sha256=_hash(payload), response=payload))
            if not rows:
                completed = True
                break
            page_events = []
            for row in rows:
                if not isinstance(row, dict) or row.get("symbol") != symbol:
                    raise HistoryError("funding API returned wrong symbol")
                try:
                    timestamp = int(row["fundingRateTimestamp"])
                    rate = float(row["fundingRate"])
                except (KeyError, TypeError, ValueError, OverflowError) as exc:
                    raise HistoryError("malformed funding event") from exc
                if not math.isfinite(rate) or timestamp < start_ms or timestamp > cursor or timestamp > snapshot:
                    raise HistoryError("invalid funding event time or rate")
                event = dict(timestamp_ms=timestamp, funding_rate=rate,
                             funding_rate_text=str(row["fundingRate"]),
                             timestamp_utc=datetime.fromtimestamp(timestamp / 1000, timezone.utc).isoformat())
                if timestamp in events and events[timestamp] != event:
                    raise HistoryError("conflicting duplicate funding events")
                events[timestamp] = event
                page_events.append(timestamp)
            oldest = min(page_events)
            if oldest > cursor:
                raise HistoryError("funding pagination made no progress")
            cursor = oldest - 1
        if cursor < start_ms:
            completed = True
        ordered = [events[key] for key in sorted(events)]
        spacing = sorted({b["timestamp_ms"] - a["timestamp_ms"] for a, b in zip(ordered, ordered[1:])})
        return dict(schema_version=1, source="bybit_public_funding_history", read_only=True,
                    api_documentation=API_DOCUMENTATION, api_path=API_PATH, base_url=self.base_url,
                    symbol=symbol, category=category, range_start_ms=start_ms,
                    range_end_exclusive_ms=end_ms, exchange_snapshot_ms=min(snapshots),
                    fetched_at=datetime.now(timezone.utc).isoformat(), pages=pages,
                    pagination_exhausted_for_requested_range=completed,
                    requested_end_observed=min(snapshots) >= end_ms,
                    event_count=len(ordered), observed_spacing_ms=spacing,
                    completeness_note="All public API pages consumed; no funding interval assumed or missing event interpolated.",
                    events=ordered)


class _SupportingPublicClient(BybitHistoryClient):
    def __init__(self, api_path: str, **kwargs: Any):
        if api_path not in {"/v5/market/mark-price-kline", "/v5/market/instruments-info"}:
            raise ValueError("unsupported public endpoint")
        super().__init__(cache_dir=None, **kwargs)
        self.api_path = api_path

    def _http(self, params: dict[str, Any]) -> dict[str, Any]:
        url = self.base_url + self.api_path + "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(url, headers={"User-Agent": "research-funding-readonly/1.0"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))


def fetch_mark_hourly(symbol: str, start_ms: int, end_ms: int) -> dict[str, Any]:
    duration = 3_600_000
    if start_ms % duration or end_ms % duration or end_ms <= start_ms:
        raise ValueError("mark range must be aligned to UTC hours")
    client = _SupportingPublicClient("/v5/market/mark-price-kline")
    cursor = end_ms - 1
    collected: dict[int, dict[str, Any]] = {}
    pages = []
    while cursor >= start_ms:
        params = dict(category="linear", symbol=symbol, interval="60", start=start_ms, end=cursor, limit=1000)
        payload = client._request(params)
        result = payload.get("result", {})
        if result.get("category") != "linear" or result.get("symbol") != symbol:
            raise HistoryError("wrong mark-price response identity")
        rows = result.get("list")
        snapshot = payload.get("time")
        if not isinstance(rows, list) or not isinstance(snapshot, int) or snapshot < end_ms:
            raise HistoryError("mark response does not cover historical endpoint")
        pages.append(dict(request=params, exchange_snapshot_ms=snapshot, response=payload,
                          response_sha256=_hash(payload)))
        if not rows:
            break
        times = []
        for row in rows:
            try:
                opened = int(row[0])
                o, h, low, c = map(float, row[1:5])
            except (ValueError, TypeError, IndexError) as exc:
                raise HistoryError("malformed mark-price row") from exc
            if opened % duration or not start_ms <= opened <= cursor or opened + duration > snapshot:
                raise HistoryError("invalid mark timestamp")
            if not all(math.isfinite(x) and x > 0 for x in (o, h, low, c)) or not low <= min(o, c) <= max(o, c) <= h:
                raise HistoryError("invalid mark OHLC")
            bar = dict(open_time_ms=opened, close_time_ms=opened + duration,
                       open=o, high=h, low=low, close=c)
            if opened in collected and collected[opened] != bar:
                raise HistoryError("conflicting duplicate mark-price bar")
            collected[opened] = bar
            times.append(opened)
        cursor = min(times) - 1
    bars = [collected[key] for key in sorted(collected)]
    if [b["open_time_ms"] for b in bars] != list(range(start_ms, end_ms, duration)):
        raise HistoryError("mark-price hourly coverage is incomplete")
    return dict(schema_version=1, source="bybit_public_mark_price_kline", read_only=True,
                api_documentation="https://bybit-exchange.github.io/docs/v5/market/mark-kline",
                symbol=symbol, category="linear", interval="1h", range_start_ms=start_ms,
                range_end_exclusive_ms=end_ms, bar_count=len(bars), coverage_complete=True,
                exchange_snapshot_ms=min(p["exchange_snapshot_ms"] for p in pages),
                note="Hourly mark open is a funding-notional proxy, not guaranteed exact settlement mark.",
                bars=bars, pages=pages)


def fetch_current_instrument(symbol: str) -> dict[str, Any]:
    client = _SupportingPublicClient("/v5/market/instruments-info")
    params = dict(category="linear", symbol=symbol)
    payload = client._request(params)
    result = payload.get("result", {})
    rows = result.get("list", [])
    if result.get("category") != "linear" or len(rows) != 1 or rows[0].get("symbol") != symbol:
        raise HistoryError("wrong instrument metadata identity")
    instrument = rows[0]
    price_filter = instrument.get("priceFilter", {})
    quantity_filter = instrument.get("lotSizeFilter", {})
    values = {"tick_size": price_filter.get("tickSize"), "qty_step": quantity_filter.get("qtyStep"),
              "min_order_qty": quantity_filter.get("minOrderQty"),
              "min_notional_value": quantity_filter.get("minNotionalValue")}
    for name, value in values.items():
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise HistoryError(f"missing instrument filter: {name}") from exc
        if not math.isfinite(number) or number <= 0:
            raise HistoryError(f"invalid instrument filter: {name}")
    return dict(schema_version=1, source="bybit_public_current_instruments_info", read_only=True,
                api_documentation="https://bybit-exchange.github.io/docs/v5/market/instrument",
                symbol=symbol, category="linear", exchange_snapshot_ms=payload.get("time"),
                historical_metadata=False,
                historical_application_assumption="Current tick/quantity filters assumed unchanged during August and September 2026; historical stability is not verified.",
                filters=values, instrument=instrument, request=params, response=payload,
                response_sha256=_hash(payload))


def join_mark_open_prices(history: dict[str, Any], mark_path: Path) -> dict[str, Any]:
    marks = json.loads(mark_path.read_text(encoding="utf-8"))
    if marks.get("symbol") != history["symbol"] or marks.get("interval") != "1h" or not marks.get("coverage_complete"):
        raise HistoryError("mark source identity/coverage mismatch")
    lookup = {b["open_time_ms"]: b for b in marks["bars"]}
    events = []
    for source in history["events"]:
        event = dict(source)
        timestamp = event["timestamp_ms"]
        if timestamp not in lookup:
            raise HistoryError("funding timestamp is not an available mark hour open")
        if "price" in event:
            event["trade_1m_open_proxy"] = event["price"]
        event.update(price=lookup[timestamp]["open"], price_source="mark_1h_open_proxy",
                     price_observed_at_ms=timestamp, price_is_exact_settlement_mark=False)
        events.append(event)
    return dict(history, events=events, mark_price_source_path=str(mark_path),
                mark_price_source_sha256=hashlib.sha256(mark_path.read_bytes()).hexdigest(),
                price_estimation_note="Actual funding rates multiplied by hourly mark-price open at the funding timestamp; exact settlement mark may differ.")


def join_minute_open_prices(history: dict[str, Any], minute_path: Path) -> dict[str, Any]:
    minutes = json.loads(minute_path.read_text(encoding="utf-8"))
    if minutes.get("symbol") != history["symbol"] or minutes.get("interval") != "1m" or minutes.get("category") != history["category"]:
        raise HistoryError("price source identity mismatch")
    if not minutes.get("coverage_complete"):
        raise HistoryError("incomplete minute price source")
    lookup = {bar["open_time_ms"]: bar for bar in minutes["bars"]}
    events = []
    for source in history["events"]:
        event = dict(source)
        timestamp = event["timestamp_ms"]
        if timestamp not in lookup:
            raise HistoryError("funding timestamp lacks an exact minute open")
        price = lookup[timestamp]["open"]
        if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
            raise HistoryError("invalid minute price")
        event.update(price=price, price_source="trade_1m_open_proxy",
                     price_is_exact_settlement_mark=False)
        events.append(event)
    return dict(history, events=events, price_source_path=str(minute_path),
                price_source_sha256=hashlib.sha256(minute_path.read_bytes()).hexdigest(),
                price_estimation_note="Actual funding rates multiplied by saved trade-price minute open; exact settlement mark price is not provided by this source.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbol")
    parser.add_argument("start_ms", type=int)
    parser.add_argument("end_ms", type=int)
    parser.add_argument("--minute-prices", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--supporting-data-only", action="store_true")
    args = parser.parse_args()
    if args.supporting_data_only:
        mark_path = args.output.with_name(f"{args.symbol}_mark_1h.json")
        instrument_path = args.output.with_name(f"{args.symbol}_instrument.json")
        mark = fetch_mark_hourly(args.symbol, args.start_ms, args.end_ms)
        mark_path.write_text(json.dumps(mark, indent=2) + "\n", encoding="utf-8")
        instrument = fetch_current_instrument(args.symbol)
        instrument_path.write_text(json.dumps(instrument, indent=2) + "\n", encoding="utf-8")
        funding = json.loads(args.output.read_text(encoding="utf-8"))
        funding = join_mark_open_prices(funding, mark_path)
        args.output.write_text(json.dumps(funding, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(dict(symbol=args.symbol, mark_bar_count=mark["bar_count"],
                              funding_event_count=funding["event_count"], filters=instrument["filters"])))
        return
    result = FundingHistoryClient(cache_dir=None).fetch_funding(args.symbol, args.start_ms, args.end_ms)
    if args.minute_prices:
        result = join_minute_open_prices(result, args.minute_prices)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in {"events", "pages"}}, indent=2))


if __name__ == "__main__":
    main()
