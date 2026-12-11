"""Prevent reversal of the reviewed BTC lows or a one-sided transfer to daily highs."""
from functools import lru_cache
import unittest

from candidate_validation import market_input
from combined_daily_validation import algorithm
from dated_turn_transfer import engine, prior_close_check


@lru_cache(maxsize=2)
def daily_candidates(key):
    discovery=engine(algorithm('confirmed_returns')[0],'level_discovery')
    raw=market_input(key)[0][-365:]
    bars=[discovery.Bar(row['open_time_ms'],row['open'],row['high'],row['low'],row['close'],0) for row in raw]
    params=discovery.DiscoveryParams(working_selection=True)
    by_day={(raw[i]['open_time'][:10],side):dict(w,index=i,kind=side)
            for (i,side),w in discovery.inflection_anchors(bars,params).items()
            if w.get('status')=='confirmed' and 'current_leg_reaction' in w}
    return discovery,bars,params.pivot_wing,by_day


class DatedSwingRoleTests(unittest.TestCase):
    def assert_role(self, key, day, side, quote, earlier_close, current_close, accepted):
        discovery,bars,wing,by_day=daily_candidates(key)
        witness=by_day[day,side]
        self.assertEqual(witness['price'],quote)
        known=witness['confirmation_index']+1
        check=prior_close_check(bars,witness,discovery,wing)
        self.assertEqual(check,prior_close_check(bars[:known],witness,discovery,wing))
        self.assertEqual((check['reference_close'],check['close'],check['passes']),
                         (earlier_close,current_close,accepted))

    def test_BTC_august_lows(self):
        self.assert_role('BTCUSDT_2025-11-28','2025-08-02','L',111950.,108881.9,112518.,False)
        self.assert_role('BTCUSDT_2025-11-28','2025-08-29','L',107432.6,114147.1,108355.3,True)

    def test_AAVE_highs_in_both_directions(self):
        self.assert_role('AAVEUSDT_2026-01-25','2025-08-13','H',335.69,303.66,332.22,True)
        self.assert_role('AAVEUSDT_2026-01-25','2026-01-14','H',180.23,196.8,178.34,False)
