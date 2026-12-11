"""Saved spacing-stage replay ONLY; no native engine, PN, or final postfilters.

The semantic guard below is a diagnostic hypothesis, not a production guard:
full OHLC/certificate validation belongs to the future integration. The saved
terminal audit is used only when its initial spacing outcome is reproduced.
"""
from copy import deepcopy
from math import isclose
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE = T/'J0242_quality_20261125'

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def semantic_probe(a,b,cutoff):
    """No prices/dates/bonus in comparison; exact bound producer inputs only."""
    ao,bo = a['independent_strength'],b['independent_strength']
    ae,be = ao['origin_strength_evidence'],bo['origin_strength_evidence']
    leg=a.get('own_current_leg_evidence')
    if (not leg or not ao['confirmed_inflection'] or not a['confirmed_inflection']
        or leg.get('status')!='confirmed' or leg.get('index')!=a['bsu_index']
        or leg.get('price')!=a['price'] or leg.get('kind')!=ao['profile']['kind']
        or not leg.get('closed_ordinary_departure_validation',{}).get('origin_is_ordinary_contact')
        or leg['closed_ordinary_departure_validation']['known_at_ms']>cutoff):
        return False
    if any(o['observed_closed_at_ms']!=cutoff or o['as_of_ms']!=cutoff
        or o['foreign_automatic_context_used'] or o['foreign_reaction_attribution_used']
        for o in (ao,bo)):
        return False
    for r,o in ((a,ao),):
        for e in (r['origin_evidence'],o['origin_strength_evidence']):
            g=e.get('separated_stopping_group')
            if (not e.get('original_foundation_valid') or not g
                or r['bsu_index'] not in g['indices']
                or g.get('kind')!=o['profile']['kind'] or len(set(g['indices']))<2
                or not g.get('independent_stopping_contexts_verified')):
                return False
    if (bo['confirmed_inflection'] or b['confirmed_inflection']
        or bo['independent_held_limit_basis'] or b.get('independent_held_limit_basis')):
        return False
    for e in (b['origin_evidence'],be):
        if (e.get('original_foundation_valid') or e.get('confirmed_PN_research_route')
            or not e.get('own_mirror_research_route') or e.get('own_reactions')):
            return False
    at,bt=ao['touch_entry_evidence'],bo['touch_entry_evidence']
    if any(v['known_at_ms']>cutoff for t in (at,bt) for v in t['ordinary_contacts']+t['LP_confirmations']):
        return False
    return (at['ordinary_contact_count']>bt['ordinary_contact_count']
        and at['LP_pattern_count']>=bt['LP_pattern_count'])

def is_spacing_input(r):
    return (r['decision']=='kept' or 'neighbor_ATR_postfilter' in r
        or 'local_chop_neighbor' in r or r['reasons'] in
        [['too_close_to_stronger_level'],['nearby_independent_held_boundary']])

def spacing(rows,cutoff,apply=False,edges=()):
    selected=[];reject={};overrides=[]
    conflict=lambda a,b: abs(a['price']-b['price'])/min(a['price'],b['price'])<a['min_distance_percent']/100 and not isclose(abs(a['price']-b['price'])/min(a['price'],b['price']),a['min_distance_percent']/100,rel_tol=1e-12,abs_tol=1e-15)
    rank=lambda r:(-r['strength_score'],r['bsu_index'],r['price'])
    ordered=[];remaining={r['price']:r for r in rows}
    while remaining:
        ready=[r for price,r in remaining.items() if not any(e['other']==price and e['preferred'] in remaining for e in edges)]
        if not ready:
            ordered=sorted(rows,key=rank);break
        nxt=min(ready,key=rank);ordered.append(nxt);remaining.pop(nxt['price'])
    for r in ordered:
        collisions=[old for old in selected if conflict(r,old)]
        if not collisions:
            selected.append(r)
        elif apply and len(collisions)==1 and semantic_probe(r,collisions[0],cutoff):
            old=collisions[0]
            selected[selected.index(old)]=r
            reject[old['price']]=r['price']
            overrides.append(dict(preferred=r['price'],other=old['price'],
                preferred_score=r['strength_score'],other_score=old['strength_score']))
        else:
            reject[r['price']]=collisions[0]['price']
    return [r['price'] for r in selected],reject,overrides

frames={}; hashes={};controls=[]
for name,directory in [('current',BASE/'replays/current'),('2026-01-14',BASE/'replays/2026-01-14'),
                      ('2025-12-17_trial',BASE/'december_selection/2025-12-17/trial')]:
    audit=directory/'selection_audit.json';snap=directory/'snapshot.json'
    for p in (audit,snap): hashes[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    records=read(audit);snapshot=read(snap)
    cutoff=snapshot['last_closed_D1_open']+86400000
    eligible=[r for r in records if is_spacing_input(r)]
    # Retain the recorded existing held edges and reproduce their old stable
    # dependency order. New semantic override never adds a graph edge.
    edges=[r['held_boundary_comparison'] for r in eligible if r['reasons']==['nearby_independent_held_boundary']]
    held=[e['other'] for e in edges]
    prior,reject,_=spacing(eligible,cutoff,edges=edges)
    expected_reject={r['price']:r['stronger_price'] for r in eligible if r['reasons'] in [['too_close_to_stronger_level'],['nearby_independent_held_boundary']]}
    expected_kept={r['price'] for r in eligible if r['price'] not in expected_reject}
    matches=reject==expected_reject and set(prior)==expected_kept
    candidate=None
    if matches:
        after,after_reject,overrides=spacing(eligible,cutoff,True,edges)
        changed_rejections=[dict(price=p,before=reject.get(p),after=after_reject.get(p))
            for p in sorted(set(reject)|set(after_reject)) if reject.get(p)!=after_reject.get(p)]
        candidate=dict(spacing_survivors=after,overrides=overrides,
            added=sorted(set(after)-set(prior)),removed=sorted(set(prior)-set(after)),
            changed_rejection_relations=changed_rejections,
            final_postfilters_not_run=True,actual_final_selection_claimed=False)
    frames[name]=dict(all_audit_count=len(records),spacing_inputs=len(eligible),baseline_reproduced=matches,
        inherited_holding_edges_present=held,baseline_survivors=prior,probe=candidate)
    pair={r['price']:r for r in records if r['price'] in (107432.6,108455.1)}
    a,b=pair[107432.6],pair[108455.1]
    controls.append(dict(name=f'{name}:positive_semantic_pair',passed=semantic_probe(a,b,cutoff)))
    for title,modify in [
      ('missing_turn',lambda x,y:x.pop('own_current_leg_evidence')),
      ('wrong_origin',lambda x,y:x['own_current_leg_evidence'].update(index=-1)),
      ('future_turn',lambda x,y:x['own_current_leg_evidence']['closed_ordinary_departure_validation'].update(known_at_ms=cutoff+1)),
      ('missing_separated_own_group',lambda x,y:x['independent_strength']['origin_strength_evidence'].pop('separated_stopping_group')),
      ('other_own_foundation',lambda x,y:y['independent_strength']['origin_strength_evidence'].update(original_foundation_valid=True)),
      ('other_PN',lambda x,y:y['origin_evidence'].update(confirmed_PN_research_route=True)),
      ('other_turn',lambda x,y:y.update(confirmed_inflection=True)),
      ('future_LP',lambda x,y:x['independent_strength']['touch_entry_evidence']['LP_confirmations'][0].update(known_at_ms=cutoff+1)),
      ('foreign_own_view',lambda x,y:x['independent_strength'].update(foreign_automatic_context_used=True)),
      ('no_contact_advantage',lambda x,y:x['independent_strength']['touch_entry_evidence'].update(ordinary_contact_count=0))]:
        x,y=deepcopy(a),deepcopy(b);modify(x,y)
        controls.append(dict(name=f'{name}:{title}',passed=not semantic_probe(x,y,cutoff)))

hashes[Path(__file__).relative_to(ROOT).as_posix()]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
out=dict(schema='saved_spacing_suffix_diagnostic_v1',frames=frames,controls=controls,
    all_controls_passed=all(c['passed'] for c in controls),
    stage_scope='initial working spacing only; full public candidate and later postfilters remain required',
    no_engine_import=True,no_PN_or_discovery=True,no_candidate_changed=True,
    algorithm_ready_for_production=False,
    limitations=['semantic_probe is not a validated certificate consumer; source OHLC binding, live profile scope and manual constraints need root implementation guards.',
      'A changed initial spacing can affect later filters even if only one direct pair changes. Do not claim final selections from this report.',
      'Terminal audit reconstruction is used only where the old exact spacing result is reproduced; it does not infer missing eligibility from proximity.'],
    source_hashes=hashes)
(OUT/'spacing_diagnostic.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(dict(all_controls_passed=out['all_controls_passed'],control_count=len(controls),
    frames={k:dict(baseline=v['baseline_reproduced'],input_count=v['spacing_inputs'],probe=v['probe']) for k,v in frames.items()})))
