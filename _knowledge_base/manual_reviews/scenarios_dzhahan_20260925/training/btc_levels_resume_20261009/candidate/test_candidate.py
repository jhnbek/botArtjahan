"""Focused regression of the isolated fork, never the archived builder."""
from copy import deepcopy
from dataclasses import asdict, replace
from decimal import Decimal
from math import sin
from pathlib import Path
import ast
import importlib
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(OUT.parent))
sys.path.insert(0,str(OUT.parent.parent/'general_chop_minute_audit_20261008'))
from candidate.author_scale import DAY, author_atr_series, piercing
from candidate.engine.level_discovery import Bar, DiscoveryParams
from candidate.engine import level_structure as structure, level_origin_context as origin
from candidate.pn import paranormal_observation, is_paranormal_range
from candidate.snapshot import discover_author_daily_levels
from knowledge_bot.scenario_author_atr import closed_author_atr


def fixture(n=45):
    result=[]
    for i in range(n):
        opening=(i+100)*DAY; o=100+7*sin(i/4); c=100+7*sin((i+1)/4)
        result.append(dict(open_time_ms=opening,close_time_ms=opening+DAY,
            open=o,high=max(o,c)+2,low=min(o,c)-2,close=c))
    return result


def bars(rows):
    return [Bar(r['open_time_ms'],*[r[k] for k in ('open','high','low','close')],0.) for r in rows]


class CandidateTests(unittest.TestCase):
    def test_nested_author_scales_and_subject_exclusion(self):
        rows=fixture(); b=bars(rows)
        expected=[None]*10+[closed_author_atr(rows[i-10:i],rows[i]['open_time_ms'],interval_ms=DAY)['value'] for i in range(10,len(rows))]
        self.assertEqual(author_atr_series(b),expected)
        for name in ('level_structure','level_discovery','level_selection','level_origin_context'):
            m=importlib.import_module('candidate.engine.'+name)
            self.assertEqual(m.atr_series(b,14),expected,name)
        from candidate.engine.scn002_strict_kb_backtest import atr_at
        self.assertEqual([atr_at(b,i,14) for i in range(len(b))],expected)
        changed=deepcopy(b); changed[20].high+=100
        self.assertEqual(atr_at(b,20),atr_at(changed,20))
        self.assertIsNone(atr_at(b,9))

    def test_range_class_small_body_exact_decimal_boundary(self):
        self.assertTrue(is_paranormal_range(118,100,10))
        self.assertFalse(is_paranormal_range(117.999999999,100,10))
        self.assertTrue(is_paranormal_range(1000000000000.018,1000000000000,0.01))
        self.assertFalse(is_paranormal_range(1000000000000.017,1000000000000,0.01))
        rows=[dict(open_time_ms=(i+100)*DAY,open=105.,high=110.,low=100.,close=105.) for i in range(11)]
        rows[-1].update(open=105.,close=105.01,high=118.,low=100.)
        result=paranormal_observation(rows,10,interval_ms=DAY)
        self.assertEqual(result['scale']['value'],10.)
        self.assertTrue(result['confirmed'])
        b=bars(rows)
        self.assertTrue(structure.paranormal_bar(b,10,1000000,1))
        self.assertTrue(structure.paranormal_bar(b,10,0.00001,999))

    def test_PN_prior_warmup_gap_and_future_do_not_backfill(self):
        rows=fixture(15)
        self.assertIsNone(paranormal_observation(rows,9,interval_ms=DAY)['confirmed'])
        a=paranormal_observation(rows,10,interval_ms=DAY)
        changed=deepcopy(rows); changed[10]['high']+=10000
        self.assertEqual(a['scale'],paranormal_observation(changed,10,interval_ms=DAY)['scale'])
        changed=deepcopy(rows); changed[3]['open_time_ms']-=DAY
        self.assertIsNone(paranormal_observation(changed,10,interval_ms=DAY)['confirmed'])
        changed=deepcopy(rows); changed[11]={'open_time_ms':rows[11]['open_time_ms'],'high':'future'}
        self.assertEqual(a,paranormal_observation(changed,10,interval_ms=DAY))

    def test_retired_body_and_custom_class_threshold_rejected(self):
        from candidate.engine.detector_prototype import is_paranormal_body
        from candidate.engine.scn002_strict_kb_backtest import Params, backtest_symbol
        with self.assertRaises(ValueError): is_paranormal_body(100,116,10)
        # This is an offline compatibility function; no orders/network are used.
        import inspect
        args={k: [] for k in inspect.signature(backtest_symbol).parameters if k not in ('p','symbol')}
        with self.assertRaisesRegex(ValueError,'PN_class_fixed'):
            backtest_symbol(symbol='TEST',p=replace(Params(),paranormal_atr_mult=2.),**args)

    def test_price_piercing_mirror_boundary_and_no_ATR_luft(self):
        for side,sign,kind in [('long',1,'H'),('short',-1,'L')]:
            for fraction,expected in [(.00026,False),(.0003,True),(.00039,True)]:
                value=100*(1+sign*fraction)
                self.assertEqual(piercing(100,value,side),expected)
                b=[Bar((100+i)*DAY,99 if sign==1 else 101,value if sign==1 else 102,
                    98 if sign==1 else value,99 if sign==1 else 101,0) for i in range(2)]
                self.assertEqual(structure.wick_is_piercing(b,1,100,kind,10000,structure.StructureParams(),[10000]*2),expected)
                records=origin.prior_origin_false_breakouts(b,[dict(index=0,kind=kind,price=100,
                    known_index=0,atr=10000,time='t',two_bar_earliest_index=5)],structure.StructureParams(),[10000]*2)[1]
                self.assertEqual(bool(records),expected)

    def test_future_poison_and_prefix_closed_boundary(self):
        rows=fixture(); cutoff=rows[-1]['close_time_ms']
        a=discover_author_daily_levels(rows,cutoff)
        future=dict(open_time_ms=cutoff,open='unobserved',high=None,low=-999,close=float('nan'))
        self.assertEqual(a,discover_author_daily_levels(rows+[future],cutoff))
        self.assertEqual(discover_author_daily_levels(rows[:-1],cutoff-1),
                         discover_author_daily_levels(rows,cutoff-1))
        self.assertFalse(a['active_model_connected'])

    def test_invalid_observed_rejected(self):
        for key,value in [('open',float('nan')),('high',1.)]:
            rows=fixture(); rows[-1][key]=value
            with self.assertRaises(ValueError): discover_author_daily_levels(rows,rows[-1]['close_time_ms'])
        rows=fixture(); del rows[20]
        with self.assertRaises(ValueError): discover_author_daily_levels(rows,rows[-1]['close_time_ms'])

    def test_LP_not_structural_contact_or_future_two_bar_confirmation(self):
        b=bars(fixture(25)); b[-2]=Bar(b[-2].open_time,99,100.04,98,99,0)
        b[-1]=Bar(b[-1].open_time,99,101,98,100.5,0)
        events=structure.level_events(b,100)
        lp=[e for e in events if e['index']==len(b)-2 and e['kind']=='H']
        self.assertTrue(lp); self.assertFalse(lp[0]['confirms_level']); self.assertTrue(lp[0]['entry_context_only'])
        self.assertFalse(any(e['index']==len(b)-1 and e['role']=='false_breakout_two_bar' for e in events))

    def test_all_defaults_unchanged_except_authorized_PN_class(self):
        for name,cls in [('level_discovery','DiscoveryParams'),('level_structure','StructureParams'),('scn002_strict_kb_backtest','Params')]:
            old=asdict(getattr(importlib.import_module('autonomous_candidate.author_engine.'+name),cls)())
            new=asdict(getattr(importlib.import_module('candidate.engine.'+name),cls)())
            if name=='scn002_strict_kb_backtest':
                self.assertEqual(old.pop('paranormal_atr_mult'),1.6)
                self.assertEqual(new.pop('paranormal_atr_mult'),1.8)
            self.assertEqual(old,new,name)
        self.assertEqual(DiscoveryParams().min_level_distance_fraction,.015)
        self.assertEqual(DiscoveryParams().nearest_window_atr,3.)

    def test_package_local_imports(self):
        names={p.stem for p in (OUT/'engine').glob('*.py')}
        for p in (OUT/'engine').glob('*.py'):
            for node in ast.walk(ast.parse(p.read_text('utf-8'))):
                if isinstance(node,ast.ImportFrom) and node.module in names:
                    self.assertGreater(node.level,0,(p.name,node.lineno))


if __name__=='__main__': unittest.main(verbosity=2)
