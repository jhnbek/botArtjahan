"""Bind the author's PN foundation / local chop-edge distinction to sources."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'countertrend_origin_20261014'
Q = T / 'level_chop_context_20261014'

def read(path): return json.loads(path.read_text('utf8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name, value):
    path = OUT / name
    if path.exists(): raise FileExistsError(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', 'utf8')

def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for path in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore',
                 T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(path, checkpoint/path.name)
    runtime = [*(ROOT/'knowledge_bot').glob('*.py'), T/'ACTIVE_SCENARIO_MODEL.json',
               T/'LP_runtime_guard_20261014/model.json']
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in runtime})
    quote = ('уровень 119 844.9 не может иметь выше балл, чем уровень от 10 июля. Причина: уровень образовался пн баром '
             'и после этого начался распил от от этого уровня и в этого цена не шла в лонг вплоть до 10 августа. '
             'А уровень 119 844 - это локалбный уровень, он определял границу распила канала, этот уровень был виден только на распиле')
    write('author_instruction.json', dict(source_kind='direct_user_message', exact_text=quote,
        recorded_utc=datetime.now(timezone.utc).isoformat(), symbol='BTCUSDT', interval='1d',
        preferred=dict(price=117896.7, origin='2025-07-10', role='PN_foundation_followed_by_chop'),
        disfavored=dict(price=119844.9, origin='2025-07-28', role='local_boundary_formed_in_that_chop'),
        author_relation='117896.7 must score above 119844.9 in the reviewed historical context',
        interpretation='No sustained long continuation through August10, not an assertion that all intervening highs/closes were below the level.',
        constraints=['Keep both explicit line withdrawals:120321 and119844.9.',
            'No new universal distance, lookback or score weight is supplied.',
            'PN classification and independently confirmed PN foundation are different timestamps.',
            'A later ordinary confirmation is not the birth of a local channel origin.']))
    contexts = []
    for identifier, relative, start, end in [
        ('PN_foundation_vs_local', '0b41c9393e8bcccdc1a5964229472cab3c40de2c835ed8b41dda402de9d48f7b/source_unit-0001.md',473,503),
        ('local_channel_origin', '21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,405),
        ('historical_origin_and_confirmation', '06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',455,527)]:
        path = ROOT/'knowledge/catalog/lectures'/relative
        contexts.append(dict(id=identifier,path=path.relative_to(ROOT).as_posix(),sha256=sha(path),
            line_start=start,line_end=end,excerpt='\n'.join(path.read_text('utf8').splitlines()[start-1:end])))
    write('primary_contexts.json', contexts)
    parent = T/'neighbor_spacing_20261015/source_preferences_v6.json'
    prefs = deepcopy(read(parent))
    identifier = 'A20261015_PN_FOUNDATION_OVER_CHOP_EDGE'
    prefs['sources'][identifier] = dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_instruction.json'),json_pointer='/exact_text',source_kind='direct_user_message',quote=quote)
    for c in contexts: prefs['primary_contexts'][c['id']] = c
    pair = next(p for p in prefs['preferences'] if p['id']=='P117_JUL28')
    pair['author_source_ids'].append(identifier)
    pair['primary_context_ids'] += ['PN_foundation_vs_local','local_channel_origin']
    pair['relation_scope'] = 'independent_PN_foundation_over_local_boundary_formed_in_subsequent_chop'
    pair['interpretation'] = 'July10 PN foundation precedes the chop; July28 only defines a local boundary inside it. Author explicitly requires the former to score higher.'
    prefs.update(schema='author_level_origin_preferences_v7',
        parent_binding=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent)),
        version_note='Refines the reason for the existing P117_JUL28 preference; no labels or price identities changed.',
        verification=dict(exact_origin_learning_pairs=9,labels_changed=False,pairwise_fit_performed=False,production_promoted=False))
    write('source_preferences_v7.json',prefs)
    shutil.copytree(BASE/'candidate', OUT/'candidate', ignore=shutil.ignore_patterns('__pycache__'))
    write('baseline_code.json', {p.relative_to(BASE/'candidate').as_posix():sha(p)
        for p in (BASE/'candidate').rglob('*.py')})
    print('Source checkpoint, primary KB excerpts, author preference and isolated candidate prepared.')

if __name__ == '__main__': main()
