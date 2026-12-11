"""Complete implicit LP2 consumers before freezing the feature producer."""
from pathlib import Path
import hashlib
import json

D = Path(__file__).resolve().parent
p = D / 'candidate_runtime/level_structure.py'
s = p.read_text('utf8')
changes = [
    ('        if j and sign*(bars[j-1].open-price)>0>sign*(bars[j-1].close-price):continue',
     "        if j and qualifying_two_bar_return(bars, j-1, price, opposite == 'H', j+1):continue"),
    ('            if (opening_distance <= 0 or j+1 >= stop\n                    or direction*(bars[j+1].close-price) <= 0):',
     "            if not qualifying_two_bar_return(bars, j, price, kind == 'H', stop):"),
]
for old, new in changes:
    assert s.count(old) == 1, old
    s = s.replace(old, new)
p.write_text(s, 'utf8')
manifest = json.loads((D/'origin_manifest.json').read_text('utf8'))
manifest['candidate_runtime_sha256'] = {
    p.relative_to(D/'candidate_runtime').as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (D/'candidate_runtime').rglob('*.py')}
(D/'origin_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', 'utf8')
print('Implicit LP2 guards completed; root runtime untouched.')
