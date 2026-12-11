"""Version the exact author comparison; do not overwrite historical labels."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import shutil

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())


def read(p): return json.loads(p.read_text('utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    dest=OUT/name
    assert not dest.exists(), dest
    dest.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')


def main():
    checkpoint=OUT/'source_checkpoint'
    checkpoint.mkdir(exist_ok=False)
    for path in [ROOT/'TRAINING_HANDOFF.md',ROOT/'AGENTS.md',ROOT/'.gitignore',
                 T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(path,checkpoint/path.name)
    quote='дело в том что бар от 29 августа остановил падение, а бар от 19 мая не остановил движение и цена дальше пошла вверх, этто бар не заметен на фоне других. А бар от 29 августа развернул движение в другую сторону и лонговый фон продолжался вплоть до 18 сентября 2025 года'
    question='BTC, дневные бары 2025 года: робот в проверяемой версии выбирает максимум 19 мая — 107 134,3, а вы выбрали минимум 29 августа — 107 432,6. Подтверждения вашей линии 20 мая и 7 июля уже учтены. Что именно делает опору 19 мая хуже: какой признак вы видите при сравнении этих двух баров и их окружения?'
    source=dict(schema='direct_author_origin_stop_comparison_v1',
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        source_kind='direct_user_reply_preserved_verbatim',exact_text=quote,
        question_context=question,questionItemId='["request_user_input_async","call_414f85bf4c2d4999b32a697ed69cbde7",0]',
        preferred=dict(symbol='BTCUSDT',interval='1d',date='2025-08-29',wick='L',price=107432.6),
        disfavored_in_this_comparison=dict(symbol='BTCUSDT',interval='1d',date='2025-05-19',wick='H',price=107134.3),
        interpretation='Own originating stop and sustained reversal matter; later unrelated reactions cannot substitute for that role.',
        limits=['Not a permanent price blacklist or denial of every mirror/PN foundation at May19.',
                'May20/July7 remain confirmations, not replacement BSUs.',
                'No universal body, ATR, duration or absolute priority threshold supplied.',
                'Follow-through through September18 is retrospective; it is not known on August29.',
                'No change to author ATR, PN range1.8, LP-prebar, piercing0.03% or trading entry rules.'])
    write('author_instruction.json',source)
    write('author_question_policy.json',dict(
        source_kind='direct_user_message_preserved_verbatim',
        exact_text='на будущее спрашивай почему я не выбираю некоторые бары робота (также можешь спросить по всем прошлым уровням)',
        interpretation='Ask concrete unresolved robot-bar rejection reasons, including older level reviews; first check saved explanations and primary KB, then show specific bars and surroundings. Do not ask all already answered questions again.',
        applies_to='future level review workflow including historical levels',
        no_extra_permission_needed_for_independent_work=True))
    specs=[
        ('knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md',609,645,
         'A meaningful reverse movement distinguishes a trend break from a brief pause or a single reversed bar; the two-week example is not a duration rule.'),
        ('knowledge/catalog/lectures/5acffb0221301ca34485e8864a41661db8fda1964de2e242c9d72e5f691b0515/source_unit-0001.md',489,521,
         'Select the point that started or stopped meaningful movement, not just equal wick prices.'),
        ('knowledge/catalog/lectures/06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md',455,527,
         'Originating historical event and later confirmation are distinct. Older LP-strength claims are superseded by the author.'),
        ('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,369,
         'Changing the broader movement matters; no universal rejection of small bars or internal levels follows.')]
    contexts=[]
    for rel,start,end,meaning in specs:
        path=ROOT/rel
        contexts.append(dict(path=rel,sha256=sha(path),line_start=start,line_end=end,
            exact_context='\n'.join(path.read_text('utf8').splitlines()[start-1:end]),
            use=meaning,does_not_supply_new_numeric_threshold=True))
    write('primary_contexts.json',contexts)
    old_path=T/'level_origin_learning_20261014/source_preferences.json'
    old=read(old_path)
    revised=deepcopy(old)
    pair=next(p for p in revised['preferences'] if p['id']=='P107_MAY19')
    before=deepcopy(pair)
    assert before['status']=='unknown' and before['pairwise_label'] is None
    pair.update(status='explicit',relation_scope='own_stop_and_sustained_reversal_over_continuing_neighbor',
        strict_pairwise_training_eligible=True,exact_origin_learning_eligible=True,pairwise_label=1,
        interpretation='The author directly prefers Aug29 because it stopped the decline and reversed the movement. May19 did not stop the advance; this is a contextual neighboring-origin comparison.',
        author_source_ids=[*pair['author_source_ids'],'A20261014_OWN_STOP'],
        supersession=[*pair['supersession'],'Prior unknown exact comparison P107_MAY19 is resolved by direct author reply.'],
        constraints=source['limits'])
    revised['schema']='author_level_origin_preferences_v2'
    revised['created_date']='2026-10-14'
    revised['parent_binding']=dict(path=old_path.relative_to(ROOT).as_posix(),sha256=sha(old_path))
    revised['sources']['A20261014_OWN_STOP']=dict(
        path=(OUT/'author_instruction.json').relative_to(ROOT).as_posix(),
        sha256=sha(OUT/'author_instruction.json'),json_pointer='/exact_text',
        source_kind=source['source_kind'],quote=quote)
    revised['summary'].update(status_counts=dict(Counter(p['status'] for p in revised['preferences'])),
        strict_pairwise_eligible=sum(p['strict_pairwise_training_eligible'] for p in revised['preferences']),
        exact_origin_learning_eligible=sum(p['exact_origin_learning_eligible'] for p in revised['preferences']))
    revised['version_note']='Only P107_MAY19 updated. Historical coverage/context metadata retained; new author source adds a sixth exact pair. No model weights or runtime choices changed.'
    revised['verification']=dict(parent_sha_verified=True,
        unchanged_other_pairs=all(a==b for a,b in zip(old['preferences'],revised['preferences']) if a['id']!='P107_MAY19'),
        pairwise_fit_performed=False,production_promoted=False)
    assert revised['summary']['exact_origin_learning_eligible']==6
    assert revised['verification']['unchanged_other_pairs']
    write('source_preferences_v2.json',revised)
    write('supervision_change.json',dict(before=before,after=pair,
        original_file_sha256_unchanged=sha(old_path)==revised['parent_binding']['sha256'],
        exact_pair_count_before=5,exact_pair_count_after=6,
        global_negative_label_added=False,author_question_resolved=True))
    # Preserve a before-binding for proving that research preparation did not
    # replace production code or the active model.
    write('runtime_before.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [*(ROOT/'knowledge_bot').glob('*.py'),T/'ACTIVE_SCENARIO_MODEL.json']})
    print('Author explanation preserved; exact contextual pairs:5 ->6; unrelated labels unchanged.')


if __name__=='__main__': main()
