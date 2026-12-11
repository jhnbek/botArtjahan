"""Preserve the first replay; strengthen cached ticket input validation."""
import shutil
from common import *

source=OUT/'historical_consumer/integration_review/historical_second_crossing_v3.py'
assert sha(source)=='1566bf3ac5399b137f062f7112cfee4dc44c5cf2ec95c3e137bdcffb7b417e16'
assert read(OUT/'historical_consumer/result_v3.json')['all_checks_passed']
candidate=OUT/'candidate_validated'
assert not candidate.exists()
shutil.copytree(OUT/'candidate_final',candidate,ignore=shutil.ignore_patterns('__pycache__'))
(candidate/'engine/historical_second_crossing.py').write_bytes(source.read_bytes())
p=candidate/'engine/breakout_attribution.py';s=p.read_text(encoding='utf-8')
old='''                        applied=list(subject.applied.values()))'''
new='''                        applied=list(subject.applied.values()),
                        cache_scope_refusals=list(subject.cache_scope_refusals.values()))'''
assert old in s;s=s.replace(old,new);p.write_text(s,encoding='utf-8')
p=OUT/'run_public.py';s=p.read_text(encoding='utf-8')
s=s.replace("OUT/'candidate_final'","OUT/'candidate_validated'")
p.write_text(s,encoding='utf-8')
print('Validated candidate ready; earlier replay frozen')
