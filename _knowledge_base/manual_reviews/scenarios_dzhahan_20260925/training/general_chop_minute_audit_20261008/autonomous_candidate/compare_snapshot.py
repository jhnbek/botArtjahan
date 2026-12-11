"""One frozen BTC D1 snapshot: no price fitting or active-pipeline changes."""
from pathlib import Path
from datetime import datetime
import hashlib,json,sys,time

OUT=Path(__file__).resolve().parent;V=OUT.parent;T=V.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(V))
from autonomous_candidate.snapshot import discover_author_daily_levels

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')

def main():
    start=time.perf_counter()
    A=T/'full_knowledge_audit_20261007/levels/current_recalculation'
    input_path=A/'snapshot.json';baseline_path=A/'selection_report.json'
    rows=read(input_path)['bars'];old=read(baseline_path)
    cutoff=int(datetime.fromisoformat(old['as_of'].replace('Z','+00:00')).timestamp()*1000)
    outputs={};trace={}
    for label,legacy in [('historical',True),('author',False)]:
        called=set()
        def profile(frame,event,arg):
            if event=='call' and 'autonomous_candidate' in frame.f_code.co_filename:
                called.add((frame.f_code.co_filename,frame.f_code.co_name))
        sys.setprofile(profile)
        try: outputs[label]=discover_author_daily_levels(rows,cutoff,historical=legacy)
        finally:sys.setprofile(None)
        trace[label]=sorted([[Path(path).relative_to(OUT).as_posix(),name] for path,name in called]);write(OUT/(label+'_snapshot.json'),outputs[label])
        print(label,'levels',len(outputs[label]['levels']),'seconds',round(time.perf_counter()-start,2),flush=True)
    assert not any(path.startswith('historical_engine/') for path,name in trace['author'])
    assert any(path=='author_scale.py' and name=='_prior' for path,name in trace['author'])
    refs=[]
    for item in old['reference_comparison']:
        price=item['user_price'];matches={}
        for lane,r in outputs.items():
            matches[lane]=[dict(price=v['price'],bsu_time=v['bsu_time'],basis_tags=v['basis_tags']) for v in r['levels'] if abs(v['price']/price-1)<=.002]
        refs.append(dict(reference_price=price,reference_id=item['id'],diagnostic_matches=matches))
    correction_file=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    anchors=[]
    for ref in read(correction_file)['examples']:
        price=ref.get('robot_price',ref.get('observed_origin_high',ref.get('manual_price')))
        anchors.append(dict(author_reference=ref,price=price,selected_exact={lane:[v['price'] for v in r['levels'] if v['price']==price] for lane,r in outputs.items()}))
    source_paths=[input_path,baseline_path,correction_file,V/'autonomous_level_next_step.json',OUT/'build_manifest.json',ROOT/'knowledge_bot/scenario_author_atr.py',ROOT/'knowledge_bot/scenario_author_piercing.py']
    result=dict(schema='isolated_author_level_single_snapshot_comparison_v1',scope='bounded_historical_regression_not_quality_target',
        as_of=old['as_of'],closed_bars={k:v['closed_D1_count'] for k,v in outputs.items()},
        counts={k:len(v['levels']) for k,v in outputs.items()},
        removed_prices=sorted({v['price'] for v in outputs['historical']['levels']}-{v['price'] for v in outputs['author']['levels']}),
        added_prices=sorted({v['price'] for v in outputs['author']['levels']}-{v['price'] for v in outputs['historical']['levels']}),
        references=refs,anchors=anchors,call_trace=trace,source_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths},
        limitations=['Original candidate/selection defaults retained, including nearest3ATR output scope; absent distant references are not classified as rejected author levels.',
          '19 reference prices use the old0.2% diagnostic matching convention only, never an input/filter or quality target.',
          '9 anchor notes are checked as diagnostics; later resolution such as Aug29 BSU must be read through the full385-record author correction registry.',
          'Unchanged engineering selection thresholds are not newly author-confirmed. ATR/piercing migration can legitimately alter counts.',
          'No 404-case fitting, active model integration, minute signals, channel-skill validation or profitability evaluation.'],
        elapsed_seconds=time.perf_counter()-start)
    write(OUT/'comparison.json',result);print(json.dumps(result['counts']))

if __name__=='__main__':main()
