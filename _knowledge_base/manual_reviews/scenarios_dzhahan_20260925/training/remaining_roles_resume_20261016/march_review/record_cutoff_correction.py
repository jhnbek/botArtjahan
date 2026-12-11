from trace import *
from hashlib import sha256
import shutil

old=OUT/'before_closed_cutoff_correction'
old.mkdir(exist_ok=True)
records=[]
for filename in ['focused_checks.json','source_review.json','witness_probe.json']:
    p=OUT/filename
    if p.exists():
        target=old/filename
        if target.exists():raise RuntimeError('historical_diagnostic_already_saved')
        shutil.copy2(p,target)
        records.append(dict(path=target.relative_to(ROOT).as_posix(),sha256=sha256(target.read_bytes()).hexdigest()))
note=dict(schema='diagnostic_cutoff_correction_v1',recorded_UTC=datetime.now(timezone.utc).isoformat(),
    issue='Initial diagnostic trace.py retained the raw openSeptember23 bar. It was outside the accepted snapshot cutoff. This affected the focused role availability timestamp and made its then-current full-array diagnostic scope imprecise.',
    corrected='Filter diagnostic bars by open_time+DAY<=acceptedasof before constructing local arrays. Current focused check has549local/701fullclosed bars throughSeptember22.',
    unchanged='candidate_march algorithm and all full replays already use snapshot.py closed-bar filtering; none changed. April12/13 prefix probes end before the extra raw bar and remain unaffected.',
    no_algorithm_change=True,preserved_initial_diagnostics=records)
(OUT/'closed_cutoff_correction.json').write_text(json.dumps(note,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
