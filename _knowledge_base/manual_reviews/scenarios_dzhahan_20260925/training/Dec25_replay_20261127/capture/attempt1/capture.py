"""Regenerate Dec25 producer inputs; stop before full working selection.

Only selector is patched, in memory. No historical directory is executed as a
runner or written. Regenerated parameters are never described as saved inputs.
"""
from pathlib import Path
from dataclasses import asdict,is_dataclass
import hashlib,importlib,importlib.util,json,os,platform,sys,threading,time,traceback

OUT=Path(__file__).resolve().parent;STAGE=OUT.parent;T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
PROVENANCE=T/'J0240_J0236_source_roles_20261127/Dec25_parameter_provenance'
DAY=86400000;ASOF=1766620800000
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def save(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def normalize(value):
    if is_dataclass(value):return normalize(asdict(value))
    if isinstance(value,dict):return {str(k):normalize(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [normalize(v) for v in value]
    return value
def tuple_paths(value,path=()):
    if is_dataclass(value):value=asdict(value)
    result=[list(path)] if isinstance(value,tuple) else []
    if isinstance(value,dict):
        for key,item in value.items():result.extend(tuple_paths(item,(*path,key)))
    elif isinstance(value,(list,tuple)):
        for n,item in enumerate(value):result.extend(tuple_paths(item,(*path,n)))
    return result
def diff(a,b,limit=80):
    out=[]
    def visit(a,b,path):
        if a==b or len(out)>=limit:return
        if isinstance(a,dict) and isinstance(b,dict):
            for key in sorted(a.keys()|b.keys()):
                if key not in a or key not in b:out.append(dict(path=path+'.'+key,missing='generated' if key not in a else 'reference'))
                else:visit(a[key],b[key],path+'.'+key)
        elif isinstance(a,list) and isinstance(b,list):
            if len(a)!=len(b):out.append(dict(path=path,generated_length=len(a),reference_length=len(b)))
            for n,(x,y) in enumerate(zip(a,b)):visit(x,y,f'{path}[{n}]')
        else:out.append(dict(path=path,generated=a,reference=b))
    visit(a,b,'$');return out[:limit]

assert not (OUT/'report.json').exists(),'completed capture is immutable'
contract=read(PROVENANCE/'capture_contract.json');candidate=ROOT/contract['frozen_import_root']
market=ROOT/contract['closed_daily_source'];reference=ROOT/contract['reference_raw']
assert sha(market)==contract['closed_daily_source_sha256']
assert sha(reference)==contract['reference_raw_sha256']
original_verification=T/'level_group_coverage_20261123/historical_availability/2025-12-25/verification.json'
old=read(original_verification)
assert all(sha(ROOT/path)==digest for path,digest in old['source_hashes'].items()),'original bound producer sources changed'
bars=[b for b in read(market)['bars'] if b['open_time_ms']+DAY<=ASOF]
assert len(bars)==429 and bars[-1]['open_time_ms']+DAY==ASOF
assert all(b['open_time_ms']+DAY<=ASOF for b in bars)
assert [b['open_time_ms'] for b in bars]==sorted(b['open_time_ms'] for b in bars)
assert all(b['open_time_ms']-a['open_time_ms']==DAY for a,b in zip(bars,bars[1:]))
save('closed_bars.json',bars)
source_hashes={rel(p):sha(p) for p in [Path(__file__),PROVENANCE/'capture_contract.json',PROVENANCE/'report.json',
    PROVENANCE/'external_helper_provenance.json',original_verification,market,reference,*sorted(candidate.rglob('*.py'))]}
executed_modules={};blocked_writes=[]
def audit(event,args):
    if event=='exec':
        filename=getattr(args[0],'co_filename','')
        if filename and not filename.startswith('<'):
            path=Path(filename).resolve()
            if path.is_file() and path.is_relative_to(ROOT):
                key=rel(path)
                if key not in executed_modules:executed_modules[key]=sha(path)
    elif event=='open':
        filename,mode,flags=args
        writing=(isinstance(mode,str) and any(x in mode for x in 'wax+')) or bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if writing and isinstance(filename,(str,bytes)):
            path=Path(os.fsdecode(filename)).resolve()
            if not path.is_relative_to(OUT):
                blocked_writes.append(str(path));raise RuntimeError('capture forbids writes outside its output directory:'+str(path))
sys.dont_write_bytecode=True
sys.addaudithook(audit)
search_path=[ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014']
sys.path[:0]=list(map(str,search_path))
name='_Dec25_exact_capture_historical_20261127'
spec=importlib.util.spec_from_file_location(name,candidate/'__init__.py',submodule_search_locations=[str(candidate)])
package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
api=importlib.import_module(name+'.snapshot');selection=importlib.import_module(name+'.engine.level_selection')
original=selection.select_working_levels
captured={};calls=0
class CapturedBeforeSelection(BaseException):pass
def capture(local_bars,levels,params,audit=None,**kwargs):
    global calls
    calls+=1
    native=dict(params=asdict(params),raw=[asdict(x) for x in levels],
        selector_context=dict(bars=local_bars,full_bars=kwargs.get('full_bars'),
            kwargs={k:v for k,v in kwargs.items() if k!='full_bars'},audit_argument=audit))
    save('tuple_paths.json',dict(schema='captured_Python_tuple_container_paths_v1',
        roots=dict(params='selection_params.json.params',raw='preselection.json',selector_context='selector_context.json'),
        paths=tuple_paths(native),restore_order='Deepest paths first; replace list container at exact captured path with tuple. No inferred conversions.'))
    captured.update(preselection=normalize([asdict(x) for x in levels]),
        selection_params=dict(params=normalize(asdict(params)),working_offset=kwargs.get('working_offset')),
        selector_context=dict(bars=normalize(local_bars),full_bars=normalize(kwargs.get('full_bars')),
            kwargs=normalize({k:v for k,v in kwargs.items() if k!='full_bars'}),audit_argument=normalize(audit)))
    save('preselection.json',captured['preselection'])
    save('selection_params.json',captured['selection_params'])
    save('selector_context.json',captured['selector_context'])
    print(json.dumps(dict(phase='captured_before_selection',raw_count=len(levels),parameter_fields=len(asdict(params)),selector_calls=calls)),flush=True)
    raise CapturedBeforeSelection()
selection.select_working_levels=capture
started=time.perf_counter();stop=threading.Event();error=None;intercepted=False
def heartbeat():
    while not stop.wait(30):
        print(json.dumps(dict(phase='discovery_PN_recomputation_in_progress',seconds=round(time.perf_counter()-started,1),project_modules_observed=len(executed_modules))),flush=True)
thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
print(json.dumps(dict(phase='historical_producer_capture_started',as_of_ms=ASOF,closed_D1=len(bars),frozen_candidate=rel(candidate))),flush=True)
try:
    api.discover_author_daily_levels(bars,ASOF)
except CapturedBeforeSelection:
    intercepted=True
except BaseException as exc:
    error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
finally:
    selection.select_working_levels=original;stop.set();thread.join(timeout=2)
seconds=round(time.perf_counter()-started,3)
module_rows=[]
for module_name,module in sorted(sys.modules.items()):
    filename=getattr(module,'__file__',None)
    if not filename:continue
    path=Path(filename).resolve()
    if not path.is_file() or not path.is_relative_to(ROOT):continue
    key=rel(path);digest=sha(path)
    module_rows.append(dict(module=module_name,path=key,sha256=digest,
        before_execution_sha256=executed_modules.get(key),
        bound_by_original_Dec25_verification=old['source_hashes'].get(key)==digest,
        inside_historical_candidate=path.is_relative_to(candidate)))
save('actual_modules.json',dict(modules=module_rows,executed_project_sources=executed_modules,
    source_path_order=list(map(rel,search_path)),python_executable=sys.executable,python_version=sys.version,
    platform=platform.platform(),sys_dont_write_bytecode=sys.dont_write_bytecode))
source_hashes.update(executed_modules)
unchanged=all(sha(ROOT/path)==digest for path,digest in source_hashes.items())
ref=read(reference);raw=captured.get('preselection',[])
context=captured.get('selector_context',{});cfg=captured.get('selection_params',{})
ohlc=lambda values:[(x.get('open_time',x.get('open_time_ms')),x['open'],x['high'],x['low'],x['close']) for x in values]
checks=dict(private_sentinel_intercepted=intercepted,selector_call_count_one=calls==1,
    full_working_selector_not_called=intercepted and error is None,exact_closed_input_count=len(bars)==429,
    exact_closed_cutoff=bars[-1]['open_time_ms']+DAY==ASOF,working_offset_zero=cfg.get('working_offset')==0,
    local_bars_exact=ohlc(context.get('bars',[]))==ohlc(bars),full_bars_exact=ohlc(context.get('full_bars') or [])==ohlc(bars),
    complete_raw_count_514=len(raw)==len(ref)==514,complete_ordered_raw_exact=raw==ref,
    params_from_exact_producer_call=bool(captured) and len(cfg['params'])==46,
    original_bound_sources_and_actual_execution_sources_unchanged=unchanged,no_external_writes=not blocked_writes,
    patched_selector_restored=selection.select_working_levels is original)
if raw!=ref:
    save('raw_diff.json',dict(generated_count=len(raw),reference_count=len(ref),ordered_full_equality=False,
        first_differences=diff(raw,ref),generated_identity=[(r['price'],r['bsu_index'],r['bsu_time']) for r in raw],
        reference_identity=[(r['price'],r['bsu_index'],r['bsu_time']) for r in ref]))
unbound=[x for x in module_rows if not x['bound_by_original_Dec25_verification']]
report=dict(schema='Dec25_historical_producer_regenerated_input_capture_v1',
    status='PASS_EXACT_RAW_REGENERATED_PARAMS_QUALIFIED_HELPER_PROVENANCE' if all(checks.values()) else 'FAIL_CAPTURE_OR_RAW_MISMATCH',
    all_checks_passed=all(checks.values()),checks=checks,as_of_ms=ASOF,closed_D1_count=len(bars),raw_count=len(raw),
    working_offset=cfg.get('working_offset'),parameter_field_count=len(cfg.get('params',{})),seconds=seconds,
    discovery_recomputed=True,historical_PN_recomputed=True,full_selection_executed=False,
    parameter_provenance='Regenerated now through frozen producer API, not a recovered saved Dec25 parameter artifact.',
    historical_helper_resolution_proven=False,
    helper_provenance_qualification='Separate older manifests bind several current helper bytes; original Dec25 verification did not record all actual helper imports. Exact raw equality is tested independently and does not prove historical runtime resolution or uniqueness of dynamic params.',
    actual_project_module_count=len(module_rows),originally_unbound_actual_modules=unbound,
    source_hashes=source_hashes,reference_raw=rel(reference),reference_raw_sha256=sha(reference),
    capture_contract=rel(PROVENANCE/'capture_contract.json'),error=error,blocked_external_writes=blocked_writes,
    output_paths={key:rel(OUT/name) for key,name in dict(raw='preselection.json',params='selection_params.json',closed_bars='closed_bars.json',context='selector_context.json',modules='actual_modules.json',tuple_paths='tuple_paths.json').items()})
save('report.json',report)
save('manifest.json',{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json'})
print(json.dumps({key:report[key] for key in ('status','all_checks_passed','seconds','raw_count','parameter_field_count','actual_project_module_count')},ensure_ascii=False),flush=True)
if not report['all_checks_passed']:raise SystemExit(1)
