"""Record the final-review correction of two stale resume aliases; preserve initial hashes."""
from common import *

assert not (OUT/'checkpoint_alias_correction.json').exists()
validate(read(OUT/'manifest.json'))
validate(read(OUT/'root_after.json'))
save(OUT/'manifest_before_alias_correction.json', read(OUT/'manifest.json'))
save(OUT/'root_after_before_alias_correction.json', read(OUT/'root_after.json'))
changes = []
question_id = read(OUT/'questions.json')['pending'][0]['id']
for name in ('TRAINING_STATE.json', 'NEXT_MODEL_TASKS.json'):
    p = T/name
    state = read(p)
    old = {k:state.get(k) for k in ('current_level_pending_author_questions', 'current_level_author_bar_questions')}
    state['current_level_pending_author_questions'] = [question_id]
    state['current_level_author_bar_questions'] = OUT.name+'/questions.json'
    save(p, state)
    changes.append(dict(path=rel(p), before=old,
        after={k:state[k] for k in old}))
save(OUT/'checkpoint_alias_correction.json', dict(
    reason='Final independent review found two stale question aliases in each resume document.',
    changes=changes, no_new_author_answer=True, no_candidate_or_runtime_change=True))
old_root = read(OUT/'root_after.json')
save(OUT/'root_after.json', {p:sha(ROOT/p) for p in old_root})
save(OUT/'manifest.json', {rel(p):sha(p) for p in sorted(OUT.rglob('*'))
    if p.is_file() and p.name != 'manifest.json' and '__pycache__' not in p.parts and p.suffix != '.pyc'})
print('Two question aliases synchronized in both resume documents; initial hashes retained.')
