"""Use necessary native incoming-stop conditions to reject impossible interventions before a costly full replay."""
from collections import Counter
from functools import lru_cache
from inspect import getsource
from pathlib import Path
from os import replace
import argparse
import json
import departure_study as trial
from departure_study import ROOT,STUDY,TRAINING,DAY,jobs,get_frame,chart_bands,observations,level_selection,read,save,digest
from candidate.engine.level_discovery import Bar, DiscoveryParams,author_atr_at
from candidate.engine import channel_stop_quality

ORIGINAL_DIR=trial.FOLDER
P=DiscoveryParams()

@lru_cache(maxsize=8)
def history(path,sha):
    file=TRAINING.parent/path;assert digest(file)==sha
    return read(file)['bars']

def necessary(raw,proposals):
    bars=[Bar(b['open_time_ms'],b['open'],b['high'],b['low'],b['close'],b['volume']) for b in raw]
    indices={b.open_time:i for i,b in enumerate(bars)}
    trace=[]
    for r in proposals:
        i=indices[r['origin_ms']];b=bars[i];k=r['kind'];p=r['price']
        atr=author_atr_at(bars,i);assert atr and i>=10 and i>=P.working_stop_lookback
        sign=1 if k=='L' else -1
        tail=(min(b.open,b.close)-b.low if k=='L' else b.high-max(b.open,b.close))/atr
        arrival=sign*(bars[i-P.working_stop_lookback].close-bars[i-1].close)/atr
        trace.append(dict(origin=r['origin'],price=p,kind=k,ATR=atr,tail_ATR=tail,incoming_ATR=arrival,
                possible=tail<P.working_rejection_tail_atr and arrival>=P.working_min_arrival_atr))
    return trace

def guards():
    stop=getsource(level_selection.stopping_contexts)
    assert stop.count("'incoming_stop'")==2
    assert "if tail >= p.working_rejection_tail_atr else 'incoming_stop'" in stop
    assert "if arrived_from_held_side and arrival >= p.working_min_arrival_atr else None" in stop
    assert "reason == 'incoming_stop'" in stop
    s=getsource(channel_stop_quality.channel_stop_quality)
    assert "context.get('basis')=='incoming_stop'" in s or "context['basis']=='incoming_stop'" in s
    return dict(native_stopping_code=digest(Path(level_selection.__file__)),channel_gate_code=digest(Path(channel_stop_quality.__file__)),
                tail_threshold=P.working_rejection_tail_atr,arrival_threshold=P.working_min_arrival_atr,lookback=P.working_stop_lookback,
                scale='preceding closed D1 author ATR')

def main():
    rules=guards();pending=[];c=Counter()
    for key,item in reversed(jobs().items()):
        j=item['job'];fr=get_frame(key,[key] if item['shared'] else [])
        raw=[b for b in history(j['source'],j['source_sha256']) if b['open_time'][:10]>=fr['history_start'] and b['close_time_ms']<=j['at']]
        assert len(raw)==fr['closed_days'] and raw[-1]['close_time_ms']==j['at']
        out=ORIGINAL_DIR/(key+'.json')
        exists=out.exists();current=read(out) if exists else None
        candidates=current['proposals'] if exists else observations(raw,fr)
        possible=necessary(raw,candidates)
        if exists:
            for r,v in zip(candidates,possible):
                assert not r['intervened'] or v['possible'],(key,r,v)
                c['independent_full_proposal_checks' if 'proof_method' not in current else 'already_proved_proposals']+=1
            if not any(v['possible'] for v in possible):assert not current['added'] and not current['removed']
            continue
        if any(v['possible'] for v in possible):
            pending.append(key);continue
        before=set(fr['variants']['native']);lines=[]
        for line in chart_bands(fr,item['labels']):
            lo,hi=line['pixel_band'];match=any(lo<=p<=hi for p in before)
            lines.append(dict(scenario=line['scenario'],tf=line['timeframe'],reference=line['matches_reference_entry_level'],before=match,after=match))
        for rec,proof in zip(candidates,possible):
            rec.update(intervened=False,necessary_conditions=proof,after=dict(price=rec['price'],origin=rec['origin'],
                decision=rec['native'],reasons=rec['native_reasons'],same_as_original=True))
        cfg=dict(code=digest(Path(trial.__file__)),source=j['source_sha256'],clock=j['at'],labels=item['labels'])
        # Same experiment and frozen baseline. Keep explicit provenance for analytic no-op results.
        tmp=out.with_suffix('.proof.tmp')
        save(tmp,dict(configuration=cfg,market=j['symbol'],proposals=candidates,added=[],removed=[],lines=lines,
            proof_method='no_origin_can_reach_the_native_incoming_stop_wick_veto',proof_inputs=rules,
            proof_code_sha256=digest(Path(__file__))))
        if not out.exists():replace(tmp,out)
        else:tmp.unlink()
        c['certified_clocks']+=1;c['certified_candidate_clocks']+=bool(candidates)
    save(ROOT/'departure_gate_proof.json',dict(method=rules,counts=c,remaining_full_replays=pending))
    print(c,len(pending),flush=True)

if __name__=='__main__':main()
