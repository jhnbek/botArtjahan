"""Run existing behavioral contracts against the combined candidate and cutoff."""
from pathlib import Path
import copy
import importlib
import io
import json
import sys
import time
import unittest

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=[str(OUT),str(ROOT)]

def main():
    dest=OUT/'qualified_experiment'
    assert not (dest/'verification.json').exists()
    dense=importlib.import_module('test_dense_held_group')
    contact=importlib.import_module('contact_experiment.test_contact_candidate')
    for module in (dense,contact):
        # Reuse meaningful contracts with the actual combined implementations.
        for name,value in list(vars(module).items()):
            path=getattr(value,'__module__','')
            if path.startswith(('dense_candidate.','contact_candidate.')):
                replacement=importlib.import_module('qualified_candidate.'+path.split('.',1)[1])
                setattr(module,name,getattr(replacement,value.__name__))
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (dense,contact))
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    (dest/'tests.log').write_text(stream.getvalue(),'utf8')
    assert result.wasSuccessful(),stream.getvalue()
    from qualified_candidate.snapshot import discover_author_daily_levels,DAY
    before=json.loads((dest/'snapshot.json').read_text('utf8'))
    source=OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=json.loads(source.read_text('utf8'))['bars']
    closed=[r for r in rows if r['open_time_ms']+DAY<=before['as_of_ms']]
    poison=copy.deepcopy(closed)
    poison.append(dict(open_time_ms=closed[-1]['open_time_ms']+DAY,
                       open=float('nan'),high=-1,low=float('inf'),close=None))
    start=time.perf_counter()
    replay=discover_author_daily_levels(poison,before['as_of_ms'])
    assert replay==before,'future_row_changed_closed_snapshot'
    report=dict(behavioral_tests=result.testsRun,passed=True,
        future_poison_and_closed_prefix_exact=True,closed_bars=len(closed),
        replay_seconds=time.perf_counter()-start,production_promoted=False)
    (dest/'verification.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps(report),flush=True)

if __name__=='__main__':main()
