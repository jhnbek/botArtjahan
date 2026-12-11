"""Prepare a fresh public replay once the bounded consumer is ready."""
from prepare import OUT,T

source=(T/'eligible_representative_20261026/run_public.py').read_text(encoding='utf-8')
source=source.replace('"""Full replay of unchanged salience admission before neighbor suppression."""',
    '"""Fresh public replay of causal reaction termination after LP reclassification."""')
source=source.replace("all_strength_scores_unchanged=all(a[p]['strength_score']==b[p]['strength_score'] for p in a),",
    "finite_nonnegative_scores=all(__import__('math').isfinite(b[p]['strength_score']) and b[p]['strength_score']>=0 for p in b),")
source=source.replace("raw_changed=raw_changed,audit_changed=changed,working_before=len(old_kept),working_after=len(new_kept),",
    "raw_changed=raw_changed,audit_changed=changed,working_before=len(old_kept),working_after=len(new_kept),\n"
    "        score_changed=sorted(p for p in a if a[p]['strength_score']!=b[p]['strength_score']),")
source=source.replace("print(json.dumps({k:v for k,v in report.items() if k!='source_hashes'},ensure_ascii=False),flush=True)",
    "print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','raw_changed','audit_changed')},ensure_ascii=False),flush=True)")
(OUT/'run_public.py').write_text(source,encoding='utf-8')
print('Fresh replay runner prepared; not run yet.')
