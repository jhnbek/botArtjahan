"""Test the new D1 admission condition against the complete captured historical BTC input."""
import json
from importlib import import_module
from pathlib import Path
from candidate_validation import HERE, candidate, version
from review_data import DAY, TRAIN, read, save, digest

def main():
    candidate()
    d=import_module('closed_departure_candidate.engine.level_discovery')
    s=import_module('closed_departure_candidate.engine.level_selection')
    module=import_module('closed_departure_candidate.engine.corroborated_departure')
    parent=TRAIN/'author_Aug29_neighbor_20261127/validation_plan'
    repo=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
    history=read(TRAIN/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json')['bars']
    summary={}
    for name,cfg in read(parent/'case_inputs_and_PN_coverage.json').items():
        source,parameters=repo/cfg['raw'],repo/cfg['params']
        assert digest(source)==cfg['raw_sha256'] and digest(parameters)==cfg['params_sha256']
        raw=read(source);settings=read(parameters);offset=cfg['working_offset']
        assert settings['working_offset']==offset and len(raw)==cfg['raw_count']
        values=settings['params']
        for k in ('excluded_contacts','automatic_origin_exclusions'):
            values[k]=tuple(tuple(x) for x in values[k])
        p=d.DiscoveryParams(**values)
        closed=[r for r in history if r['open_time_ms']+DAY<=cfg['as_of_ms']]
        assert len(closed)==cfg['closed_D1']
        bars=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0) for r in closed[offset:]]
        atrs=d.author_atr_series(bars)
        baseline=read(parent/('final_'+name)/'selection_audit.json')
        assert len(baseline)==len(raw)
        possible=[]
        preserved=[]
        for r,old in zip(raw,baseline):
            i,price=r['bsu_index'],r['price']
            assert r['bsu_time']==old['bsu_time'] and price==old['price'] and old['bsu_index']==i+offset
            if price in (97963.2,107432.6,71805.,85211.1,88560.1):
                preserved.append(dict(price=price,origin=r['bsu_time'][:10],decision=old['decision'],types=old['type_confluence']['types']))
            for kind in ('L','H'):
                if not atrs[i] or not s.previous_wick_passed_level(bars,i,price,kind):
                    continue
                proof=module.prior_departure_at_origin(bars,i,kind,price,atrs[i],p)
                if proof:
                    possible.append(dict(price=price,kind=kind,day=r['bsu_time'][:10],proof=proof))
        summary[name]=dict(raw_origins=len(raw),working_days=len(bars),input_d1=len(closed),admission_conditions=possible,
                          before=preserved,captured_source=cfg['raw'],captured_source_sha256=cfg['raw_sha256'])
    save(HERE/'historical_controls.json',dict(candidate_version=version(),checks=summary,
        interpretation='Necessary admission condition evaluated for both sides on every captured raw origin. '
        'When none qualifies the new ranking and spacing paths have no candidate. Frozen author gates are prior measurements.'))
    print({k:(v['raw_origins'],len(v['admission_conditions'])) for k,v in summary.items()})
if __name__=='__main__':
    main()
