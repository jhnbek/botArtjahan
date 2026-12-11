"""Re-run the existing contact/group contracts and closed-cutoff replay."""
from pathlib import Path
import copy
import hashlib
import importlib
import io
import json
import sys
import unittest

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
N = OUT.parent/'level_revision_20261013'
sys.path[:0] = [str(OUT), str(N), str(ROOT)]


def main():
    destination = OUT/'verification.json'
    assert not destination.exists()
    modules = [importlib.import_module('test_dense_held_group'),
               importlib.import_module('contact_experiment.test_contact_candidate')]
    bindings = [(m, name, value.__module__.split('.', 1)[1], value.__name__)
                for m in modules for name, value in vars(m).items()
                if getattr(value, '__module__', '').startswith(('dense_candidate.', 'contact_candidate.'))]
    suites = []
    for package in ['pn_candidate']:
        for module, name, suffix, target in bindings:
            replacement = importlib.import_module(package + '.' + suffix)
            setattr(module, name, getattr(replacement, target))
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in modules)
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        (OUT/(package+'_tests.log')).write_text(stream.getvalue(), 'utf8')
        suites.append(dict(package=package, tests=result.testsRun, passed=result.wasSuccessful()))
        if not result.wasSuccessful():
            print(stream.getvalue()); raise AssertionError(package)
    from pn_candidate.snapshot import discover_author_daily_levels, DAY
    before = json.loads((OUT/'pn_experiment/snapshot.json').read_text('utf8'))
    source = OUT.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    raw = json.loads(source.read_text('utf8'))['bars']
    closed = [r for r in raw if r['open_time_ms'] + DAY <= before['as_of_ms']]
    poison = copy.deepcopy(closed)
    poison.append(dict(open_time_ms=closed[-1]['open_time_ms']+DAY,
                       open=float('nan'), high=-1, low=float('inf'), close=None))
    assert discover_author_daily_levels(poison, before['as_of_ms']) == before
    report = dict(behavioral_suites=suites, distinct_inherited_contracts=suites[0]['tests'],
                  future_poison_and_closed_prefix_exact=True, closed_bars=len(closed),
                  production_promoted=False)
    destination.write_text(json.dumps(report, indent=2)+'\n', 'utf8')
    print(json.dumps(report))


if __name__ == '__main__': main()
