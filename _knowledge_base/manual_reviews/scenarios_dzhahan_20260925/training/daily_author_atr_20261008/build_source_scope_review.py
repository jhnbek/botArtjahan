"""Bounded read-only source review for migrating the D1 prerequisite ATR scale.

Writes this stage's source_scope_review.json only. No trading module, label,
model, old source or prior report is modified. The historical Pine reference
module is imported for four diagnostic measurements; its main is not run.
"""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
L='knowledge/catalog/lectures/'
SOURCE=T/'context_and_signal_resume_20261008'

def read(path):return Path(path).read_text(encoding='utf-8-sig')
def load(path):return json.loads(read(path))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rel(path):return Path(path).resolve().relative_to(ROOT).as_posix()

def evidence(identifier,path,start=None,end=None,*,needle=None,kind,scope):
    path=Path(path);lines=read(path).splitlines()
    if needle is not None:start=next(i for i,l in enumerate(lines,1) if needle in l)
    start=1 if start is None else start
    end=len(lines) if end is None else end
    assert 1<=start<=end<=len(lines)
    return dict(id=identifier,path=rel(path),sha256=sha(path),source_kind=kind,
                line_start=start,line_end=end,excerpt='\n'.join(lines[start-1:end]),
                support_scope=scope)

def main():
    sources=[]
    def add(identifier,path,start=None,end=None,**kwargs):
        sources.append(evidence(identifier,path,start,end,**kwargs))
    add('standing_scope',OUT/'source_checkpoint/AGENTS.md',kind='preserved_standing_instructions',scope='Author correction first; distinguish current bar, closed bar, formula and cutoff; no invented D1 two-ATR tolerance.')
    add('handoff_at_start',OUT/'source_checkpoint/TRAINING_HANDOFF.md',1,31,kind='saved_assistant_handoff',scope='Latest task boundary and explicit preservation of PN264 withdrawal and frozen features.')
    add('author_supplied_ATR',SOURCE/'author_ATR_instruction.json',kind='preserved_direct_author_quotes_with_assistant_metadata',scope='Author provides ATR script and identifies three red D1 bars in262; does not specify universal D1 detector or PN denominator timestamp.')
    add('Pine_defaults_and_formula',SOURCE/'author_ATR_Tradingview.txt',kind='author_supplied_primary_code',scope='Five bars, High-Low, enabled50-150% filter, historical-slot replacement; defines indicator output on each bar, not the consumer PN cutoff.')
    add('manual_ATR_range',ROOT/(L+'1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/source_unit-0001.md'),67,97,kind='primary_lecture',scope='Range is High-Low over comparable recent days, not body and not TR14. No PN consumer timestamp specified.')
    add('manual_ATR_filter',ROOT/(L+'1627fea7259a92d6d338819aa97614453c9225eaab35c1762e19db2d34472b69/source_unit-0001.md'),257,295,kind='primary_lecture',scope='Manual omission of abnormally small/large ranges; old1.8 wording is not the latest author1.6-body threshold and is not an instruction to replace supplied Pine slot logic.')
    add('day_ATR_timing',ROOT/(L+'9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md'),561,591,kind='primary_lecture',scope='Closed day can enter reference-size calculation; current travel is from previous daily close. Does not explicitly select same-bar/prior-bar/next-day denominator for classifying completed PN or a close-near premise.')
    add('near_level_half_ATR',ROOT/(L+'86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0001.md'),737,757,kind='primary_lecture',scope='Previous-day close less than half ATR from level is the near-close premise. Equality discussion permits a possible breakout, not identical ideal near-close classification. Exact ATR observation timestamp absent.')
    add('uninterrupted_approach',ROOT/(L+'20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md'),399,429,kind='primary_lecture',scope='Long day-after-day movement without pullback favors a failed first breakout; later nearby retest/no reaction can change context. No exact bar-count, open/high anchor, or >=2 tolerance specified.')
    add('PN_latest_threshold_record',ROOT/'_knowledge_base/manual_reviews/paranormal_body_1_6_20260925/README.md',1,11,kind='saved_assistant_summary_of_author_threshold_and_existing_implementation',scope='Lines3-7 record author body>=1.6ATR replacing2.5. Lines7-8 separately retain previous14TR exclusion convention; not a verbatim author quote approving that statistic or cutoff.')
    add('wick_body_author_rule',T/'direction_wick_body_20261002/author_instruction.json',kind='direct_author_quote_plus_separate_assistant_interpretation',scope='author_quote specifies wick<=10%body and PN accumulation exception. paranormal_prior_author_definition is outside that quote, so its prior/current-excluded description is project provenance.')
    for sid,name,scope in [
      (145,'author_145_accumulation_20261002.json','No accumulation inside specified D1; removes only PN close-at-high exception, not other entry conditions.'),
      (145,'author_145_direction_tie_20261002.json','Explicit long close beyond level versus short PN approach, one vote each; examine H1.'),
      (273,'author_273_accumulation_20261002.json','Accumulation confirmed inside this specified D1; not universal detector nor separate extra vote.'),
      (264,'remove_pn264_20261008/author_instruction.json','Latest explicit withdrawal of PN and dependent no-pullback-after-PN premises; preserve independent near prior close and later H1 context.'),
      (262,'direction_false_breakout_262_20261005/author_instruction.json','Author long-uninterrupted premise accepted in262, near-close-on-LP excluded; no numeric universal D1 threshold.')]:
        add('author_'+str(sid)+'_'+Path(name).stem,T/name,kind='preserved_author_message_and_scoped_interpretation',scope=scope)
    reference=SOURCE/'verify_author_atr.py'
    add('reference_Pine_port',reference,43,96,kind='previous_verified_project_port_not_new_trading_rule',scope='Used only to measure prior-indicator versus same-indicator values below; original source is authoritative.')
    spec=importlib.util.spec_from_file_location('bounded_reference_Pine',reference)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    observations=[]
    cases=[(145,'ZECUSDT','2025-09-06',46.08242374919186),
           (273,'XAUTUSDT','2026-01-20',None),
           (264,'BNBUSDT','2026-04-20',633.5660896752925),
           (262,'BNBUSDT','2026-05-28',633.5731554090391)]
    for sid,symbol,date,level in cases:
        path=T/f'bybit_history/bybit_linear_{symbol}_1d_1704067200000_1790467200000.json'
        bars=load(path)['bars'];index=next(i for i,b in enumerate(bars) if b['open_time'].startswith(date));bar=bars[index]
        trace=module.pine_trace(bars,bar['close_time_ms'],module.DAY)
        body=abs(bar['close']-bar['open']);prior,same=trace[-2],trace[-1]
        observations.append(dict(scenario_id=sid,subject_D1=bar,level=level,
          source=dict(path=rel(path),sha256=sha(path),json_pointer=f'/bars/{index}'),
          old_prior_TR14=module.prior_tr14(bars,index),
          prior_closed_D1_indicator=dict(atr=prior['atr'],indicator_bar_open_ms=prior['open_time_ms'],available_at_ms=prior['close_time_ms'],body_ATR=body/prior['atr'],PN=body>=1.6*prior['atr'],close_distance_ATR=None if level is None else abs(bar['close']-level)/prior['atr'],branch=prior['branch']),
          same_closed_D1_indicator_diagnostic_only=dict(atr=same['atr'],indicator_bar_open_ms=same['open_time_ms'],available_at_ms=same['close_time_ms'],body_ATR=body/same['atr'],PN=body>=1.6*same['atr'],branch=same['branch']),
          future_after_subject_close_excluded=True,
          author_review_replaced_by_measurement=False))
    expected={145:True,273:True,264:False}
    assert all(row['prior_closed_D1_indicator']['PN']==expected[row['scenario_id']] for row in observations if row['scenario_id'] in expected)
    report=dict(schema='D1_author_ATR_source_scope_review_v1',created_at_utc=datetime.now(timezone.utc).isoformat(),
      scope='Bounded source and cutoff interpretation for D1 PN/near-close migration; no general audit or trading-module mutation.',
      confirmed=[
        dict(id='formula',finding='Use supplied High-Low five-bar filtered Pine formula; default settings are supplied, actual chart overrides are unknown.',sources=['author_supplied_ATR','Pine_defaults_and_formula','manual_ATR_range','day_ATR_timing']),
        dict(id='PN_threshold',finding='Latest preserved author threshold remains real body>=1.6ATR. Pine upper150% is its range-filter bound, not a replacement1.5body PN criterion.',sources=['PN_latest_threshold_record','Pine_defaults_and_formula']),
        dict(id='near_close',finding='Near-level prerequisite uses close-to-level distance less than half D1 ATR, distinct from0.2-0.3% entry proximity. A returned LP close is not an independent vote under author262.',sources=['near_level_half_ATR','author_262_author_instruction']),
        dict(id='PN264_withdrawal',finding='Do not restore PN264 or its dependent premise because the ATR statistic changes; latest explicit author withdrawal has priority. The measured20April body remains below1.6 under both candidate cutoffs.',sources=['author_264_author_instruction']),
        dict(id='author145273',finding='145 still has PN body and author-confirmed absence of accumulation;273 still has PN body and author-confirmed accumulation. Preserve opposite exception outcomes and145 explicit1:1 rather than altering reviews based only on scaling.',sources=['author_145_author_145_accumulation_20261002','author_145_author_145_direction_tie_20261002','author_273_author_273_accumulation_20261002'])],
      project_choices=[
        dict(id='prior_cutoff',choice='For a subject closed D1 b, normalize PN/body and close-distance with the supplied indicator output on the previous closed D1. Preserve the pre-existing exclusion of b while replacing only the ATR formula.',classification='preserved_project_convention_not_new_author_quote',
          exact_saved_wording='Ровно 1,6 ATR подходит. Учитывается тело без хвостов. ATR считается прежним способом по 14 предыдущим True Range, без включения текущего бара.',
          provenance='README lines7-8 is a saved assistant summary. direction_wick_body.paranormal_prior_author_definition is separate from the actual author_quote. Neither proves a direct user statement selecting prior-indicator output.',
          sources=['PN_latest_threshold_record','wick_body_author_rule'],
          reason='Changing the formula alone does not authorize silently changing its evaluation time. Version this choice and measure full-corpus effects before promotion.'),
        dict(id='same_bar_diagnostic',choice='Keep indicator output on the subject closed D1 as a distinctly named diagnostic. Pine may use current-inclusive raw mean in the fallback branch and historical slots in the filtered branch.',classification='causally_available_after_close_but_not_explicitly_chosen_consumer_cutoff',sources=['Pine_defaults_and_formula','day_ATR_timing']),
        dict(id='next_bar',choice='Do not backdate next-day indicator values to the preceding bar. Historical finalized next-day output would use future market history; even an output computable at next open represents a different index and must be labelled separately.',classification='causality_and_index_boundary',sources=['Pine_defaults_and_formula','handoff_at_start'])],
      not_established=[
        'No inspected direct author quote or cited primary excerpt explicitly chooses same-bar versus previous-bar versus next-day ATR for classifying an already completed D1 PN or near-close prerequisite.',
        'Three red D1 bars identify the reviewed262 episode. They do not independently define a universal detector, minimum number of bars, size of tolerated counter-move, open/high starting anchor, or fixed denominator date.',
        'The reviewed262 path1.996369166... using28May14.64 is approximately2 but strictly below2. No rounding, epsilon,2.0 acceptance tolerance or transferred H1 entry threshold is authorized for a universal D1 vote.',
        'Receiving the full script does not authorize rewriting frozen model feature scales or replacing scoped145/273/264 author reviews.'],
      scenario262=dict(author_three_red_dates=['2026-05-26','2026-05-27','2026-05-28'],reviewed_first_open=662.8,level=633.5731554090391,indicator_on_May28=14.64,path_ATR_on_May28=(662.8-633.5731554090391)/14.64,strict_ge_2=False,universal_detector_can_be_derived_without_new_condition=False,sources=['author_supplied_ATR','author_262_author_instruction','uninterrupted_approach']),
      observations=observations,source_manifest=sources,
      integrity=dict(trading_modules_changed=False,prior_reports_changed=False,labels_changed=False,models_changed=False,new_thresholds_added=False))
    ids=[x['id'] for x in sources];assert len(ids)==len(set(ids))
    for row in report['confirmed']+report['project_choices']:
        assert all(x in ids for x in row['sources']),row
    (OUT/'source_scope_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps({'sources':len(sources),'measured_D1':len(observations),'PN145273_retained':True,'PN264_absent':True,'prior_cutoff':'project_convention','runtime_modified':False}))

if __name__=='__main__':main()
