"""Regression checks for the availability clock and independent same-price visits on real D1 bars."""
from functools import lru_cache
import unittest
from all_wick_scope import modules
from candidate_validation import market_input
from repeated_exact_wicks import corroboration
from repeated_mirror_departures import repeated_mirror_proof


@lru_cache(maxsize=12)
def period(market,day):
    discovery,g,mirror,*_=modules()
    raw=market_input(market+"_"+day)[0][-365:]
    bars=[discovery.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    ds=discovery.DiscoveryParams()
    policy=mirror.own_geometry_params(discovery.structure_params(ds))
    return raw,bars,g.atr_series(bars,ds.atr_period),ds,policy,g,discovery


def probe(market,day,origin,side,price,method):
    raw,bars,atrs,ds,policy,g,d=period(market,day)
    i=next(i for i,row in enumerate(raw) if row["open_time"][:10]==origin)
    profile=g.level_profile(bars,price,i,side,policy,atrs)
    proof=(corroboration(bars,profile,policy,g,atrs) if method=="exact"
           else repeated_mirror_proof(bars,profile,ds,g,d))
    return (raw[proof["known_index"]]["close_time"][:10],proof,profile) if proof else (None,None,profile)


class DatedEvidenceTests(unittest.TestCase):
    def test_exact_resistance_waits_for_second_departure(self):
        def at(day):return probe("WLDUSDT",day,"2024-08-01","H",2.145,"exact")[0]
        self.assertIsNone(at("2024-09-26"))
        self.assertIsNone(at("2024-10-01"))
        self.assertEqual(at("2024-10-02"),"2024-10-02")
        self.assertEqual(at("2024-10-30"),"2024-10-02")

    def test_same_wicks_at_support_do_not_predate_later_mirror(self):
        day,proof,profile=probe("WLDUSDT","2024-10-30","2024-02-12","L",2.46,"exact")
        later_turn=proof["exact_separate_stops"][-1]["ordinary_end"]
        self.assertGreater(max(profile["mirror_pair"]),later_turn)
        self.assertGreaterEqual(proof["known_index"],max(profile["mirror_pair"]))
        self.assertTrue(all(v["kind"]=="L" for v in proof["exact_separate_stops"]))

    def test_nearby_price_cannot_borrow_repeated_exact_stops(self):
        self.assertIsNone(probe("WLDUSDT","2024-10-30","2024-07-23","L",2.148,"exact")[1])
        self.assertIsNone(probe("WLDUSDT","2024-10-30","2024-07-26","H",2.457,"exact")[1])

    def test_ADA_later_bounce_is_available_only_after_close(self):
        def at(day):return probe("ADAUSDT",day,"2026-01-31","L",.2681,"mirror")
        self.assertIsNone(at("2026-02-19")[1])
        self.assertIsNone(at("2026-03-16")[1])
        self.assertEqual(at("2026-03-17")[0],"2026-03-17")
        self.assertEqual(at("2026-04-19")[0],"2026-03-17")


if __name__=="__main__":
    unittest.main()
