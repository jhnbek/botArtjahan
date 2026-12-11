from copy import deepcopy
from dataclasses import asdict
from math import sin
from pathlib import Path
import ast
import importlib
import sys
import unittest

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(OUT.parent))
from autonomous_candidate.author_scale import DAY,author_atr_series,piercing
from autonomous_candidate.author_engine.level_discovery import Bar,DiscoveryParams,structure_params
from autonomous_candidate.author_engine import level_structure as structure
from autonomous_candidate.author_engine import level_origin_context as origin
from autonomous_candidate.author_engine.detector_prototype import is_paranormal_body
from autonomous_candidate.snapshot import discover_author_daily_levels
from knowledge_bot.scenario_author_atr import closed_author_atr


def fixture(n=45):
    rows=[]
    for i in range(n):
        opening=(i+100)*DAY;op=100+7*sin(i/4);cl=100+7*sin((i+1)/4)
        rows.append(dict(open_time_ms=opening,close_time_ms=opening+DAY,
            open=op,high=max(op,cl)+2,low=min(op,cl)-2,close=cl))
    return rows


class CandidateTests(unittest.TestCase):
    def test_all_nested_scale_routes_are_author_and_exact_prior(self):
        rows=fixture();bars=[Bar(r['open_time_ms'],*[r[k] for k in ('open','high','low','close')],0.) for r in rows]
        expected=[None]*10+[closed_author_atr(rows[i-10:i],rows[i]['open_time_ms'],interval_ms=DAY)['value'] for i in range(10,len(rows))]
        self.assertEqual(author_atr_series(bars),expected)
        self.assertEqual(structure.atr_series(bars,14),expected)
        for module in ('level_discovery','level_selection','level_origin_context'):
            m=importlib.import_module('autonomous_candidate.author_engine.'+module)
            self.assertEqual(m.atr_series(bars,14),expected)
        from autonomous_candidate.author_engine.scn002_strict_kb_backtest import atr_at
        self.assertEqual([atr_at(bars,i,14) for i in range(len(bars))],expected)
        changed=deepcopy(bars);changed[20].high+=100
        self.assertEqual(atr_at(bars,20),atr_at(changed,20))
        self.assertIsNone(atr_at(bars,9))

    def test_mirror_exact_boundary_and_prior_origin_no_old_ATR_depth_gate(self):
        for side,sign,kind in [('long',1,'H'),('short',-1,'L')]:
            for fraction,expected in [(.00026,False),(.0003,True),(.00039,True)]:
                value=100*(1+sign*fraction)
                self.assertEqual(piercing(100,value,side),expected)
                bars=[Bar((100+i)*DAY,99 if sign==1 else 101,
                    value if sign==1 else 102,98 if sign==1 else value,
                    99 if sign==1 else 101,0) for i in range(2)]
                self.assertEqual(structure.wick_is_piercing(bars,1,100,kind,10000,structure.StructureParams(),[10000]*2),expected)
                records=origin.prior_origin_false_breakouts(bars,[dict(index=0,kind=kind,
                    price=100,known_index=0,atr=10000,time='t',two_bar_earliest_index=5)],structure.StructureParams(),[10000]*2)[1]
                self.assertEqual(bool(records),expected)

    def test_future_OHLC_poison_and_exact_closed_cutoff_same_snapshot(self):
        rows=fixture();cutoff=rows[-1]['close_time_ms']
        a=discover_author_daily_levels(rows,cutoff)
        future=dict(open_time_ms=cutoff,open='unobserved',high=None,low=-999,close=float('nan'))
        self.assertEqual(a,discover_author_daily_levels(rows+[future],cutoff))
        b=discover_author_daily_levels(rows,cutoff-1)
        self.assertEqual(b['closed_D1_count'],len(rows)-1)
        self.assertLess(b['last_closed_D1_open'],rows[-1]['open_time_ms'])
        self.assertFalse(a['active_model_connected'])

    def test_LP_never_contact_and_two_bar_event_not_before_return(self):
        rows=fixture(25);bars=[Bar(r['open_time_ms'],*[r[k] for k in ('open','high','low','close')],0.) for r in rows]
        bars[-2]=Bar(bars[-2].open_time,99,100.04,98,99,0)
        bars[-1]=Bar(bars[-1].open_time,99,101,98,100.5,0)
        events=structure.level_events(bars,100)
        lp=[e for e in events if e['index']==len(bars)-2 and e['kind']=='H']
        self.assertTrue(lp);self.assertFalse(lp[0]['confirms_level'])
        self.assertTrue(lp[0]['entry_context_only'])
        self.assertFalse(any(e['index']==len(bars)-1 and e['role']=='false_breakout_two_bar' for e in events))

    def test_confirmed_author_thresholds_and_defaults_not_retuned(self):
        self.assertTrue(is_paranormal_body(100,116,10))
        self.assertFalse(is_paranormal_body(100,115.999,10))
        from autonomous_candidate.historical_engine.level_discovery import DiscoveryParams as Old
        self.assertEqual(asdict(DiscoveryParams()),asdict(Old()))
        self.assertEqual(DiscoveryParams().min_level_distance_fraction,.015)

    def test_nested_imports_are_package_local_not_active_absolute_modules(self):
        names={p.stem for p in (OUT/'author_engine').glob('*.py')}
        for p in (OUT/'author_engine').glob('*.py'):
            for node in ast.walk(ast.parse(p.read_text('utf-8'))):
                if isinstance(node,ast.ImportFrom) and node.module in names:
                    self.assertGreater(node.level,0,(p.name,node.lineno))


if __name__=='__main__':unittest.main(verbosity=2)
