"""Append dated author supervision; do not alter historical annotations."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
BASE = T / 'J0242_quality_20261125'
PREVIOUS = T / 'J0240_J0236_source_roles_20261127'
PREFS = T / 'author_88560_group_20261124/source_preferences_v46.json'
MARKET = T / 'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


assert not (OUT / 'author_reply.json').exists(), 'Author record already saved'
save(OUT / 'baseline.json', {rel(p): sha(p) for folder in (BASE, PREVIOUS)
    for p in sorted(folder.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'})
runtime = read(PREVIOUS / 'runtime_after.json')
assert all(sha(ROOT / p) == h for p, h in runtime.items())
save(OUT / 'runtime_before.json', runtime)
save(OUT / 'root_before.json', {rel(p): sha(p) for p in (
    ROOT / 'AGENTS.md', ROOT / 'TRAINING_HANDOFF.md', ROOT / '.gitignore',
    T / 'TRAINING_STATE.json', T / 'NEXT_MODEL_TASKS.json')})
shutil.copytree(BASE / 'candidate', OUT / 'candidate', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
stamp = datetime.now(timezone.utc).isoformat()
quote = 'от 29 августа 2025. Там бар от 29 августа остаовил шорт, до этого цена отскакивала от этого уровня на барах от 7 июля 2025. было небольшое накопление у уровня с 5-8 июля 2025. Был ложный пробой 4 июля (признак рабочей ТВХ). 23 октября 2025 - лимитный бар'
old_question = read(PREVIOUS / 'questions.json')['pending'][0]
source_id = 'A20261127_AUG29_OVER_JUL3_DATED_CONFIRMATIONS'
reply = dict(id=source_id, received_utc=stamp, source_kind='verbatim_author_reply_in_current_conversation',
    question_id=old_question['id'], question=old_question['question'], quote=quote,
    preferred=dict(price=107432.6, date='2025-08-29', wick='low'),
    compared_neighbor=dict(price=108455.1, date='2025-07-03', wick='low'),
    author_reasons=[
        dict(date='2025-08-29', role='stopped_short_trend'),
        dict(date='2025-07-07', role='bounce_from_level'),
        dict(start='2025-07-05', end='2025-07-08', role='small_accumulation_near_level'),
        dict(date='2025-07-04', role='false_breakout_workable_entry_evidence'),
        dict(date='2025-10-23', role='limit_bar')],
    comparison_scope='prefer_Aug29_working_level_over_nearby_Jul3_group',
    no_new_numeric_threshold=True, neighbor_existence_denied=False,
    actual_trade_profit_confirmed=False, author_reason_is_not_automatic_detector_proof=True,
    prior_question_source=dict(path=rel(PREVIOUS / 'questions.json'), sha256=sha(PREVIOUS / 'questions.json')))
save(OUT / 'author_reply.json', reply)
save(OUT / 'questions.json', dict(pending=[], resolved=[dict(id=old_question['id'],
    question=old_question['question'], answer=quote, source=rel(OUT / 'author_reply.json'), status='answered')]))
bars = read(MARKET)['bars']


def observation(date, wick):
    for i, b in enumerate(bars):
        if datetime.fromtimestamp(b['open_time_ms'] / 1000, timezone.utc).strftime('%Y-%m-%d') == date:
            return dict(source_path=rel(MARKET), source_sha256=sha(MARKET), json_pointer=f'/bars/{i}',
                open_time_ms=b['open_time_ms'], bar_open_UTC=date+'T00:00:00Z',
                actual_close_time_ms=b['open_time_ms']+86400000,
                OHLC={k:b[k] for k in ('open','high','low','close')}, wick=wick,
                observed_wick_price=b[wick], price_identity_exact=True)
    raise AssertionError(date)


old = read(PREFS)
prefs = deepcopy(old)
preferred = deepcopy(next(p for p in old['preferences'] if p['id']=='P107_MAY19')['preferred'])
disfavored = dict(reference_price=108455.1, manual_line_price=None,
    author_explicitly_assigned_this_BSU=True, role='candidate_origin', exchange='bybit',
    market='linear', symbol='BTCUSDT', interval='1d', observed_OHLC_identity=observation('2025-07-03','low'),
    other_author_observed_bars=[])
assert disfavored['observed_OHLC_identity']['observed_wick_price'] == 108455.1
pair = dict(id='P107_AUG29_OVER_JUL3_108455', status='explicit', preferred=preferred, disfavored=disfavored,
    relation_scope='independent_trend_stop_with_dated_repeated_confirmation_over_nearby_group',
    author_source_ids=[source_id], primary_context_ids=['origin_quality','history'],
    interpretation='Author prefers Aug29 foundation using the trend stop and July/October evidence. The neighbor is not declared nonexistent or universally bad.',
    strict_pairwise_training_eligible=True, exact_origin_learning_eligible=True, pairwise_label=1,
    author_supervision_received_utc=stamp,
    comparison_market_evidence_available_after_ms=observation('2025-10-23','low')['actual_close_time_ms'],
    other_is_universally_bad=False, author_claims=deepcopy(reply['author_reasons']),
    constraints=['No runtime price blacklist or deletion of the neighbor historical evidence.',
        'July and October confirmations keep their own dates; October evidence is not available in August.',
        'Author-labelled accumulation and limit contact require a separate detector/source review.',
        'False breakout as evidence of a workable entry does not prove an actual profitable trade.',
        'This new pair does not promote P107_MAY27 from inferred or relabel other aliases.'])
prefs['preferences'].append(pair)
prefs['sources'][source_id]=dict(path=rel(OUT / 'author_reply.json'), sha256=sha(OUT / 'author_reply.json'),
    json_pointer='/quote', source_kind='verbatim_author_reply', quote=quote)
prefs['parent_binding']=dict(path=rel(PREFS), sha256=sha(PREFS))
prefs['version_note']='v47: explicit Aug29/107432.6 preference over Jul3/108455.1; dated stop, July LP/accumulation/bounce and October limit evidence. Existing labels retained.'
prefs['summary']=dict(total_pairs=len(prefs['preferences']),
    status_counts=dict(Counter(p['status'] for p in prefs['preferences'])),
    strict_pairwise_eligible=sum(p.get('strict_pairwise_training_eligible') is True for p in prefs['preferences']),
    exact_origin_learning_eligible=sum(p.get('exact_origin_learning_eligible') is True for p in prefs['preferences']))
prefs['verification']=dict(exact_origin_learning_pairs=prefs['summary']['exact_origin_learning_eligible'],
    existing_labels_changed=False, new_pairs=1, pairwise_fit_performed=False, production_promoted=False)
prefs['v47_extension']=dict(source=rel(OUT / 'author_reply.json'), source_sha256=sha(OUT / 'author_reply.json'),
    previous=rel(PREFS), previous_sha256=sha(PREFS), new_explicit_pair=pair['id'], old_labels_preserved=True)
assert prefs['preferences'][:-1] == old['preferences']
save(OUT / 'source_preferences_v47.json', prefs)
print(json.dumps(dict(author_saved=True, previous_pairs_preserved=len(old['preferences']),
    new_explicit_pair=pair['id'], candidate_copied_without_changes=True), ensure_ascii=False))
