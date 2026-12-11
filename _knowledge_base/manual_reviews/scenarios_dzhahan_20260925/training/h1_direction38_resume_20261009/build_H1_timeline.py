"""Read-only closed-H1 chronology for the author's case38 retest explanation.

No public predictions, proposed signal threshold, state/labels/model writes.
Geometric measurements are kept separate from the existing LP classifier and
from the author's qualitative no-reaction/near-retest interpretation.
"""
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import sys
from datetime import datetime,timezone

OUT=Path(__file__).resolve().parent
T=OUT.parent
E=T/'entry_family_resume_20261009'
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.dont_write_bytecode=True
sys.stdout.reconfigure(encoding='utf8')
sources={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(p,expected=None):
 value=sha(p);assert expected is None or expected==value,(str(p),value,expected)
 sources[p.relative_to(ROOT).as_posix()]=value;return p
def read(p,expected=None):return json.loads(record(p,expected).read_text(encoding='utf8'))
def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc).isoformat()
def excerpt(path,start,end):
 text=record(path).read_text(encoding='utf8').splitlines()
 return dict(path=path.relative_to(ROOT).as_posix(),sha256=sha(path),lines=[start,end],text='\n'.join(text[start-1:end]))


def main():
 package=E/'source_code/knowledge_bot'
 spec=importlib.util.spec_from_file_location('timeline38_frozen',package/'__init__.py',submodule_search_locations=[str(package)])
 module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
 atr=importlib.import_module('timeline38_frozen.scenario_author_atr')
 lp=importlib.import_module('timeline38_frozen.scenario_hourly_false_breakout')
 pierce=importlib.import_module('timeline38_frozen.scenario_author_piercing')
 HOUR,DAY=lp.HOUR,lp.DAY
 proof=read(E/'case38_replay/minute_verification.json');assert proof['all_checks_passed']
 replay=read(E/'case38_replay/minute_report.json',proof['artifacts_sha256']['minute_report.json'])
 case=next(json.loads(line) for line in record(T/'market_v2/cases.jsonl').read_bytes().splitlines() if json.loads(line)['scenario_id']==38)
 h=read(T.parent/case['source_hourly_cache'],case['source_hourly_cache_sha256'])['bars']
 d=read(T.parent/case['source_daily_cache'],case['source_daily_cache_sha256'])['bars']
 level=case['level'];start=case['signal_d1_open_time_ms']+DAY;end=start+30*HOUR
 veto=read(E/'h1_false_breakout_review_inputs.json')['38'];bounds=veto['level_bounds']
 previous_author=read(E/'author_38_adhesion_resolution.json',veto['source_sha256'])
 reconciled=read(T/'scenario_entry_resume_20261009/author_reconciled_counts38.json')
 assert reconciled['confirmed_counts']==dict(long=2,short=2)
 for rel,value in case['source_images_sha256'].items():record(T.parent/rel,value)
 bars=[];classifier_events=[]
 for b in h:
  if not start<=b['open_time_ms']<end:continue
  known=b['close_time_ms'];prior=atr.closed_author_atr(h,b['open_time_ms'],interval_ms=HOUR)['value']
  at_close=atr.closed_author_atr(h,known,interval_ms=HOUR)['value']
  up=pierce.classify_level_piercing(level,b['high'],'long')
  down=pierce.classify_level_piercing(level,b['low'],'short')
  line_short=b['open']<level and b['close']<level and up['breakout_confirmed']
  line_long=b['open']>level and b['close']>level and down['breakout_confirmed']
  band_short=b['open']<bounds[0] and b['close']<bounds[0] and b['high']>bounds[1]
  band_long=b['open']>bounds[1] and b['close']>bounds[1] and b['low']<bounds[0]
  existing={}
  for side in ['long','short']:
   result=lp.assess_closed_hourly_false_breakout(h,level,known,side,start,level_bounds=bounds,daily_scale_method='author_prior_closed_D1_ATR5')
   existing[side]=[dict(kind=e['kind'],known_at_ms=e['known_at_ms'],known_UTC=utc(e['known_at_ms']),
                       source_bar_open_times=[x['open_time_ms'] for x in e['bars']]) for e in result['events']]
   classifier_events.extend(dict(direction=side,**event) for event in existing[side])
  row={k:b[k] for k in ['open_time_ms','close_time_ms','open_time','close_time','open','high','low','close']}
  row.update(known_at_ms=known,known_UTC=utc(known),real_body=abs(b['close']-b['open']),
    upper_wick=b['high']-max(b['open'],b['close']),lower_wick=min(b['open'],b['close'])-b['low'],
    subject_prior_author_H1_ATR=prior,current_closed_author_H1_ATR=at_close,
    level_contact=b['low']<=level<=b['high'],
    whole_H1_below_band=b['high']<bounds[0],whole_H1_above_band=b['low']>bounds[1],
    close_signed_distance_price=b['close']-level,close_signed_distance_current_ATR=(b['close']-level)/at_close,
    upper_piercing_percent=up['penetration_percent'],lower_piercing_percent=down['penetration_percent'],
    center_line_LP1_geometry=dict(long=line_long,short=line_short),
    line_band_LP1_geometry=dict(long=band_long,short=band_short),
    existing_shared_classifier_fresh_events=existing,
    simple_geometry_is_not_entry_permission=True)
  bars.append(row)
 assert len(bars)==30
 # Concrete returns after each line-LP shape. No maximum elapsed-bars or
 # pullback-depth threshold is imposed; these are measurements only.
 geometrical=[]
 for i,b in enumerate(bars):
  for side in ['long','short']:
   if not b['center_line_LP1_geometry'][side]:continue
   following=bars[i+1:]
   contact=next((x for x in following if x['level_contact']),None)
   opposite_close=next((x for x in following if (x['close']>bounds[1] if side=='short' else x['close']<bounds[0])),None)
   geometrical.append(dict(direction=side,LP_bar_open_UTC=b['open_time'],LP_known_UTC=b['known_UTC'],
    classifier_confirmed=bool(b['existing_shared_classifier_fresh_events'][side]),
    next_range_contact=None if contact is None else dict(open_UTC=contact['open_time'],known_UTC=contact['known_UTC'],
      bars_after_LP=(contact['open_time_ms']-b['open_time_ms'])//HOUR,high=contact['high'],low=contact['low']),
    next_close_beyond_opposite_band=None if opposite_close is None else dict(open_UTC=opposite_close['open_time'],
      known_UTC=opposite_close['known_UTC'],close=opposite_close['close']),
    no_author_threshold_applied=True))
 first=bars[2];later=bars[7]
 assert first['existing_shared_classifier_fresh_events']['short']
 assert later['close']>level and later['close']<bounds[1]
 assert not later['existing_shared_classifier_fresh_events']['short']
 first_after=[b for b in bars[3:7]]
 short1008=next(s for s in replay['signals'] if s['action']=='short')
 assert short1008['utc']=='2025-07-10T10:08:00+00:00'
 q=short1008['decision']['automatic_chop_atr']['quote_comparison']
 lecturers=ROOT/'knowledge/catalog/lectures'
 primary=[
  excerpt(lecturers/'20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md',401,429),
  excerpt(lecturers/'86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0001.md',573,625),
  excerpt(lecturers/'86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0003.md',413,469)]
 for name,mod in list(sys.modules.items()):
  if name.startswith('timeline38_frozen') and getattr(mod,'__file__',None):record(Path(mod.__file__))
 record(Path(__file__))
 timeline=dict(schema='case38_closed_H1_LP_and_retest_timeline_v1',scenario_id=38,
  market_symbol='ETHUSDT',market_category='linear',level=level,level_bounds=bounds,
  original_D1_open_UTC=utc(case['signal_d1_open_time_ms']),original_D1_close_UTC=utc(start),
  original_D1_bar=next(x for x in d if x['open_time_ms']==case['signal_d1_open_time_ms']),
  original_expiry_UTC=utc(end),
  image_marker_warning='Preserve original UTC exchangeD1close2025-07-10T00:00; the image marker was aligned3hours earlier and must not redefine the permission timestamp.',
  D1_counts_unchanged=dict(long=2,short=2),bars=bars,existing_classifier_fresh_events=classifier_events,
  geometric_candidate_returns=geometrical,
  first_H1_LP=dict(bar_open_UTC=first['open_time'],known_UTC=first['known_UTC'],direction='short',
   high=first['high'],low=first['low'],open=first['open'],close=first['close'],
   next_range_retouch=dict(bar_open_UTC=bars[3]['open_time'],known_UTC=bars[3]['known_UTC'],
       high=bars[3]['high'],low=bars[3]['low'],close=bars[3]['close']),
   subsequent_full_below_bars=[dict(open_UTC=b['open_time'],known_UTC=b['known_UTC'],high=b['high'],low=b['low'],close=b['close']) for b in bars[4:6]],
   return_body_cross_above=dict(bar_open_UTC=bars[6]['open_time'],known_UTC=bars[6]['known_UTC'],
       open=bars[6]['open'],high=bars[6]['high'],low=bars[6]['low'],close=bars[6]['close']),
   minimum_after_LP_before_crossing_close=min(b['low'] for b in first_after),
   measurement_no_good_reaction_threshold_invented=True),
  later_0700_0800=dict(OHLC={k:later[k] for k in ['open','high','low','close']},
   known_UTC=later['known_UTC'],close_above_center_line=True,close_inside_band=True,
   center_line_LONG_LP_geometry=bool(later['center_line_LP1_geometry']['long']),
   shared_classifier_confirmed_LONG=False,shared_classifier_confirmed_SHORT=False,
   interpretation='This is not a freshSHORTLP under the current one/two-bar classifier. Both-sided wicks/near-line return are part of the observed chop; do not label it SHORTLP solely from the later downward move.'),
  at_1008=dict(observed_quote=short1008['price'],observed_at_ms=short1008['at_ms'],
   quote_comparison=q,known_closed_H1_last_bar=bars[9],unfinished_H1_bar=bars[10]['open_time'],
   unfinished_H1_extremes_not_available=True,
   existing_execution_family=short1008['decision']['selected_setup'],
   H1_count_added_to_D1=False,
   author_no_reaction_near_retest_context_is_separate_from_existing_geometric_LP_classifier=True),
  author_context=dict(previous_exact_answer=previous_author['author_answer_exact'],
   previous_followup=previous_author['author_followup_exact'],
   newest_relayed_fragments=['после лп на часовике там нету хорошей реакции',
    'Также после закрытия дневки при первом лп мы видим возвращение обратно черех несколько баров (это ближний ретест через ложный пробой, это предпосылка в лонг)'],
   fragments_are_parent_relay_not_fabricated_complete_author_message=True,
   latest_full_author_source_to_be_saved_by_parent=True,
   exact03_veto_does_not_express_later_H1_LONG_context=True,
   do_not_invent_new_D1_vote_or_general_reaction_threshold=True),
  primary_KB=primary,source_sha256=sources,all_source_hash_checks_passed=True,
  measured_only=True,public_prediction_calls=0,production_models_labels_state_oldreports_modified=False,
  replay_adaptation_notes=dict(
   baseline='entry_family_resume_20261009/case38_replay/minute_quotes.jsonl.gz; same1800M1opens andWmodel',
   new_context='Parent-owned source-bound H1 direction policy/review after its freeze; do not substitute a scenario-ID direction gate.',
   preserve=['D1counts2:2','independentLONG07:09@2810.88','original30hclock','noimmediateLONGcreatedbycontext',
    'Wmodel/labels','currentauthorATRand0.03piercing'],
   review_specific_controls=['No-new-H1-context controls03:00/07:09/10:08 matchEbaseline',
    'All1800 public calls; record every laterSHORT and exact context readiness/invalidation',
    'FutureOHLCpoison and closed-prefix parity at firstcontextknown/LONG07:09/oldSHORT10:08',
    'Originalexpiry,consumeonce,sourceandcodedigestinvariance'],
   unresolved_before_code='Which causally observed author-bound H1 context choosesLONG and how long that context remains valid must be explicit; do not infer a universal all-day direction lock from oneLP rejection.'))
 with (OUT/'H1_timeline.json').open('x',encoding='utf8') as f:
  json.dump(timeline,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps(dict(complete=True,bars=len(bars),classifier_events=classifier_events,
  sha256=sha(OUT/'H1_timeline.json')),ensure_ascii=False))


if __name__=='__main__':main()
