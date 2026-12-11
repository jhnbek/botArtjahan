"""Compare clocks on saved closed prefixes, without changing active artifacts."""
from pathlib import Path
from dataclasses import fields
import importlib, importlib.util, json, sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
BASE=T/'author_88560_group_20261124'
spec=importlib.util.spec_from_file_location('_clock_common',BASE/'common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
m=c.package(OUT/'candidate','_mirror_clock_candidate')
d=m['engine.level_discovery'];s=m['engine.level_selection']
g=importlib.import_module('_mirror_clock_candidate.engine.level_structure')
clock=importlib.import_module('_mirror_clock_candidate.engine.delayed_mirror_clock')
rows=[]
market=c.read(c.MARKET)['bars']
for date in ['2026-01-14','current']:
    folder=BASE/'prefixes'/date
    config=c.read(folder/'selection_params.json')
    raw=c.read(folder/'preselection.json')
    saved=c.read(folder/'snapshot.json')
    full=[d.Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],0.)
          for b in market if b['open_time_ms']+c.DAY<=saved['as_of_ms']]
    offset=config['working_offset']; bars=full[offset:]
    p=d.DiscoveryParams(**config['params']);sp=d.structure_params(p)
    atrs=g.atr_series(bars,p.atr_period)
    lv=next(x for x in raw if x['price']==88560.1)
    original=lv['structure']
    prepared=clock.prepare_profile(original,bars,sp,atrs)
    chop=s.interaction_chopping(bars,lv['price'],prepared['events'],atrs,p)
    context=s.stopping_contexts(bars,lv['price'],prepared['events'],p,chop['runs'],origin_index=lv['bsu_index'])
    from_module=importlib.import_module('_mirror_clock_candidate.engine.breakout_attribution')
    levels=[d.Level(**{k:v for k,v in x.items() if k in {f.name for f in fields(d.Level)}}) for x in raw]
    attr=from_module.BreakoutAttribution(bars,levels,p,full_bars=full,working_offset=offset)
    minimum,ev=importlib.import_module('_mirror_clock_candidate.engine.reaction_minimum_clock').reaction_minimum(bars,prepared,p)
    episodes=s.ordinary_departures(bars,lv['price'],prepared['events'],p,minimum,
        contexts=context,attribution=attr,minimum_evidence=ev,
        subject_origin_index=lv['bsu_index'],subject_origin_kind='H')
    row=dict(date=date,offset=offset,closed=len(full),
        audit=prepared.get('delayed_mirror_clock_audit'),
        episodes=episodes,unresolved_chop=s.unresolved_chopping(prepared,len(bars)-sp.chop_window),
        marked=[{k:v for k,v in e.items() if k in ('index','kind','known_index','own_geometry_known_index',clock.MARKER)}
                for e in prepared['events'] if e.get(clock.MARKER)],
        context_refusals=[v for v in context.values() if 'delayed_mirror_reaction_clock_refusal' in v])
    rows.append(row)
    print(json.dumps(row,ensure_ascii=False),flush=True)
c.save(OUT/'probe.json',rows)
