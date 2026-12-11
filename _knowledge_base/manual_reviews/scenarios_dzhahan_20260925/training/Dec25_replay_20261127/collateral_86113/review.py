"""Read-only frozen-input collateral review; no selector/discovery/PN calls."""
import json, hashlib, html
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / 'knowledge_bot').is_dir())
T = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
DAY = 86400000
sources = {}
def read(p):
    p = Path(p); raw = p.read_bytes()
    sources[p.relative_to(ROOT).as_posix()] = hashlib.sha256(raw).hexdigest()
    return raw.decode('utf-8-sig')
def load(p): return json.loads(read(p))
def save(name, obj): (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def compact(r):
    keys = ['price','bsu_index','bsu_time','decision','reasons','strength_score','native_admission_strength_score','representative_price','representative_bsu_time','stronger_price','neighbor_ATR_postfilter']
    return {k:r[k] for k in keys if k in r}

market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
bars=load(market_path)['bars']
audits={m:load(T/f'Dec25_replay_20261127/selection/{m}/selection_audit.json') for m in ['baseline','trial']}
selected={m:load(T/f'Dec25_replay_20261127/selection/{m}/selector_selected_levels.json') for m in ['baseline','trial']}
rows={m:next(x for x in a if x['price']==86113.6) for m,a in audits.items()}
s=next(x for x in selected['trial'] if x['price']==86113.6)
pref_path=T/'author_Aug29_neighbor_20261127/source_preferences_v47.json'
pref_text=read(pref_path); pref=json.loads(pref_text)
journal_path=ROOT/'_knowledge_base/user_level_feedback.jsonl'; journal_text=read(journal_path)
inventory_path=T/'level_group_coverage_20261123/source_inventory.json'; inventory_text=read(inventory_path)
reply=load(T/'contact_density_review_20261020/author_reply.json')
prior=load(T/'representative_priority_20261124/collateral_review/report.json')
kb_path=ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
kb_lines=read(kb_path).splitlines()
engine_path=T/'author_Aug29_neighbor_20261127/candidate/engine/level_selection.py'
engine_lines=read(engine_path).splitlines()
own=rows['trial']['independent_strength']; native=s['structure']
last_chop=max(max(x['indices']) for x in native['chopping_runs'])
end=next(i for i in range(last_chop+1,429) if bars[i]['low']>86113.6 or bars[i]['high']<86113.6)
fact_indices=sorted(set([22,29,31,152,173,399,405,406,407,*range(419,429)]))
facts=[dict(index=i, date=bars[i]['open_time'][:10], OHLC={k:bars[i][k] for k in ['open','high','low','close']}, actual_close_ms=bars[i]['open_time_ms']+DAY) for i in fact_indices]
checks={
 'exact_Low_13Nov2024':bars[22]['open_time'][:10]=='2024-11-13' and bars[22]['low']==86113.6 and native['kind']=='L',
 'baseline_unresolved_chop':rows['baseline']['reasons']==['unresolved_chop'],
 'trial_kept':rows['trial']['decision']=='kept',
 'own_score_unchanged':rows['baseline']['strength_score']==rows['trial']['strength_score'],
 'native_score_unchanged':rows['baseline']['native_admission_strength_score']==rows['trial']['native_admission_strength_score'],
 'reactions_unchanged':rows['baseline']['reaction_episodes']==rows['trial']['reaction_episodes'],
 'no_exact_price_or_date_in_v47_or_journal':all(t not in txt for t in ['86113','86 113','2024-11-13'] for txt in [pref_text,journal_text]),
 'prior_audit_same_identity_not_author_label':prior['rows'][0]['identity']['price']==86113.6,
 'chop_end_20Dec':end==424 and bars[end]['open_time'][:10]=='2025-12-20',
 'chop_end_closed_by_cutoff':bars[end]['open_time_ms']+DAY<=own['as_of_ms'],
 'Apr13_identity_distinct':bars[173]['high']==86099 and bars[173]['open_time'][:10]=='2025-04-13' and 173!=22,
 'native_Apr13_not_ordinary':not any(e.get('index')==173 and e.get('confirms_level') for e in native['events']),
 'own_Apr13_diagnostic_only':any(e.get('index')==173 and e.get('confirms_level') for e in own['profile']['events']),
 'question_not_sent':True,
}
context={
 'exact_identity':facts[0], 'wick':'L', 'side_field':'mirror',
 'author_source_status':'No exact verdict found in v47, journal, inventory or earlier bounded collateral review. Absence is neither approval nor rejection.',
 'search_scope':{'v47_price_matches':pref_text.count('86113'),'journal_price_matches':journal_text.count('86113'),'inventory_price_matches':inventory_text.count('86113')},
 'Apr13_rejection':reply,
 'scope_boundary':'Apr13 High86099 rejection concerns its two reviewed Apr13/Dec2 contacts. No source authorizes transferring it to Nov13 Low86113.6, deleting the whole price area, or forbidding every pair of distant contacts.',
 'primary_KB':[{'path':kb_path.relative_to(ROOT).as_posix(),'lines':[57,87],'text':'\n'.join(kb_lines[56:87]),'interpretation':'Prior history and later contacts can strengthen an existing level; this is not exact approval of this origin or a guarantee of working selection.'}],
 'mechanism_source':{'path':engine_path.relative_to(ROOT).as_posix(),'lines':[334,368],'text':'\n'.join(engine_lines[333:368])},
 'audit_comparison':{m:compact(r) for m,r in rows.items()},
 'actual_causal_neighbors':{m:[compact(x) for x in a if x['price'] in [84250,91981.4,91856.3]] for m,a in audits.items()},
 'mechanism':'Baseline rejects unresolved_chop. Trial allows a whole closed bar beyond the line to end the latest chop: index424/20Dec, available21Dec. Own/native scores and reaction episodes are unchanged. Trial86113 passes neighbor ATR and rejects84250. 91981.4 is separately rejected in favor of91856.3, not86113.6.',
 'raw_legacy_flags':'repeated_chop/currently_chopped remain true in stored profile; they preserve historical classification. The current closed-bar eligibility check ends that chop without manufacturing an LP or an entry.',
 'own_vs_native':{'own_ordinary_contacts':own['touch_entry_evidence']['ordinary_contacts'],'own_LP_patterns':own['touch_entry_evidence']['LP_confirmations'],'native_confirming_events':[e for e in native['events'] if e.get('confirms_level')],'native_reactions':rows['trial']['reaction_episodes'],'native_foreign_Apr13':[e for e in native['events'] if 173 in e.get('indices',[])],'own_chop_reinforcement':own.get('chop_reinforcement_evidence')},
 'geometry':facts,
 'remaining_question':'The distinct Nov13 origin has not been directly author reviewed; do its origin reaction and later dated contacts warrant working status despite the nearby separately rejected Apr13 origin? No negative or positive training label is created.',
}
save('evidence.json',context)

# Four independent windows, each with actual OHLC ticks and explicit calendar dates.
windows=[(18,32,'Origin: November 2024'),(148,156,'Mirror contact: March 2025'),(170,177,'Separate rejected origin: April 2025'),(395,428,'December reinforcement and chop end')]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1140" viewBox="0 0 1400 1140">','<rect width="1400" height="1140" fill="white"/>','<style>text{font-family:Arial,sans-serif;fill:#182331}.axis{stroke:#ccd4dd}.level{stroke:#a12731;stroke-dasharray:7 4}</style>','<text x="50" y="30" font-size="20">BTCUSDT Bybit D1 — 86113.6 / Low 2024-11-13</text>','<text x="50" y="52" font-size="13">Real frozen OHLC; left tick = open, right tick = close. Separate windows; no invented bars.</text>']
for panel,(lo,hi,title) in enumerate(windows):
 top=90+panel*260; left=95; width=1210; height=180
 subset=bars[lo:hi+1]; ymin=min(min(b['low'] for b in subset),86113.6); ymax=max(max(b['high'] for b in subset),86113.6); pad=(ymax-ymin)*.08;ymin-=pad;ymax+=pad
 def y(v):return top+height-(v-ymin)/(ymax-ymin)*height
 svg.append(f'<text x="50" y="{top-13}" font-size="16">{html.escape(title)}</text>')
 for j in range(5):
  value=ymin+(ymax-ymin)*j/4; yy=y(value);svg.append(f'<line x1="{left}" y1="{yy}" x2="1320" y2="{yy}" class="axis"/><text x="20" y="{yy+4}" font-size="11">{value:.0f}</text>')
 yy=y(86113.6);svg.append(f'<line x1="{left}" y1="{yy}" x2="1320" y2="{yy}" class="level"/><text x="1323" y="{yy+4}" font-size="11">86113.6</text>')
 for j,b in enumerate(subset):
  x=left+(j+.5)*width/len(subset); tick=min(7,width/len(subset)*.22);color='#167064' if b['close']>=b['open'] else '#6d4288'
  svg.append(f'<path d="M{x},{y(b["high"])} V{y(b["low"])} M{x-tick},{y(b["open"])} H{x} M{x},{y(b["close"])} H{x+tick}" fill="none" stroke="{color}" stroke-width="1.7"><title>{b["open_time"][:10]} O {b["open"]} H {b["high"]} L {b["low"]} C {b["close"]}</title></path>')
  if len(subset)<20 or j%3==0:svg.append(f'<text x="{x}" y="{top+height+17}" font-size="10" text-anchor="middle">{b["open_time"][5:10]}</text>')
  if lo+j in [22,152,173,406,424]:svg.append(f'<circle cx="{x}" cy="{y(b["low"] if lo+j in [22,406,424] else b["high"])}" r="4" fill="none" stroke="#b02b30" stroke-width="2"/>')
svg.append('</svg>');(OUT/'OHLC_86113.svg').write_text('\n'.join(svg),encoding='utf-8')
# Raster export uses the same numeric OHLC input; this is a scientific chart,
# not a generative illustration. PNG permits an actual visual review.
from PIL import Image, ImageDraw, ImageFont
im=Image.new('RGB',(1400,1140),'white'); draw=ImageDraw.Draw(im)
font_path='C:/Windows/Fonts/arial.ttf'
fonts={n:ImageFont.truetype(font_path,n) for n in [11,13,16,20]}
def txt(x,y,t,n=13,fill='#182331'):draw.text((x,y),t,font=fonts[n],fill=fill)
txt(50,12,'BTCUSDT Bybit D1 — 86113.6 / Low 2024-11-13',20)
txt(50,42,'Frozen real OHLC: left tick = open; right tick = close. Red circles identify the dated bars.',13)
for panel,(lo,hi,title) in enumerate(windows):
 top=90+panel*260;left=95;width=1210;height=180;subset=bars[lo:hi+1]
 ymin=min(min(b['low'] for b in subset),86113.6);ymax=max(max(b['high'] for b in subset),86113.6);pad=(ymax-ymin)*.08;ymin-=pad;ymax+=pad
 def y(v):return top+height-(v-ymin)/(ymax-ymin)*height
 txt(50,top-24,title,16)
 for j in range(5):
  value=ymin+(ymax-ymin)*j/4;yy=y(value);draw.line((left,yy,1320,yy),fill='#ccd4dd');txt(20,yy-6,f'{value:.0f}',11)
 yy=y(86113.6)
 for xx in range(left,1320,12):draw.line((xx,yy,min(xx+7,1320),yy),fill='#a12731',width=2)
 txt(1323,yy-6,'86113.6',11)
 for j,b in enumerate(subset):
  x=left+(j+.5)*width/len(subset);tick=min(7,width/len(subset)*.22);color='#167064' if b['close']>=b['open'] else '#6d4288'
  draw.line((x,y(b['high']),x,y(b['low'])),fill=color,width=2);draw.line((x-tick,y(b['open']),x,y(b['open'])),fill=color,width=2);draw.line((x,y(b['close']),x+tick,y(b['close'])),fill=color,width=2)
  if len(subset)<20 or j%3==0:txt(x-15,top+height+5,b['open_time'][5:10],11)
  if lo+j in [22,152,173,406,424]:
   yy=y(b['low'] if lo+j in [22,406,424] else b['high']);draw.ellipse((x-5,yy-5,x+5,yy+5),outline='#b02b30',width=2);txt(x-15,top+height+25,b['open_time'][5:10],11,'#a12731')
im.save(OUT/'OHLC_86113.png')
question='BTC D1, срез после закрытия 24 декабря 2025. Какой статус вы дали бы линии 86 113,6 по Low13Nov2024 — рабочая, только локальная или не выбирать — и какой признак определяет это решение? Бар13Nov: O87968 H93400 L86113.6 C90411.2; далее на графике High86088 от23Mar2025 и Low86148.4 от2Dec2025. После пересечений15–19Dec весь бар20Dec находится выше линии. Нужна оценка именно этого основания; прежний отказ отдельному High86099 от13Apr2025 на него не переносим.'
save('question_draft.json',{'status':'prepared_not_sent','question':question,'chart':'OHLC_86113.png','vector_chart':'OHLC_86113.svg','scope':'Exact origin quality and local/working status, not a request to repeat the resolved Apr13 verdict. No new author label until reply.'})
read(Path(__file__))
for p,h in list(sources.items()):
 checks['stable_input:'+p]=hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
save('report.json',{'schema':'Dec25_exact86113_collateral_source_review_v1','all_checks_passed':all(checks.values()),'checks':checks,'summary':context['mechanism'],'identity':{'price':86113.6,'date':'2024-11-13','wick':'L','full_index':22},'source_verdict':context['author_source_status'],'scope_boundary':context['scope_boundary'],'not_author_approved':True,'not_author_rejected':True,'question_prepared_not_sent':True,'no_selector_discovery_PN_calls':True,'source_hashes':sources,'artifacts':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.name!='report.json'}})
print(json.dumps({'all_checks_passed':all(checks.values()),'checks':len(checks),'chop_end_index':end,'out':str(OUT)},ensure_ascii=False))
