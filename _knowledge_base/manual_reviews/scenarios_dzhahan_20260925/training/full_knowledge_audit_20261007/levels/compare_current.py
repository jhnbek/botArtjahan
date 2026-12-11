"""Compare current levels against every saved reference; no threshold fitting."""
from __future__ import annotations
import hashlib
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[6]
OUT=Path(__file__).resolve().parent/'current_recalculation'
REVIEW=ROOT/'_knowledge_base/manual_reviews'
sys.path.insert(0,str(ROOT/'knowledge_bot'))
from build_level_feedback_statistics import read_records
from chart_level_modes import closed_candle_rows,rejected_contact_constraints
from level_discovery import Bar,DiscoveryParams,discover_levels

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    current=read(OUT/'selection_report.json')
    previous_path=REVIEW/'type_confluence_20260925/historical/selection_report.json'
    previous=read(previous_path)
    anchors=read(REVIEW/'anchor_size_review_20260925/review.json')['examples']
    refs=read(REVIEW/'spacing_and_rejections_20260924/review.json')
    snap=read(OUT/'snapshot.json')
    asof=int(datetime.fromisoformat(current['as_of'].replace('Z','+00:00')).timestamp()*1000)
    rows=closed_candle_rows(snap['bars'],as_of_ms=asof)
    bars=[Bar(int(r['open_time_ms']),*[float(r[k]) for k in ('open','high','low','close','volume')]) for r in rows]
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    constraints=rejected_contact_constraints(read_records(journal),('bybit','BTCUSDT','1d'))
    raw=discover_levels(bars,DiscoveryParams(nearest_window_atr=float('inf'),excluded_contacts=constraints,
                                           working_selection=False),interval='1d',as_of_ms=asof)
    assert len(raw)==current['counts']['raw_candidates']
    channels={(c['lower'],c['upper'],c['start_time'],c['end_time']):c
              for lv in raw for c in lv.structure.get('channels',[])}
    channel_rows=[]
    for ref in refs['channels']:
        matches=[c for c in channels.values() if abs(c['lower']/ref['lower']-1)<=.001
                 and abs(c['upper']/ref['upper']-1)<=.001
                 and c['end_time'][:10]>=ref['start'] and c['start_time'][:10]<=ref['end']]
        nearest=min(channels.values(),key=lambda c:max(abs(c['lower']/ref['lower']-1),abs(c['upper']/ref['upper']-1)),default=None)
        channel_rows.append({'reference':ref,'matching_automatic_channels':matches,'closest_boundary_pair':nearest,
                             'match_policy':'both_boundaries_within_0.1_percent_and_any_date_overlap'})
    general=current['general_selected_levels'];final=current['full_selected_levels']
    general_audit={r['price']:r for r in current['general_audit']}
    final_audit={r['price']:r for r in current['final_audit']}
    raw_map={v.price:v for v in raw}
    anchor_rows=[]
    for ref in anchors:
        price=ref.get('robot_price',ref.get('observed_origin_high',ref.get('manual_price')))
        exact=raw_map.get(price)
        nearby=[v for v in raw if abs(v.price/price-1)<=.002]
        anchor_rows.append({'reference':ref,'reference_price_for_lookup':price,
           'exact_raw_candidate':None if exact is None else {'price':exact.price,'bsu_time':exact.bsu_time,'tags':exact.basis_tags},
           'general_decision':general_audit.get(price),'final_decision':final_audit.get(price),
           'nearby_candidates':[{'price':v.price,'bsu_time':v.bsu_time,'tags':v.basis_tags,
                                 'general_decision':general_audit.get(v.price),'final_decision':final_audit.get(v.price)} for v in nearby],
           'nearest_general':min(general,key=lambda v:abs(v['price']/price-1)),
           'nearest_final':min(final,key=lambda v:abs(v['price']/price-1))})
    comparisons=[]
    for ref in current['reference_comparison']:
        price=ref['user_price']
        comparisons.append({'reference':ref,
          'raw_candidates_within_0_2_percent':[{'price':v.price,'bsu_time':v.bsu_time,'tags':v.basis_tags} for v in raw if abs(v.price/price-1)<=.002],
          'general_all_type_matches':[{'price':v['price'],'bsu_time':v['bsu_time'],'tags':v['basis_tags']} for v in general if abs(v['price']/price-1)<=.002],
          'final_all_type_matches':[{'price':v['price'],'bsu_time':v['bsu_time'],'tags':v['basis_tags']} for v in final if abs(v['price']/price-1)<=.002]})
    diffs={}
    for key in ('general_selected_levels','full_selected_levels'):
        before={v['price'] for v in previous[key]};after={v['price'] for v in current[key]}
        audit=general_audit if key=='general_selected_levels' else final_audit
        diffs[key]={'removed':[{'price':p,'current_decision':audit.get(p)} for p in sorted(before-after)],
                    'added':[{'price':p,'current_decision':audit.get(p)} for p in sorted(after-before)]}
    old_refs={r['user_price'] for r in previous['reference_comparison']}
    new_refs={r['user_price'] for r in current['reference_comparison']}
    old_journal=[value for key,value in previous['sha256'].items() if key.endswith('user_level_feedback.jsonl')]
    checks={'same_reference_prices':old_refs==new_refs,'same_journal_sha256':old_journal==[sha(journal)],
            'same_source_snapshot':sha(REVIEW/'type_confluence_20260925/historical/snapshot.json')==sha(OUT/'snapshot.json'),
            'same_closed_bar_count':previous['closed_bars']==current['closed_bars'],
            'same_retained_bar_count':previous['history_window']['retained_count']==current['history_window']['retained_count']}
    assert all(checks.values()),checks
    result={'source_as_of':current['as_of'],'read_only_runtime':True,'input_parity':checks,
       'previous_counts':previous['counts'],'current_counts':current['counts'],
       'all_type_reference_count':len(comparisons),'all_type_matched_with_constraints':sum(bool(r['final_all_type_matches']) for r in comparisons),
       'all_type_matched_general':sum(bool(r['general_all_type_matches']) for r in comparisons),
       'anchor_count':len(anchor_rows),'raw_automatic_channel_count':len(channels),
       'author_channel_count':len(channel_rows),'matched_author_channels':sum(bool(r['matching_automatic_channels']) for r in channel_rows),
       'references':comparisons,'anchors':anchor_rows,'channels':channel_rows,'changed_levels':diffs,
       'sources_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in
         [previous_path,OUT/'selection_report.json',REVIEW/'anchor_size_review_20260925/review.json',
          REVIEW/'spacing_and_rejections_20260924/review.json',journal,Path(__file__)]},
       'limits':['Known examples used in development; not an independent generalization metric.',
                 'Channels compare all raw discovered candidates before final spacing/rejections.',
                 'All type matches are reported separately from mirror/limit-only selection_report.',
                 'Saved old code hashes do not all match available historical code; report differences do not identify one causal code line.']}
    (OUT/'comparison_current_vs_checkpoint.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'raw_current_levels.json').write_text(json.dumps([asdict(v) for v in raw],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k in ['input_parity','current_counts','all_type_reference_count','all_type_matched_with_constraints','all_type_matched_general','anchor_count','raw_automatic_channel_count','author_channel_count','matched_author_channels']},ensure_ascii=True))

if __name__=='__main__':main()
