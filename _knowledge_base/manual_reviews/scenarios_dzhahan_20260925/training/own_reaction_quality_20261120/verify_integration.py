"""Check clock-only scope across every native and independent record."""
from common import *


def differences(a,b,path=''):
    if isinstance(a,dict) and isinstance(b,dict):
        return sum((differences(a.get(k),b.get(k),path+'/'+k) for k in sorted(a.keys()|b.keys())),[])
    if isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        return sum((differences(x,y,path+'/'+str(i)) for i,(x,y) in enumerate(zip(a,b))),[])
    return [] if a==b else [dict(path=path,before=a,after=b)]


def main():
    source=BASE/'public_result/snapshot.json'
    result=OUT/'result/snapshot.json'
    before={r['price']:r for r in read(source)['selection_audit']}
    after={r['price']:r for r in read(result)['selection_audit']}
    changes={str(p):differences(before[p],r) for p,r in after.items() if before[p]!=r}
    checks=dict(all687prices=set(before)==set(after) and len(after)==687,
        only114710record_changed=set(changes)=={'114710.0'},
        all_strength_scores_unchanged=all(r['strength_score']==before[p]['strength_score'] and
            r['native_admission_strength_score']==before[p]['native_admission_strength_score'] and
            r['independent_strength']['score']==before[p]['independent_strength']['score'] for p,r in after.items()),
        all_decisions_and_reasons_unchanged=all(r['decision']==before[p]['decision'] and r['reasons']==before[p]['reasons'] for p,r in after.items()))
    for key in ('profile','stopping_contexts','interaction_chopping','type_confluence',
                'independent_held_limit_basis','own_channel_origin_evidence','own_PN_lineage_evidence'):
        checks['own_'+key+'_unchanged']=all(r['independent_strength'][key]==before[p]['independent_strength'][key] for p,r in after.items())
    allowed={'known_index','known_time','known_at_ms','reaction_end_index','reaction_end_time','minimum_evidence'}
    checks['only_availability_fields_changed']=all(d['path'].rsplit('/',1)[-1] in allowed for ds in changes.values() for d in ds)
    expected=after[114710.0]
    for name,episodes in (('native',expected['reaction_episodes']),('own',expected['independent_strength']['reaction_episodes'])):
        checks[name+'_one_episode_physical278_available330']=len(episodes)==1 and episodes[0]['end_index']==278 and episodes[0]['best']['reaction_end_index']==278 and episodes[0]['best']['known_index']==330
    checks['manual_constraints_preserved']=all(r['independent_strength']['manual_constraints_retained'] for r in after.values())
    checks['foreign_masks_absent_from_strength']=all(not r['independent_strength']['foreign_automatic_context_used'] and not r['independent_strength']['foreign_reaction_attribution_used'] for r in after.values())
    oldcode=read(OUT/'candidate_before.json')
    newcode={p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')}
    changed=[p for p in newcode if newcode[p]!=oldcode.get(p)]
    checks['only_three_engine_files_changed']=set(changed)=={'engine/reaction_minimum_clock.py','engine/level_selection.py','engine/independent_strength.py'}
    checks['no_exact_target_in_engine_fix']=not any(token in (OUT/'candidate'/p).read_text(encoding='utf-8') for p in changed for token in ('114710','116123','2025-09-17','2025-07-27'))
    assert_bindings(read(OUT/'runtime_before.json'))
    assert_bindings(read(OUT/'protected_inputs.json'))
    checks['runtime_and_frozen_inputs_preserved']=True
    paths=[source,result,Path(__file__),*(OUT/'candidate'/p for p in changed)]
    save(OUT/'integration_verification.json',dict(all_checks_passed=all(checks.values()),checks=checks,
        changed_records=changes,changed_candidate_files=changed,
        source_hashes={rel(p):sha(p) for p in paths}))
    print('Integration',checks)
    print('Changed paths',[d['path'] for ds in changes.values() for d in ds])
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
