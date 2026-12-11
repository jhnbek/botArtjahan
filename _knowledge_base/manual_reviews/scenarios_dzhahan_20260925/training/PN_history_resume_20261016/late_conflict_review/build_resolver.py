"""Build one new isolated module from frozen Q producer contract and stream core."""
from pathlib import Path
import hashlib
import json

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
source=T/'level_chop_context_20261014/pn_causal_lineage.py'
target=STAGE/'candidate/engine/historical_PN_lineage.py'
text=source.read_text(encoding='utf-8')
start=text.index('def _resolve(');end=text.index('\ndef discover_PN_lineage(',start)
text=text[:start]+(OUT/'stream_resolver_impl.py').read_text(encoding='utf-8')+'\n'+text[end:]
text=text.replace('F = HERE',"F = HERE.parents[2]/'level_chop_context_20261014'")
text=text.replace("schema='research_causal_PN_lineage_v1'","schema='research_historical_PN_lineage_temporal_replay_v2'")
text=text.replace("processing='strictly_increasing_known_time_no_suppressed_or_same_time_parents'", "processing='closed_time_ledger_with_causal_reconsideration_no_same_time_parent_veto'")
text=text.replace("finite_bound=dict(nodes=len(local['PN_candidates']), contact_attempts_at_most=2*len(options),\n                              admitted_parents_at_most=len(local['PN_candidates']))", "finite_bound=dict(nodes=len(local['PN_candidates']), contact_attempts_at_most=len(closed)*len(options),\n                              admitted_parent_intervals_at_most=len(closed)*len(local['PN_candidates']),\n                              withdrawals_at_most=len(closed)*len(local['PN_candidates']))")
text=text.replace('Pending external roles cannot admit parents. Late reclassification blocks\n    combined outputs explicitly; it is not retroactively applied to decisions.',
    'Pending external roles cannot admit parents. Later role evidence withdraws\n    current unsupported parents from its observed close; the decision ledger\n    preserves historical admissions. This is an isolated research semantics.')
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(text,encoding='utf-8')
(OUT/'resolver_build.json').write_text(json.dumps(dict(frozen_source=str(source),
    frozen_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    new_module=str(target),new_module_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
    no_existing_source_modified=True),indent=2)+'\n',encoding='utf-8')
print(target)

if __name__=='__main__':pass
