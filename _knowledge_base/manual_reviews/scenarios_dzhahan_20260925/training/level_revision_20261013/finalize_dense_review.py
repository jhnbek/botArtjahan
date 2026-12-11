"""Source evidence and explicit price probes, separate from target-free discovery."""
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import importlib
import importlib.util
import json
import subprocess
import sys

STAGE=Path(__file__).resolve().parent
ROOT=next(p for p in STAGE.parents if (p/'knowledge_bot').is_dir())
BASE=STAGE.parent/'btc_levels_resume_20261009/candidate'
OUT=STAGE/'dense_experiment'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(STAGE)]

def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def write(p,d):
    if p.exists():
        assert read(p)==d,('existing_artifact_differs',p)
        return
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat()
def package(name,path):
    spec=importlib.util.spec_from_file_location(name,path/'__init__.py',submodule_search_locations=[str(path)])
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
    return [importlib.import_module(name+'.engine.'+n) for n in
            ('level_discovery','level_structure','level_history','level_selection')]
def excerpt(path,start,end):
    file=ROOT/path
    return dict(path=path,sha256=sha(file),line_start=start,line_end=end,
        exact_text='\n'.join(file.read_text('utf-8').splitlines()[start-1:end]))

def main():
    manifest=read(STAGE/'dense_candidate/build_manifest.json')
    for key in ('source_sha256','candidate_sha256','protected_sha256'):
        for path,expected in manifest[key].items():assert sha(ROOT/path)==expected,path
    log=OUT/'tests.log'
    if log.exists():
        accepted=read(OUT/'tests_verification.json')
        assert accepted['exit_code']==0 and accepted['log_sha256']==sha(log)
        assert accepted['test_sha256']==sha(STAGE/'test_dense_held_group.py')
        assert accepted['candidate_sha256']==manifest['candidate_sha256']
    else:
        run=subprocess.run([sys.executable,'-B','-X','utf8',str(STAGE/'test_dense_held_group.py')],
            cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        log.write_text(run.stdout+run.stderr,encoding='utf-8')
        assert run.returncode==0
        write(OUT/'tests_verification.json',dict(exit_code=run.returncode,tests_passed=10,
            test_path=rel(STAGE/'test_dense_held_group.py'),test_sha256=sha(STAGE/'test_dense_held_group.py'),
            log_sha256=sha(log),candidate_sha256=manifest['candidate_sha256']))
    journal=ROOT/'_knowledge_base/user_level_feedback.jsonl'
    lines=journal.read_text('utf-8').splitlines()
    primary=[excerpt('knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md',109,146),
        excerpt('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md',35,70),
        excerpt('knowledge/catalog/lectures/91023573885f6470247ccfa8d501a1e1064dccc1178729010ac395b5d2e2108b/source_unit-0002.md',639,692),
        excerpt('knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md',337,370)]
    anchor=ROOT/'_knowledge_base/manual_reviews/anchor_size_review_20260925/review.json'
    author=read(anchor)
    write(OUT/'source_scope.json',dict(schema='held_density_source_scope_v1',primary_sources=primary,
        author_journal=dict(path=rel(journal),sha256=sha(journal),records=[dict(line=i,record=json.loads(lines[i-1])) for i in (145,193,236)]),
        anchor_review=dict(path=rel(anchor),sha256=sha(anchor),principles=author['principles'],
            relevant_examples=[x for x in author['examples'] if x.get('robot_price') in (93538.4,112577.7)]),
        interpretation=[
            'Repeated historical contact and a held same-side group are distinct forms of evidence.',
            'The candidate reuses stopping_contexts held-open/close invariant for dense-group bonuses and origin validation.',
            'An ordinary outside open/close or an LP context ends that held episode; it does not erase historical contacts or mirror types.',
            'No day-count cap is inferred from the lecture statement that nearer contacts strengthen a limit.',
            'J193 explicitly rejects 94511.7; this is distinct from the later 93538.4 rejection in favor of 94000.',
            'Legacy body1.6 PN text in the anchor review is superseded by High-Low1.8 and author prior-closed ATR; candidate does not alter those definitions.',
            'This geometric distinction is an implementation interpretation, not a newly quoted author numeric formula.'
        ],production_promoted=False))
    baseline=read(BASE/'PN_snapshot.json');current=read(OUT/'snapshot.json')
    source=STAGE.parent/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    rows=[r for r in read(source)['bars'] if r['open_time_ms']+86400000<=baseline['as_of_ms']]
    before={x['price']:x for x in baseline['selection_audit']}
    after={x['price']:x for x in current['selection_audit']}
    old_modules=package('_dense_review_frozen',BASE)
    new_modules=package('_dense_review_current',STAGE/'dense_candidate')
    probes=[]
    # These explicit diagnostic prices never enter either detector snapshot.
    for price in (94000.,94511.7,110485.7,111968.,112577.7,71805.2):
        item=dict(price=price,before=before.get(price),after=after.get(price),diagnostic_only=True)
        oldgroup=(before.get(price,{}).get('origin_evidence') or {}).get('dense_group')
        if oldgroup:
            indices=oldgroup['indices']
            item['old_dense_group_bars']=[dict(original_index=i,**rows[i]) for i in indices]
            first=rows[indices[0]]
            held_kind='L' if abs(first['low']-price)<abs(first['high']-price) else 'H'
            direction=1 if held_kind=='L' else -1
            breaks=[dict(original_index=i,**rows[i]) for i in range(indices[0],indices[-1]+1)
                if direction*(rows[i]['open']-price)<0 or direction*(rows[i]['close']-price)<0]
            item['held_kind_from_first_contact']=held_kind
            item['first_outside_body_in_old_span']=breaks[0] if breaks else None
        if price not in before:
            seeds=[(i,'L' if r['low']==price else 'H') for i,r in enumerate(rows) if r['low']==price or r['high']==price]
            item['actual_wick_seeds']=[dict(index=i,kind=kind,bar=rows[i]) for i,kind in seeds]
            if seeds:
                origin,kind=seeds[0]
                item['isolated_profile_probes']=[]
                for name,mods in [('frozen',old_modules),('dense',new_modules)]:
                    d,s,h,selection=mods
                    full=[d.Bar(r['open_time_ms'],r['open'],r['high'],r['low'],r['close'],0.) for r in rows]
                    bars,history=h.daily_level_history(full,interval='1d',as_of_ms=baseline['as_of_ms'])
                    index=origin-history['start_index']
                    atrs=s.atr_series(bars,d.DiscoveryParams().atr_period)
                    profile=s.level_profile(bars,price,index,kind,s.StructureParams(),atrs)
                    lv=d.Level(price,index,d.bar_time(bars[index]),'support' if kind=='L' else 'resistance',
                        basis_tags=list(profile['basis_tags']),structure=deepcopy(profile),
                        source='explicit_probe_not_detector',atr=atrs[-1])
                    audit=[]
                    selection.select_working_levels(bars,[lv],d.DiscoveryParams(),audit=audit)
                    item['isolated_profile_probes'].append(dict(version=name,
                        strong=profile['strong'],profile_basis=profile['basis_tags'],quality=audit[0],
                        no_injected_inflection=True,no_competing_spacing_checked=True))
        probes.append(item)
    delta=read(OUT/'comparison.json')
    changed=[dict(price=v['price'],bsu_time=v['bsu_time'],before=v['before']['decision'],after=v['after']['decision'],
        reasons=v['after']['reasons']) for v in delta['changes'] if v['decision_changed']]
    write(OUT/'focus_diagnostics.json',dict(probes=probes,decision_changes=changed,
        source_sha256={rel(source):sha(source)},
        limitations=['A source-consistent removal of a false density bonus can expose other missing origin evidence.',
            'No labels are forced; the 71805.2 loss and all other changed selections require review.',
            'An isolated explicit profile probe is not proof that the actual detector nominated that price.']))
    print(json.dumps(dict(tests=10,decision_changes=len(changed),focus_records=len(probes),
        source_scope=rel(OUT/'source_scope.json'),diagnostics=rel(OUT/'focus_diagnostics.json'))))

if __name__=='__main__':main()
