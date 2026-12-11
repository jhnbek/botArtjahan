"""Freeze the author's answer and build one isolated, bounded candidate.

Frozen Q remains the PN-lineage producer. Only its downstream contact consumer
is copied and changed. No active model, runtime file or historical report is
overwritten. New contact distances and level-specific detector IDs are forbidden.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
Q = T/'level_chop_context_20261014'

def read(path): return json.loads(path.read_text('utf8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name, value):
    path = OUT/name
    if path.exists(): raise FileExistsError(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')

def main():
    checkpoint = OUT/'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for path in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore',
                 T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(path, checkpoint/path.name)
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'), T/'ACTIVE_SCENARIO_MODEL.json']})
    contexts = read(T/'level_neighbor_priority_20261014/foreign_event_diagnostic.json')['primary_KB_contexts']
    for ctx in contexts:
        path=ROOT/ctx['path']
        assert sha(path)==ctx['sha256']
        assert '\n'.join(path.read_text('utf8').splitlines()[ctx['line_start']-1:ctx['line_end']])==ctx['context_read']
    write('author_instruction.json', dict(
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        exact_user_answer='мой бар от 18 сентября считаем что он повторно подтвердил уровень (усилил его) , то что немного не добил до уровня, это допустимо',
        question_source='own_stop_selection_20261014/foreign_LP_question_context.json',
        question_tool_call='call_a4fff5dc742149bbbae390ffc3bece3f',
        identity=dict(symbol='BTCUSDT', interval='D1', date='2025-09-18', kind='H',
                      observed_wick=117884.0, confirmed_level=117896.7, own_origin_date='2025-07-10'),
        confirmed_meaning='This observed underreach confirms and strengthens the existing author line even though the bar is a false breakout of a distinct lower line.',
        not_author_confirmed=['The lower robot line is not globally approved or rejected.',
                              'No new universal numerical tolerance was supplied.',
                              'No new origin may be manufactured from the false-breakout wick.',
                              'A universal exemption for every nearby level, LP2 or chop was not supplied.'],
        candidate_scope='Engineering implementation: one-bar foreign LP, independently prefix-confirmed exact PN line already known before that bar, ordinary held close-wick contact at that own line; prior distance thresholds unchanged.',
        primary_KB_contexts=contexts,
        prior_question_closed=True,
        source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [
            T/'own_stop_selection_20261014/foreign_LP_question_context.json',
            T/'own_stop_selection_20261014/BTC_117896_foreign_LP.png',
            T/'level_neighbor_priority_20261014/foreign_event_diagnostic.json',
            Q/'author_followup.json']}))
    shutil.copytree(Q/'candidate', OUT/'candidate', ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    structure=OUT/'candidate/engine/level_structure.py'
    text=structure.read_text('utf8')
    marker='    automatic_origin_events: tuple = ()     # causal provenance of those wick exclusions\n'
    assert text.count(marker)==1
    text=text.replace(marker, marker+'    independent_confirmed_PN_origins: tuple = ()  # prior exact foundations; confirmation only\n')
    text=text.replace('def wick_is_piercing(', (OUT/'contact_scope_impl.txt').read_text('utf8')+'\n\ndef wick_is_piercing(',1)
    # Origin exclusions stay untouched. Only the confirmation consumer changes.
    old='    if contact_is_excluded(bar,price,kind,atr,p):\n        return None\n'
    assert text.count(old)==1
    text=text.replace(old,'    if confirmation_contact_is_excluded(bars,index,price,kind,p,atrs):\n        return None\n')
    old="        index, kind = source['index'], source['kind']\n        atr = atrs[index]\n"
    assert text.count(old)==1
    text=text.replace(old,"        if independent_foreign_confirmation(bars, price, source, p, atrs) is not None:\n            continue\n"+old)
    structure.write_text(text,'utf8')
    for name in ['level_discovery.py','level_selection.py']:
        path=OUT/'candidate/engine'/name
        text=path.read_text('utf8')
        old='                           automatic_origin_events=p.automatic_origin_events)'
        assert text.count(old)==1
        text=text.replace(old,'                           automatic_origin_events=p.automatic_origin_events,\n                           independent_confirmed_PN_origins=p.research_PN_lineage_origins)')
        path.write_text(text,'utf8')
    write('build_manifest.json',dict(
        base_source_sha256={p.relative_to(Q/'candidate').as_posix():sha(p) for p in (Q/'candidate').rglob('*.py')},
        candidate_sha256={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')},
        changed_files=['engine/level_structure.py','engine/level_discovery.py','engine/level_selection.py'],
        PN_lineage_producer='level_chop_context_20261014/pn_causal_lineage.py',
        detector_contains_no_reviewed_price_or_date=True,
        production_promoted=False))
    print('Author answer saved; isolated confirmation consumer built.')

if __name__=='__main__': main()
