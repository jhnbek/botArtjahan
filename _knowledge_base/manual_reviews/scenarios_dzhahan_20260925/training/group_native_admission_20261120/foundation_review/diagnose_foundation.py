"""Read-only source/clock diagnosis. No selector or PN replay, no runtime change."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
sys.path.insert(0, str(STAGE))
import common as c


def compact(row):
    evidence = row['origin_evidence']
    mirror = evidence.get('own_mirror_witness') or evidence.get('independent_mirror_group_admission')
    group = mirror.get('formation_group', mirror) if mirror else None
    own = row['independent_strength']
    return dict(price=row['price'], bsu_index=row['bsu_index'], decision=row['decision'], reasons=row['reasons'],
        confirmed_inflection=row['confirmed_inflection'], origin_valid=evidence['valid'],
        origin_reaction_count=len(evidence.get('own_reactions', [])),
        PN_foundation=evidence.get('confirmed_PN_research_route'),
        separated_stopping_group=evidence.get('separated_stopping_group'),
        ordinary_mirror_group=({k: group.get(k) for k in ('indices', 'contacts', 'known_index', 'known_at_ms')} if group else None),
        native_episodes=[dict(index=e['best']['index'], end_index=e['end_index'],
            known_index=e['best']['known_index'], basis=e['best']['stopping_context']['basis']) for e in row['reaction_episodes']],
        native_stops=[{k:s.get(k) for k in ('index','kind','known_index','basis')} for s in row['stopping_contacts']],
        own_contact_counts={k:own['touch_entry_evidence'][k] for k in ('ordinary_contact_count','LP_pattern_count','confirmation_count')},
        own_strength=own['score'], channel_context=row.get('channel_context'))


def main():
    started = time.perf_counter()
    snapshot_path=c.BASE/'public_result/snapshot.json'
    raw_path=c.BASE/'public_result/preselection.json'
    frames_path=c.BASE/'public_result/guarded_frames.json'
    journal=c.ROOT/'_knowledge_base/user_level_feedback.jsonl'
    author_review=c.ROOT/'_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json'
    lecture=c.ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md'
    prior_group=c.T/'native_start_priority_20261120/next_quality_review/new_level_source_review.json'
    source_paths=[snapshot_path,raw_path,frames_path,journal,author_review,lecture,prior_group,c.MARKET,c.PREFS,Path(__file__),STAGE/'common.py',
                  *sorted((c.BASE/'candidate').rglob('*.py'))]
    bindings={c.rel(p):c.sha(p) for p in source_paths}
    snapshot=c.read(snapshot_path); raw=c.read(raw_path); frames=c.read(frames_path)
    records={r['price']:r for r in snapshot['selection_audit']}; raw_by={r['price']:r for r in raw}
    offset=snapshot['breakout_attribution']['working_offset']
    inflection=deepcopy(raw_by[81787.0]['inflection_check'])
    lines=journal.read_text(encoding='utf-8-sig').splitlines()
    accepted=json.loads(lines[105]); marker_rejection=json.loads(lines[134])
    l09=next(r for r in c.read(author_review)['levels'] if r['id']=='L09')
    source_group=c.read(prior_group)
    models=c.package(c.BASE/'candidate','_group_foundation_clock_diagnostic')
    d=models['engine.level_discovery']
    market=[b for b in c.read(c.MARKET)['bars'] if b['open_time_ms']+c.DAY<=snapshot['as_of_ms']]
    bars=[d.Bar(b['open_time_ms'],*(b[k] for k in ('open','high','low','close')),0.0) for b in market]
    fresh=[]
    for closed in (570,574):
        values=next(frame['params'] for frame in frames['frames'] if frame['closed_count']==closed)
        params=d.DiscoveryParams(**deepcopy(values))
        anchors=d.inflection_anchors(bars[:closed],params)
        anchor=anchors.get((560,'H'))
        fresh.append(dict(closed_count=closed,as_of_ms=market[closed-1]['open_time_ms']+c.DAY,
            accepted_origin_index=560,confirmed=anchor is not None,anchor=anchor,
            guarded_params_sha256=__import__('hashlib').sha256(json.dumps(values,sort_keys=True).encode()).hexdigest(),
            cached_guarded_params_only=True,current_tags_imported=False,new_PN_runs=0))
    c.save(OUT/'closed_inflection_frames.json',dict(frames=fresh,source_hashes={c.rel(p):c.sha(p) for p in (c.MARKET,frames_path)}))
    held=[x['index']+offset for x in inflection['held_retests']]
    known=inflection['confirmation_index']+offset
    controls=[compact(records[p]) for p in (81787.0,115750.0,71805.2,104203.9,62216.4,67300.1,74900.0,117896.7,88560.1,85211.1,114710.0)]
    checks={
        'full701_closed_and687_candidates':len(market)==701 and len(records)==687,
        'guarded_frames_bind_same_market':frames['source_market_sha256']==c.sha(c.MARKET),
        'J106_explicit_origin_5May_preserved_through_LP2':accepted['human_bsu_date']==dict(year=2026,month=5,day=5)
            and all(x['user_keeps_original_bsu'] for x in accepted['human_false_breakouts']),
        'J106_and_L09_same_author_explanation':accepted['human_explanation']==l09['statement'],
        'J135_rejects_marker_only_not_level':marker_rejection['scope']=='bar_marker_only' and marker_rejection['bsu']['index']==560,
        '81787_current_inflection_known573_and_uses567':known==573 and 567 in held,
        '81787_held_retest_predates_joint_confirmation':max(held)<known,
        'fresh570_has_no_confirmed81787_inflection':fresh[0]['confirmed'] is False,
        'fresh574_confirms81787_at573':fresh[1]['confirmed'] and fresh[1]['anchor']['confirmation_index']==573,
        'fresh574_confirms_same_retest_dependency':fresh[1]['confirmed'] and [x['index'] for x in fresh[1]['anchor']['held_retests']]==held,
        'target115750_has_no_inflection_certificate':records[115750.0]['confirmed_inflection'] is False,
        'target115750_has_real_ordinary_group_not_nonexistent_level':bool(records[115750.0]['origin_evidence']['separated_stopping_group']),
        'accepted_group_controls_need_no_mandatory_inflection':all(records[p]['decision']=='kept' and not records[p]['confirmed_inflection'] for p in (71805.2,104203.9,62216.4,67300.1)),
        'accepted_group_controls_need_no_mandatory_PN':all(not records[p]['origin_evidence'].get('confirmed_PN_research_route') for p in (71805.2,104203.9,62216.4,67300.1)),
        'historical_target_review_source_valid':source_group['all_checks_passed'],
        'all_source_bindings_unchanged':all(c.sha(c.ROOT/path)==digest for path,digest in bindings.items()),
    }
    textlines=lecture.read_text(encoding='utf-8-sig').splitlines()
    excerpts=[]
    for start,end,meaning in [(573,579,'Later trading and confirmations may establish a valid line after price originally crossed it.'),
            (585,595,'Compare actual entry opportunities and overall context; a PN label alone is insufficient.'),
            (619,645,'Repeated confirmations including LP strengthen a level; do not make PN mandatory.'),
            (651,673,'A local level between stronger boundaries may exist but be unsuitable as a main working level.')]:
        excerpts.append(dict(path=c.rel(lecture),line_start=start,line_end=end,text='\n'.join(textlines[start-1:end]),interpretation=meaning))
    report=dict(schema='joint_foundation_vs_channel_stop_quality_review_v1',all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=bindings,author_sources={'J106':accepted,'J135':marker_rejection,'L09':l09,'historical_target_group':source_group['source_record']},
        primary_KB_excerpts=excerpts,raw_inflection=dict(local_evidence=inflection,index_offset=offset,global_known_index=known,global_held_retests=held),
        controls=controls,fresh_prefix_file=c.rel(OUT/'closed_inflection_frames.json'),
        conclusions=[
            '81787 is explicitly retained from its May5 origin by the author after May10/11 LP2. May7/12 are valid later confirmations, not a reason to relocate that origin.',
            'The existing inflection proof is jointly completed at573 and depends on the disputed567 retest. Calling it already independently established before567 would be circular and backdated.',
            '115750 has a genuine ordinary group and mirror foundation. Its existence is not itself evidence that it is an appropriate working level within a stronger channel.',
            'The former blanket incoming-stop veto was falsified by loss of81787. No new mandatory inflection/PN/large-origin filter is justified; accepted71805/104203/62216/67300 use other foundation routes.',
            'A separate qualified stop view scoped to the existing relational channel policy is a viable bounded hypothesis. Preserve physical episodes, own strength, native origin admission and all contacts. Do not claim universal author confirmation of this new predicate.',
            'Use the same qualified episodes/evidence for early channel checks and later exceptions. Compare both child and boundaries through the same score perspective. Existing inflection/PN exceptions remain unchanged; no new blanket exemption.',
            'Any qualified-view proof must retain the original delayed known_index and maximum dependencies. A current-asof relation does not establish a historical first-trade availability.',
            'Mirror/limit group evidence remains valid existence evidence. A proposed channel-only diagnostic is not a production price blacklist and must not silently erase those groups.'
        ],
        proposed_consumer_status='bounded hypothesis awaiting independent all687 replay and all source-bound gates',
        runtime_changed=False,selector_runs=0,new_PN_runs=0,active_promoted=False,algorithm_quality_improved_claimed=False,
        elapsed_seconds=time.perf_counter()-started)
    c.save(OUT/'report.json',report)
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),failed=[k for k,v in checks.items() if not v],fresh=[dict(closed=x['closed_count'],confirmed=x['confirmed']) for x in fresh],elapsed=report['elapsed_seconds'])))


if __name__=='__main__':main()
