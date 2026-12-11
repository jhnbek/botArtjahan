"""Fresh research pipeline for one immutable candidate and closed history."""
from common import *
from dataclasses import asdict
from datetime import datetime,timezone
import argparse,time


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--date',required=True,choices=['2025-12-17','2025-12-25','current'])
    parser.add_argument('--variant',required=True)
    args=parser.parse_args()
    assert args.variant.replace('_','').isalnum()
    candidate=OUT/args.variant
    assert candidate.is_dir()
    folder=OUT/'experiments'/args.variant/args.date
    assert not (folder/'snapshot.json').exists()
    reference_folder=BASE/'public_result' if args.date=='current' else PREV/'historical_availability'/args.date
    reference=read(reference_folder/'snapshot.json')
    asof=reference['as_of_ms']
    bars=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=asof]
    bindings={rel(p):sha(p) for p in [Path(__file__),OUT/'common.py',MARKET,
        reference_folder/'snapshot.json',reference_folder/'preselection.json',
        *sorted(candidate.rglob('*.py')),
        *sorted((T/'level_chop_context_20261014').glob('*.py')),
        *sorted((T/'level_causal_lineage_20261014').glob('*.py'))]}
    m=package(candidate,'_channel_'+args.variant+'_'+args.date.replace('-',''))
    s=m['engine.level_selection'];original=s.select_working_levels;captured={}
    def capture(local,levels,params,audit=None,**kwargs):
        captured['preselection']=[asdict(x) for x in levels]
        captured['selection_params']=asdict(params)
        captured['working_offset']=kwargs.get('working_offset',0)
        print(json.dumps({'phase':'selection','date':args.date,'raw':len(levels)},ensure_ascii=False),flush=True)
        return original(local,levels,params,audit=audit,**kwargs)
    s.select_working_levels=capture
    print(json.dumps({'phase':'fresh_discovery','date':args.date,'input_closed_D1':len(bars)},ensure_ascii=False),flush=True)
    started=time.perf_counter()
    try: result=m['snapshot'].discover_author_daily_levels(bars,asof)
    finally:s.select_working_levels=original
    save(folder/'snapshot.json',result)
    save(folder/'preselection.json',captured['preselection'])
    save(folder/'selection_params.json',dict(params=captured['selection_params'],working_offset=captured['working_offset']))
    old={(r['price'],r['bsu_index']):r for r in reference['selection_audit']}
    new={(r['price'],r['bsu_index']):r for r in result['selection_audit']}
    old_kept={p for (p,i),r in old.items() if r['decision']=='kept'}
    new_kept={p for (p,i),r in new.items() if r['decision']=='kept'}
    own_changes=[list(k) for k in old.keys()&new.keys() if old[k]['independent_strength']!=new[k]['independent_strength']]
    checks=dict(all_closed_input=all(b['open_time_ms']+DAY<=asof for b in bars),
        correct_closed_count=result['closed_D1_count']==len(bars),same_cutoff=result['as_of_ms']==asof,
        raw_geometry_exact=captured['preselection']==read(reference_folder/'preselection.json'),
        audit_identities_exact=old.keys()==new.keys(),own_strength_all_exact=not own_changes,
        native_reactions_exact=all(old[k]['reaction_episodes']==new[k]['reaction_episodes'] for k in old.keys()&new.keys()),
        catalog_proved_exact=reference['formation_catalog']['proved_formation_records']==result['formation_catalog']['proved_formation_records'],
        catalog_pending_exact=reference['formation_catalog']['pending_candidates']==result['formation_catalog']['pending_candidates'],
        source_hashes_unchanged=all(sha(ROOT/p)==h for p,h in bindings.items()),
        no_orders_or_model=result['automatic_orders_allowed'] is False and result['active_model_connected'] is False)
    changes=[dict(price=k[0],origin=k[1],old_decision=old[k]['decision'],new_decision=new[k]['decision'],
        old_reasons=old[k]['reasons'],new_reasons=new[k]['reasons']) for k in old.keys()&new.keys()
        if old[k]['decision']!=new[k]['decision'] or old[k]['reasons']!=new[k]['reasons']]
    save(folder/'changes.json',dict(rows=changes,added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept)))
    kept=[r for r in result['selection_audit'] if r['decision']=='kept']
    save(folder/'working_selection.json',dict(as_of_ms=asof,selection=kept,selection_count=len(kept)))
    report=dict(schema='closed_pipeline_channel_comparison_experiment_v1',date=args.date,
        checks=checks,all_checks_passed=all(checks.values()),source_hashes=bindings,
        input_closed_count=len(bars),raw_count=len(old),working_count=len(kept),
        added=sorted(new_kept-old_kept),removed=sorted(old_kept-new_kept),
        own_strength_changes=own_changes,seconds=round(time.perf_counter()-started,3),
        frozen_baseline_unchanged=True,candidate_adopted=False,author_constraints_evaluated=False)
    save(folder/'verification.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='source_hashes'},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
