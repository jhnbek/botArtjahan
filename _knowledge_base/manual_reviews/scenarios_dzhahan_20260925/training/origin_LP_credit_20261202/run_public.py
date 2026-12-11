"""Full offline BTC public-API replay of the two selectors on identical closed bars."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
MARKET=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
PREVIOUS=T/'level_selection_followup_20261202'


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def run(day,version):
    stage={'before':PREVIOUS, 'after':OUT, 'all_contacts':T/'contact_LP_credit_20261202'}[version]
    sys.path[:0]=list(map(str,(stage,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
    from candidate.snapshot import discover_author_daily_levels
    old=read(PREVIOUS/(day+'.json'))
    asof=old['as_of_ms']
    rows=[b for b in read(MARKET)['bars'] if b['open_time_ms']+86400000<=asof]
    snap=discover_author_daily_levels(rows,asof)
    assert snap['no_teacher_inputs'] and snap['closed_D1_count']==len(rows)
    audit=snap['selection_audit']
    selected=[r['price'] for r in audit if r['decision']=='kept']
    abbreviated=[]
    for r in audit:
        own=r['independent_strength']
        view=dict(price=r['price'],origin=r['bsu_time'],index=r['bsu_index'],decision=r['decision'],
                  reasons=r['reasons'],score=r['strength_score'],native_score=r['native_admission_strength_score'],
                  stronger=r.get('stronger_price'),turn=r['confirmed_inflection'],
                  own_profile=digest(own['profile']),own_mirror=own['profile'].get('mirror_pair'),
                  independent_ordinary_indices=[e['best']['index'] for e in own['reaction_episodes']],
                  native_ordinary_indices=[e['best']['index'] for e in r['reaction_episodes']],
                  touches=digest(own['touch_entry_evidence']),
                  independent_credit=own.get('departure_after_separate_LP',[]),
                  native_credit=r.get('departure_after_separate_LP',[]),
                  native_origin_valid=r['origin_evidence']['original_foundation_valid'],
                  native_geometry_still_mirror=r['origin_evidence']['own_mirror_research_route'])
        abbreviated.append(view)
    source_roles=None
    if day=='2026-09-23':
        check=runpy.run_path(str(T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py'))['evaluate']
        with TemporaryDirectory(dir=OUT) as temp:
            file=Path(temp)/'audit.json'
            file.write_text(json.dumps(audit),encoding='utf-8')
            source_roles=check(file)['status']
    report=dict(date=day,version=version,as_of_ms=asof,closed_D1=len(rows),raw=len(audit),
                market=MARKET.relative_to(ROOT).as_posix(),market_sha256=hashlib.sha256(MARKET.read_bytes()).hexdigest(),
                no_teacher_inputs=snap['no_teacher_inputs'],selected=selected,
                archived_selector_set_equal=set(selected)==set(old['trial_working']),
                J0218=source_roles,audit=abbreviated,
                engine_files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in
                              sorted({Path(m.__file__).resolve() for key,m in sys.modules.items()
                                      if key.startswith('candidate.') and getattr(m,'__file__',None)})})
    (OUT/f'{day}_{version}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(day,version,len(rows),len(audit),len(selected),selected,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('day',choices=('2025-12-17','2025-12-25','2026-01-14','2026-09-23'))
    cli.add_argument('version',choices=('before','after','all_contacts'))
    a=cli.parse_args()
    run(a.day,a.version)
