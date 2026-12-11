"""Regression checks for the corroborated ordinary departure and spacing decision."""
import unittest
from importlib import import_module
from types import SimpleNamespace
from candidate_validation import candidate, market_input

class DepartureChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        candidate()
        cls.module=import_module('closed_departure_candidate.engine.corroborated_departure')
        cls.discovery=import_module('closed_departure_candidate.engine.level_discovery')
        cls.params=cls.discovery.DiscoveryParams()

    def fixture(self,key,start=None):
        raw=market_input(key)[0][-365:]
        if start:
            raw=[r for r in raw if r['open_time'][:10]>=start]
        bars=[self.discovery.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0) for r in raw]
        return raw,bars

    def test_completed_LDO_departure_precedes_PN_origin(self):
        raw,bars=self.fixture('LDOUSDT_2026-06-07')
        i=next(i for i,r in enumerate(raw) if r['open_time'][:10]=='2026-06-02')
        atr=self.discovery.author_atr_series(bars)[i]
        proof=self.module.prior_departure_at_origin(bars,i,'H',.3331,atr,self.params)
        self.assertEqual(raw[proof['prior_index']]['open_time'][:10],'2026-02-19')
        self.assertEqual(raw[proof['prior_departure_known_index']]['close_time'][:10],'2026-02-24')
        self.assertEqual(proof,self.module.prior_departure_at_origin(bars[:i+1],i,'H',.3331,atr,self.params))
        self.assertLess(proof['prior_departure_known_index'],i-1)

    def test_prior_contacts_on_BTC_do_not_prove_a_previous_departure(self):
        raw,bars=self.fixture('BTCUSDT_2025-12-04')
        i=next(i for i,r in enumerate(raw) if r['open_time'][:10]=='2025-12-02')
        atr=self.discovery.author_atr_series(bars)[i]
        self.assertIsNone(self.module.prior_departure_at_origin(bars,i,'L',86148.4,atr,self.params))

    def test_earlier_reaction_is_required_and_short_or_long_is_symmetric(self):
        raw,bars=self.fixture('LDOUSDT_2026-06-04','2026-02-01')
        i=len(raw)-2
        self.assertEqual(raw[i]['open_time'][:10],'2026-06-02')
        price=.3331
        atr=self.discovery.author_atr_series(bars)[i]
        direct=self.module.prior_departure_at_origin(bars,i,'H',price,atr,self.params)
        self.assertIsNotNone(direct)
        mirrored=[self.discovery.Bar(b.open_time,2*price-b.open,2*price-b.low,2*price-b.high,2*price-b.close,0) for b in bars]
        self.assertTrue(all(b.low>0 for b in mirrored))
        opposite=self.module.prior_departure_at_origin(mirrored,i,'L',price,self.discovery.author_atr_series(mirrored)[i],self.params)
        self.assertIsNotNone(opposite)
        self.assertEqual(direct['prior_index'],opposite['prior_index'])
        cut=next(i for i,r in enumerate(raw) if r['open_time'][:10]=='2026-05-01')
        truncated=bars[cut:]
        self.assertIsNone(self.module.prior_departure_at_origin(truncated,i-cut,'H',price,
            self.discovery.author_atr_series(truncated)[i-cut],self.params))

    def test_one_ATR_boundary_and_multiple_surviving_neighbors(self):
        a,b,c=[SimpleNamespace(price=p) for p in (100.,101.,99.5)]
        def prefer(p,other):
            return dict(preferred_price=p,other_price=other,known_index=10)
        comparer=SimpleNamespace(preference=prefer)
        def records():
            return {p:dict(decision='rejected' if p==100. else 'kept',reasons=[],neighbor_ATR_postfilter={},
                corroborated_origin_departure=({'index':5} if p==100. else None)) for p in (100.,101.,99.5)}
        fn=self.module.resolve_single_spacing_conflict
        self.assertEqual(fn([a,b],[b],records(),1.0,comparer),[b])
        self.assertEqual(fn([a,b,c],[b,c],records(),2.0,comparer),[b,c])
        rows=records()
        self.assertEqual(fn([a,b],[b],rows,1.1,comparer),[a])
        self.assertEqual(rows[101.]['stronger_price'],100.)
        self.assertEqual(rows[101.]['neighbor_ATR_postfilter']['decision'],'rejected')
        self.assertEqual(rows[100.]['decision'],'kept')
        self.assertEqual(rows[100.]['neighbor_ATR_postfilter']['decision'],'kept')

if __name__=='__main__':
    unittest.main()
