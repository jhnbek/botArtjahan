"""Bounded real-quote integration checks, not a search for first daily entries."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
sys.dont_write_bytecode=True
from minute_38_PN_replay import CandidateInputs,ROOT,T,HOUR,DAY,MINUTE,MODEL_SHA,sha,read,write
from minute_replay import assert_sources,check_decision,describe,utc
from knowledge_bot.active_scenario_model import load_active_model,predict_active_scenario
from knowledge_bot.scenario_entry_execution import consume_once


class RefitInputs(CandidateInputs):
    def __init__(self):
        super().__init__()
        self.code[Path(__file__).relative_to(ROOT).as_posix()]=sha(Path(__file__))
        self.manifest_path=OUT/'candidate_active_model.json'
        manifest=self.load(self.manifest_path)
        self.expected_sha=manifest['model_sha256']
        self.record(ROOT/manifest['model_path'],self.expected_sha)
        self.model=load_active_model(self.manifest_path)

    def predict(self,sid,cutoff,event,*,history=None):
        c=self.cases[sid]
        h=self.history(sid) if history is None else history
        raw=predict_active_scenario(h['daily'],h['hourly'],c['level'],cutoff,
            c['signal_d1_open_time_ms'],manifest_path=self.manifest_path,
            level_bounds=self.bounds[sid],price_event=event,
            market_symbol=c['market_symbol'],market_category=c['market_category'],
            **{key:mapping.get(str(sid)) for key,mapping in self.reviews.items()})
        assert raw['active_model']['model_sha256']==self.expected_sha
        assert raw['active_model']['legacy_fallback_used'] is False
        return raw


def ms(text):
    return int(datetime.fromisoformat(text.replace('Z','+00:00')).timestamp()*1000)


SPECS={
    195:('confirmation_distance_20261002/minutes/195.json','2026-03-16T01:00:00Z','2026-03-16T01:14:00Z','close'),
    307:('direction_entry_260_307_20261007/minutes/307.json','2025-04-20T03:30:00Z','2025-04-20T06:01:00Z','close'),
    215:('compression215_resume_20261008/minutes/215.json','2025-04-22T09:00:00Z','2025-04-22T09:31:00Z','open'),
    264:('no_reaction_264_20261006/minutes/264.json','2026-04-22T02:00:00Z','2026-04-22T02:11:00Z','open'),
    185:('direction_entry_260_307_20261007/minutes/185.json','2026-03-16T03:00:00Z','2026-03-16T03:22:00Z','close'),
}


def main():
    x=RefitInputs()
    fit=x.load(OUT/'fitting_verification.json')
    assert fit['all_checks_passed'] and fit['all_fitted_arrays_identical_to_previous_model']
    q=x.load(T/'d1_tie260_quarantine_20261008/model.json')
    model_differences=sorted(k for k in set(q)|set(x.model) if q.get(k)!=x.model.get(k))
    assert model_differences==['provenance','refit_kind'],model_differences
    results=[]
    all_checks=[]
    def verify(name,passed,**detail):
        all_checks.append(dict(name=name,passed=bool(passed),**detail))
    for sid,(relative,critical,target,critical_kind) in SPECS.items():
        c=x.cases[sid]
        doc=x.load(T/relative)
        verify(f'{sid}_source_market_identity',doc['symbol']==c['market_symbol'] and doc['category']==c['market_category'])
        bars=doc['bars']
        verify(f'{sid}_contiguous_closed_M1',doc['interval']=='1m' and doc['coverage_complete']
            and all(b['closed'] and b['close_time_ms']==b['open_time_ms']+MINUTE for b in bars)
            and all(b['close_time_ms']==n['open_time_ms'] for b,n in zip(bars,bars[1:])))
        hourly={b['open_time_ms']:b for b in x.history(sid)['hourly']}
        aggregates=[]
        for opening in range(bars[0]['open_time_ms'],bars[-1]['close_time_ms'],HOUR):
            part=[b for b in bars if opening<=b['open_time_ms']<opening+HOUR]
            if len(part)!=60 or opening%HOUR:continue
            value=dict(open=part[0]['open'],high=max(b['high'] for b in part),
                       low=min(b['low'] for b in part),close=part[-1]['close'])
            equal=all(math.isclose(value[k],hourly[opening][k],rel_tol=1e-12,abs_tol=0) for k in value)
            verify(f'{sid}_M1_H1_{opening}',equal)
            aggregates.append(dict(open_time_ms=opening,OHLC_equal=equal))
        def quote(at,kind):
            key='open_time_ms' if kind=='open' else 'close_time_ms'
            b=next(b for b in bars if b[key]==at)
            return dict(price=b[kind],observed_at_ms=at)
        negative_at,target_at=ms(critical),ms(target)
        events=[('critical_wait',quote(negative_at,critical_kind),critical_kind),
                ('previous_observed_close',quote(target_at-MINUTE,'close'),'close'),
                ('historical_accepted_close',quote(target_at,'close'),'close'),
                ('same_event_duplicate',quote(target_at,'close'),'close')]
        deadline=c['signal_d1_open_time_ms']+DAY+30*HOUR
        endbar=next(b for b in x.history(sid)['hourly'] if b['close_time_ms']==deadline)
        events.append(('original_expiry',dict(price=endbar['close'],observed_at_ms=deadline),'H1_close'))
        memory=None
        observations=[]
        for label,event,kind in events:
            at=event['observed_at_ms'];cutoff=at-at%HOUR
            raw=x.predict(sid,cutoff,event)
            check_decision(raw,c,cutoff,at)
            emitted,memory=consume_once(raw,memory)
            expected='long' if label in ('historical_accepted_close','same_event_duplicate') else 'wait'
            verify(f'{sid}_{label}_raw_action',raw['action']==expected and raw['execution_signal']==(expected=='long'),
                   expected=expected,actual=raw['action'],reason=raw.get('reason'))
            if label=='same_event_duplicate':
                verify(f'{sid}_duplicate_suppression',emitted['action']=='wait' and emitted['duplicate_signal_suppressed'])
            if label=='original_expiry':
                verify(f'{sid}_original_clock',not raw['setup_expiry']['active'] and raw['setup_expiry']['deadline_ms']==deadline)
            if sid==264:
                ledger=raw['daily_prerequisite_ledger']
                pn_facts=[f for f in ledger['facts'] if f['prerequisite_id'] in
                          ('D1.paranormal_approach','D1.no_pullback_after_paranormal_approach')]
                verify(f'264_{label}_withdrawn_PN_facts_absent',not pn_facts)
            observations.append(dict(role=label,quote_kind=kind,utc=utc(at),event=event,
                raw=describe(raw),consumed=describe(emitted),full_public_output=raw))
        results.append(dict(scenario_id=sid,source=relative,source_sha256=sha(T/relative),
            observations=observations,aggregation_checks=aggregates,final_memory=memory,
            complete_daily_first_entry_search=False,signals_are_not_fills=True))
        print(f'Historical event pair {sid}: 5 public calls complete',flush=True)
    # Bind the long Q-weight minute run to independently verified W refit weights.
    replay_proof=x.load(OUT/'minute_38_PN_verification.json')
    assert replay_proof['all_checks_passed'] and replay_proof['model_sha256']==MODEL_SHA
    assert_sources(replay_proof['code_sha256'])
    for name,digest in replay_proof['artifacts_sha256'].items():x.record(OUT/name,digest)
    replay=x.load(OUT/'minute_38_PN_report.json')
    parity=[]
    for at_text,row in replay['selected_observations'].items():
        at=ms(at_text)
        actual=x.predict(38,at-at%HOUR,dict(price=row['price'],observed_at_ms=at))
        left={k:v for k,v in row['raw'].items() if k!='active_model'}
        right={k:v for k,v in actual.items() if k!='active_model'}
        verify(f'38_Q_W_public_output_parity_{at}',left==right)
        parity.append(dict(utc=at_text,price=row['price'],all_decision_fields_equal=left==right,
                           manifest_and_model_provenance_deliberately_different=True))
    assert_sources(x.code);assert_sources(x.sources)
    output=OUT/'protected_historical_event_pairs.json'
    write(output,dict(schema='bounded_real_M1_historical_event_pairs_v1',
        model_sha256=x.expected_sha,all_checks_passed=all(v['passed'] for v in all_checks),
        actual_public_calls=25,protected_scenario_ids=list(SPECS),results=results,checks=all_checks,
        scope='Historical event pairs and one negative boundary, duplicate, original expiry per case; not continuous first-entry search.',
        fills_or_profitability_evaluated=False,runtime_or_labels_modified=False))
    binding=OUT/'minute_38_Q_W_model_binding.json'
    write(binding,dict(all_checks_passed=all(v['passed'] for v in all_checks),
        Q_model_sha256=MODEL_SHA,W_model_sha256=x.expected_sha,model_fields_differing=model_differences,
        all_other_model_fields_exactly_equal=True,actual_additional_W_public_calls=len(parity),public_parity=parity,
        Q_replay_actual_M1_opens=1800,Q_replay_full_public_calls=1803,
        equivalence_scope='Identical deterministic inference inputs/feature schema/mean/scale/weights/bias and frozen runtime imply identical decision sequence; four full public W checks corroborate. The 1800-loop itself used Q manifest.',
        refit_training_provenance_preserved=True,code_sha256=x.code,source_sha256=x.sources,
        artifact_sha256={output.name:sha(output)},
        blocking_findings=[v for v in all_checks if not v['passed']]))
    print(json.dumps(dict(all_checks_passed=all(v['passed'] for v in all_checks),
        protected_public_calls=25,model_parity_calls=len(parity),report_sha256=sha(output),
        binding_sha256=sha(binding),failures=[v for v in all_checks if not v['passed']])),flush=True)
    if any(not v['passed'] for v in all_checks):raise SystemExit(1)


if __name__=='__main__':main()
