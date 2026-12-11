"""Record the universal close-based low-update rule and resolved P107 context."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,shutil

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'local_chop_neighbor_20261015';PREVIOUS=T/'origin_followthrough_20261015'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    p=OUT/name
    if p.exists():raise FileExistsError(p)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')

def main():
    checkpoint=OUT/'source_checkpoint';checkpoint.mkdir(exist_ok=False)
    for p in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',ROOT/'.gitignore',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        shutil.copy2(p,checkpoint/p.name)
    before=read(PREVIOUS/'runtime_before.json')
    assert all(sha(ROOT/p)==h for p,h in before.items())
    write('existing_runtime_before.json',before)
    quote=('по поводу вопроса насчёт 30 августа:обновить лои - это когда бар закрылся ниже предыдущего. '
        'В данном случае излом тренда произошел 29 августа, а бар 30 августа не смог обновить лои. '
        'В базе данных есть объяснение про "излом тренда".  29 авгусста - это уровень излоа тренда , '
        'мы же до этго уже разбирали уровни.\n\nНасчёт 1 сентября - это ложный пробой уровня')
    universal='не только в этом вопросе, а это железное правило "обновить лои" это закрытие бара ниже предыдущего. Зафиксируй это правило'
    write('author_rule.json',dict(schema='author_global_close_based_low_update_v1',
        source_kind='two_direct_user_messages',recorded_utc=datetime.now(timezone.utc).isoformat(),
        clarification_quote=quote,global_scope_quote=universal,status='author_confirmed_required',
        scope='Global: all instruments, timeframes, scenarios and future project work using the term обновить лои.',
        rule_id='low_update_is_lower_close_than_previous_close',
        definition='Close[current] < Close[previous]',comparison='strict',equal_closes_update_lows=False,
        only_closed_bars=True,wick_low_is_not_the_criterion=True,
        current_implementation='knowledge_bot/author_bar_progression.py::updates_lows',
        preserves=['Actual OHLC Low remains the wick low; level prices and ATR still use their own definitions.',
            'Wick piercing and LP detection remain separate from this close-based update.',
            'No new distance, ATR threshold or trend horizon follows from this definition.'],
        case_resolution=dict(year=2025,symbol='BTCUSDT',
            August29=dict(price=107432.6,author_level_type='trend_inflection',author_confirmed=True),
            August30=dict(previous_close=108355.3,current_close=108780.7,updates_lows=False),
            September1=dict(price=107432.6,author_pattern='false_breakout',new_origin_from_LP_wick=False))))
    write('question_resolution.json',dict(status='resolved_by_author_definition_and_pattern_classification',
        supersedes=(PREVIOUS/'pending_author_questions.json').relative_to(ROOT).as_posix(),
        answers=dict(AUG30_wick_vs_followthrough='Use strict close-to-previous-close comparison, globally. August30 does not update lows.',
            OCT10_return_after_formation='September1 is an LP of the August29 inflection level. Early LP interaction and later return are distinct; no assertion that no wick crossed before October10.'),
        pending_questions=[],repeat_author_question_required=False,
        additional_formal_formation_end_threshold_inferred=False))
    source=ROOT/'knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md'
    write('primary_contexts.json',[dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source),line_start=609,line_end=679,
        excerpt='\n'.join(source.read_text('utf8').splitlines()[608:679]),
        scope='Meaningful reversal, following close and preservation of original BSU despite false-break wick; latest direct author definition governs exact close-to-close comparison.')])
    prefs=read(PREVIOUS/'source_preferences_v9.json')
    pair=next(p for p in prefs['preferences'] if p['id']=='P107_MAY19')
    write('author_confirmed_inflection.json',dict(status='author_confirmed_not_automatic_detection',
        symbol='BTCUSDT',interval='1d',price=107432.6,
        observed_OHLC_identity=pair['preferred']['observed_OHLC_identity'],
        author_origin_date='2025-08-29',author_origin_type='trend_inflection',
        source_path=(OUT/'author_rule.json').relative_to(ROOT).as_posix(),source_sha256=sha(OUT/'author_rule.json'),
        automatic_detector_already_recognizes=False,selection_override_applied=False))
    write('source_bindings.json',{p.relative_to(ROOT).as_posix():sha(p) for p in
        [BASE/'snapshot.json',BASE/'preselection.json',PREVIOUS/'source_preferences_v9.json',
         PREVIOUS/'current_context_inputs.json',PREVIOUS/'current_own_stop_adapter.py']})
    print('Universal rule, author-confirmed Aug29 inflection and resolved questions saved.')
if __name__=='__main__':main()
