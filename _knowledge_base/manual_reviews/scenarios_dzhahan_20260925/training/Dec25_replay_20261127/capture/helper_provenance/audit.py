"""Bounded static historical helper-byte provenance. Does not import helpers."""
from pathlib import Path
import json,hashlib
OUT=Path(__file__).resolve().parent
T=OUT.parents[2]
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
sources=[T/'level_chop_context_20261014/final_verification.json',
         T/'local_chop_neighbor_20261015/dependency_manifest.json',
         T/'countertrend_origin_20261014/dependency_manifest.json',
         T/'author_88560_group_20261124/prefixes/2026-01-14/verification.json',
         T/'level_group_coverage_20261123/historical_availability/2025-12-25/verification.json',
         T/'J0240_J0236_source_roles_20261127/Dec25_parameter_provenance/external_helper_provenance.json',
         T/'level_group_coverage_20261123/replay_level_availability.py']
files=[T/'level_chop_context_20261014'/n for n in ['automatic_PN_origins.py','historical_protection.py','chop_context.py','own_mirror_foundation.py','pn_causal_lineage.py']]
files += [T/'author_90422_rejection_20261123/candidate/engine/historical_PN_context.py',
          T/'author_90422_rejection_20261123/candidate/engine/historical_PN_lineage.py',
          T/'level_causal_lineage_20261014/own_mirror_foundation.py']
def bindings(x,needle,pointer=''):
    out=[]
    if isinstance(x,dict):
        for k,v in x.items():
            if v==needle:out.append(pointer+'/'+k)
            out += bindings(v,needle,pointer+'/'+k)
    elif isinstance(x,list):
        for i,v in enumerate(x):out+=bindings(v,needle,pointer+'/'+str(i))
    return out
rows=[]
historical=read(sources[4])
for p in files:
    digest=sha(p);matches=[]
    for source in sources:
        if source.suffix!='.json':continue
        pointers=bindings(read(source),digest)
        if pointers:matches.append(dict(source=rel(source),sha256=sha(source),pointers=pointers))
    rows.append(dict(path=rel(p),current_sha256=digest,recorded_hash_matches=matches,
        bound_by_original_Dec25_verification=bool(bindings(historical,digest))))
report=dict(schema='Dec25_external_helper_historical_hash_review_v1',
    scope='Static bounded manifest search. No imports, PN, discovery, selector, git mutation or mtime inference.',
    files=rows,
    conclusion='Several external helper byte identities are already recorded in older immutable stage manifests, but the original Dec25 verification did not bind their resolved imports. These manifests establish historical byte retention, not the exact Dec25 runtime module closure.',
    qualified_capture_requirement='Record actual resolved module paths and hashes in the fresh process, exact producer/call signature and full regenerated raw equality. Describe params as regenerated; do not silently promote matching historical manifest bytes into a proved old Dec25 import log.',
    no_claim_of_exhaustive_history=True,
    source_hashes={rel(p):sha(p) for p in sources+files+[Path(__file__)]})
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(files=len(rows),old_Dec25_bound=[r['path'] for r in rows if r['bound_by_original_Dec25_verification']],
    external_paths_recorded_elsewhere=[r['path'] for r in rows if r['recorded_hash_matches'] and not r['bound_by_original_Dec25_verification']]),ensure_ascii=False))
