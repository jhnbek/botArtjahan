"""Regression coverage for the dated PN retest, in both real market directions."""
import unittest
from copy import deepcopy
from candidate_validation import market_input
from d1_review import geometry, discovery, OWN
from preexisting_retest import retest_preference


def sample(key, earlier, reversal, first, later):
    raw=market_input(key)[0][-365:]
    bars=[discovery.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0) for b in raw]
    date={b['open_time'][:10]:idx for idx,b in enumerate(raw)}
    atrs=geometry.atr_series(bars,discovery.DiscoveryParams().atr_period)
    profile={p:dict(bsu_index=date[d],events=geometry.level_events(bars,p,OWN,atrs))
             for p,d in [(earlier,first),(reversal,later)]}
    return bars,profile,atrs


class RetestChecks(unittest.TestCase):
    def proof(self,bars,profile,atrs,a,b):
        return retest_preference(bars,profile,a,b,OWN,atrs,geometry)

    def test_existing_support_and_next_day_reversal(self):
        a,b=.003952,.003984
        bars,profiles,atrs=sample('1000PEPEUSDT_2026-05-14',a,b,'2025-11-21','2025-12-02')
        result=self.proof(bars,profiles,atrs,a,b)
        self.assertEqual(result['side'],'L')
        self.assertLess(result['first_departure_known_index'],result['PN_retest_index'])
        self.assertEqual(result['PN_retest_index']+1,result['reversal_index'])
        self.assertEqual(result['retest_known_index'],result['reversal_index'])
        self.assertIsNone(self.proof(bars,profiles,atrs,b,a))
        last=result['reversal_index']
        self.assertIsNone(self.proof(bars[:last],profiles,atrs[:last],a,b))
        closed={p:dict(bsu_index=pf['bsu_index'],events=geometry.level_events(bars[:last+1],p,OWN,atrs[:last+1]))
                for p,pf in profiles.items()}
        early=self.proof(bars[:last+1],closed,atrs[:last+1],a,b)
        self.assertEqual(early['retest_known_index'],last)
        self.assertEqual(early['comparison_known_index'],last)

    def test_real_resistance_is_symmetric(self):
        a,b=.638,.6366
        bars,profiles,atrs=sample('XRPUSDT_2025-01-14',a,b,'2024-03-28','2024-07-18')
        result=self.proof(bars,profiles,atrs,a,b)
        self.assertEqual(result['side'],'H')
        self.assertEqual((len(result['preferred_intervals']),len(result['other_intervals'])),(3,1))
        self.assertIsNone(self.proof(bars,profiles,atrs,b,a))

    def test_ordinary_next_bar_or_unestablished_origin_cannot_replace_neighbor(self):
        a,b=.003952,.003984
        bars,profiles,atrs=sample('1000PEPEUSDT_2026-05-14',a,b,'2025-11-21','2025-12-02')
        j=profiles[b]['bsu_index']
        changed=bars.copy()
        p=bars[j]
        changed[j]=discovery.Bar(p.open_time,p.open,p.high,p.low,p.open,0)
        self.assertIsNone(self.proof(changed,profiles,atrs,a,b))
        wrong={**profiles,a:{**profiles[a],'bsu_index':j-1}}
        self.assertIsNone(self.proof(bars,wrong,atrs,a,b))


if __name__=='__main__':
    unittest.main()
