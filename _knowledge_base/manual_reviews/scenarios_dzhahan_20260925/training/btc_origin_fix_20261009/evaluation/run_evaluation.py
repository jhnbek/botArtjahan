"""Freeze and evaluate an independently produced research snapshot."""
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import json
from snapshot_evaluator import evaluate,identity,origin_date,load_registry

OUT=Path(__file__).resolve().parent;N=OUT.parent;T=N.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
BASE=T/'btc_levels_resume_20261009/candidate/PN_snapshot.json'
JOURNAL=ROOT/'_knowledge_base/user_level_feedback.jsonl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')


def run(name,snapshot_path,preselection_path,output_name=None):
    if not name.isalnum():raise ValueError('simple_experiment_name_required')
    output=OUT/(output_name or 'comparison'+name+'.json')
    if output.exists():raise FileExistsError(output)
    source_paths=[BASE,OUT/'author_registry.json',JOURNAL]
    frozen=[]
    for tag,path in [('snapshot',Path(snapshot_path)),('preselection',Path(preselection_path))]:
        dst=OUT/('frozen_'+name+'_'+tag+'.json')
        if dst.exists():raise FileExistsError(dst)
        dst.write_bytes(path.read_bytes());source_paths.extend([path,dst]);frozen.append(dst)
    after=read(frozen[0]);pre=read(frozen[1]);enriched=deepcopy(after)
    history=after['levels'][0]['history_window']
    assert history['input_count']==after['closed_D1_count'] and history['end_index']==after['closed_D1_count']
    enriched['all_levels']=pre;enriched['all_levels_index_offset']=history['start_index']
    result=evaluate(read(BASE),enriched)
    result['source_sha256']={p.resolve().relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    result['code_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in (Path(__file__),OUT/'snapshot_evaluator.py')}
    result['evidence_index_binding']=dict(preselection_local_offset=history['start_index'],
        origin_date_for_each_detail_verified=True,selection_audit_already_global=True)
    result['experiment_status']='research_candidate_not_activated'
    events=[json.loads(line) for line in JOURNAL.read_text('utf-8').splitlines()]
    typed=[];selected={(x['price'],origin_date(x)) for x in after['selection_audit'] if x['decision']=='kept'}
    for line in (98,99):
        event=events[line-1]
        assert event['action']=='hide_robot_level' and event['review_mode']=='inflection'
        key=(event['price'],event['bsu']['time'][:10])
        matches=[x for x in pre if (x['price'],origin_date(x))==key]
        typed.append(dict(source_event=f'LEVEL-J{line:04d}',price=key[0],origin_date=key[1],
            saved_author_wording={k:event.get(k) for k in ('note','reason_labels')},review_mode=event['review_mode'],
            selected=key in selected,selected_as_inflection=key in selected and any('inflection' in x.get('basis_tags',[]) for x in matches),
            basis_tags=[x.get('basis_tags',[]) for x in matches],
            scope='Objection to inflection classification; not an automatic ban of every level at this price.',
            specific_J98_limit_mirror_allowed=(line==98),
            source=dict(path=JOURNAL.relative_to(ROOT).as_posix(),sha256=sha(JOURNAL),line_start=line,line_end=line)))
    result['supplemental_type_scoped_reviews']=typed
    result['supplemental_type_scoped_findings_count']=sum(x['selected_as_inflection'] for x in typed)
    write(output,result)
    print(json.dumps(dict(output=output.name,sha256=sha(output),changes=len(result['all_candidate_changes']),
        critical_ids=[x['id'] for x in result['critical_review_findings']],
        type_scoped_ids=[x['source_event'] for x in typed if x['selected_as_inflection']],
        before=result['before']['summary'],after=result['after']['summary'])))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--name',required=True);p.add_argument('--snapshot',required=True)
    p.add_argument('--preselection',required=True);p.add_argument('--output-name');a=p.parse_args()
    run(a.name,a.snapshot,a.preselection,a.output_name)
