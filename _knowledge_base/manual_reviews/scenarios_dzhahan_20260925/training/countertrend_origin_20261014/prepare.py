"""Preserve author evidence and isolate origin classification from stop claims."""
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
BASE = T / 'prior_wick_stop_20261014/origin_only'
Q = T / 'level_chop_context_20261014'

def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name, value):
    path = OUT / name
    if path.exists(): raise FileExistsError(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', 'utf8')

def bind_primary_registry(prefs, contexts):
    """Resolve new context IDs and the inherited Aug23 local-channel ID."""
    for c in contexts:
        identifier=c.get('id')
        if identifier is None and '/21d38b9' in c['path']:
            identifier='local_channel'
        if identifier and identifier not in prefs['primary_contexts']:
            prefs['primary_contexts'][identifier]={**{k:c[k] for k in ['path','sha256','line_start','line_end']},
                'excerpt':c['exact_context'], 'scope':c.get('assistant_scope_interpretation',c.get('use'))}
    assert all(key in prefs['primary_contexts'] for pair in prefs['preferences'] for key in pair.get('primary_context_ids',[]))

def main():
    checkpoint = OUT / 'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md', ROOT/'TRAINING_HANDOFF.md', ROOT/'.gitignore', T/'TRAINING_STATE.json', T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p, checkpoint/p.name)
    write('runtime_before.json', {p.relative_to(ROOT).as_posix(): sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'), T/'ACTIVE_SCENARIO_MODEL.json']})
    quote = ('линия от 22 августа не может быть баром, который остановил движение. Причина - падение началось еще раньше, '
        'а бар от 22 августа сделал только краткострчоное движение вверх (задёрг). По поводу бара от 10 июля - это бар пн '
        '(или как минимум выше пн) и после его хвоста мы увидели небольшую попытку пойти вверх, но основное движение '
        'до 30 июля - это распил.\n\nВажно - не каждый разворот мы считаем за уровень, иногда общее движение может идти '
        'в шорт и будут кракосрочные импульсы против движения. Появление таких импульсов не значит, что там начался разворот')
    write('author_instruction.json', dict(source_kind='direct_user_message_transport_whitespace_normalized',
        recorded_utc=datetime.now(timezone.utc).isoformat(), exact_text=quote,
        cases=[dict(date='2025-08-22', price=117374.5, kind='H', role='countertrend_impulse_inside_existing_decline',
                    is_main_movement_stop=False),
               dict(date='2025-07-10', price=117896.7, kind='H', PN=True,
                    following_context='small_up_attempt_then_chop_through_July30', immediate_sustained_reversal=False)],
        general_rule='A brief countertrend impulse does not by itself establish a meaningful reversal or a new stopping level.',
        boundaries=['PN class and movement-stop role are separate.',
                    'No universal ban of all pullback levels, lower highs, higher lows, or PN origins.',
                    'No author-defined numerical trend horizon or reversal threshold was supplied.',
                    'Later evidence may not be backdated to the origin.'],
        implementation='Repair missing own PN classification and withdraw unsupported stop tags; broad movement recognition remains a separate task.'))
    contexts = read(T/'author_origin_stop_20261014/primary_contexts.json')
    for c in contexts:
        assert sha(ROOT/c['path']) == c['sha256']
    for identifier, relative, start, end, scope in [
        ('main_downtrend', '00d0ea8bc60358b36eb8de36292e2cbfceac930309dd3fce34267774d0846d02/source_unit-0002.md', 573, 601,
         'Lower swing lows and failure to renew highs can preserve the overall decline despite upward waves.'),
        ('correction_not_known_in_advance', '13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec/source_unit-0001.md', 451, 459,
         'Do not call a correction a full reversal before subsequent structure is observed.'),
        ('pullback_level_scope', '447cf6363ddcb5e6642240e3c2ff9f204df51021764b617b2ed9b1698d8f6ed9/source_unit-0001.md', 7, 45,
         'Pullback levels have their own continuation evidence; author rule is not a blanket ban of every countertrend bar.')]:
        p = ROOT/'knowledge/catalog/lectures'/relative
        contexts.append(dict(id=identifier, path=p.relative_to(ROOT).as_posix(), sha256=sha(p),
            line_start=start, line_end=end, exact_context='\n'.join(p.read_text('utf8').splitlines()[start-1:end]),
            assistant_scope_interpretation=scope))
    write('primary_contexts.json', contexts)
    parent = T/'prior_wick_stop_20261014/source_preferences_v3.json'
    old = read(parent); prefs = deepcopy(old)
    pair = deepcopy(next(p for p in old['preferences'] if p['id']=='P117_AUG23'))
    source = ROOT/old['market_source']['path']; rows = read(source)['bars']
    stamp = int(datetime(2025,8,22,tzinfo=timezone.utc).timestamp()*1000)
    index = next(i for i,b in enumerate(rows) if b['open_time_ms']==stamp); bar=rows[index]
    endpoint = pair['disfavored']; endpoint['reference_price']=117374.5
    identity=endpoint['observed_OHLC_identity']
    identity.update(json_pointer='/bars/'+str(index), open_time_ms=stamp, bar_open_UTC='2025-08-22T00:00:00Z',
        actual_close_time_ms=stamp+86400000, OHLC={k:bar[k] for k in ['open','high','low','close']}, observed_wick_price=117374.5)
    assert bar['high']==117374.5
    pair.update(id='P117_AUG22', relation_scope='historical_PN_origin_over_countertrend_impulse_in_existing_decline',
        author_source_ids=['A20261014_AUG22_COUNTERTREND'], primary_context_ids=['origin_quality','main_downtrend','pullback_level_scope'],
        interpretation='July10 is PN with later chop, not an immediate sustained reversal. Aug22 is a brief bounce in the preexisting decline, not its original stopping point.',
        supersession=['Unanswered July10/Aug22 comparison is resolved.'], constraints=read(OUT/'author_instruction.json')['boundaries'])
    prefs['preferences'].append(pair)
    prefs['sources']['A20261014_AUG22_COUNTERTREND']=dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_instruction.json'), json_pointer='/exact_text', source_kind='direct_user_message', quote=quote)
    prefs['schema']='author_level_origin_preferences_v4'
    prefs['parent_binding']=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent))
    prefs['summary'].update(total_pairs=len(prefs['preferences']), status_counts=dict(Counter(p['status'] for p in prefs['preferences'])),
        strict_pairwise_eligible=sum(p['strict_pairwise_training_eligible'] for p in prefs['preferences']),
        exact_origin_learning_eligible=sum(p['exact_origin_learning_eligible'] for p in prefs['preferences']))
    prefs['verification']=dict(previous_21_pairs_unchanged=prefs['preferences'][:-1]==old['preferences'],
        exact_new_OHLC_identities_verified=True, pairwise_fit_performed=False, production_promoted=False)
    prefs['version_note']='Adds Aug22 countertrend rejection and July10 PN/chop clarification. Legacy benchmark is unchanged.'
    bind_primary_registry(prefs,contexts)
    write('source_preferences_v4.json',prefs)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=OUT/'candidate/engine/level_discovery.py'; code=path.read_text('utf8')
    helper='''def normalize_origin_classification(bars, levels, p, structural_params, atrs):
    """Use the same own-bar PN class for pivot and structural candidates.

    This changes observation tags, never origin admission or LP exclusions.
    A large span (possibly the origin bar's own range) alone proves no stop.
    Independent inflection/reaction/foundation tests remain in the selector.
    """
    for level in levels:
        tags = set(level.basis_tags)
        tags.discard('strong_movement_stop')
        i = level.bsu_index
        atr = atrs[i]
        if atr is not None and atr > 0:
            for kind, wick in [('H', bars[i].high), ('L', bars[i].low)]:
                own_contact = any(e['index'] == i and e['kind'] == kind
                                  and e.get('confirms_level')
                                  and not e.get('entry_context_only')
                                  for e in level.structure.get('events', []))
                if (exact_price(wick, level.price) and own_contact
                        and not contact_is_excluded(bars[i], level.price, kind, atr, structural_params)
                        and is_paranormal(bars, i, atr, p)):
                    tags.add('paranormal_bar')
        level.basis_tags = ordered_basis(list(tags))


'''
    marker='def ordered_basis(tags: list[str]) -> list[str]:'
    assert code.count(marker)==1; code=code.replace(marker,helper+marker)
    marker='    if p.working_selection:\n'
    assert code.count(marker)==1
    code=code.replace(marker,'    normalize_origin_classification(bars, levels, p, structural_params, structural_atrs)\n\n'+marker)
    path.write_text(code,'utf8')
    write('build_manifest.json',dict(base_sha256={p.relative_to(BASE/'candidate').as_posix():sha(p) for p in (BASE/'candidate').rglob('*.py')},
        candidate_sha256={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')},
        changed_files=['engine/level_discovery.py'], numeric_weights_changed=False, author_labels_are_detector_inputs=False,
        broad_trend_detector_implemented=False, production_promoted=False))
    print('Author rule and eighth exact pair saved; isolated classification candidate built.')

if __name__=='__main__': main()
