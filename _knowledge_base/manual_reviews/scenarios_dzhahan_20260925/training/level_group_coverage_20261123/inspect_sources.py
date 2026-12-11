from common import *
from collections import Counter

paths=[T/'author_correction_kb_alignment_20261007/levels/correction_registry.json',
 T/'author_correction_kb_alignment_20261007/levels/summary.json',
 T/'level_revision_20261013/history/benchmark.json',
 T/'level_revision_20261013/history/archive_resolution.json',
 BASE/'source_preferences_v44.json',BASE/'public_result/snapshot.json']
for p in paths:
    obj=read(p)
    shape={'file':rel(p),'type':type(obj).__name__,'size':len(obj)}
    if isinstance(obj,dict):
        shape['keys']=list(obj)
        shape['sizes']={k:len(v) for k,v in obj.items() if isinstance(v,(list,dict))}
    elif obj:
        shape['first_keys']=list(obj[0])
        shape['ids']=[r.get('id',r.get('source_id')) for r in obj[:4]]
    print(json.dumps(shape,ensure_ascii=False))
