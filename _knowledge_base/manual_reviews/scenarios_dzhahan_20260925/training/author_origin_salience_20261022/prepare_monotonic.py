"""Preserve the failed admission-first variant before comparing final pruning."""
from pathlib import Path
import shutil

p=Path(__file__).resolve().parent
dst=p/'candidate_monotonic'
assert not dst.exists()
shutil.copytree(p/'candidate',dst,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
s=(p/'verify_candidate.py').read_text(encoding='utf-8')
s=s.replace("RESULT=OUT/'result'","RESULT=OUT/'result_monotonic'")
s=s.replace("OUT/'candidate'","OUT/'candidate_monotonic'")
s=s.replace("OUT/'baseline_author_evaluation.json'","OUT/'baseline_monotonic_author_evaluation.json'")
(p/'verify_monotonic.py').write_text(s,encoding='utf-8')
print('monotonic copy prepared')
