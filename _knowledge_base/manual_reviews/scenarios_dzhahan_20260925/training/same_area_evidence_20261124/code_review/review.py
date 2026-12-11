"""Independent saved-output audit; writes only this review directory."""
from pathlib import Path
import ast, hashlib, importlib, importlib.util, json
OUT=Path(__file__).resolve().parent
TRIAL=OUT.parent
T=TRIAL.parent
BASE=T/'author_chop_end_20261124'
spec=importlib.util.spec_from_file_location('_direct_review_common',T/'author_88560_group_20261124/common.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
m=c.package(TRIAL/'candidate','_direct_review')
o=importlib.import_module('_direct_review.engine.own_evidence_preference')
g=importlib.import_module('_direct_review.engine.level_structure')
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def walk(value,path=''):
    if isinstance(value,dict):
        for k,v in value.items():
            yield path+'/'+k,k,v
            yield from walk(v,path+'/'+k)
    elif isinstance(value,list):
        for i,v in enumerate(value):yield from walk(v,path+'/'+str(i))
old=(BASE/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
new=(TRIAL/'candidate/engine/level_selection.py').read_text(encoding='utf-8')
a,b=ast.parse(old),ast.parse(new)
removed=[]
for node in ast.walk(b):
    if isinstance(node,ast.If) and isinstance(node.test,ast.Compare) and isinstance(node.test.left,ast.Name) and node.test.left.id=='winner':
        if node.orelse and isinstance(node.orelse[0],ast.ImportFrom) and node.orelse[0].module=='own_evidence_preference':
            removed=node.orelse[:3]
            node.orelse=node.orelse[3:]
changed=[]
for p in (TRIAL/'candidate').rglob('*.py'):
    q=BASE/'candidate'/p.relative_to(TRIAL/'candidate')
    if not q.exists() or p.read_bytes()!=q.read_bytes():changed.append(p.relative_to(TRIAL/'candidate').as_posix())
report={'schema':'direct_same_area_independent_code_review_v1',
 'code_checks':{'exact_added_override_nodes':len(removed)==3,'baseline_AST_identical_after_removing_override':ast.dump(a)==ast.dump(b),'only_expected_python_changes':set(changed)=={'engine/level_selection.py','engine/own_evidence_preference.py'},'changed_python_files':changed},
 'code_findings':[],
 'source_assessment':{'status':'Conservative engineering hypothesis consistent with independent-own-evidence comparison; not a universal author strength rule.','supported_families':'Separate ordinary touch and LP entry confirmations; existing body/arrival evidence, independently confirmed turns and optional holds, existing chop fraction and own ordinary reaction qualities.','preserved_scope':'Already eligible origins only; first six exact/round/group/mirror-type priorities and legacy traversal unchanged; direct same-zone strict dominance required. If declined, existing own-group/current-leg branches and all later policies remain.','source_limits':'Feature-family vetoes are conservative override conditions, not existence/admission requirements. No new numerical tradeoff or foreign-masked own score is introduced. Not evidence of historical universality or trading profitability.'},
 'algorithm_assessment':'Direct proof fixes the topological experiment counterexample: no third candidate moves earlier in traversal. Every newly added replacement must dominate the specific incumbent it replaces. Existing pairwise zone and later-policy semantics remain as before.',
 'clock_assessment':'The helper consumes the current closed-prefix own evidence. It checks prefix/foreign-context flags and touch/LP availability; other family clocks are trusted from the unchanged IndependentStrengthComparator producer. Saved-output audit below verifies all known-index/time fields. No new clock producer or backward evidence transfer.',
 'replays':{},'candidate_changed_by_reviewer':False,'full_discovery_run_by_reviewer':False}
for date in ('current','2026-01-14'):
    dest=TRIAL/'replays'/date
    if not (dest/'report.json').exists():
        report['replays'][date]={'status':'pending'};continue
    producer=read(dest/'report.json');rows=read(dest/'selection_audit.json');prior=read(BASE/'replays'/date/'selection_audit.json')
    rm={x['price']:x for x in rows};bm={x['price']:x for x in prior}
    count=producer['closed_D1'];cutoff=rows[0]['independent_strength']['as_of_ms'];bad=[];checked=0
    for r in rows:
        own=r['independent_strength']
        if own['as_of_ms']!=cutoff or own['observed_closed_at_ms']!=cutoff:bad.append([r['price'],'prefix_mismatch'])
        for path,k,v in walk(own):
            if v is None:continue
            if k in ('known_index','confirmation_index') and isinstance(v,int):
                checked+=1
                if not 0<=v<count:bad.append([r['price'],path,v])
            if k=='known_at_ms' and isinstance(v,(int,float)):
                checked+=1
                if v>cutoff:bad.append([r['price'],path,v])
    proofs=[]
    for r in rows:
        proof=r.get('own_evidence_representative_comparison')
        if proof is None:continue
        other=rm[proof['displaced_price']];left=r['independent_strength'];right=other['independent_strength']
        va,vb=o.evidence_vector(left,cutoff),o.evidence_vector(right,cutoff)
        first=o.profile_priority(left['profile'],comparison_strength=left['score']);second=o.profile_priority(right['profile'],comparison_strength=right['score'])
        checks={'direct_dominance':o.dominates(va,vb),'same_first_six':first[:6]==second[:6], 'same_zone':o.same_price_zone(left['profile'],right['profile'],g.StructureParams()), 'proof_vectors_exact':va==proof['preferred_evidence'] and vb==proof['other_evidence'],'proof_cutoff_exact':proof['known_at_ms']==cutoff,'preferred_identity_exact':proof['preferred_price']==r['price']}
        proofs.append({'preferred':r['price'],'displaced':other['price'],'preferred_final_decision':r['decision'],'displaced_final_decision':other['decision'],'checks':checks,'preferred_evidence':va,'other_evidence':vb})
    report['replays'][date]={'status':'reviewed','raw_count':len(rows),'closed_D1':count,'producer_checks_passed':producer['all_checks_passed'],'working_before':producer['working_before'],'working_after':producer['working_after'],'added_working':producer['added_working'],'removed_working':producer['removed_working'],'every_own_evidence_unchanged':all(r['independent_strength']==bm[r['price']]['independent_strength'] for r in rows),'every_native_reaction_unchanged':all(r['reaction_episodes']==bm[r['price']]['reaction_episodes'] for r in rows),'checked_own_clock_fields':checked,'bad_own_clock_fields':bad,'actual_direct_replacements':proofs,'all_replacement_checks_passed':all(all(p['checks'].values()) for p in proofs),'source_hashes':{str(p):sha(p) for p in [dest/'report.json',dest/'selection_audit.json',BASE/'replays'/date/'selection_audit.json']}}
files=[TRIAL/'candidate/engine/own_evidence_preference.py',TRIAL/'candidate/engine/level_selection.py',TRIAL/'candidate/engine/level_structure.py',T/'author_touch_entry_quality_20261120/author_answers.json',T/'author_74900_quality_20261120/author_independent_strength.json',T/'separated_holding_rule_20261022/author_reply.json',T/'level_origin_structure_20261014/README.md']
report['source_hashes']={str(p):sha(p) for p in files}
complete=all(r['status']=='reviewed' for r in report['replays'].values())
valid=all(v for k,v in report['code_checks'].items() if k!='changed_python_files') and all(r.get('all_replacement_checks_passed',True) and not r.get('bad_own_clock_fields') and r.get('every_own_evidence_unchanged',True) and r.get('every_native_reaction_unchanged',True) for r in report['replays'].values())
report['recommendation']='No blocking code or clock issue found; accept as bounded research correction subject to parent source/collateral acceptance.' if complete and valid else 'No blocking code issue found; wait for completed replay/source checks.'
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'recommendation':report['recommendation'],'code_checks':report['code_checks'],'replays':{k:{x:v.get(x) for x in ['status','raw_count','working_before','working_after','added_working','removed_working','checked_own_clock_fields','bad_own_clock_fields','all_replacement_checks_passed']} for k,v in report['replays'].items()}},ensure_ascii=False,indent=2))
