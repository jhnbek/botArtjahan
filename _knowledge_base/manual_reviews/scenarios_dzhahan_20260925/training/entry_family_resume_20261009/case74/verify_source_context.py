"""Read-only independent source/causal-boundary review for authored case74.

Produces a generic source-bound family review without H1 target timestamps.
This is not a public execution replay and does not add a runtime detector.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
S=T/'scenario_entry_resume_20261009'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.prepare_market_training import DAY,HOUR
from knowledge_bot.scenario_prior_atr_chop import assess_prior_atr_chop
from knowledge_bot.scenario_breakout_state import replay_breakout_state
from knowledge_bot.scenario_author_atr import closed_author_atr
from knowledge_bot.scenario_author_piercing import classify_level_piercing
from tests.corpus_fixture import load_prepared_cases

sources={}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p, expected=None):
    digest=sha(p)
    assert expected is None or digest==expected,(str(p),expected,digest)
    sources[p.relative_to(ROOT).as_posix()]=digest
    return p
def read(p):return json.loads(record(p).read_text(encoding='utf-8'))
def utc(at):return datetime.fromtimestamp(at/1000,timezone.utc).isoformat()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def ohlc(b):return {k:b[k] for k in ('open_time_ms','close_time_ms','open','high','low','close')}


def main():
    record(Path(__file__))
    record(ROOT/'AGENTS.md')
    original=read(S/'case74_source_review.json')
    learned=read(S/'learned_wait_candidates.json')
    old74=next(x for x in learned['candidates'] if x['scenario_id']==74)
    source_resolution=[]
    for name,digest in original['source_sha256'].items():
        path=ROOT/name
        if sha(path)!=digest:
            archive=S/'source_code'/name
            record(archive,digest)
            source_resolution.append(dict(original_path=name,sha256=digest,
                resolved_via_immutable_archive=archive.relative_to(ROOT).as_posix()))
        else:
            record(path,digest)
    author_path=T/'author_tvx_corrections_20260928.json'
    author=read(author_path)['instructions'][7]
    assert author['scenario_ids']==[74]
    assert author['author_text']==original['author_source']['quote']
    threshold=read(T/'daily_author_atr_20261008/author_instruction.json')
    assert threshold['interpretation']['breakout_min_fraction_inclusive']==.0003
    primary=[]
    for context in original['primary_sources']:
        path=record(ROOT/context['path'])
        a,b=context['lines']
        quote='\n'.join(path.read_text(encoding='utf-8').splitlines()[a-1:b])
        assert quote==context['quote']
        primary.append(dict(context,sha256=sha(path)))
    prepared,_,_=load_prepared_cases(COLLECTION)
    case=next(c for c in prepared if c['scenario_id']==74)
    d=load_case_history(COLLECTION,case,'daily')
    h=load_case_history(COLLECTION,case,'hourly')
    for tf in ('daily','hourly'):
        record(COLLECTION/case[f'source_{tf}_cache'],case[f'source_{tf}_cache_sha256'])
    for name,digest in case['source_images_sha256'].items():record(COLLECTION/name,digest)
    daily_open=case['signal_d1_open_time_ms'];known=daily_open+DAY
    bar=next(b for b in d if b['open_time_ms']==daily_open)
    level=case['level'];bounds=original['observed']['level_bounds']
    # Exactly the existing algorithm chooses the pre-D1 episode, never the
    # reviewed04:00 target or a manually picked recent origin.
    frozen=assess_prior_atr_chop(h,level,known,daily_open,'long',level_bounds=bounds)
    assert not frozen['applies'] and frozen['prior_ATR_hits']==[]
    episode=frozen['episode_start_ms']
    boundary=next(b for b in h if b['open_time_ms']==frozen['episode_boundary']['bar_open_time_ms'])
    assert boundary['high']<bounds[0] and episode==boundary['close_time_ms']
    prefix=[b for b in h if b['close_time_ms']<=known]
    assert frozen==assess_prior_atr_chop(prefix,level,known,daily_open,'long',level_bounds=bounds)
    rows=[];candidates=[]
    for b in h:
        if not known<=b['open_time_ms']<known+30*HOUR:continue
        piercing=classify_level_piercing(level,b['close'],'long')
        central_cross=b['open']<=level and b['close']>level
        band_close=b['close']>bounds[1]
        minimum_geometry=central_cross and band_close and piercing['breakout_confirmed']
        row=dict(bar=ohlc(b),known_at_UTC=utc(b['close_time_ms']),
            body_opens_on_central_incoming_side=b['open']<=level,
            body_opens_below_incoming_pixel_band=b['open']<=bounds[0],
            body_closes_above_outgoing_pixel_band=band_close,
            body_crosses_center=central_cross, whole_H1_incoming_exact_line=b['high']<level,
            whole_H1_incoming_pixel_band=b['high']<bounds[0],
            whole_H1_outgoing_exact_line=b['low']>level,
            whole_H1_outgoing_pixel_band=b['low']>bounds[1],
            close_piercing=piercing, proposed_geometry_qualifies=minimum_geometry,
            entry_authorized_by_this_measurement=False)
        if minimum_geometry:
            pre=replay_breakout_state(h,level,b['open_time_ms'],episode,'long',pullback_measure='body')
            after=replay_breakout_state(h,level,b['close_time_ms'],episode,'long',pullback_measure='body')
            row.update(pre_bar_state=pre,after_bar_state=after,
                already_armed_repeat_before_this_H1=pre['repeat_touch_armed'] and not pre['blocked'])
            candidates.append(row)
        rows.append(row)
    assert len(rows)==30
    first=candidates[0]
    assert first['bar']['close_time_ms']==known+4*HOUR
    assert first['already_armed_repeat_before_this_H1'] is True
    assert first['after_bar_state']['blocked'] is True
    assert any(e['event']=='later_contact_observed' and e.get('qualified_before_bar') is True
               and e['bar_open_time_ms']==first['bar']['open_time_ms'] for e in first['after_bar_state']['events'])
    for r in rows[:3]:assert r['proposed_geometry_qualifies'] is False
    incoming=next(b for b in h if b['open_time_ms']==known+HOUR)
    counter=next(b for b in h if b['open_time_ms']==known+2*HOUR)
    counter_atr=closed_author_atr(h,counter['open_time_ms'],interval_ms=HOUR)['value']
    assert abs(counter['close']-counter['open'])/counter_atr<.5
    poison=deepcopy(h)
    for b in poison:
        if b['close_time_ms']>first['bar']['open_time_ms']:
            b.update(open=float('nan'),high=-1.,low=99999.,close='future')
    assert first['pre_bar_state']==replay_breakout_state(poison,level,first['bar']['open_time_ms'],episode,'long',pullback_measure='body')
    assert frozen==assess_prior_atr_chop(poison,level,known,daily_open,'long',level_bounds=bounds)
    review=dict(schema='author_reviewed_explicit_entry_family_v1',entry_family='closed_H1_body_breakout',
        direction='long',explicit_author_supervision=True,market_symbol=case['market_symbol'],
        market_category=case['market_category'],level=level,level_bounds=list(bounds),
        signal_daily_bar=ohlc(bar),daily_known_at_ms=known,
        source_ref=author_path.relative_to(ROOT).as_posix(),source_sha256=sha(author_path),
        source_quote=author['author_text'])
    assert not any(k in review for k in ('scenario_id','target_hour','entry_hour','entry_time_ms','confirmation_time_ms'))
    write('review_inputs.json',{'74':review})
    code_names=['scenario_prior_atr_chop.py','scenario_breakout_state.py','scenario_author_atr.py',
        'scenario_hourly_atr.py','scenario_author_piercing.py','scenario_author_entry.py',
        'scenario_pre_daily_chop_confirmation.py','scenario_automatic_confirmation_zone.py']
    code={('knowledge_bot/'+n):sha(ROOT/'knowledge_bot'/n) for n in code_names}
    result=dict(schema='case74_independent_closed_body_family_source_review_v1',all_checks_passed=True,
        scenario_id=74,author_correction=dict(path=author_path.relative_to(ROOT).as_posix(),
            json_pointer='/instructions/7',value=author),primary_KB_contexts=primary,
        later_piercing_rule=dict(path=(T/'daily_author_atr_20261008/author_instruction.json').relative_to(ROOT).as_posix(),
            author_quote=threshold['exact_boundary_author_reply'],minimum_fraction=.0003,
            old_lecture_any_penny_is_not_current_threshold=True),
        exact_episode_calls=[
            "frozen = assess_prior_atr_chop(hourly, level, signal_daily_open+DAY, signal_daily_open, direction, level_bounds=level_bounds)",
            "episode_start = frozen['episode_start_ms']",
            "pre_bar = replay_breakout_state(hourly, level, candidate_H1['open_time_ms'], episode_start, direction, pullback_measure='body')"],
        episode_is_derived_without_author_target_time=True,episode_boundary_H1=ohlc(boundary),
        frozen_prior_ATR_chop=frozen,first_eligible_geometry=first,
        incoming_release_H1=ohlc(incoming),counter_H1=ohlc(counter),counter_prior_author_ATR=counter_atr,
        counter_body_prior_ATR=abs(counter['close']-counter['open'])/counter_atr,
        no_half_ATR_pullback_claim=True,H1_geometry_rows=rows,
        body_geometry_matches_within30h=[dict(known_at_ms=r['bar']['close_time_ms'],known_at_UTC=r['known_at_UTC'],
            repeat_armed_before_bar=r['already_armed_repeat_before_this_H1']) for r in candidates],
        observed_current_executor_comparison=dict(author_target_UTC=old74['label_cutoff_utc'],
            prior_wait_at_target=True,current_first_sampled_H1_signal=old74['raw_first_chronological_signal'],
            prior_report_is_not_an_exact_M1_first_entry_search=True),
        proposed_bounded_semantics=[
            'Review chooses this exact market/D1/level family and direction; no unconditional timestamp trigger.',
            'After D1, require an actually closed body from incoming center to beyond outgoing band; its close must pass current0.03% price piercing. Opening beyond incoming band is not an additional author-defined requirement.',
            'Existing long-approach/chop eligibility is assessed before the candidate H1. This example is a permitted repeated approach after a whole incoming H1, not a fresh extended first touch.',
            'The crossing H1 may set post-bar chop again; that cannot erase its already qualified-before-bar retouch when the source author explicitly chose the completed body break.',
            'Immediate execution is observable only at that fresh H1-close boundary; never synthesize04:00 permission on a later quote.',
            'Preserve first eligible closed-body event/cycle. A later body recross is not a new authorized attempt; consume_once must suppress the same-side cycle including an old05:00 full-H1 route.',
            'Preserve original30h expiry,195/explicit zone/retest obligations, independent existing entries, final chosen-D1 direction guard, and model output as model output.',
            'The04:00 close is about0.946% away, but195.applies is false. Do not apply a new blanket0.3% entry limit or generic near-D1 threshold from this case.'
        ],
        explicit_limits=[
            'The existing replay exposes a historical1ATR extended threshold. In this source-bound case its6.104ATR approach exceeds the current2ATR condition as well; this audit does not adopt1ATR as a new general rule.',
            'Pixel band is preserved as supplied identity/conservative outgoing-close check. It is not a replacement for the exact level or a numeric definition of near-D1 close.',
            'The review provides author-supervised family selection, not a blind out-of-sample improvement or universal automatic selector.',
            'No runtime/state/model/labels were changed and no public candidate executor was evaluated here.'
        ],
        required_candidate_tests=[
            '00–03 WAIT for this family; actual closed03–04 can authorize04 without saved H1target time.',
            'Unclosed03–04 OHLC poison cannot change a03:00 decision; future poison and exact closed-prefix equality.',
            'Same historical confirmation with04:01 or05:00 observation cannot mint immediate-close entry.',
            'Later crossing after first candidate, duplicate delivery, same-side consume_once, original30h expiry.',
            'Wrong market/category/level/band/D1 OHLC/source field, missing history, invalid observed bars fail closed.',
            'SymmetricSHORT synthetic market;0.03% inclusive close piercing boundary.',
            'Blocked extended first approach, actual195prior-ATR context, activezone/retest and opposing chosenD1 cannot be bypassed.'
        ],
        tested_causal_checks=dict(pre_D1_episode_prefix_equal=True,future_poison_before_trigger_ignored=True,
            earliest_body_geometry_known_at04=True,no_body_geometry_before04=True,
            repeat_eligibility_precedes_trigger_bar=True,post_trigger_chop_does_not_describe_pre_trigger_permission=True),
        historical_source_hash_resolution=source_resolution,source_sha256=sources,code_sha256=code,
        review_sha256=sha(OUT/'review_inputs.json'),runtime_changed=False,state_changed=False)
    for name,digest in {**sources,**code}.items():assert sha(ROOT/name)==digest,name
    write('independent_source_review.json',result)
    print(json.dumps(dict(all_checks_passed=True,geometry_candidates=len(candidates),
        candidate_closes_UTC=[r['known_at_UTC'] for r in candidates],
        review_sha256=sha(OUT/'review_inputs.json'),report_sha256=sha(OUT/'independent_source_review.json'))))


if __name__=='__main__':main()
