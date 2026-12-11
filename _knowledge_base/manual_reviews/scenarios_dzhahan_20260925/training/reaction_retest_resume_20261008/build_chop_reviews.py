"""Bind latest author-confirmed ATR family, without a manually chosen H1 time."""
from pathlib import Path
import hashlib
import json
import sys

OUT=Path(__file__).resolve().parent;T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.prepare_market_training import DAY

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(name,v):
    with (OUT/name).open('x',encoding='utf8') as stream:
        json.dump(v,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def main():
    source=dict(schema='author185_307_chop_one_H1_ATR_clarification_v1',
        author_question='Уточню подтверждение отсутствия реакции на ЛП. В №185 (DOGE, 16 марта 2026) первый H1 закрывается выше уровня в 01:00 UTC, следующий возвращается под уровень, а в 03:00 закрытие снова выше. В №307 (TAO, 20 апреля 2025) аналогичные закрытия происходят в 04:00, 05:00 и 06:00. Можно ли уже после первого закрытия над уровнем ждать входа при прохождении 1 H1 ATR, или нужен повторный возврат над уровень / другой признак? Сам вход раньше 1 ATR не предлагаю.',
        author_answer='у нас там начался распил, поэтому ждём прохождения 1 атр и заходим в сделку',
        source_kind='direct_user_answer_this_session',scenario_ids=[185,307],
        interpretation='For these author-reviewed LP/chop contexts, observe chop causally and wait for an actual quote one closed-H1 ATR beyond the level. Do not require assistant-chosen03:00/06:00 or a second above-level close as an additional timer.',
        superseded='The hardcoded3/6-hour H1 review prefix in direction_entry_260_307_20261007/build_review_inputs.py is no longer the arming gate.',
        runtime_chop_detector='existing replay_breakout_state with body pullback measure; no newly invented duration or proximity threshold',
        general_family_selector_automated=False,
        reviewed_family_scope_not_a_new_D1_vote=True,
        preserves=['original30h expiry','author ATR','195 prior-ATR/full-H1/zone restrictions','307 explicit D1 LONG guard','260 exclusion'],
        not_inferred=['automatic no-reaction classifier','universal impulse/extreme anchor','new daily direction vote','all D1 false breakouts may reverse after one ATR','intrabar fill from completed H1 high/low'],
        supporting_sources={name:sha(T/name) for name in (
            'direction_entry_260_307_20261007/source_review_185.json',
            'direction_entry_260_307_20261007/source_review_307.json',
            'author_h1_atr_corrections_20260928.json',
            'compression215_resume_20261008/author_307_D1_long_context.json',
            'reaction_retest_resume_20261008/source185_review.json',
            'reaction_retest_resume_20261008/source307_review.json')})
    write('author_chop_ATR_instruction.json',source)
    cases={c['scenario_id']:c for c in load_prepared_cases(COLLECTION)[0]}
    checkpoint=read(OUT/'source_checkpoint/TRAINING_STATE.json')
    old=read(T/checkpoint['current_context_review_inputs']['reverse_lp_atr_review'])
    assert set(old)=={'185','307'}
    reviews={};fields=('open_time_ms','close_time_ms','open','high','low','close')
    bindings={}
    for sid in (185,307):
        c=cases[sid];daily=load_case_history(COLLECTION,c,'daily')
        signal=next(b for b in daily if b['open_time_ms']==c['signal_d1_open_time_ms'])
        cache=COLLECTION/c['source_daily_cache'];assert sha(cache)==c['source_daily_cache_sha256']
        bindings[cache.relative_to(ROOT).as_posix()]=sha(cache)
        assert old[str(sid)]['direction']=='long'
        reviews[str(sid)]=dict(schema='author_reviewed_chop_ATR_family_v2',explicit_author_supervision=True,
            entry_family='observed_one_H1_ATR_after_chop',direction='long',
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            level=c['level'],level_bounds=old[str(sid)]['level_bounds'],
            signal_daily_bar={k:signal[k] for k in fields},daily_known_at_ms=c['signal_d1_open_time_ms']+DAY,
            source_ref=(OUT/'author_chop_ATR_instruction.json').relative_to(ROOT).as_posix(),
            source_sha256=sha(OUT/'author_chop_ATR_instruction.json'),source_quote=source['author_answer'])
    write('review_inputs.json',reviews)
    write('review_input_verification.json',dict(source_sha256=bindings,review_inputs_sha256=sha(OUT/'review_inputs.json'),
        author_source_sha256=sha(OUT/'author_chop_ATR_instruction.json'),replaced_schema='author_reviewed_reverse_LP_ATR_v1',
        new_schema='author_reviewed_chop_ATR_family_v2',scenario_ids=[185,307],
        removed_fields=['known_at_ms','hourly_bars','no_false_breakout_reaction_confirmed'],
        family_selection_remains_explicit_author_supervision=True,
        timing_and_chop_are_computed_from_closed_observed_history=True,entry_direction_votes_not_added=True,
        current_model_or_labels_changed=False,script_sha256=sha(Path(__file__))))
    print('Saved source-bound185/307 family reviews without H1 timing labels')

if __name__=='__main__':main()
