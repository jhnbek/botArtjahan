"""Read-only preparation of the next original-author entry case; no inference run."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[5]
C = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925'
T = C / 'training'
E = Path(__file__).resolve().parent

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ref(path, first=None, last=None, key=None):
    result = {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}
    if first is not None:
        lines = path.read_text(encoding='utf-8').splitlines()
        result.update(lines=[first, last], excerpt='\n'.join(lines[first-1:last]))
    if key is not None:
        result['json_pointer_or_record'] = key
    return result

scan_path = T/'scenario_entry_resume_20261009/learned_wait_candidates.json'
scan = load(scan_path)
row = next(r for r in scan['candidates'] if r['scenario_id'] == 346)
registry_path = T/'author_correction_kb_alignment_20261007/entries/all_409_cases_correction_alignment.json'
registry = next(r for r in load(registry_path) if r['scenario_id'] == 346)
assert registry['author_correction_status'] == 'original_no_author_correction'
cases_path = T/'market_v2/cases.jsonl'
case = next(json.loads(line) for line in cases_path.read_text(encoding='utf-8').splitlines()
            if json.loads(line)['scenario_id'] == 346)
hpath = T/'bybit_history/bybit_linear_LTCUSDT_1h_1770249600000_1773792000000.json'
dpath = T/'bybit_history/bybit_linear_LTCUSDT_1d_1704067200000_1790467200000.json'
hourly = load(hpath)['bars']
daily = load(dpath)['bars']
permission = row['original_signal_D1']['close_time_ms']
deadline = permission + 30*3600000
daily_row = next(b for b in daily if b['open_time_ms'] == permission-86400000)
for k in ('open','high','low','close'):
    assert daily_row[k] == row['original_signal_D1'][k]
post = [b for b in hourly if permission <= b['open_time_ms'] < deadline]
assert len(post) == 30 and all(b['open_time_ms'] == permission+i*3600000 for i,b in enumerate(post))
first_range_touch = next((b for b in post if b['low'] <= row['level'] <= b['high']), None)
first_below_close = next((b for b in post if b['close'] < row['level_bounds'][0]), None)
first_full_below = next((b for b in post if b['high'] < row['level_bounds'][0]), None)

primary_near = ROOT/'knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/transcript_segment-0002.md'
primary_compression = ROOT/'knowledge/catalog/lectures/a596b3431b6f215ca6d00b62f7cc1c54fa2cca6621538e28e787fbb578eca455/source_unit-0002.md'
author_lp = T/'author_daily_false_breakout_20260929.json'
author_full = T/'author_confirmation_distance_129_195_20261002.json'
author_general_zone = T/'automatic_confirmation_zone_20261007/author_rule.json'
manifest_path = T/'ACTIVE_SCENARIO_MODEL.json'
manifest = load(manifest_path)
mapping_path = E/'entry_family_review_inputs.json'
mapping = load(mapping_path)
assert '346' not in mapping

excluded = {'source_code','source_checkpoint','revisions','initial_attempts','before_latest_307_guard',
            'before_daily_direction_restriction','pending_implementation','staged_code'}
searched = []
matches = []
pattern = re.compile(r'"scenario_id"\s*:\s*346\b|"346"\s*:|№\s*346\b')
for p in sorted(T.rglob('*.json')):
    if excluded.intersection(p.relative_to(T).parts):
        continue
    if not any(s in p.name.lower() for s in ('author','correction','review_inputs')):
        continue
    if p.stat().st_size > 2_000_000:
        continue
    searched.append(p.relative_to(ROOT).as_posix())
    lines = p.read_text(encoding='utf-8').splitlines()
    found = [i for i,line in enumerate(lines,1) if pattern.search(line)]
    if found:
        matches.append({**ref(p), 'matching_lines': found})

data_sources = [hpath,dpath,cases_path,scan_path,registry_path,
                T/'anchor_reviews_306_409.jsonl', manifest_path,mapping_path,
                C/'images/1D_346.jpg',C/'images/1H_346.jpg',author_lp,author_full,
                author_general_zone,T/'scenario_entry_resume_20261009/learned_wait_H1_verification.json']
for p in data_sources:
    previous = scan.get('source_sha256', {}).get(p.relative_to(ROOT).as_posix())
    if previous is not None:
        assert sha(p) == previous, p
runtime_paths = [ROOT/'knowledge_bot'/f for f in ('active_scenario_model.py',
    'scenario_author_daily_atr.py','scenario_reviewed_entry_family.py',
    'scenario_entry_execution.py','unified_setup_pipeline.py')]
historic_code_changes = [p.relative_to(ROOT).as_posix() for p in runtime_paths
    if scan.get('code_sha256', {}).get(p.relative_to(ROOT).as_posix()) != sha(p)]

report = {
  'schema': 'next_case346_original_entry_source_review_v1',
  'scenario_id':346, 'scope':'Source-only preparation; no new runtime prediction or minute replay.',
  'runtime_changed':False,'labels_changed':False,'model_changed':False,'new_public_calls':0,
  'automatic_order_execution_allowed':False,
  'original_author_annotations':{
    'kind':'original_image_caption_not_new_individual_author_correction',
    'images_visually_inspected':True,
    'D1':['18 февраля 2026 ltc','1) поджатие сверху','2) закрытие близко к уровню'],
    'H1':['накопление','закрытие дневки','твх: сразу после закрытия дневки'],
    'interpretation':'The caption selects an immediate SHORT at the original D1 close. The marked H1 price is still above the lower working level; it does not say to wait for that level to break.',
    'registry_status':registry['author_correction_status'],
    'later_individual_correction_found':False,
    'agent_alignment_not_author_quote':row['annotation_anchor_review'],
  },
  'market_identity':{'symbol':'LTCUSDT','category':'linear','level':row['level'],
       'level_bounds':row['level_bounds'],'signal_D1':row['original_signal_D1'],
       'permission_ms':permission,'permission_utc':row['label_cutoff_utc'],
       'deadline_ms':deadline,'deadline_utc':'2026-02-20T06:00:00+00:00',
       'split':case['split'],'supplied_level_not_autonomous_discovery':True},
  'at_original_boundary':{
    'price':53.28,'quote_kind':'last_closed_H1_and_D1_close_not_assumed_fill',
    'D1_counts':row['D1_counts'],
    'counted_prerequisite_ids':[f['prerequisite_id'] for f in row['counted_prerequisites']],
    'price_on_incoming_side_for_short':True,
    'distance_price_percent':row['D1_close_signed_distance_percent'],
    'distance_prior_author_D1_ATR':row['D1_close_absolute_distance_prior_author_ATR'],
    'prior_author_D1_ATR':row['author_D1_ATR_before_signal_bar'],
    'closed_signal_D1_low_above_entire_working_band':daily_row['low']>row['level_bounds'][1],
    'original_D1_is_neither_working_level_LP_nor_body_breakout':True,
    'learned_readiness':row['at_label_model_readiness'],
    'D1_continuation':row['at_label_daily_breakout_continuation'],
  },
  'source_context':[
    {**ref(primary_near,7,119),
      'interpretation':'Closing near the level is a breakout premise in D1 ATR units (<0.5; approximately <=0.2 described as favourable). It is not the execution 0.2–0.3 percent zone and does not itself authorize immediate pre-break entry for every chart.',
      'case_relation':'0.1895088 prior D1 ATR supports the captioned near-close premise despite price distance0.8747445%.'},
    {**ref(primary_compression,437,511),
      'interpretation':'Compression is toward an existing level. The lecture discusses stop orders at the breakout and the risk of entering beforehand; its description of traders who anticipate a break is not a universal early-entry permission.',
      'case_relation':'Supports compression as SHORT premise; precise entry timing still comes from this original H1 caption. Latest author pair rule has priority over older idealized counts/shapes.'},
    {**ref(author_lp,key='author_teaching / runtime_requirements'),
      'interpretation':'0.2–0.3% after a distant D1 false breakout is scoped to that family. №346 signal D1 never reaches the working band, so this does not establish that its original pre-break entry is withdrawn. Historical PNbody/TR14 conventions in this old file are superseded and are not used here.'},
    {**ref(author_full,key='question / corrections'),
      'interpretation':'The withdrawal129 / zone195 reply addresses entry after a full H1 confirmation. It does not explicitly withdraw346 before the working-level break.'},
    {**ref(author_general_zone,key='original_question_context / conditions / limits'),
      'interpretation':'General195 zone applies to matching extended approach, unresolved chop, prior H1 ATR and first full outgoing H1. Do not universalize it to every original D1-close entry.'},
  ],
  'existing_H1_scan':{
    'source':ref(scan_path,key='candidates[scenario_id=346]'),
    'first_sampled_signal':row['raw_first_chronological_signal'],
    'first_sampled_signal_is_not_proven_first_M1_or_tick_signal':True,
    'historical_scan_model_sha256':scan['model_sha256'],
    'current_active_model_sha256':manifest['model_sha256'],
    'current_runtime_files_differing_from_historical_scan':historic_code_changes,
    'no_new_current_public_result_claimed':True,
    'current_source_bound_entry_family_review_ids':list(mapping),
    'case346_has_entry_family_review':False,
  },
  'causal_history_availability':{
    'post_D1_closed_H1_count_in_original_30h':len(post),
    'post_D1_H1_no_gaps':True,
    'first_range_touch_H1_retrospective_only':first_range_touch,
    'first_close_below_entire_band_H1':first_below_close,
    'first_whole_H1_below_band':first_full_below,
    'M1_named_cache_paths_found':[p.relative_to(ROOT).as_posix() for p in T.rglob('*LTCUSDT*1m*.json')],
    'M1_data_downloaded_in_this_task':False,
    'intrabar_minimum_used_as_execution':False,
  },
  'current_code_locations':[
    {**ref(ROOT/'knowledge_bot/unified_setup_pipeline.py',121,209),
      'finding':'Learned WAIT returns before incoming-breakout routing; even learned readiness needs an observed breakout for the listed incoming families, so boosting the SHORT probability alone does not define immediate D1-close execution.'},
    {**ref(ROOT/'knowledge_bot/scenario_entry_execution.py',32,96),
      'finding':'D1 continuation requires a body crossing. Correctly absent in346; loosening this general selector is not a source-supported fix.'},
    {**ref(ROOT/'knowledge_bot/scenario_author_daily_atr.py',20,59),
      'finding':'Current outer entry-family wrapper is optional and source-bound; current mapping contains only74/380. Neither of those two triggers describes346.'},
  ],
  'author_search':{'method':'Original all409 registry plus focused current author/correction/review-input JSON files <=2MB; archives excluded, no claim of a new complete historical audit.',
       'searched_paths':searched,'matching_records':matches},
  'assessment':{
    'classification':'explicit_original_pre_break_D1_close_family_not_yet_executed',
    'source_timing_is_clear':True,
    'later_zone_rule_proven_to_cancel_this_original_entry':False,
    'generic_early_entry_selector_established':False,
    'minute_replay_is_not_required_to_identify_boundary_mismatch':True,
    'minute_replay_cannot_decide_family_or_author_intent':True,
    'not_established':'A generic criterion selecting every pre-break D1-close entry, and a universal price-distance cap for this particular family, are not established by the read sources. Do not invent either or apply0.3% globally.'},
  'next_action':{
    'recommended':'Treat346 as the next bounded original-caption family review: immediate execution at original D1 permission boundary, before the working-level break, preserving selected D1SHORT and existing independent restrictions. First compare current public boundary00:00 with the caption; any implementation requires an explicit source-bound family instead of weakening the model/tie/body-cross selector.',
    'following_validation':'If this original family is carried into runtime, use mirrored exact-boundary/no-late-catch-up/source/causality tests, then a 30h actual-M1-open replay for dedup and alternative signals. A minute replay can measure observed current behavior, not choose or disprove the author family.',
    'questions_asked_in_this_task':0,'production_activation_requested':False},
  'source_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in data_sources},
  'current_code_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in runtime_paths},
  'producer_sha256':sha(Path(__file__)),
}
out = E/'next_case346_source_review.json'
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'path':out.relative_to(ROOT).as_posix(),'sha256':sha(out),
    'author_files_searched':len(searched),'matching_author_files':len(matches),
    'first_touch_closed_at_ms':None if first_range_touch is None else first_range_touch['close_time_ms'],
    'first_full_below_closed_at_ms':None if first_full_below is None else first_full_below['close_time_ms'],
    'M1_named_cache_paths':report['causal_history_availability']['M1_named_cache_paths_found']},ensure_ascii=False))
