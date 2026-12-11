"""Independent candidate: distinguish held density from historical recurrence."""
from pathlib import Path
import difflib
import hashlib
import json

STAGE = Path(__file__).resolve().parent
ROOT = next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
BASE = STAGE.parent/'btc_levels_resume_20261009/candidate'
DEST = STAGE/'dense_candidate'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()

WRAPPER = '''def dense_stopping_group(contacts, contexts, price, precision_atr=0.02, chop_runs=(),
                         *, bars, events=()):
    """Density supports one held side; historical returns remain separate evidence.

    Use the existing stopping_contexts held-side invariant, without a new day
    limit: all intervening opens/closes hold the same side. LP bars cannot be
    structural contacts or connect a held group across a broken episode.
    """
    forbidden = {i for e in events if e.get('entry_context_only')
                 for i in e.get('indices', [e['index']])}
    by_index = {}
    for event in contacts:
        if (event.get('confirms_level') and not event.get('entry_context_only')
                and event['index'] not in forbidden):
            by_index.setdefault((event['index'], event['kind']), []).append(event)
    groups = []
    for kind, direction in (('L', 1), ('H', -1)):
        held_contacts = []
        for index, bar in enumerate(bars):
            broken = (index in forbidden or direction*(bar.open-price) < 0
                      or direction*(bar.close-price) < 0)
            if broken:
                if held_contacts:
                    group = _dense_price_group(held_contacts, contexts, price,
                                               precision_atr, chop_runs)
                    if group:
                        group['kind'] = kind
                        group['held_side_verified'] = True
                        groups.append(group)
                held_contacts = []
                continue
            held_contacts.extend(by_index.get((index, kind), ()))
        if held_contacts:
            group = _dense_price_group(held_contacts, contexts, price,
                                       precision_atr, chop_runs)
            if group:
                group['kind'] = kind
                group['held_side_verified'] = True
                groups.append(group)
    return min(groups, key=lambda g: (-g['density'], g['indices'][0])) if groups else None


'''

def main():
    DEST.mkdir(exist_ok=False)
    files = [BASE/n for n in ('__init__.py','author_scale.py','pn.py','snapshot.py')]
    files += sorted((BASE/'engine').glob('*.py'))
    baseline_verification=json.loads((BASE/'verification.json').read_text('utf-8'))
    for file in files:
        expected=baseline_verification['code_sha256'].get(rel(file))
        if expected: assert sha(file)==expected,rel(file)
        target=DEST/file.relative_to(BASE)
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(file.read_bytes())
    target=DEST/'engine/level_evidence_strength.py'
    old=target.read_text('utf-8')
    signature='def dense_stopping_group(contacts, contexts, price, precision_atr=0.02, chop_runs=()):'
    assert old.count(signature)==1
    new=old.replace(signature,WRAPPER+signature.replace('dense_stopping_group','_dense_price_group'))
    call='group = dense_stopping_group(contacts, contexts, level.price, chop_runs=chop_runs)'
    assert new.count(call)==1
    new=new.replace(call,'group = dense_stopping_group(contacts, contexts, level.price, chop_runs=chop_runs,\n'
                        '                                 bars=bars, events=profile[\'events\'])')
    target.write_text(new,encoding='utf-8',newline='\n')
    (DEST/'dense_group.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
        fromfile=rel(BASE/'engine/level_evidence_strength.py'),tofile=rel(target))),encoding='utf-8')
    protected={rel(p):sha(p) for p in (ROOT/'knowledge_bot').glob('*.py')}
    manifest=dict(schema='isolated_held_dense_group_v1',
        source_sha256={rel(p):sha(p) for p in files+[BASE/'PN_snapshot.json',BASE/'verification.json']},
        candidate_sha256={rel(p):sha(p) for p in DEST.rglob('*.py')},protected_sha256=protected,
        baseline_snapshot=rel(BASE/'PN_snapshot.json'),
        only_modified_module='engine/level_evidence_strength.py',
        no_target_price_inputs=True,no_new_day_threshold=True,
        numerical_thresholds_changed=False,production_promoted=False)
    (DEST/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n','utf-8')
    print(json.dumps(dict(candidate=rel(DEST),sha256=sha(target))))

if __name__=='__main__':main()
