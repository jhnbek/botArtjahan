"""Preserve contact contracts and closed-data parity for the isolated variants."""
from pathlib import Path
import copy
import importlib
import io
import json
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N = OUT.parent/'level_revision_20261013'
sys.path[:0] = [str(OUT),str(N),str(ROOT)]


def main(package):
    assert package in ('confirmed_PN_candidate','lineage_candidate','mirror_lineage_candidate')
    dest = OUT/(package+'_verification.json')
    assert not dest.exists()
    modules=[importlib.import_module('test_dense_held_group'),
             importlib.import_module('contact_experiment.test_contact_candidate')]
    for module in modules:
        for name,value in list(vars(module).items()):
            provenance=getattr(value,'__module__','')
            if provenance.startswith(('dense_candidate.','contact_candidate.')):
                replacement=importlib.import_module(package+'.'+provenance.split('.',1)[1])
                setattr(module,name,getattr(replacement,value.__name__))
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
    output=io.StringIO()
    result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    (OUT/(package+'_tests.log')).write_text(output.getvalue(),'utf8')
    assert result.wasSuccessful(), output.getvalue()
    snapshot=importlib.import_module(package+'.snapshot')
    folder=OUT/(package.removesuffix('_candidate')+'_experiment')
    expected=json.loads((folder/'snapshot.json').read_text('utf8'))
    source=OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars=json.loads(source.read_text('utf8'))['bars']
    closed=[r for r in bars if r['open_time_ms']+snapshot.DAY<=expected['as_of_ms']]
    poison=copy.deepcopy(closed)
    poison.append(dict(open_time_ms=closed[-1]['open_time_ms']+snapshot.DAY,
                       open=float('nan'),high=-1,low=float('inf'),close=None))
    assert snapshot.discover_author_daily_levels(poison,expected['as_of_ms']) == expected
    report=dict(package=package,inherited_contracts=result.testsRun,passed=True,
        future_poison_and_closed_prefix_exact=True,production_promoted=False)
    dest.write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps(report))


if __name__=='__main__': main(sys.argv[1])
