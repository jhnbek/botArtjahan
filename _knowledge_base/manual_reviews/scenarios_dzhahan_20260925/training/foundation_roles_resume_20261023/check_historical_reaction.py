"""Independent OHLC/clock trace for the reviewed June limit foundation.

This arithmetic diagnostic does not replace native LP, attribution or quality
guards, and grants no working-level admission.
"""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'mirror_native_integration_20261023/integration/candidate'
BOUND={}

def read(p):
    BOUND[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    prefs=read(T/'author_mar2_noise_20261023/source_preferences_v32.json')
    reviewed=next(p for p in prefs['preferences'] if p['id']=='P580_59081')
    price=reviewed['disfavored']['reference_price']
    raw=read(BASE/'preselection.json')
    snapshot=read(BASE/'snapshot.json')
    row=next(r for r in raw if r['price']==price)
    audit=next(r for r in snapshot['selection_audit'] if r['price']==price)
    offset=audit['bsu_index']-row['bsu_index']
    proof=row['structure']['independent_limit_foundation']
    event=next(e for e in row['structure']['events'] if e['index']==proof['index'] and e['confirms_level'])
    market_path=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    bars=read(market_path)['bars']
    start=event['index']+offset
    formation=proof['known_index']+offset
    # Parameters are read from the frozen module's AST literal definitions,
    # avoiding a second detector or a newly chosen numeric rule.
    import ast
    params_path=T/'mirror_native_integration_20261023/candidate/engine/level_discovery.py'
    BOUND[params_path.relative_to(ROOT).as_posix()]=hashlib.sha256(params_path.read_bytes()).hexdigest()
    names={'working_reaction_bars','working_min_reaction_atr','working_min_reaction_efficiency'}
    tree=ast.parse(params_path.read_text('utf-8-sig'))
    params={n.target.id:ast.literal_eval(n.value) for n in ast.walk(tree)
            if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id in names}
    forbidden={i+offset for e in row['structure']['events'] if e.get('entry_context_only') for i in e.get('indices',[e['index']])}
    path=0.0;previous=price;trace=[]
    direction=1 if event['kind']=='L' else -1
    for i in range(start,start+params['working_reaction_bars']+1):
        bar=bars[i]
        path+=abs(bar['close']-previous);previous=bar['close']
        displacement=direction*(bar['close']-price)
        efficiency=displacement/path if path else 0.0
        distance=displacement/event['atr']
        trace.append(dict(index=i,open_time_ms=bar['open_time_ms'],close=bar['close'],
                          ordinary_price_displacement_atr=distance,path_efficiency=efficiency,
                          meets_numeric_size_and_efficiency=distance>=params['working_min_reaction_atr'] and efficiency>=params['working_min_reaction_efficiency'],
                          source_contact_consumer_known=event['known_index']+offset,
                          old_loop_clock_condition=i>=event['known_index']+offset,
                          own_entry_pattern=i in forbidden))
    numeric=[r for r in trace if r['meets_numeric_size_and_efficiency']]
    checks=dict(
        exact_author_comparison_price=price==reviewed['disfavored']['reference_price'],
        complete_group_known_after_reaction_window=formation>trace[-1]['index'],
        old_loop_clock_condition_never_true=not any(r['old_loop_clock_condition'] for r in trace),
        historical_move_meets_existing_numeric_parameters=bool(numeric),
        no_own_entry_bars_in_reviewed_window=not any(r['own_entry_pattern'] for r in trace),
        group_known_after_closed_retest=proof['known_at_ms']==bars[formation]['open_time_ms']+86400000,
        full_current_history_contains_both_events=proof['known_at_ms']<=snapshot['as_of_ms'],
        baseline_rejects_no_fast_reaction='no_fast_strong_reaction' in audit['reasons'],
    )
    result=dict(schema='independent_limit_historical_reaction_clock_trace_v1',
        price=price,proof_global_formation_index=formation,proof_known_at_ms=proof['known_at_ms'],
        origin_global_index=start,source_ATR=event['atr'],existing_parameters=params,
        trace=trace,checks=checks,all_checks_passed=all(checks.values()),
        interpretation='The prior market movement exists, but consumer availability is later. No historical admission may be backdated to the movement.',
        native_attribution_evaluated=False,native_replay_still_required=True,
        working_admission_claimed=False,source_hashes=BOUND)
    (OUT/'historical_reaction_trace.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=checks,numeric_qualified_indices=[r['index'] for r in numeric],formation_known_index=formation),ensure_ascii=False))

if __name__=='__main__':main()
