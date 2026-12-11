"""Isolate a test of the existing contact coefficient, preserving native admission."""
import shutil
from common import *

assert not (OUT/'candidate').exists()
assert_bindings(read(OUT/'runtime_before.json'))
assert_bindings(read(OUT/'protected_inputs.json'))
shutil.copytree(PREV/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')})
print('Isolated contact-strength experiment prepared.')
