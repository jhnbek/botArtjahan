"""Preserve the author's rejection of the Aug23 origin and one bounded fix."""
from collections import Counter
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,shutil

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'foreign_contact_scope_20261014';Q=T/'level_chop_context_20261014'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    path=OUT/name
    if path.exists():raise FileExistsError(path)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json']})
    quote=('я не вижу оснований выбирать уровень от 23 августа 2025, т.к этот бар не дает никакой информации. '
        '(какую информацию ты видишь?). Темболее до него бар 22 августа перебил хаи хвостом , т.е. 23 августа '
        'не выступает баром, который остановил движение. Я вобще не понимаю почему ты выбираешь этот бар от '
        '23 августа. Это обычный бар внутри канального шума.\n\nбар от 23 августа:\n'
        '1) не заадает направление тренда, т..к за день до этого бар был выше его')
    write('author_instruction.json',dict(source_kind='direct_user_message_text_with_transport_whitespace_normalized',
        recorded_utc=datetime.now(timezone.utc).isoformat(),exact_text=quote,
        question_context='foreign_contact_scope_20261014/next_neighbor_comparison.json',
        rejected_identity=dict(symbol='BTCUSDT',interval='1d',date='2025-08-23',kind='H',price=116998.),
        earlier_extreme=dict(date='2025-08-22',kind='H',price=117374.5),
        author_reason='Aug23 is ordinary channel noise, not the bar stopping/defining the movement; the preceding bar already traded higher.',
        implementation_scope='Remove the incoming_stop attribution based only on prior closes when the immediately preceding wick already pierced this price. Separate clean-hold/rejection-tail and independently established foundations retain their own tests.',
        boundaries=['No manual price/date exclusion in detection.',
            'Not a universal ban of every lower high or higher low, independent PN/mirror/limit bases remain separate.',
            'Previous-wick piercing uses the existing author0.03% threshold; no new numerical author rule is claimed.',
            'This author response concerns level origin, not a new D1/H1 directional vote.']))
    contexts=read(T/'author_origin_stop_20261014/primary_contexts.json')
    for c in contexts:
        p=ROOT/c['path'];assert sha(p)==c['sha256']
        assert '\n'.join(p.read_text('utf8').splitlines()[c['line_start']-1:c['line_end']])==c['exact_context']
    write('primary_contexts.json',contexts)
    parent=T/'author_origin_stop_20261014/source_preferences_v2.json';old=read(parent);new=deepcopy(old)
    raw_path=ROOT/old['market_source']['path'];assert sha(raw_path)==old['market_source']['sha256']
    rows=read(raw_path)['bars']
    def endpoint(date,price,preferred):
        ms=int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp()*1000)
        index=next(i for i,b in enumerate(rows) if b['open_time_ms']==ms);bar=rows[index]
        assert bar['high']==price
        return dict(reference_price=price,manual_line_price=None,author_explicitly_assigned_this_BSU=preferred,
            role='candidate_origin',exchange='bybit',market='linear',symbol='BTCUSDT',interval='1d',
            observed_OHLC_identity=dict(source_path=raw_path.relative_to(ROOT).as_posix(),source_sha256=sha(raw_path),
                json_pointer='/bars/'+str(index),open_time_ms=ms,bar_open_UTC=date+'T00:00:00Z',
                actual_close_time_ms=ms+86400000,OHLC={k:bar[k] for k in ['open','high','low','close']},
                wick='high',observed_wick_price=price,price_identity_exact=True),other_author_observed_bars=[])
    pair=dict(id='P117_AUG23',status='explicit',preferred=endpoint('2025-07-10',117896.7,True),
        disfavored=endpoint('2025-08-23',116998.,False),
        relation_scope='historical_origin_over_later_lower_high_channel_noise',
        author_source_ids=['A20261014_AUG23_NO_STOP'],primary_context_ids=['origin_quality','history','local_channel'],
        interpretation='Author rejects the exact Aug23 origin: prior Aug22 wick already higher, so later decline alone is not this bar stopping the trend.',
        strict_pairwise_training_eligible=True,exact_origin_learning_eligible=True,pairwise_label=1,
        supersession=['Prior unanswered Aug23/July10 comparison is resolved.'],
        constraints=read(OUT/'author_instruction.json')['boundaries'])
    new['preferences'].append(pair)
    new['sources']['A20261014_AUG23_NO_STOP']=dict(path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_instruction.json'),json_pointer='/exact_text',source_kind='direct_user_message',quote=quote)
    new['schema']='author_level_origin_preferences_v3'
    new['parent_binding']=dict(path=parent.relative_to(ROOT).as_posix(),sha256=sha(parent))
    new['summary'].update(total_pairs=len(new['preferences']),status_counts=dict(Counter(p['status'] for p in new['preferences'])),
        strict_pairwise_eligible=sum(p['strict_pairwise_training_eligible'] for p in new['preferences']),
        exact_origin_learning_eligible=sum(p['exact_origin_learning_eligible'] for p in new['preferences']))
    new['verification']=dict(previous_20_pairs_unchanged=new['preferences'][:-1]==old['preferences'],
        exact_new_OHLC_identities_verified=True,pairwise_fit_performed=False,production_promoted=False)
    new['version_note']='Adds exact Aug23/July10 contextual comparison; old20 pairs and legacy75-fact benchmark remain unchanged.'
    assert new['summary']['exact_origin_learning_eligible']==7
    write('source_preferences_v3.json',new)
    shutil.copytree(BASE/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    path=OUT/'candidate/engine/level_selection.py';text=path.read_text('utf8')
    marker='def stopping_contexts(bars, price, events, p, runs=()):'
    helper='''def previous_wick_passed_level(bars, index, price, kind):
    """Do not credit an incoming stop below/above the preceding traded extreme.

    This veto concerns the close-only incoming_stop shortcut, not all level
    foundations. Exact touches and existing author-defined wick luft remain.
    """
    if index <= 0:
        return False
    from ..author_scale import piercing
    wick = bars[index-1].high if kind == 'H' else bars[index-1].low
    return piercing(price, wick, 'long' if kind == 'H' else 'short')


'''
    assert text.count(marker)==1;text=text.replace(marker,helper+marker)
    marker='        if nearby_runs and not clean_hold:\n'
    assert text.count(marker)==1
    text=text.replace(marker,"        prior_wick_veto = (reason == 'incoming_stop' and\n"
        "                           previous_wick_passed_level(bars, i, price, kind))\n"
        "        if prior_wick_veto:\n            reason = None\n"+marker)
    marker='    return contexts\n'
    assert text.count(marker)==1
    text=text.replace(marker,"        if prior_wick_veto:\n"
        "            contexts[i, kind]['incoming_stop_rejected_by_prior_wick'] = {\n"
        "                'prior_index': i-1,\n"
        "                'prior_wick': bars[i-1].high if kind == 'H' else bars[i-1].low,\n"
        "                'reason': 'preceding_bar_already_traded_beyond_this_price'}\n"+marker)
    path.write_text(text,'utf8')
    write('build_manifest.json',dict(changed_files=['engine/level_selection.py'],
        base_source_sha256={p.relative_to(BASE/'candidate').as_posix():sha(p) for p in (BASE/'candidate').rglob('*.py')},
        candidate_sha256={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')},
        source_preferences_not_detector_input=True,price_specific_veto=False,production_promoted=False))
    print('Author rejection saved,7 exact pairs; incoming-stop candidate built.')

if __name__=='__main__':main()
