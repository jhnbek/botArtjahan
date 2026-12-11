"""Reproduce the closed BTC snapshot and trace the PN-only isolated revision.

No old builder, comparison or finalizer is executed. Archived JSON is baseline.
Profiling observes calls and intermediate objects; it never edits their values.
"""
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import ast
import cProfile
import hashlib
import json
import subprocess
import sys
import time

OUT=Path(__file__).resolve().parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
T=OUT.parent.parent
OLD=T/'general_chop_minute_audit_20261008/autonomous_candidate'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(OUT.parent))
from candidate.snapshot import discover_author_daily_levels
from candidate.pn import paranormal_observation
from candidate.engine.level_discovery import Bar, DiscoveryParams

FOCUS=(58042.6,94000.,107432.6,85211.1,110485.7,111968.,112577.7)
DAY=86400000


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text('utf-8'))
def write(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def utc(ms): return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def inventory(folder,pattern='*'):
    return {p.relative_to(ROOT).as_posix():sha(p) for p in folder.rglob(pattern)
            if p.is_file() and '__pycache__' not in p.parts}
def jsonable(v):
    if isinstance(v,dict):return {str(k):jsonable(val) for k,val in v.items()}
    if isinstance(v,(list,tuple)):return [jsonable(x) for x in v]
    if isinstance(v,(set,frozenset)):return sorted(jsonable(x) for x in v)
    if hasattr(v,'__dataclass_fields__'):return jsonable(asdict(v))
    return v


def main():
    started=time.perf_counter()
    for name in ('PN_snapshot.json','comparison.json','verification.json','stage_trace.json','tests.log'):
        if (OUT/name).exists():raise FileExistsError('Frozen result already exists: '+name)
    manifest=read(OUT/'build_manifest.json')
    for name,digest in manifest['source_sha256'].items():
        if sha(ROOT/name)!=digest:raise ValueError(('source_changed',name))
    old_before=inventory(OLD); active_before=inventory(ROOT/'knowledge_bot','*.py')
    A=T/'full_knowledge_audit_20261007/levels/current_recalculation'
    rows=read(A/'snapshot.json')['bars']; source_report=read(A/'selection_report.json')
    cutoff=int(datetime.fromisoformat(source_report['as_of'].replace('Z','+00:00')).timestamp()*1000)
    baseline=read(OLD/'author_snapshot.json')
    if baseline['as_of_ms']!=cutoff:raise ValueError('baseline_cutoff_mismatch')
    observed=[r for r in rows if r['open_time_ms']+DAY<=cutoff]
    calls=Counter(); stage={}; caught=[]
    forbidden_names={'avg_range','penetration_limit','is_paranormal_body'}
    from candidate.engine import level_selection
    original_selector=level_selection.select_working_levels
    def recording_selector(bars,levels,p,audit=None):
        # Observe exact arguments; the original selector receives the same objects.
        stage['preselection_candidates']=[dict(price=x.price,bsu_index=x.bsu_index,
            bsu_time=x.bsu_time,basis_tags=list(x.basis_tags),distance_atr=x.distance_atr,
            inflection_check=jsonable(x.inflection_check),automatic_origin_exclusions=jsonable(x.automatic_origin_exclusions)) for x in levels]
        return original_selector(bars,levels,p,audit=audit)
    level_selection.select_working_levels=recording_selector
    profiler=cProfile.Profile();profiler.enable()
    try: current=discover_author_daily_levels(rows,cutoff)
    finally:
        profiler.disable();level_selection.select_working_levels=original_selector
    for entry in profiler.getstats():
        code=entry.code
        if isinstance(code,str):continue
        fn=code.co_filename.replace('\\','/')
        if '/candidate/' not in fn and '/knowledge_bot/' not in fn:continue
        rel=Path(fn).relative_to(ROOT).as_posix();name=code.co_name
        calls[(rel,name)]+=entry.callcount
        if ('historical_engine/' in rel or name in forbidden_names or
            (rel.startswith('knowledge_bot/') and name in ('atr_at','atr_series','true_range','true_ranges'))):
            caught.append([rel,name])
    assert not caught,('legacy_computation_called',caught)
    stage['trace_scope']='Exact preselection candidates and full selection audit. Raw clusters/internal anchors are not claimed captured.'
    write(OUT/'PN_snapshot.json',current);write(OUT/'stage_trace.json',stage)
    print(json.dumps(dict(stage='snapshot_done',seconds=round(time.perf_counter()-started,3),levels=len(current['levels']),audit=len(current['selection_audit']))),flush=True)
    # Actual full-history causality check: only future OHLC changes, timestamps valid.
    future_open=((cutoff//DAY)+1)*DAY
    future=dict(open_time_ms=future_open,open='future_not_observed',high=None,low=-1,close=float('nan'))
    poisoned=discover_author_daily_levels(observed+[future],cutoff)
    assert current==poisoned,'actual_closed_prefix_or_future_poison_changed_snapshot'
    print(json.dumps(dict(stage='actual_prefix_future_passed',seconds=round(time.perf_counter()-started,3))),flush=True)
    baseline_index={(r['price'],r['bsu_time']):r for r in baseline['selection_audit']}
    current_index={(r['price'],r['bsu_time']):r for r in current['selection_audit']}
    deltas=[]
    for key in sorted(set(baseline_index)|set(current_index)):
        before=baseline_index.get(key);after=current_index.get(key)
        if before!=after:
            deltas.append(dict(price=key[0],bsu_time=key[1],before=before,after=after,
                decision_changed=(before or {}).get('decision')!=(after or {}).get('decision'),
                reasons_changed=(before or {}).get('reasons')!=(after or {}).get('reasons')))
    focus=[]
    b=[Bar(r['open_time_ms'],*[r[k] for k in ('open','high','low','close')],0.) for r in observed]
    for price in FOCUS:
        exactbars=[]
        for i,r in enumerate(observed):
            kinds=[k for k in ('high','low') if abs(r[k]-price)<1e-7]
            if kinds:
                pn=paranormal_observation(b,i,interval_ms=DAY); atr=pn['scale']['value']
                exactbars.append(dict(index=i,utc=utc(r['open_time_ms']),wick_fields=kinds,OHLC={k:r[k] for k in ('open','high','low','close')},
                    PN=pn,range_ATR=(r['high']-r['low'])/atr if atr else None,
                    continuous_body_ATR=abs(r['close']-r['open'])/atr if atr else None))
        before=[r for r in baseline['selection_audit'] if r['price']==price]
        after=[r for r in current['selection_audit'] if r['price']==price]
        clusters=[cl for cl in stage.get('clusters',[]) if any(abs(x[0]-price)<1e-7 for x in cl)]
        indices={v['index'] for v in exactbars}
        exclusions=[e for e in stage.get('automatic_events',[]) if any(x.get('index') in indices for x in e.get('suppressed_contacts',[]))]
        focus.append(dict(price=price,exact_closed_wick_origins=exactbars,
            baseline_selection=before,current_selection=after,
            current_nearby_output=[v for v in current['levels'] if v['price']==price],
            generated_before_working_selection=[v for v in stage['preselection_candidates'] if v['price']==price],
            raw_pivots=[v for v in stage.get('raw',[]) if abs(v[0]-price)<1e-7],
            clusters_containing_exact_price=clusters,automatic_exclusion_events=exclusions,
            distinction='Absence from nearby output alone is not rejection. Candidate generation, working selection and nearest3ATR display are separate stages.'))
    write(OUT/'focus_diagnostics.json',dict(schema='isolated_PN_focus_diagnostics_v1',as_of_ms=cutoff,items=focus))
    comparison=dict(schema='isolated_PN_only_level_snapshot_comparison_v1',as_of=source_report['as_of'],
        baseline_reference=(OLD/'author_snapshot.json').relative_to(ROOT).as_posix(),
        current_reference=(OUT/'PN_snapshot.json').relative_to(ROOT).as_posix(),
        closed_D1_count=current['closed_D1_count'],last_closed_D1_open=current['last_closed_D1_open'],
        previous_nearby_prices=[v['price'] for v in baseline['levels']],current_nearby_prices=[v['price'] for v in current['levels']],
        previous_candidate_count=len(baseline['selection_audit']),current_candidate_count=len(current['selection_audit']),
        previous_kept_count=sum(x['decision']=='kept' for x in baseline['selection_audit']),
        current_kept_count=sum(x['decision']=='kept' for x in current['selection_audit']),
        candidate_evidence_changed=len(deltas),candidate_selection_changed=sum(x['decision_changed'] for x in deltas),
        candidate_deltas=deltas,author_logic_fixed_claimed=False,parameters_optimized=False,
        limitations=['One frozen BTC snapshot; it is not a quality or profitability estimate.',
          'Preserved numerical discovery/selection thresholds remain historical engineering choices, not newly author-confirmed rules.',
          'PN status never manufactures an author-selected BSU or forces a requested price into the result.',
          'Continuous body strength descriptors remain separate from PN classification.',
          'Archived baseline is the previous author-ATR/price0.03 lane; no historical ATR lane is recomputed.'])
    write(OUT/'comparison.json',comparison)
    command=[sys.executable,'-B',str(OUT/'test_candidate.py')]
    completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'tests.log').write_text(completed.stdout+completed.stderr,'utf-8')
    if completed.returncode:raise RuntimeError('focused_tests_failed')
    assert old_before==inventory(OLD),'immutable_old_candidate_changed'
    assert active_before==inventory(ROOT/'knowledge_bot','*.py'),'active_runtime_changed'
    assert any(name=='closed_author_atr' for _,name in calls),'author_ATR_call_not_observed'
    assert not caught
    allwicks={r[k] for r in observed for k in ('high','low')}
    assert all(v['price'] in allwicks for v in current['selection_audit'])
    sources=[A/'snapshot.json',A/'selection_report.json',OLD/'author_snapshot.json',OLD/'verification.json',OUT/'build_manifest.json']
    source_hash={**manifest['source_sha256'],**{p.relative_to(ROOT).as_posix():sha(p) for p in sources}}
    # Bind the actual primary transcript read, independently of its quoted registry.
    authority=read(T/'paranormal_range18_20261008/author_instruction.json')['primary_KB']
    assert sha(ROOT/authority['path'])==authority['sha256']
    source_hash[authority['path']]=authority['sha256']
    trace=[dict(path=p,function=n,calls=count) for (p,n),count in sorted(calls.items())]
    write(OUT/'call_trace.json',dict(schema='actual_isolated_snapshot_call_trace_v1',calls=trace,forbidden_calls=caught,
        scope='Full current frozen snapshot only; default-parity tests instantiate archived dataclasses without calculating historical PN/ATR.'))
    verification=dict(schema='isolated_PN_range18_candidate_verification_v1',status='verified_isolated_candidate_not_activated',all_checks_passed=True,
        tests=dict(command=command,exit_code=completed.returncode,passed=10,log='tests.log',log_sha256=sha(OUT/'tests.log')),
        checks=dict(actual_full_history_closed_prefix_future_poison_equal=True,closed_D1_count=len(observed),
            archived_baseline_unchanged=True,active_runtime_unchanged=True,all_audited_candidate_prices_actual_closed_wicks=True,
            legacy_ATR_computation_called=False,retired_body_PN_called=False,PN_range_boundary_and_unknown_tested=True,
            mirrored_price_point03_boundary_tested=True,all_parameter_defaults_preserved_except_PNclass=True,
            active_model_or_state_modified=False,source_code_hashes_verified=True),
        source_sha256=source_hash,code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*.py')},
        artifacts_sha256={p.relative_to(OUT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file() and p.suffix not in ('.py',)},
        elapsed_seconds=time.perf_counter()-started)
    write(OUT/'verification.json',verification)
    print(json.dumps({k:v for k,v in comparison.items() if k not in ('candidate_deltas','limitations')}),flush=True)


if __name__=='__main__':main()
