"""Compare the two complete experiments without changing author labels."""
from common import *
from datetime import datetime,timezone


def main():
    base=read(BASE/'result/snapshot.json')['selection_audit']
    nearest=read(OUT/'experiment/audit_global.json')
    conservative=read(OUT/'experiment_conservative/audit_global.json')
    a,b,c=({r['price']:r for r in rows} for rows in (base,nearest,conservative))
    market=read(MARKET)['bars'];partitions=read(OUT/'experiment/partitions.json')
    date=lambda i:datetime.fromtimestamp(market[i]['open_time_ms']/1000,timezone.utc).date().isoformat()
    reports=[read(OUT/p/'report.json') for p in ('experiment','experiment_conservative')]
    changes=[]
    for price in sorted(a):
        if a[price]['decision']==b[price]['decision']:continue
        contacts={}
        for p in partitions:
            if p['price']!=price:continue
            key=p['contact_index'];q=p['observation']['boundary']
            contacts[key]=dict(index=key,date=date(key),method=p['method'],boundary=q['price'],
                boundary_origin_date=date(q['origin_index']),foundation_types=q['quality_certificate']['types'])
        changes.append(dict(price=price,origin_date=date(a[price]['bsu_index']),
            before=dict(decision=a[price]['decision'],reasons=a[price]['reasons'],score=a[price]['strength_score']),
            after=dict(decision=b[price]['decision'],reasons=b[price]['reasons'],score=b[price]['strength_score']),
            directly_partitioned_contacts=list(contacts.values()),
            same_result_with_least_subtraction=b[price]['decision']==c[price]['decision']))
    own=a[107432.6]['own_current_leg_evidence']
    certificate_before=read(OUT/'catalogs.json')['catalogs']['447']
    facts=dict(
        Aug29_own_leg=dict(origin_index=own['index'],confirmation_index=own['confirmation_index'],
            current_leg_reaction=own['current_leg_reaction'],
            closed_validation=own['closed_ordinary_departure_validation'],
            removed_historical_episode_dates=[date(x['index']) for x in a[107432.6]['reaction_episodes']],
            own_leg_record_missing_after_reselection='own_current_leg_evidence' not in b[107432.6],
            classification_changes=[a[107432.6]['confirmed_inflection'],b[107432.6]['confirmed_inflection']],
            diagnosis='no_fast_strong_reaction is set before own_leg classification; existing independent own-leg validation is not an admission route'),
        manual90025=dict(dense_group=a[90025.]['origin_evidence']['dense_group'],
            dense_group_preserved=b[90025.]['origin_evidence']['dense_group']==a[90025.]['origin_evidence']['dense_group'],
            foundation_exported_before_Jan12=any(q['price']==90025. for q in certificate_before),
            accepted_retest=a[90025.]['reaction_episodes'][0]['best']['stopping_context'],
            diagnosis='held dense group is not exported as an independent foundation; partition removes the only qualifying later reaction'),
        weak101333=dict(own_audit_score_unchanged=a[101333.]['strength_score']==b[101333.]['strength_score'],
            cause='previously hidden by stronger neighbor; returns when100688 loses own reaction/eligibility'),
        active_choice='unchanged_native_breakout_attribution_20261021',
        no_author_answer_should_be_reasked_for_existing_accepted_levels=True,
        future_patch_not_authorized_by_this_diagnosis='no unconditional own-leg/dense-group waiver; independently recompute and regress all598 first')
    checks=dict(both_replays_technically_valid=all(r['all_checks_passed'] for r in reports),
        same_working_set={p for p in b if b[p]['decision']=='kept'}=={p for p in c if c[p]['decision']=='kept'},
        same_author_failures=reports[0]['failed_author_constraints']==reports[1]['failed_author_constraints'],
        known_author_constraints_not_passed=bool(reports[0]['failed_author_constraints']),
        own_leg_known_after_historical_July_contact=own['index']>258,
        prior_Sep18_confirmation_and_80092_fix_preserved=all(a[p]==b[p]==c[p] for p in (117896.7,80092.3)),
        active_inputs_runtime_unchanged=all(sha(ROOT/p)==h for p,h in
            {**read(OUT/'active_inputs_before.json'),**read(OUT/'runtime_before.json')}.items()))
    paths=[Path(__file__),MARKET,BASE/'result/snapshot.json',
        BASE/'candidate/engine/level_selection.py',OUT/'catalogs.json']
    for folder in ('experiment','experiment_conservative'):
        paths.extend(OUT/folder/n for n in ('report.json','audit_global.json','partitions.json','author_evaluation.json'))
    write(OUT/'regression_analysis.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in paths},working_changes=changes,facts=facts,
        failed_author_constraints=reports[0]['failed_author_constraints'],
        policy_sensitive_audit_prices=[p for p in b if b[p]!=c[p]],
        generalization_accepted=False,production_promoted=False,labels_changed=False))
    print(dict(checks=checks,working_changes=len(changes),policy_sensitive_audits=sum(b[p]!=c[p] for p in b)))
    assert all(checks.values())

if __name__=='__main__':main()
