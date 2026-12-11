"""Single-price closed-prefix diagnosis; no full discovery or selector replay."""
from __future__ import annotations
import importlib
import importlib.util
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
T = ROOT/'_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training'
OUT = Path(__file__).resolve().parent
ACTIVE = T/'formation_catalog_20261029/candidate'
PREFIX = T/'level_quality_resume_20261030/prefix_replay/2025-12-18'
DAY = 86400000
BOUND = {}


def load(path):
    data = path.read_bytes()
    BOUND[path.relative_to(ROOT).as_posix()] = hashlib.sha256(data).hexdigest()
    return json.loads(data.decode('utf-8-sig'))


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    sys.path[:0] = [str(ROOT), str(T/'level_chop_context_20261014'), str(T/'level_causal_lineage_20261014')]
    name = '_independent_temporal85211'
    spec = importlib.util.spec_from_file_location(name, ACTIVE/'__init__.py',submodule_search_locations=[str(ACTIVE)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name+'.engine.level_discovery')
    st = importlib.import_module(name+'.engine.level_structure')
    pn = importlib.import_module(name+'.engine.historical_PN_context')
    il = importlib.import_module(name+'.engine.independent_limit_foundation')
    snapshot = load(PREFIX/'snapshot.json')
    captured = load(PREFIX/'preselection.json')
    market = load(T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')
    asof = snapshot['as_of_ms']
    rows = [r for r in market['bars'] if r['open_time_ms']+DAY<=asof]
    bars = [d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in rows]
    p = d.DiscoveryParams()
    recent, history = d.daily_level_history(bars, interval='1d',as_of_ms=asof)
    started = time.perf_counter()
    context = pn.build_historical_PN_context(bars,recent,history,p)
    print('Closed-prefix PN context complete',len(bars),round(time.perf_counter()-started,3),flush=True)
    sp = d.structure_params(p)
    atrs = st.atr_series(recent,p.atr_period)
    anchors = d.inflection_anchors(recent,replace(p,current_leg_inflection=False))
    origins = d.pending_reversal_origins(recent,p,sp,
        lambda i,k,a:d.inflection_context(recent,i,k,a,p),
        lambda i,k,a:d.historical_mirror_confirmation(recent,i,k,a,p),anchors,atrs)
    constraints,events = d.prior_origin_false_breakouts(recent,origins,sp,atrs)
    params = replace(p,research_PN_lineage_origins=tuple(context['retained_origins']),
        automatic_origin_exclusions=tuple(sorted(set(constraints)|set(map(tuple,context['constraints'])))),
        automatic_origin_events=tuple([*events,*context['events']]))
    actual = d.structure_params(params)
    offset = history['start_index']
    seed = 398-offset
    price = recent[seed].low
    own = st.level_profile(recent,price,seed,'L',sp,atrs)
    native = st.level_profile(recent,price,seed,'L',actual,atrs)
    interests = {398-offset,420-offset,421-offset}
    owners = []
    for e in actual.automatic_origin_events:
        matches=[c for c in e.get('suppressed_contacts',[]) if c.get('index') in interests and c.get('kind')=='L']
        if matches:
            owners.append(dict(event=e,matching_contacts=matches))
    controls={}
    for quote in [85007.7,85124.4]:
        old=next(x for x in captured if x['price']==quote)
        q=st.level_profile(recent,quote,old['bsu_index'],old['structure']['kind'],actual,atrs)
        controls[str(quote)] = dict(events_exactly_reproduced=q['events']==old['structure']['events'])
    save('prefix_context.json',context)
    save('actual_params.json',dict(automatic_origin_exclusions=actual.automatic_origin_exclusions,
                                  automatic_origin_events=actual.automatic_origin_events,
                                  independent_confirmed_PN_origins=actual.independent_confirmed_PN_origins))
    save('evidence.json',dict(asof_ms=asof,offset=offset,closed_count=len(bars),seed_index=seed,price=price,
        source_rows={str(i):rows[i] for i in [398,420,421]},
        own_profile=own,native_profile=native,owner_events=owners,control_profiles=controls,
        elapsed_seconds=round(time.perf_counter()-started,3)))
    for path in ACTIVE.rglob('*.py'):
        BOUND[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    BOUND[Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    save('source_bindings.json',BOUND)
    print(json.dumps(dict(price=price,offset=offset,native_strong=native['strong'],native_reasons=native['rejection_reasons'],
        own_strong=own['strong'],native_later_events=[e for e in native['events'] if e['index']>=398-offset],
        owners=owners,controls=controls),ensure_ascii=False))


if __name__=='__main__':
    main()
