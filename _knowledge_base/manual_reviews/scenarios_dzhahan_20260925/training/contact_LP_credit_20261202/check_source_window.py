"""Check source group J0233 either side of the last documented representative's close."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in T.parents if (p/'knowledge_bot').is_dir())
sys.path[:0]=list(map(str,(OUT,ROOT,T/'level_chop_context_20261014',T/'level_causal_lineage_20261014')))
from candidate.snapshot import discover_author_daily_levels


def main(day):
    kb=T/'level_group_coverage_20261123/J0233_group_review'
    contract=json.loads((kb/'contract.json').read_bytes())
    review=runpy.run_path(str(kb/'review.py'))['classify']
    market=T/'full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json'
    cutoff=int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)
    history=[b for b in json.loads(market.read_bytes())['bars'] if b['open_time_ms']+86400000<=cutoff]
    if day=='2026-01-14':
        # Use the completed fresh public run. Recover the full own profiles
        # by exact hash. The role test below consumes only endpoint identity,
        # ordinary contacts, active mirror, market and observation clocks.
        public=json.loads((T/'origin_LP_credit_20261202'/f'{day}_all_contacts.json').read_bytes())
        archive=T/'author_Aug29_neighbor_20261127/validation_plan/final_2026-01-14/selection_audit.json'
        original={r['price']:r for r in json.loads(archive.read_bytes())}
        assert public['as_of_ms']==cutoff and public['closed_D1']==len(history) and public['no_teacher_inputs']
        assert len(original)==public['raw']==len(public['audit'])
        audit=[]
        for fresh in public['audit']:
            archived=original[fresh['price']]
            profile=archived['independent_strength']['profile']
            digest=hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            assert digest==fresh['own_profile'] and archived['bsu_index']==fresh['index'] and archived['bsu_time']==fresh['origin']
            audit.append(dict(price=fresh['price'],bsu_index=fresh['index'],bsu_time=fresh['origin'],
                         independent_strength={'profile':profile},decision=fresh['decision'],reasons=fresh['reasons']))
    else:
        snap=discover_author_daily_levels(history,cutoff)
        assert snap['closed_D1_count']==len(history) and snap['no_teacher_inputs']
        audit=snap['selection_audit']
    members=[]
    previous=json.loads((kb/'report.json').read_bytes())['matched_core_rows']
    known={r['price'] for r in previous}
    endpoints=[]
    for r in audit:
        # The author contract is used only after the selector has returned.
        match=review(r,contract,history,cutoff,contract['market_identity'])
        if day=='2026-01-14':
            # If a linked core occurs, this abridged replay cannot judge its
            # independent formation evidence. Request the full evaluation.
            assert not match['same_reviewed_anchor_core'], 'full source-role evaluation required on this date'
        if match['same_reviewed_anchor_core']:
            members.append(match)
        if r['price'] in known:
            endpoints.append(dict(price=r['price'],origin=r['bsu_time'],decision=r['decision'],
                                  native_reasons=r['reasons'],identity_status=match['status']))
    output=dict(as_of_utc=day+'T00:00:00Z',closed_D1=len(history),candidates=len(audit),
                full_native_automatic=True,teacher_inputs=False,known_endpoints=endpoints,
                missing_known_endpoints=sorted(known-{r['price'] for r in endpoints}),
                matched_core=members,selected_linked=[r['price'] for r in members if r['selected']],
                selection_with_new_support_requiring_scope_review=any(r['selected_changed_support_requires_scope_review'] for r in members),
                market_sha256=hashlib.sha256(market.read_bytes()).hexdigest(),
                source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (kb/'contract.json',kb/'review.py')})
    (OUT/f'J0233_{day}.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(day,len(audit),len(members),output['selected_linked'],output['missing_known_endpoints'])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('day',choices=('2026-01-01','2026-01-02','2026-01-14'))
    main(cli.parse_args().day)
