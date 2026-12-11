"""Prepare isolated candidate and source-bound full pipeline; do not run it yet."""
import shutil
from common import *

assert not (OUT/'candidate').exists()
shutil.copytree(PREV/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__'))
for name in ('params_adapter.py','run_public.py'):
    source=(PREV/name).read_text(encoding='utf-8')
    if name=='run_public.py':
        source=source.replace("name='_author91227_public'", "name='_author90422_public'")
        source=source.replace("schema='late_reaction_full_pipeline_v1'", "schema='author90422_full_pipeline_v1'")
    (OUT/name).write_text(source,encoding='utf-8')
print('Isolated current candidate and full pipeline prepared; no calculation run')
