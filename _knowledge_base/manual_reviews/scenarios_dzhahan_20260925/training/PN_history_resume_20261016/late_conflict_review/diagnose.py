"""Read-only bounded PN late-conflict prefixes, no discovery/selection edits."""
from copy import deepcopy
from dataclasses import replace
import importlib
import importlib.util
import io
import hashlib
import json
from pathlib import Path
import sys
import time
import unittest

OUT=Path(__file__).resolve().parent
T=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
CANDIDATE=T/'author_97963_roles_20261015/candidate'
Q=T/'level_chop_context_20261014'
sys.path[:0]=[str(ROOT),str(Q)]
name='_late_conflict_current_candidate'
spec=importlib.util.spec_from_file_location(name,CANDIDATE/'__init__.py',submodule_search_locations=[str(CANDIDATE)])
pkg=importlib.util.module_from_spec(spec);sys.modules[name]=pkg;spec.loader.exec_module(pkg)
d=importlib.import_module(name+'.engine.level_discovery')
g=importlib.import_module(name+'.engine.level_structure')
import pn_causal_lineage as lineage

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
SOURCE=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
raw=read(SOURCE)['bars']
full=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in raw if r['open_time_ms']+86400000<=1790143200000]

def external_context(bars):
    params=replace(d.DiscoveryParams(),current_leg_inflection=False)
    structural=d.structure_params(params);atrs=g.atr_series(bars,params.atr_period)
    anchors=d.inflection_anchors(bars,params)
    origins=d.pending_reversal_origins(bars,params,structural,
        lambda i,k,a:d.inflection_context(bars,i,k,a,params),
        lambda i,k,a:d.historical_mirror_confirmation(bars,i,k,a,params),anchors,atrs)
    constraints,events=d.prior_origin_false_breakouts(bars,origins,structural,atrs)
    return origins,events

def main():
    started=time.monotonic();runs=[];checks=[]
    def check(name,value):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise AssertionError(name)
    inputs=[SOURCE,Path(lineage.__file__),Path(lineage.producer.__file__),
        CANDIDATE/'engine/level_discovery.py',CANDIDATE/'engine/level_structure.py',
        CANDIDATE/'engine/level_origin_context.py',Path(__file__)]
    for last in (569,573,700):
        bars=full[:last+1];origins,events=external_context(bars)
        saved={};actual=lineage._resolve
        def capture(closed,local,options,profiles,external_origin_events=()):
            target=[c for c in local['PN_candidates'] if c['index']==127 and c['kind']=='L']
            assert len(target)==1
            ident=lineage._id(target[0]);saved.update(
                PN127_candidate=deepcopy(target[0]),
                PN127_options=deepcopy([o for o in options if o['node_id']==ident]),
                PN127_profile=deepcopy(profiles[ident]))
            return actual(closed,local,options,profiles,external_origin_events)
        lineage._resolve=capture
        try:result=lineage.discover_PN_lineage(bars,as_of_ms=bars[-1].open_time+86400000,external_origin_events=events)
        finally:lineage._resolve=actual
        node=next(n for n in result['nodes'] if n['origin']['index']==127 and n['origin']['kind']=='L')
        parent=next((o for o in origins if o['index']==560 and o['kind']=='H'),None)
        if isinstance(origins,dict):parent=None
        parent_events=[e for e in events if e['origin_index']==560 and e['origin_price']==81787.]
        related=[r for r in result['relations'] if r['parent_id']==node['id'] or r['child_id']==node['id']]
        run=dict(last_closed_index=last,closed_count=len(bars),last_closed_bar=raw[last],
            actual_as_of_ms=bars[-1].open_time+86400000,
            external_origin_count=len(origins),external_event_count=len(events),
            origin81787=parent,origin81787_events=parent_events,
            PN127_node=node,PN127_related_edges=related,
            PN127_emitted_events=[e for e in result['events'] if e['origin_index']==127 and e['origin_kind']=='L'],
            resolver_blocked=result['blocked_external_late_reclassification'],
            late_conflicts=result['external_late_conflicts'],
            published_retained_count=len(result['retained_origins']),
            published_events_count=len(result['events']),
            proposed_nodes_not_accepted=True,**saved)
        write(f'prefix_{last}.json',run);runs.append(run)
        check(f'prefix{last}_only_observed_events',all(e['known_index']<=last for e in events))
        check(f'prefix{last}_full_closed_history',len(bars)==last+1 and bars[-1].open_time+86400000==run['actual_as_of_ms'])
        check(f'prefix{last}_blocked_outputs_empty',not run['resolver_blocked'] or not result['retained_origins'] and not result['events'] and not result['constraints'])
        print(last,node['status'],node['accepted_known_index'],'blocked',run['resolver_blocked'],
              '81787',None if parent is None else (parent.get('status'),parent.get('known_index')),flush=True)
    # Exercise the existing semantic contract on the actual current Q resolver.
    testpath=T/'level_causal_lineage_20261014/test_pn_causal_lineage.py'
    testspec=importlib.util.spec_from_file_location('_frozen_lineage_core_tests',testpath)
    tests=importlib.util.module_from_spec(testspec);sys.modules[testspec.name]=tests;testspec.loader.exec_module(tests)
    check('existing_tests_bind_current_Q_resolver',Path(tests.m.__file__).resolve()==Path(lineage.__file__).resolve())
    stream=io.StringIO();outcome=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(tests.CoreTests))
    write('existing_core_tests.json',dict(tests=outcome.testsRun,failures=len(outcome.failures),errors=len(outcome.errors),
        successful=outcome.wasSuccessful(),output=stream.getvalue(),source=str(testpath.relative_to(ROOT)),source_sha256=sha(testpath)))
    check('existing_core_tests_pass',outcome.wasSuccessful())
    write('diagnostic_summary.json',dict(scope='Three closed-prefix full-history PN-subset diagnostics only; no complete working discovery.',
        input_SHA256={p.relative_to(ROOT).as_posix():sha(p) for p in inputs},checks=checks,
        runs=[dict(last_closed_index=r['last_closed_index'],PN127_status=r['PN127_node']['status'],
            accepted_known_index=r['PN127_node']['accepted_known_index'],blocked=r['resolver_blocked'],
            late_conflicts=r['late_conflicts'],source_file=f'prefix_{r["last_closed_index"]}.json') for r in runs],
        elapsed_seconds=time.monotonic()-started,candidate_or_runtime_changed=False))

if __name__=='__main__':main()
