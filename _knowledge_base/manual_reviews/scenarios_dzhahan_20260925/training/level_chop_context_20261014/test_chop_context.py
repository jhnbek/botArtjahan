from pathlib import Path
import json
import sys
import unittest

D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(D),str(R)]
from chop_context import spans_level, separated_prebar, qualifying_two_bar_return
from candidate.engine.scn002_strict_kb_backtest import Bar
from candidate.engine.level_structure import StructureParams, level_events
from candidate.engine.level_discovery import _two_bar_rejection
from candidate.engine.level_origin_context import prior_origin_false_breakouts
from historical_protection import historical_false_breakouts, DAY

def bars(rows, mirror=False):
    if mirror:rows=[(200-o,200-l,200-h,200-c) for o,h,l,c in rows]
    return [Bar(i*DAY,*row,0) for i,row in enumerate(rows)]

class ContextTests(unittest.TestCase):
    def test_missing_prebar_does_not_prove_LP(self):
        b=bars([(98,102,97,101),(101,102,98,99)])
        self.assertFalse(separated_prebar(b,0,100))
        self.assertFalse(qualifying_two_bar_return(b,0,100,True))
        self.assertFalse(any(e['role'].startswith('false_breakout') for e in level_events(b,100,atrs=[2]*2)))

    def test_touch_and_author_luft_are_not_crossing(self):
        for mirror in [False,True]:
            for tip in [100,100.026]:
                b=bars([(98,tip,97,99)],mirror)
                self.assertFalse(spans_level(b[0],100))

    def test_confirmed_piercing_is_crossing(self):
        for mirror in [False,True]:
            for tip in [100.03,100.039,101]:
                self.assertTrue(spans_level(bars([(98,tip,97,99)],mirror)[0],100))

    def test_body_crossing_mixed_colors_block_LP2(self):
        for mirror in [False,True]:
            b=bars([(98,99,97,98),(98,101,97,100.5),(99,102,98,101),(101,102,98,99)],mirror)
            self.assertFalse(qualifying_two_bar_return(b,2,100,not mirror))
            self.assertFalse(_two_bar_rejection(b,2,100,not mirror,len(b)))

    def test_clean_LP2_remains_in_both_directions(self):
        for mirror in [False,True]:
            b=bars([(98,99,97,98),(98,102,97,101),(101,102,98,99)],mirror)
            self.assertTrue(qualifying_two_bar_return(b,1,100,not mirror))
            self.assertEqual(_two_bar_rejection(b,1,100,not mirror,len(b))['return_index'],2)
            e=[e for e in level_events(b,100,atrs=[2]*3) if e['role']=='false_breakout_two_bar']
            self.assertEqual(len(e),1);self.assertEqual(e[0]['known_index'],2)

    def test_future_return_cannot_complete_LP2(self):
        b=bars([(98,99,97,98),(98,102,97,101),(101,102,98,99)])
        self.assertFalse(qualifying_two_bar_return(b,1,100,True,2))
        self.assertFalse(_two_bar_rejection(b,1,100,True,2))

    def test_one_non_crossing_bar_separates_new_attempt(self):
        b=bars([(98,101,97,99),(98,101,97,99),(98,99,97,98),(98,102,97,101),(101,102,98,99)])
        self.assertTrue(qualifying_two_bar_return(b,3,100,True))
        self.assertTrue(any(e['index']==3 and e['role']=='false_breakout_two_bar' for e in level_events(b,100,atrs=[2]*len(b))))

    def test_clean_LP1_remains_in_both_directions(self):
        for mirror in [False,True]:
            b=bars([(98,99,97,98),(98,101,97,99)],mirror)
            self.assertTrue(any(e['index']==1 and e['role']=='false_breakout' for e in level_events(b,100,atrs=[2]*2)))

    def test_LP1_after_crossing_is_chop(self):
        for mirror in [False,True]:
            b=bars([(98,99,97,98),(98,101,97,99),(98,101,97,99)],mirror)
            e=[e for e in level_events(b,100,atrs=[2]*3) if e['index']==2]
            self.assertTrue(any(e['role']=='chop' for e in e))
            self.assertFalse(any(e['role'].startswith('false_breakout') for e in e))

    def test_ordinary_contacts_not_relabelled_chop(self):
        for mirror in [False,True]:
            for tip in [100,100.026]:
                b=bars([(98,99,97,98),(98,tip,97,99),(98,tip,97,99)],mirror)
                e=level_events(b,100,atrs=[2]*3)
                self.assertFalse(any(e['role']=='chop' for e in e))
                self.assertTrue(any(e['confirms_level'] for e in e))

    def test_historical_and_legacy_context_agree_on_blocked_LP2(self):
        for mirror in [False,True]:
            b=bars([(98,100,97,99),(98,99,97,98),(98,101,97,99),(98,101,97,99),(99,102,98,101),(101,102,98,99)],mirror)
            kind='L' if mirror else 'H'
            origin=dict(index=0,known_index=1,kind=kind,price=100,atr=2,time='1970-01-01',confirmation_index=1)
            for events in [historical_false_breakouts(b,[origin])[1],prior_origin_false_breakouts(b,[origin],StructureParams(),[2]*len(b))[1]]:
                self.assertFalse(any(e['role']=='false_breakout_two_bar' and e['index']==4 for e in events))
                self.assertTrue(any(e['role']=='chop' and e['index']==4 for e in events))

    def test_actual_BTC_June30_is_chop_and_June25_is_anchor(self):
        source=D.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
        raw=json.loads(source.read_text('utf8'))['bars'][:-1]
        b=[Bar(x['open_time_ms'],*[x[k] for k in ['open','high','low','close']],0) for x in raw]
        ix={x['open_time'][:10]:i for i,x in enumerate(raw)}
        parent=dict(index=ix['2026-06-05'],known_index=ix['2026-06-26'],kind='L',price=59081.4)
        self.assertEqual(b[ix['2026-06-25']].low,58042.6)
        self.assertGreater(b[ix['2026-06-30']].low,58042.6)
        for day in ['2026-06-28','2026-06-29']:self.assertTrue(spans_level(b[ix[day]],59081.4))
        constraints,events=historical_false_breakouts(b,[parent])
        j=ix['2026-06-30'];atj=[e for e in events if e['index']==j]
        self.assertTrue(any(e['role']=='chop' for e in atj))
        self.assertFalse(any(e['role'].startswith('false_breakout') for e in atj))
        cutoff=b[j].open_time+DAY
        closed=historical_false_breakouts(b[:j+1],[parent],as_of_ms=cutoff)
        poisoned=[*b[:j+1],Bar(cutoff,float('nan'),0,0,0,0)]
        self.assertEqual(closed,historical_false_breakouts(poisoned,[parent],as_of_ms=cutoff))

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContextTests))
    (D/'context_tests.json').write_text(json.dumps(dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),passed=result.wasSuccessful()),indent=2)+'\n','utf8')
    raise SystemExit(not result.wasSuccessful())
