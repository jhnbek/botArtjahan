"""Bind final code, bounded controls and author-collateral observations."""
from run_replay import *

def main():
    report=json.loads((OUT/'report.json').read_text(encoding='utf8'))
    checks=report['checks']
    scope=read(OUT/'scope_checks.json')
    checks.update({'scope_'+k:v for k,v in scope['checks'].items()})
    collateral=read(STAGE/'collateral/review.json')
    audit=read(OUT/'candidate/snapshot.json')['selection_audit']
    records={r['price']:r for r in audit}
    categories=('exact_reviewed_working_rejection','exact_price_reviewed_rejection_missing_origin_identity')
    observed=[dict(price=r['price'],source_category=r['category'],decision=records[r['price']]['decision'],
        reasons=records[r['price']]['reasons'],source_review_pointer='/all89/'+str(n),new_label_created=False)
        for n,r in enumerate(collateral['all89']) if r['category'] in categories]
    checks['all8_exact_and2_price_only_negative_observations_not_working']=len(observed)==10 and all(x['decision']!='kept' for x in observed)
    checks['v32_all_existing_constraints_pass']=report['passes_all_author_constraints']
    checks['native_author_group_and_later_roles_match']=report['group_assessment_passes']
    checks['only_author_group_added_to_working']=report['added_working']==[71805.2] and not report['removed_working']
    report['collateral_negative_observations']=observed
    report['working_group_admission_known_index']=records[71805.2]['independent_mirror_group_reinforcement']['known_index']
    report['working_group_admission_clock_scope']='latest required native reaction witness; not earliest full historical discovery'
    report['all_checks_passed']=all(checks.values())
    # The only post-replay source edit was clarification of the adapter docstring.
    allowed={str((STAGE/'candidate/engine/mirror_group_admission.py').relative_to(ROOT)).replace('\\','/'),
             str((OUT/'mirror_group_admission.py').relative_to(ROOT)).replace('\\','/')}
    stale=[]
    for path,old in report['source_hashes'].items():
        current=hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
        if current!=old:
            assert path in allowed, ('unexpected source change',path)
            stale.append(path)
            report['source_hashes'][path]=current
    for p in [Path(__file__),OUT/'check_scope.py',OUT/'scope_checks.json',STAGE/'collateral/review.json',
              OUT/'first_trial_summary.json',OUT/'ordinary_restoration_summary.json',OUT/'gate_review.json']:
        bind(p)
    report['source_hashes'].update(HASHES)
    report['post_replay_docstring_only_bindings_refreshed']=stale
    report['scope_checks_count']=len(scope['checks'])
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in report['source_hashes'].items())
    save(OUT/'report.json',report)
    print(dict(checks=len(checks),all_checks_passed=report['all_checks_passed'],bindings=len(report['source_hashes']),
        report_sha256=hashlib.sha256((OUT/'report.json').read_bytes()).hexdigest(),working=report['working_after']),flush=True)

if __name__=='__main__':main()
