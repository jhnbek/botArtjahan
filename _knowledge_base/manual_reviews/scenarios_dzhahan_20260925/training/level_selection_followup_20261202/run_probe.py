"""Replay only the new selection order against the already verified native frame."""
import argparse
import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import json

OUT=Path(__file__).resolve().parent
T=OUT.parent
CLOCK=T/'working_ATR_clock_20261130'
ENGINE=T/'author_Aug29_neighbor_20261127'
DEC=T/'Dec25_replay_20261127/selection/trial'
sys.path.insert(0,str(CLOCK))
from replay_clock import read, digest, load_module


def run(day):
    reference=read(CLOCK/f'{day}_spacing_last.json')
    if day=='2025-12-25':
        case=dict(raw=str(DEC/'preselection.json'),params=str(DEC/'selection_params.json'),frozen_output=str(DEC))
    else:
        name='current' if day=='2026-09-23' else day
        case=read(ENGINE/'validation_plan/case_inputs_and_PN_coverage.json')[name]
    suffix=load_module('bounded_selection',ENGINE/'validation_plan/run_suffix.py')
    replay=suffix.frozen_suffix(OUT/'candidate',case,{})
    rows=replay['audit']
    identities=[(r['price'],r['bsu_time'],r['bsu_index']) for r in rows]
    evidence=[(r['price'],r['origin_evidence'],r['reaction_episodes'],r['independent_strength']) for r in rows]
    assert digest(identities)==reference['raw_identity_hash'] and digest(evidence)==reference['own_evidence_hash']
    assert replay['frozen_as_of_ms']==reference['as_of_ms'] and len(rows)==reference['raw_count']
    chosen=[r['price'] for r in rows if r['decision']=='kept']
    old=reference['catalog']['native_working']
    inspected={94000,92757.6,95420.3,91151,81787,79388.5,85211.1}
    inspected.update(set(chosen)^set(old))
    report=dict(as_of_ms=reference['as_of_ms'], old_working=old, trial_working=chosen,
                raw_count=len(rows), added=sorted(set(chosen)-set(old)), removed=sorted(set(old)-set(chosen)),
                scope='native working selection on saved closed evidence; independent catalog application excluded',
                own_evidence_and_order_verified=True,
                trace=[{k:r.get(k) for k in ('price','bsu_time','decision','reasons','stronger_price','representative_price','strength_score')}
                       for r in rows if r['price'] in inspected])
    if day=='2026-09-23':
        bridge=load_module('rejected_group_review',T/'nested_boundary_quality_20261124/catalogue_review/evaluate_j0218_role_bridge.py')
        with TemporaryDirectory(dir=OUT) as tmp:
            audit_path=Path(tmp)/'selection_audit.json'
            audit_path.write_text(json.dumps(rows),encoding='utf-8')
            report['rejected_group_J0218']=bridge.evaluate(audit_path)['status']
    report['source_sha256']={str(path.relative_to(T)):hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in (CLOCK/f'{day}_spacing_last.json',OUT/'candidate/engine/level_selection.py')}
    (OUT/f'{day}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(day,len(old),'->',len(chosen),'added',report['added'],'removed',report['removed'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('day',choices=('2025-12-17','2025-12-25','2026-01-14','2026-09-23'))
    run(parser.parse_args().day)
