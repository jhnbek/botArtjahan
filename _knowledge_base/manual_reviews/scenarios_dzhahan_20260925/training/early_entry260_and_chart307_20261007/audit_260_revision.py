"""Independent causal probes against the public wrapper on the real 260 inputs."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from knowledge_bot.align_scenario_market import COLLECTION,digest
from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
from knowledge_bot.train_market_scenario_models import load_prepared_cases
from knowledge_bot.scenario_full_h1_zone_tie import predict_with_full_h1_zone_tie
from knowledge_bot.scenario_reviewed_reverse_lp_atr import predict_with_reviewed_reverse_lp_atr
from knowledge_bot.prepare_market_training import DAY

OUT=Path(__file__).resolve().parent
OLD=OUT.parent/'direction_entry_260_307_20261007'


def main():
    c=next(c for c in load_prepared_cases(COLLECTION)[0] if c['scenario_id']==260)
    d,h=(load_case_history(COLLECTION,c,tf) for tf in ('daily','hourly'))
    bounds=json.loads((OLD/'case260_diagnostic.json').read_text(encoding='utf-8'))['level_bounds']
    model=json.loads((OUT.parent/'unified_setup_candidate/model.json').read_text(encoding='utf-8'))
    cutoff,observed=1745128800000,1745128860000
    kwargs=dict(price_event=dict(price=13.035,observed_at_ms=observed),level_bounds=bounds,
                market_symbol=c['market_symbol'],market_category=c['market_category'])
    def run(d,h,kwargs,predict=predict_with_full_h1_zone_tie):
        return predict(d,h,c['level'],cutoff,c['signal_d1_open_time_ms'],model,**kwargs)
    before=deepcopy((d,h,kwargs,model))
    result=run(d,h,kwargs)
    assert result['action']=='long'
    assert (d,h,kwargs,model)==before
    old=run(d,h,kwargs,predict_with_reviewed_reverse_lp_atr)
    assert old['action']=='wait' and old['reason']=='no_strict_prerequisite_majority'
    # Both a truncated real feed and absurd future OHLC must produce the same
    # complete public decision. The test does not inspect future price outcomes.
    permission=c['signal_d1_open_time_ms']+DAY
    prefix_d=[b for b in d if b['close_time_ms']<=permission]
    prefix_h=[b for b in h if b['close_time_ms']<=cutoff]
    assert run(prefix_d,prefix_h,kwargs)==result
    poisoned=deepcopy((d,h))
    for bars,limit in zip(poisoned,(permission,cutoff)):
        for bar in bars:
            if bar['close_time_ms']>limit:
                bar.update(open=float('nan'),high=-1000,low=1e9,close=float('nan'))
    assert run(*poisoned,kwargs)==result
    # Synthetic quotes are diagnostic probes, never asserted to be real fills.
    probes=[]
    for fraction,expected in ((.0019,'wait'),(.0025,'long'),(.0031,'wait'),(-.0025,'wait')):
        event=dict(price=c['level']*(1+fraction),observed_at_ms=observed)
        decision=run(d,h,{**kwargs,'price_event':event})
        assert decision['action']==expected,(fraction,decision['action'])
        probes.append(dict(distance_fraction=fraction,action=decision['action'],synthetic_not_fill=True))
    for key in ('daily_prerequisite_ledger','prerequisite_majority','setup_expiry','setup_cycle','predicted_direction'):
        assert result[key]==old[key]
    code_paths=['knowledge_bot/scenario_full_h1_zone_tie.py','knowledge_bot/scenario_daily_tie_confirmation.py',
        'knowledge_bot/scenario_prerequisite_majority.py','knowledge_bot/scenario_confirmation_zone_policy.py',
        'knowledge_bot/scenario_reviewed_reverse_lp_atr.py']
    report=dict(status='independent_review_passed',blocking_findings=[],
        runtime_module_sha256=digest(ROOT/code_paths[0]),
        code_sha256={p:digest(ROOT/p) for p in code_paths},script_sha256=digest(Path(__file__)),
        source_sha256={str((OLD/'case260_diagnostic.json').relative_to(ROOT).as_posix()):digest(OLD/'case260_diagnostic.json')},
        public_causality_checks=dict(input_mutation_absent=True,closed_feed_prefix_exact_parity=True,
            poisoned_current_and_future_OHLC_exact_parity=True,positive_tie_only_restoration=True,
            unchanged_votes_cycle_expiry_and_model_direction=True,synthetic_zone_probes=probes),
        inspected_contracts=[
            'The adapter restores only the already executable full_bar_confirmation family whose sole current veto is a positive D1 tie.',
            'It checks an exact-time base and quote, the original 30-hour D1 lifetime, recomputed equal nonzero known D1 votes, and unchanged direction.',
            'Fresh H1 confirmation must close at the current cutoff and have its entire range strictly beyond the supplied level band.',
            'The observed signed quote must lie in the original selected 0.2-0.3 percent zone; candle extremes never substitute for observation.',
            'Other WAIT gates, unrelated or executing families, consumed cycles and explicit prior entry restrictions remain in the inherited public chain.',
            'No case ID, date, price constant, new learned threshold, model refit or opposite-family direction substitution appears in runtime.',
            'The existing 307 short remains unresolved author supervision; preserving its output does not endorse that trade.'
        ],
        limitations=[
            'Full-H1 evidence is deliberately required to be fresh at the current closed-hour cutoff; later confirmation reuse is not added.',
            'The corpus H1 boundary replay is not a tick replay; the 260 actual M1 window begins at 05:00 UTC.',
            'This is still a research runtime and a partial prerequisite registry, not automatic order authorization.'
        ],automatic_orders_allowed=False)
    (OUT/'independent_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],source_sha256=report['runtime_module_sha256'],blocking_findings=[])))


if __name__=='__main__':
    main()
