import json
from pathlib import Path
import tempfile
import unittest

from knowledge_bot.research_funding_history import FundingHistoryClient, join_minute_open_prices, join_mark_open_prices
from knowledge_bot.scenario_bybit_history import HistoryError


class FundingHistoryTests(unittest.TestCase):
    def client(self, pages):
        self.params = []
        def transport(params):
            self.params.append(params)
            rows = pages.pop(0)
            return {"retCode": 0, "time": 1000000, "result": {"category": "linear", "list": rows}}
        return FundingHistoryClient(cache_dir=None, transport=transport, sleep=lambda _: None,
                                    min_request_interval=0)

    def row(self, timestamp, rate="0.0001", symbol="BTCUSDT"):
        return {"symbol": symbol, "fundingRateTimestamp": str(timestamp), "fundingRate": rate}

    def test_pages_consumed_after_short_page_zero_and_negative_rates_valid(self):
        client = self.client([[self.row(180000, "0"), self.row(120000, "-0.001")],
                              [self.row(60000)], []])
        result = client.fetch_funding("BTCUSDT", 0, 240000)
        self.assertEqual([r["timestamp_ms"] for r in result["events"]], [60000, 120000, 180000])
        self.assertEqual(self.params[1]["endTime"], 119999)
        self.assertEqual(self.params[2]["endTime"], 59999)
        self.assertTrue(result["pagination_exhausted_for_requested_range"])
        self.assertEqual(result["events"][-1]["funding_rate"], 0)

    def test_wrong_symbol_future_event_and_nan_rejected(self):
        for row in [self.row(60000, symbol="ETHUSDT"), self.row(240000), self.row(60000, "nan")]:
            with self.subTest(row=row), self.assertRaises(HistoryError):
                self.client([[row]]).fetch_funding("BTCUSDT", 0, 240000)

    def test_snapshot_before_end_never_claims_requested_end_observed(self):
        result = self.client([[]]).fetch_funding("BTCUSDT", 0, 2000000)
        self.assertFalse(result["requested_end_observed"])
        self.assertEqual(result["event_count"], 0)

    def test_price_join_explicit_proxy_and_missing_timestamp_rejected(self):
        history = self.client([[self.row(60000)], []]).fetch_funding("BTCUSDT", 0, 240000)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "minutes.json"
            data = {"symbol": "BTCUSDT", "interval": "1m", "category": "linear",
                    "coverage_complete": True, "bars": [{"open_time_ms": 60000, "open": 100}]}
            path.write_text(json.dumps(data))
            result = join_minute_open_prices(history, path)
            self.assertEqual(result["events"][0]["price"], 100)
            self.assertFalse(result["events"][0]["price_is_exact_settlement_mark"])
            data["bars"] = []
            path.write_text(json.dumps(data))
            with self.assertRaises(HistoryError):
                join_minute_open_prices(history, path)

    def test_mark_open_proxy_keeps_trade_comparison_and_requires_exact_hour(self):
        history = {"symbol": "BTCUSDT", "events": [{"timestamp_ms": 0, "funding_rate": .0001, "price": 101}]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mark.json"
            data = {"symbol": "BTCUSDT", "interval": "1h", "coverage_complete": True,
                    "bars": [{"open_time_ms": 0, "open": 100}]}
            path.write_text(json.dumps(data))
            result = join_mark_open_prices(history, path)
            event = result["events"][0]
            self.assertEqual(event["price"], 100)
            self.assertEqual(event["trade_1m_open_proxy"], 101)
            self.assertEqual(event["price_observed_at_ms"], 0)
            self.assertFalse(event["price_is_exact_settlement_mark"])
            history["events"][0]["timestamp_ms"] = 60000
            with self.assertRaises(HistoryError):
                join_mark_open_prices(history, path)


if __name__ == "__main__":
    unittest.main()
