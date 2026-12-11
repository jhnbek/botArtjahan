"""Recompute the complete BTC public decision and run the repository's existing historical validation gates."""
import argparse
import ast
from dataclasses import asdict
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from candidate_validation import HERE,CANDIDATE,candidate,version
from review_data import DAY,TRAIN,read,save,digest

ROOT=next(p for p in HERE.parents if (p/'knowledge_bot').is_dir())
ARCHIVE=TRAIN/'author_Aug29_neighbor_20261127/validation_plan'
MARKET=TRAIN/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'

def compact_file(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf-8')

def main(name):
    config=read(ARCHIVE/'case_inputs_and_PN_coverage.json')[name]
    clock=config['as_of_ms']
    ref=ROOT/config['raw']
    assert digest(ref)==config['raw_sha256']
    raw=read(ref)
    bars=[b for b in read(MARKET)['bars'] if b['open_time_ms']+DAY<=clock]
    assert len(bars)==config['closed_D1']
    public=candidate()
    pkg=public.__module__.split('.')[0]+'.engine.'
    sel=import_module(pkg+'level_selection')
    rebase=import_module(pkg+'level_history').rebase_bar_indices
    known=[(r['price'],r['bsu_index'],r['bsu_time']) for r in raw]
    saved={}
    native=sel.select_working_levels
    def capture(series,levels,params,*args,**kw):
        assert not saved
        actual=[(v.price,v.bsu_index,v.bsu_time) for v in levels]
        saved['raw_equal']=actual==known
        if not saved['raw_equal']:
            saved['raw_actual']=[asdict(v) for v in levels]
        picked=native(series,levels,params,*args,**kw)
        saved['full_selected']=rebase([asdict(v) for v in picked],kw['working_offset'])
        saved['offset']=kw['working_offset']
        return picked
    from gzip import open as gzip_open
    key=dict(candidate=version(), market=digest(MARKET), raw=digest(ref), clock=clock, count=len(bars), offset=config['working_offset'])
    storage=HERE/'historical_gate_results';storage.mkdir(exist_ok=True)
    cached=storage/(name+'.snapshot.json.gz')
    payload=None
    if cached.is_file():
        with gzip_open(cached,'rt',encoding='utf-8') as stream:
            entry=json.load(stream)
        if entry['key']==key:
            payload=entry
    if payload is None:
        with patch.object(sel,'select_working_levels',capture):
            snap=public(bars,clock)
        temp=cached.with_suffix('.tmp')
        with gzip_open(temp,'wt',encoding='utf-8',compresslevel=1) as stream:
            json.dump(dict(key=key,snapshot=snap,saved=saved),stream,separators=(',',':'),allow_nan=False)
        temp.replace(cached)
    else:
        snap=payload['snapshot'];saved=payload['saved']
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(bars) and saved['offset']==config['working_offset']
    audit=snap['selection_audit']
    working=[r for r in audit if r['decision']=='kept']
    assert sorted(r['price'] for r in working)==sorted(r['price'] for r in saved['full_selected'])
    previous=read(ARCHIVE/('final_'+name)/'selection_audit.json')
    before={r['price'] for r in previous if r['decision']=='kept'}
    after={r['price'] for r in working}
    report=dict(name=name,clock=clock,candidate_version=version(),source_market_sha256=digest(MARKET),
                raw_matches_historical_identities=saved['raw_equal'],raw_count=len(audit),working_days=len(bars)-saved['offset'],
                working=sorted(after),public=[dict(price=r['price'],kb_status=r['kb_status']) for r in snap['levels']],
                added=sorted(after-before),removed=sorted(before-after),source_raw=digest(ref),
                corroborated=[dict(price=r['price'],origin=r['bsu_time'][:10],reasons=r['reasons'],proof=r['corroborated_origin_departure'])
                    for r in audit if r.get('corroborated_origin_departure')],gates={})
    result_dir=HERE/'historical_gate_results'
    result_dir.mkdir(exist_ok=True)
    file=result_dir/(name+'.json')
    save(file,report)
    with TemporaryDirectory(prefix='.temp_level_gates_',dir=ROOT) as folder_name:
        folder=Path(folder_name)
        snapshot=folder/'snapshot.json'
        compact_file(snapshot,snap)
        if not saved['raw_equal']:
            ref=folder/'preselection.json';compact_file(ref,saved['raw_actual'])
        compact_file(folder/'selected_levels.json',saved['full_selected'])
        compact_file(folder/'working_selection.json',dict(as_of_ms=clock,selection=working,selection_count=len(working)))
        checks=dict(no_teacher_inputs=snap['no_teacher_inputs'],full_selection_matches_audit=True)
        measured=[ref,MARKET,Path(__file__),CANDIDATE/'engine/level_selection.py',CANDIDATE/'engine/corroborated_departure.py']
        bindings={p.relative_to(ROOT).as_posix():digest(p) for p in measured}
        for entry in saved['full_selected']:
            bar=bars[entry['bsu_index']]
            assert entry['price'] in (bar['low'],bar['high'])
        checks.update(snapshot_uses_supplied_D1=len(bars)==snap['closed_D1_count'],
                      selected_price_identities_verified=True,
                      raw_discovery_matches_complete_audit=len(audit)==snap['breakout_attribution']['raw_origin_count'])
        verification=dict(all_checks_passed=all(checks.values()), checks=checks, source_hashes=bindings,
                          candidate_version=version(), observed_closed_D1=len(bars), as_of_ms=clock,
                          scope='full D1 public replay with captured preselection identities')
        compact_file(folder/'report.json',verification)
        compact_file(folder/'verification.json',verification)
        paths=[ref,snapshot,*[folder/f for f in ('selected_levels.json','working_selection.json','report.json','verification.json')]]
        compact_file(folder/'manifest.json',{p.relative_to(ROOT).as_posix():digest(p) for p in paths})
        if name=='current':
            script=TRAIN/'J0242_quality_20261125/validate_replays.py'
            tree=ast.parse(script.read_text('utf-8-sig'))
            expression=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='commands' for t in n.targets))
            commands=eval(compile(ast.Expression(expression),str(script),'eval'),{'__builtins__':dict(str=str)},dict(T=TRAIN,folder=folder,
                snapshot=snapshot,raw=ref,prefs=TRAIN/'author_88560_group_20261124/source_preferences_v46.json',
                offset=saved['offset'],c=SimpleNamespace(MARKET=MARKET)))
        else:
            commands=[[TRAIN/'author_90597_rejection_20261120/group_review/evaluate.py','--snapshot',snapshot,'--output',folder/'J0242.json']]
        semantic={'author_evaluation_v46.json':'passes_all_author_constraints','causal_credit_acceptance.json':'all_checks_passed',
                'catalog_coverage.json':'all_author_areas_represented_in_catalog','group_evaluation.json':'passes_current_review_gate',
                'author81787_evaluation.json':'passes_current_review_gate','author91227_group_evaluation.json':'pass',
                'author90422_group_evaluation.json':'pass','conditional_locals.json':'input_checks_passed','J0242.json':'passes_current_review_gate'}
        for cmd in commands:
            run=subprocess.run([sys.executable,'-X','utf8','-B',*map(str,cmd)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
            output=Path(cmd[-1])
            if output.name=='role_evaluation':
                output=output/'report.json'
            data=read(output) if output.is_file() else {}
            if output.name=='report.json':
                passed=bool(data.get('checks')) and all(data['checks'].values())
            else:
                passed=data.get(semantic[output.name],False)
            report['gates'][output.parent.name if output.name=='report.json' else output.stem]=dict(
                command=Path(cmd[0]).relative_to(TRAIN).as_posix(),exit_code=run.returncode,semantic_pass=bool(passed),
                failed_checks=([k for k,ok in data['checks'].items() if ok is False]
                               if isinstance(data.get('checks'),dict) else []),
                stderr=run.stderr[-1600:],stdout=run.stdout[-600:])
            save(file,report)
        report['required_gates_pass']=len(report['gates'])==len(commands) and all(g['semantic_pass'] and g['exit_code']==0 for g in report['gates'].values())
        save(file,report)
    print(name,len(after),report['added'],report['removed'],report['required_gates_pass'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('case',choices=('current','2026-01-14','2025-12-17'))
    main(parser.parse_args().case)
