"""All687 native selector replay using source-bound archived PN contexts."""
from copy import deepcopy
from dataclasses import asdict
import importlib
import time
from common import *


def params_from_dict(d, values):
    values = deepcopy(values)
    for key in ('excluded_level_prices','excluded_contacts','automatic_origin_exclusions'):
        values[key] = tuple(tuple(v) if isinstance(v,list) else v for v in values[key])
    for key in ('automatic_origin_events','research_PN_lineage_origins','own_current_leg_evidence'):
        values[key] = tuple(values[key])
    return d.DiscoveryParams(**values)


def main():
    result = OUT/'final_selector_result'
    assert not (result/'snapshot.json').exists()
    snapshot = read(BASE/'public_result/snapshot.json')
    inputs = T/'own_strength_selection_20261120/selector_input.json'
    frame = read(inputs)
    assert_bindings(frame['source_hashes'])
    name = '_group_native_final_replay'
    m = package(OUT/'candidate_final', name)
    d,s,h = (m['engine.'+key] for key in ('level_discovery','level_selection','level_history'))
    g = importlib.import_module(name+'.engine.level_structure')
    late = importlib.import_module(name+'.engine.late_contact_attribution')
    rows = [b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY <= snapshot['as_of_ms']]
    full = [d.Bar(b['open_time_ms'], *(b[k] for k in ('open','high','low','close')),0.) for b in rows]
    offset = frame['working_offset']
    params = params_from_dict(d,frame['params'])
    rawfile = BASE/'public_result/preselection.json'
    levels = [d.Level(**r) for r in read(rawfile)]
    cached = read(BASE/'public_result/guarded_frames.json')
    assert cached['source_market_sha256'] == sha(MARKET)
    extra_frames=[OUT/'historical_consumer/closed_459_guarded_frame.json',
                  PREV/'historical_episode/closed_460_guarded_frame.json']
    for path in extra_frames:
        item=read(path)
        assert item['source_market_sha256']==sha(MARKET)
        cached['frames'].append(item)

    original = late.LateContactAttribution.__init__
    reuses = []
    def init(owner, parent, config):
        original(owner,parent,config)
        if len(parent.full)!=701 or parent.offset!=152:
            return
        for item in cached['frames']:
            n = item['closed_count']
            guarded = params_from_dict(d,item['params'])
            assert asdict(late.clean_params(guarded)) == asdict(owner.params)
            owner.guarded_discovery_params[n] = guarded
            owner.prefixes[n] = d.structure_params(guarded),g.atr_series(parent.full[:n],guarded.atr_period)
            reuses.append(n)
    late.LateContactAttribution.__init__ = init
    sources = [Path(__file__),OUT/'common.py',MARKET,inputs,rawfile,
               BASE/'public_result/snapshot.json',BASE/'public_result/guarded_frames.json',
               *extra_frames, *(OUT/'candidate_final').rglob('*.py')]
    bindings = {rel(p):sha(p) for p in sources}
    audit, attribution = [],{}
    started = time.perf_counter()
    print('Replaying all687 profiles; archived PN and closed frames',flush=True)
    try:
        s.select_working_levels(full[offset:], levels, params, audit=audit,
            full_bars=full,working_offset=offset,attribution_audit=attribution)
    finally:
        late.LateContactAttribution.__init__ = original
    rebased = h.rebase_bar_indices(audit,offset)
    before = {(r['price'],r['bsu_index']):r for r in snapshot['selection_audit']}
    after = {(r['price'],r['bsu_index']):r for r in rebased}
    oldkept = {r['price'] for r in before.values() if r['decision']=='kept'}
    newkept = {r['price'] for r in after.values() if r['decision']=='kept'}
    changed = [dict(price=k[0],origin=k[1],old_decision=before[k]['decision'],
        new_decision=after[k]['decision'],changed_fields=[f for f in before[k].keys()|after[k].keys()
            if before[k].get(f)!=after[k].get(f)]) for k in before if before[k]!=after[k]]
    checks = dict(all687=len(after)==687,identities_equal=before.keys()==after.keys(),
        own_strength_equal=all(before[k]['independent_strength']==after[k]['independent_strength'] for k in before),
        own_scores_equal=all(before[k]['strength_score']==after[k]['strength_score'] for k in before),
        sources_unchanged=all(sha(ROOT/p)==digest for p,digest in bindings.items()))
    out = dict(schema='native_stop_context_selector_replay_v1',as_of_ms=snapshot['as_of_ms'],
        selection_audit=rebased,levels=[],automatic_orders_allowed=False,active_model_connected=False,
        full_PN_recomputed=False,raw_candidate_prices_recomputed=False,
        level_payload_scope='selection_only_no_new_catalog_or_entry_payload')
    save(result/'snapshot.json',out)
    save(result/'working_selection.json',dict(as_of_ms=snapshot['as_of_ms'],
        selection=[r for r in rebased if r['decision']=='kept'],selection_count=len(newkept)))
    save(result/'attribution.json',attribution)
    report = dict(checks=checks,all_checks_passed=all(checks.values()),source_hashes=bindings,
        changed=changed,added=sorted(newkept-oldkept),removed=sorted(oldkept-newkept),
        working_count=len(newkept),reused_closed_frames=reuses,
        seconds=round(time.perf_counter()-started,3),active_promoted=False)
    save(result/'report.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes','changed','reused_closed_frames')},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
