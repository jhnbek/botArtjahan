"""Targeted percentage-floor, symbol/D1 scope and API forwarding checks."""
from copy import deepcopy
import importlib
import importlib.util
from itertools import permutations
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists())
T = HERE.parent
sys.path[:0] = [str(ROOT),str(T/'level_chop_context_20261014'),str(T/'level_causal_lineage_20261014')]
PACKAGE = '_btc_spacing_test_candidate'
spec = importlib.util.spec_from_file_location(PACKAGE,HERE/'candidate/__init__.py',submodule_search_locations=[str(HERE/'candidate')])
package = importlib.util.module_from_spec(spec);sys.modules[PACKAGE]=package;spec.loader.exec_module(package)
helper = importlib.import_module(PACKAGE+'.engine.btc_spacing')
snapshot = importlib.import_module(PACKAGE+'.snapshot')
discovery = importlib.import_module(PACKAGE+'.engine.level_discovery')
pn = importlib.import_module(PACKAGE+'.engine.historical_PN_context')

def fixtures(items):
    levels=[SimpleNamespace(price=p,bsu_index=i,bsu_time=str(i)) for p,s,i in items]
    records={p:dict(price=p,strength_score=s,decision='kept',reasons=[]) for p,s,i in items}
    return levels,records

class SpacingTests(unittest.TestCase):
    def apply(self,items,**kwargs):
        levels,records=fixtures(items)
        return helper.prune_btc_working_spacing(levels,records,symbol=kwargs.pop('symbol','BTCUSDT'),interval=kwargs.pop('interval','1d')),records

    def test_equality_and_below_boundary(self):
        kept,_=self.apply([(100.,2,0),(103.5,1,1)])
        self.assertEqual({x.price for x in kept},{100.,103.5})
        kept,_=self.apply([(100.,2,0),(103.4999,1,1)])
        self.assertEqual([x.price for x in kept],[100.])

    def test_scope_preserves_other_symbols_and_timeframes(self):
        items=[(100.,2,0),(102.,1,1)]
        for symbol,interval in [('ETHUSDT','1d'),(None,'1d'),('BTCDOMUSDT','1d'),('BTCUSDT','1w'),('BTCUSDT','1h'),('BTCUSDT',None)]:
            with self.subTest(symbol=symbol,interval=interval):
                original,records=fixtures(items);before=deepcopy(records)
                kept=helper.prune_btc_working_spacing(original,records,symbol=symbol,interval=interval)
                self.assertEqual(kept,original);self.assertEqual(records,before)
        for symbol in ['BTCUSDT','BTC','btc/usdt','BTC-USD','BTCUSDC']:
            kept,_=self.apply(items,symbol=symbol)
            self.assertEqual([x.price for x in kept],[100.])

    def test_order_independent_strength_choice_survivor_order(self):
        items=[(100.,5,2),(102.,10,3),(110.,3,4)]
        for ordering in permutations(items):
            kept,_=self.apply(ordering)
            self.assertEqual({x.price for x in kept},{102.,110.})
            self.assertEqual([x.price for x in kept],[p for p,_,_ in ordering if p in {102.,110.}])

    def test_equal_strength_explicit_tie_not_stronger(self):
        kept,records=self.apply([(102.,5,2),(100.,5,1)])
        self.assertEqual([x.price for x in kept],[100.])
        detail=records[102.]['BTC_working_spacing']
        self.assertEqual(detail['comparison'],'equal_strength_tie_break')
        self.assertFalse(detail['winner_is_strictly_stronger'])
        self.assertIsNone(records[102.]['stronger_price'])

    def test_removed_neighbor_cannot_suppress_or_resurrect(self):
        kept,records=self.apply([(100.,30,1),(102.,20,2),(105.,10,3)])
        self.assertEqual({x.price for x in kept},{100.,105.})
        # A stronger raw level is not passed to this final subset filter.
        original,records=fixtures([(100.,10,1),(104.,9,2)])
        records[102.]=dict(price=102.,strength_score=99,decision='rejected',reasons=['old_rejection'])
        frozen=deepcopy(records[102.])
        kept=helper.prune_btc_working_spacing(original,records,symbol='BTCUSDT',interval='1d')
        self.assertEqual({x.price for x in kept},{100.,104.});self.assertEqual(records[102.],frozen)

    def test_snapshot_symbol_and_raw_forwarding(self):
        daily=[dict(open_time_ms=0,open=100.,high=110.,low=90.,close=105.)]
        for raw in (False,True):
            with patch.object(discovery,'discover_levels',return_value=[]) as call:
                out=snapshot.discover_author_daily_levels(daily,86400000,raw=raw,symbol='BTCUSDT')
            args,kwargs=call.call_args
            self.assertEqual(kwargs['symbol'],'BTCUSDT');self.assertEqual(kwargs['interval'],'1d')
            self.assertEqual(args[1].working_selection,not raw)
            self.assertEqual(out['working_spacing_policy']['enabled'],not raw)
            self.assertEqual(out['working_spacing_policy']['working_selection_evaluated'],not raw)

    def test_public_discovery_forwards_symbol_and_actual_interval(self):
        for interval,step in [('1d',86400000),('1w',7*86400000)]:
            bars=[discovery.Bar(i*step,100.,110.,90.,105.,0.) for i in range(3)]
            with patch.object(pn,'build_historical_PN_context',return_value={'diagnostics':{}}),patch.object(discovery,'_discover_levels_in_window',return_value=[]) as call:
                discovery.discover_levels(bars,discovery.DiscoveryParams(),symbol='BTCUSDT',interval=interval)
            self.assertEqual(call.call_args.kwargs['symbol'],'BTCUSDT')
            self.assertEqual(call.call_args.kwargs['interval'],interval)

    def test_private_window_reaches_symbol_scoped_selection(self):
        selection=importlib.import_module(PACKAGE+'.engine.level_selection')
        bars=[discovery.Bar(i*86400000,100.+i,102.+i,99.+i,101.+i,0.) for i in range(30)]
        with patch.object(selection,'select_working_levels',return_value=[]) as call:
            discovery._discover_levels_in_window(bars,discovery.DiscoveryParams(),symbol='BTCUSDT',interval='1d')
        self.assertEqual(call.call_count,1)
        self.assertEqual(call.call_args.kwargs['symbol'],'BTCUSDT');self.assertEqual(call.call_args.kwargs['interval'],'1d')


if __name__=='__main__':
    unittest.main()
