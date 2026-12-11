"""Save bounded KB review and real OHLC bar comparison; no detector edits."""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
import importlib.util
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data): (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
audit=read(T/'neighbor_spacing_20261015/primary_context_audit.json')
primary=[]
for source in audit['primary_sources'] if 'primary_sources' in audit else audit['primary_contexts']:
    if not any(key in source['path'] for key in ('012cef9','68b149','0b41c939')):continue
    path=ROOT/source['path']; assert sha(path)==source['sha256']
    lines=path.read_text(encoding='utf-8').splitlines()
    primary.append(dict(path=source['path'],sha256=sha(path),
        excerpts=[dict(first_line=a,last_line=b,text='\n'.join(lines[a-1:b]))
                  for a,b in source['reviewed_line_ranges']],interpretation=source['interpretation']))
saved=[]
for key in ('specific_old_author_comparison','latest_author_removal'):
    source=audit[key];path=ROOT/source['path'];assert sha(path)==source['sha256']
    saved.append(dict(path=source['path'],sha256=sha(path),
        evidence=source.get('record',source.get('selection_preferences'))))
current_default=T/'inflection_context_resume_20261015/candidate_own/engine/level_discovery.py'
default_lines=[dict(line=i,text=line) for i,line in enumerate(current_default.read_text(encoding='utf-8').splitlines(),1)
               if 'min_level_distance_fraction:' in line]
write('primary_contexts.json',dict(primary_sources=primary,saved_author_corrections=saved,
    latest_author_76200_statement=dict(source_kind='parent_relay_of_direct_user_instruction',
        text='насчёт того что робот вернул линию76200. же тебе говорил, что уровни не должны быть слишком близко друг к другу (выбираем сильнейших в таких случаях)',
        meaning='General qualitative nearby-level strength selection, with specific rejection of the returned 76200 line.',
        supplies_new_numeric_threshold=False),
    default_provenance={**audit['default_provenance'],
        'current_candidate':dict(path=current_default.relative_to(ROOT).as_posix(),sha256=sha(current_default),lines=default_lines)},
    conclusions=dict(general_choose_stronger_nearby=True,confirmed_universal_percent=False,
        one_point_five_is_existing_engineering_parameter=True,two_percent_is_engineering_test=True,
        ATR_and_stops_are_trade_space_context=True,
        confirmed_exemption_for_two_independent_strong_foundations_found=False,
        one_daily_bar_crosses_both_is_rationale_not_defined_range_statistic=True),
    limits='Bounded sources named here were reread; no claim of exhaustive proof that no other statement exists.'))

baseline=read(OUT/'baseline546_spacing_result.json');shadow=read(OUT/'shadow641_spacing_result.json')
summary=read(OUT/'result.json')
facts=read(T/'level_origin_learning_20261014/label_eligibility.json')['facts']
positive_pair=[f for f in facts if f['identity']['wick_price'] in (123742.2,125849.7)]
raw_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
raw=read(raw_path)['bars']
comparison=[]
pre=read(T/'inflection_context_resume_20261015/own_origin/preselection.json')
records={r['price']:r for r in read(T/'inflection_context_resume_20261015/own_origin/snapshot.json')['selection_audit']}
for price in (123742.2,125849.7):
    lv=next(v for v in pre if v['price']==price);r=records[price]
    comparison.append(dict(price=price,origin=raw[r['bsu_index']],basis_tags=lv['basis_tags'],
        strength_score=r['strength_score'],confirmed_inflection=r['confirmed_inflection'],
        inflection_check=lv['inflection_check'],origin_evidence=r['origin_evidence'],type_confluence=r['type_confluence']))

# A second selection-only diagnostic: monotone pruning of already selected lines.
# This tests deletion-cascade safety; it does not invent a new foundation rule.
spec=importlib.util.spec_from_file_location('_neighbor_replay_for_review',OUT/'selection_ablation.py')
replay=importlib.util.module_from_spec(spec);sys.modules[spec.name]=replay;spec.loader.exec_module(replay)
monotone=[]
for dataset,folder in [('baseline546',T/'inflection_context_resume_20261015/own_origin'),
                       ('shadow641',T/'remaining_BTC_origins_20261015/shadow_removal')]:
    snap=read(folder/'snapshot.json');rows={r['price']:r for r in snap['selection_audit']}
    levels={v['price']:replay.SimpleNamespace(**replay.history.rebase_bar_indices(v,152)) for v in read(folder/'preselection.json')}
    old=[levels[p] for p,r in rows.items() if r['decision']=='kept']
    selected,decisions=replay.selector.enforce_minimum_spacing(old,.02,{p:r['strength_score'] for p,r in rows.items()})
    before={v.price for v in old};after={v.price for v in selected}
    assert after<=before
    def strength(p):
        r=rows[p]
        return dict(price=p,bsu_time=r['bsu_time'],strength_score=r['strength_score'],
            confirmed_inflection=r['confirmed_inflection'],type_confluence=r['type_confluence'],
            episode_count=len(r['reaction_episodes']),
            best_ordinary_quality=sorted([e['best']['quality'] for e in r['reaction_episodes']],reverse=True)[:2],
            origin_evidence=r['origin_evidence'],interaction_chop_fraction=r['interaction_chopping']['fraction'])
    monotone.append(dict(dataset=dataset,before=len(before),after=len(after),removed=sorted(before-after),
        added=[],decisions=decisions,
        strength_comparisons=[dict(gap_percent=d['gap_percent'],weaker=strength(d['price']),
            stronger=strength(d['stronger_price'])) for d in decisions if d['decision']=='rejected'],
        scope='Monotone subset alternative; 2% still unconfirmed; does not resolve 125849 co-selection.'))
write('monotone_postfilter.json',dict(scope='Subset-only 2% diagnostic; not author-approved universal threshold.',
    results=monotone,no_fallback_admission=True,manual_price_whitelist=False,runtime_changed=False))

write('independent_review.json',dict(scope='Bounded current-score neighbor-selection audit; no runtime or source-preference changes.',
    verdict='global_2_percent_not_ready_for_promotion',
    checks=summary['checks'],exact_pairs_reviewed_each_dataset=9,protected_reviewed_each_dataset=7,
    geometry_admission_merge_scores_frozen=True,all_decisions_recorded=[546,641],
    key_results=dict(baseline_removed=baseline['removed_selected'],baseline_added=baseline['added_selected'],
        shadow_removed=shadow['removed_selected'],shadow_added=shadow['added_selected']),
    chain_120321=dict(existing='119844.9 passes spacing then is pruned by PN-chop; it already suppressed 120321.',
        at_two_percent='119844.9 loses to 117896.7 in spacing; 120321 is 2.05629% from 117896.7 and becomes selected.',
        removed_neighbor_not_a_foundation_invalidity=True,explicit_current_author_rejection_of_120321=True),
    near_strong_pair=dict(gap_percent=(125849.7/123742.2-1)*100,
        meaning='Both origins remain independently admitted and inflection-confirmed. Only their joint working selection changes.',
        rows=comparison,positive_source_facts=positive_pair,
        unresolved='No found primary-source rule establishes whether both independent strong foundations should remain in the same active set despite this spacing.'),
    minimal_regression_proposal=dict(kind='engineering_candidate_not_activated',
        text='Use a monotone post-selection neighborhood pruning experiment to avoid new fallback admissions, then resolve the two-strong-foundations scope before choosing a proximity model.',
        no_manual_price_whitelist=True,no_new_author_numeric_claim=True,
        monotone_ablation=monotone,
        remaining_blocker='Monotonicity prevents reintroduction of120321 but still removes125849.7; this needs an explicit joint-selection decision, not a declaration that its foundation is false.'),
    proposed_question_for_root='На BTC вы раньше оставили два уровня:123742,2 от13августа2025 и125849,7 от5октября2025. Между ними1,70% — чуть меньше, чем между74900 и76200,9. Оба первых уровня имеют подтверждённый излом. В актуальной рабочей разметке тоже нужно оставить только один из них? Если оба сохраняем, по какому признаку эта пара отличается?',
    metric_limits=['The75-label table omits the later120321 rejection; shadow2% has zero of those66 negatives yet adds an explicitly rejected line.',
        'The7protected count becomes6 solely due125849 selection, not foundation invalidation.',
        'All9pair preferred origins remain selected in shadow; absence of4disfavored origins limits complete pair coverage.',
        'Baseline74900 has Apr29 origin, not the preferred March16 identity.',
        'Shadow74900 native inflection flag belongs to laterSep15 reinforcing origin, not proven ownMarch16 native inflection.',
        'The shadow graph remains incomplete and is not promotable regardless of this spacing result.'],
    chart_source=dict(path=raw_path.relative_to(ROOT).as_posix(),sha256=sha(raw_path))))

if (OUT/'atr_postfilter_result.json').exists():
    latest=read(OUT/'atr_postfilter_result.json')
    review=read(OUT/'independent_review.json')
    review['later_ATR_diagnostic']=dict(path='atr_postfilter_result.json',
        supersedes_recommended_next_experiment='Monotone 2% remains rejected; monotone1ATR now has a bounded favorable frozen-set test.',
        results=[dict(dataset=r['dataset'],before=r['selected_before'],after=r['selected_after'],
            removed=r['removed_selected'],added=r['added_selected']) for r in latest['results']],
        checks_passed=sum(c['passed'] for c in latest['checks']),checks_total=len(latest['checks']),
        conclusions=latest['conclusion'],scope_transfer_is_engineering_hypothesis=True,
        question_on_joint_123742_125849_selection='Prepared but not sent; the1ATR hypothesis distinguishes their spacing without an invented strong-origin exemption.',
        no_promotion_of_shadow_graph=True)
    write('independent_review.json',review)

from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1700,1110),'white');draw=ImageDraw.Draw(im)
font_path='C:/Windows/Fonts/arial.ttf'
font=ImageFont.truetype(font_path,22);small=ImageFont.truetype(font_path,19)
title_font=ImageFont.truetype(font_path,29)
draw.text((55,20),'BTCUSDT: два ранее выбранных уровня, расстояние 1,703%',font=title_font,fill='#202030')
draw.text((55,60),'Реальные D1-бары Bybit, UTC. Слева — открытие, справа — закрытие.',font=font,fill='#404050')
for top,start,end,anchor,title in [
    (150,'2025-07-20','2025-09-05','2025-08-13','БСУ 13 августа 2025: 123 742,2'),
    (650,'2025-09-10','2025-10-27','2025-10-05','БСУ 5 октября 2025: 125 849,7')]:
    rows=[r for r in raw if start<=r['open_time'][:10]<=end]
    left,right,bottom=110,1505,top+350
    low=min(r['low'] for r in rows);high=max(126500,max(r['high'] for r in rows));pad=(high-low)*.08
    low-=pad;high+=pad
    y=lambda p:bottom-(p-low)/(high-low)*(bottom-top)
    x=lambda i:left+(i+.5)/len(rows)*(right-left)
    draw.text((left,top-44),title,font=font,fill='#222233')
    for k in range(6):
        price=low+(high-low)*k/5;yy=y(price)
        draw.line((left,yy,right,yy),fill='#e3e7ec',width=1)
        draw.text((8,yy-10),f'{price:,.0f}',font=small,fill='#606070')
    for price,c in [(123742.2,'#2166ac'),(125849.7,'#ab5d00')]:
        yy=y(price);draw.line((left,yy,right,yy),fill=c,width=2)
        draw.text((right+8,yy-12),f'{price:,.1f}',font=small,fill=c)
    for i,r in enumerate(rows):
        xx=x(i);c='#196d4d' if r['close']>=r['open'] else '#af3030'
        draw.line((xx,y(r['low']),xx,y(r['high'])),fill=c,width=2)
        draw.line((xx-6,y(r['open']),xx,y(r['open'])),fill=c,width=2)
        draw.line((xx,y(r['close']),xx+6,y(r['close'])),fill=c,width=2)
        if i%7==0:draw.text((xx-24,bottom+12),r['open_time'][8:10]+'.'+r['open_time'][5:7],font=small,fill='#555566')
        if r['open_time'][:10]==anchor:
            yy=y(r['high']);draw.ellipse((xx-7,yy-7,xx+7,yy+7),outline='black',width=2)
            draw.line((xx,yy-9,xx,top-5),fill='#333333',width=1)
            draw.text((xx+9,top-2),anchor[8:10]+'.'+anchor[5:7],font=small,fill='#111122')
    draw.rectangle((left,top,right,bottom),outline='#a0a8b0',width=1)
draw.text((110,1070),'Высоты двух панелей масштабированы отдельно. Кругом отмечен максимум выбранного бара.',font=small,fill='#555566')
im.save(OUT/'BTC_123742_125849_bar_comparison.png')
print('Saved primary_contexts.json, independent_review.json and bar comparison.')
