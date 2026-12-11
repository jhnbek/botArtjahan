"""Actual OHLC-bar chart and bounded author-source audit; no selector replay."""
import hashlib
import html
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p/'knowledge/catalog/lectures').is_dir())
sys.path.insert(0,str(ROOT))
from PIL import Image, ImageDraw, ImageFont
from knowledge_bot.scenario_author_atr import closed_author_atr

T=ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
BASE=T/'native_breakout_attribution_20261021'
DAY=86400000
bindings={}


def bind(p):
    p=Path(p);bindings[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest();return p


def read(p):return json.loads(bind(p).read_text(encoding='utf-8-sig'))


snapshot=read(BASE/'result/snapshot.json')
raws=read(BASE/'result/preselection.json')
bars=[b for b in read(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
      if b['open_time_ms']+DAY<=snapshot['as_of_ms']]
raw=next(x for x in raws if x['price']==64137.1)
audit=next(x for x in snapshot['selection_audit'] if x['price']==64137.1)
consensus=read(ROOT/'_knowledge_base/manual_reviews/price_consensus_20260923/review.json')
channel=next(x for x in consensus['channels'] if x['id']=='C09')
for name in ('strong_levels_review_20260923','user_corrections_20260924','spacing_and_rejections_20260924','bar_rules_20260925'):
    read(ROOT/'_knowledge_base/manual_reviews'/name/'review.json')
weak=read(T/'weak_68839_continuation_20261020/author_reply.json')
pref=read(T/'author_origin_salience_20261022/source_preferences_v29.json')
jp=bind(ROOT/'_knowledge_base/user_level_feedback.jsonl')
journal=[json.loads(s) for s in jp.read_text(encoding='utf-8-sig').splitlines() if s.strip()]
exact_journal=[{'record':i+1,'action':x.get('action'),'price':x.get('price'),'note':x.get('note')}
               for i,x in enumerate(journal) if x.get('price') in (64137.1,64136)]
author_files=sorted(set(p for glob in ('author_reply*.json','author_*instruction*.json','author_*answer*.json','author_*confirmation*.json','author_instruction.json') for p in T.rglob(glob)))
pattern=re.compile(r'(?<!\d)64137(?:[.,]1)?(?!\d)|(?<!\d)64136(?:[.,]0)?(?!\d)|2026-08-06|2026-08-19|(?<!\d)(?:6|19)\s*августа',re.I)
answer_matches=[]
for p in author_files:
    d=read(p)
    for k,v in d.items():
        if k in ('verbatim','exact_user_answer','exact_reply','answer','user_answer','exact_answer') and isinstance(v,str) and pattern.search(v):
            answer_matches.append({'path':p.relative_to(ROOT).as_posix(),'field':k,'text':v})
primary=[]
for lecture,unit,a,b in [
 ('44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8','source_unit-0003.md',69,91),
 ('86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8','source_unit-0003.md',83,139)]:
    p=bind(ROOT/'knowledge/catalog/lectures'/lecture/unit)
    primary.append({'path':p.relative_to(ROOT).as_posix(),'lines':[a,b],
                    'text':'\n'.join(p.read_text(encoding='utf-8').splitlines()[a-1:b])})
for p in (ROOT/'knowledge_bot/scenario_author_atr.py',BASE/'candidate/pn.py',Path(__file__)):
    bind(p)


def observed(i):
    b=bars[i]
    history=[dict(x,close_time_ms=x['open_time_ms']+DAY) for x in bars[i-10:i]]
    atr=closed_author_atr(history,b['open_time_ms'],interval_ms=DAY)
    ratio=(b['high']-b['low'])/atr['value']
    return {'index':i,'date':b['open_time'][:10],**{k:b[k] for k in ('open','high','low','close')},
            'prior_author_ATR':atr['value'],'prior_ATR_cutoff_ms':b['open_time_ms'],
            'prior_ATR_input_indices':list(range(i-10,i)), 'range_ATR':ratio,
            'PN_by_existing_range_ge_1_8':ratio>=1.8,'known_at_ms':b['open_time_ms']+DAY}


observations=[observed(i) for i in (653,662,663,664,665,666,667,668)]
events=[{**{k:e.get(k) for k in ('kind','price','role','confirms_level','entry_context_only')},
         'index':e['index']+152,'known_index':e.get('known_index',e['index'])+152}
        for e in raw['structure']['events'] if 664<=e['index']+152<=667]

# One geometry definition feeds the SVG and PNG: high-low stem, left-open tick,
# right-close tick. No candle bodies or invented/interpolated price bars.
W,H=2000,1390
im=Image.new('RGB',(W,H),'white');draw=ImageDraw.Draw(im)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>']
fontcache={}


def text(x,y,s,size=23,color='#172637',bold=False):
    key=(size,bold)
    if key not in fontcache:fontcache[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
    draw.text((x,y),s,font=fontcache[key],fill=color)
    svg.append(f'<text x="{x:.2f}" y="{y+size*.91:.2f}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{html.escape(s)}</text>')


def line(points,color='#dbe2e8',width=1):
    draw.line(points,fill=color,width=width)
    svg.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x,y in points)}" fill="none" stroke="{color}" stroke-width="{width}"/>')


plotted=[]
def panel(x,y,w,h,start,end,title,label_every=5):
    ids=[i for i,b in enumerate(bars) if start<=b['open_time'][:10]<=end]
    plotted.extend(ids)
    lo=min([bars[i]['low'] for i in ids]+[62240]);hi=max([bars[i]['high'] for i in ids]+[65770]);pad=(hi-lo)*.09
    lo-=pad;hi+=pad
    left=x+100;right=x+w-40;top=y+54;bottom=y+h-50
    xx=lambda n:left+(right-left)*(n+.5)/len(ids)
    yy=lambda p:bottom-(p-lo)/(hi-lo)*(bottom-top)
    text(x+10,y,title,25,bold=True)
    step=1000 if hi-lo<10000 else 5000
    for p in range(math.ceil(lo/step)*step,math.floor(hi/step)*step+1,step):
        line([(left,yy(p)),(right,yy(p))]);text(x+5,yy(p)-12,f'{p:,}'.replace(',',' '),18,'#516171')
    for price,label,color in ((62240,'C09 62 240','#7d8790'),(65770,'C09 65 770','#7d8790'),(64137.1,'64 137,1','#7143b5')):
        line([(left,yy(price)),(right,yy(price))],color,2)
        text(right-145,yy(price)-24,label,18,color,True)
    for n,i in enumerate(ids):
        b=bars[i];xc=xx(n);color='#098363' if b['close']>=b['open'] else '#cf4d45';tick=min(11,(right-left)/len(ids)*.27)
        line([(xc,yy(b['low'])),(xc,yy(b['high']))],color,3)
        line([(xc-tick,yy(b['open'])),(xc,yy(b['open']))],color,3)
        line([(xc,yy(b['close'])),(xc+tick,yy(b['close']))],color,3)
        if n%label_every==0 or (n==len(ids)-1 and n%label_every>=2):text(xc-24,bottom+12,b['open_time'][8:10]+'.'+b['open_time'][5:7],17,'#516171')
        if i in (653,666):
            line([(xc,yy(b['low'])+5),(xc,yy(b['low'])+33)],'#7143b5',2)
            text(max(left,min(xc-65,right-145)),yy(b['low'])+35,'06.08 L64 137,1' if i==653 else '19.08 L64 136',18,'#7143b5',True)
    return ids


text(35,20,'BTC: минимум 6 августа и повтор цены 19 августа 2026',32,bold=True)
text(35,66,'Реальные D1 OHLC-бары: отметка слева — открытие, справа — закрытие. Зелёный: C ≥ O.',22)
text(35,100,'Серые линии — ранее указанный автором канал C09: 62 240–65 770 (3 июня — 19 августа).',22,'#516171')
panel(30,145,1940,525,'2026-07-15','2026-08-25','Контекст 15 июля — 25 августа',5)
panel(30,705,940,455,'2026-08-03','2026-08-09','Исходный минимум 6 августа',1)
panel(1010,705,960,455,'2026-08-15','2026-08-19','Перед ростом 19 августа',1)
text(45,1202,'06.08: O 64 627,3   H 64 980   L 64 137,1   C 64 288,4',24,bold=True)
text(45,1240,'19.08: O 64 693,2   H 70 052,6   L 64 136     C 69 305',24,bold=True)
text(45,1282,'17 августа рост уже начался; 19 августа тело бара также пересекло верхнюю границу канала 65 770.',21)
text(45,1320,'Источник: сохранённые исторические OHLC Bybit BTCUSDT. Все показанные бары закрыты; цены не дорисованы.',20,'#516171')
svg.append('</svg>')
svg_path=OUT/'BTC_64137_Aug6_Aug19.svg';png_path=OUT/'BTC_64137_Aug6_Aug19.png'
svg_path.write_text('\n'.join(svg)+'\n',encoding='utf-8');im.save(png_path)
question=('У линии 64 137,1 от минимума 6 августа 2026 минимум 19 августа почти повторился — 64 136. '
          'Вы бы выделили её как рабочую опору, или рост 19 августа относится к выходу из ранее указанного вами канала 62 240–65 770 и не подтверждает силу этой линии?')
by_i={o['index']:o for o in observations}
checks={
 'exact_origin_is_Aug6_Low_not_High':bars[653]['low']==64137.1 and bars[653]['high']==64980 and raw['structure']['kind']=='L',
 'Aug19_exact_OHLC':{k:bars[666][k] for k in ('open','high','low','close')}=={'open':64693.2,'high':70052.6,'low':64136.0,'close':69305.0},
 'author_channel_corrected_bounds':channel['lower']==62240 and channel['upper']==65770 and channel['end']=='2026-08-19',
 'prior_ATR_matches_saved_native_contacts':abs(by_i[653]['prior_author_ATR']-raw['structure']['atr_at_bsu'])<1e-9 and abs(by_i[666]['prior_author_ATR']-1009.08)<1e-8,
 'Aug6_not_PN_Aug17_Aug19_PN':not by_i[653]['PN_by_existing_range_ge_1_8'] and by_i[664]['PN_by_existing_range_ge_1_8'] and by_i[666]['PN_by_existing_range_ge_1_8'],
 'Aug19_body_crosses_C09_upper':bars[666]['open']<channel['upper']<bars[666]['close'],
 'Aug18_not_separated_prebar_LP_at_64137':bars[664]['low']<64137.1<bars[664]['high'] and any(e['index']==665 and e['role']=='chop' for e in events),
 'native_Aug19_ordinary_contact_preserved':any(e['index']==666 and e['role']=='touch' and e['confirms_level'] for e in events),
 'no_prior_exact_answer_in_declared_search':not answer_matches and not exact_journal,
 'no_future_chart_or_ATR_inputs':all(bars[i]['open_time_ms']+DAY<=snapshot['as_of_ms'] for i in plotted) and all(max(o['prior_ATR_input_indices'])<o['index'] for o in observations),
 'only_Aug19_saved_reaction_episode':len(audit['reaction_episodes'])==1 and audit['reaction_episodes'][0]['best']['index']==666,
 'source_hashes_unchanged':all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in bindings.items()),
}
report={
 'schema':'specific_64137_Aug6_Aug19_question_preparation_v1',
 'scope':{'selector_PN_graph_or_candidate_execution':False,'pure_author_ATR_only':True,'labels_changed':False,'question_sent':False,
          'renderer':'shared OHLC primitives rendered to SVG and PNG/Pillow; parent approved fallback because matplotlib unavailable',
          'repository_exhaustive_answer_search_claimed':False},
 'identity':{'price':64137.1,'origin_index':653,'date':'2026-08-06','kind':'L','status':'unknown'},
 'question_plain':question,'question_ready':not answer_matches and not exact_journal,
 'known_author_context':{'C09':channel,'channel_levels':[x for x in consensus['levels'] if x['id'] in ('L03','L04')],
       'Aug20_68839_answer_not_transferred':weak['verbatim'],
       'specific_prior_answer_found':False},
 'answer_search':{'direct_reply_files':len(author_files),'direct_reply_fields':['verbatim','exact_user_answer','exact_reply','answer','user_answer','exact_answer'],
       'matching_reply_fields':answer_matches,'journal_top_level_exact_quote_matches':exact_journal,'journal_records':len(journal),
       'manual_review_paths':[f'_knowledge_base/manual_reviews/{n}/review.json' for n in ('price_consensus_20260923','strong_levels_review_20260923','user_corrections_20260924','spacing_and_rejections_20260924','bar_rules_20260925')]},
 'observations':observations,'native_event_roles_Aug17_20':events,
 'native_current_score':audit['strength_score'],'native_reaction_episodes':audit['reaction_episodes'],
 'native_own_mirror':audit['origin_evidence']['own_mirror_witness'],
 'interpretation_limits':['Aug17 already has a bullish PN-range bar and crosses64137 upward; Aug18 andAug19 lows rise, but intrabar retracements exist. Do not equate increasing closes with literally no decline.',
    'Aug18 penetrates64137 and returns, but its prior bar already crossed that line; native role is chop, not a fresh separated-prebarLP. Do not invent a PN-LP chain.',
    'Aug19 nearly repeats the own price while its body breaks above the author channel. Both observations coexist; this audit does not prove exclusive movement ownership.',
    'The current native score chiefly creditsAug19 same-bar upward displacement. Its rangePN does not retrospectively makeAug6 a PN origin or assign an author quality label.',
    'Existing negative68839/Aug20 concerns a different origin/contact. The source mirror example permits a former ordinary wick to gain later confirmation; exact working quality here remains a new question.'],
 'primary_contexts':primary,
 'chart':{'PNG':png_path.relative_to(ROOT).as_posix(),'SVG':svg_path.relative_to(ROOT).as_posix(),
    'PNG_sha256':hashlib.sha256(png_path.read_bytes()).hexdigest(),'SVG_sha256':hashlib.sha256(svg_path.read_bytes()).hexdigest(),
    'plotted_unique_indices':sorted(set(plotted)),'bar_geometry':'H-L vertical; O left; C right; no candle body',
    'OHLC_source_sha256':bindings[(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json').relative_to(ROOT).as_posix()]},
 'checks':checks,'all_checks_passed':all(checks.values()),'source_hashes':bindings,
}
(OUT/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'checks':len(checks),'all_checks_passed':report['all_checks_passed'],'bindings':len(bindings),
 'PNG':str(png_path),'report_sha256':hashlib.sha256((OUT/'review.json').read_bytes()).hexdigest()},ensure_ascii=False))
