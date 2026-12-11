"""Check exact author preferences and separate roles after selector integration."""
from prepare import OUT, ROOT, BASE, PREVIOUS, read, write, sha
from evaluate_preferences import assess as assess_pairs
from evaluate_roles import assess as assess_roles


def main():
    destination=OUT/'candidate_checks'
    protected=[107432.6,123742.2,125849.7,94000.,81787.,117896.7,58042.6]
    inputs={}
    result={}
    for name,source in [('baseline',BASE/'own_origin'),('shadow',PREVIOUS/'shadow_removal')]:
        previous=source/'snapshot.json'
        current=destination/f'{name}_snapshot.json'
        profiles=destination/f'{name}_preselection.json'
        before=read(previous);after=read(current)
        rows_before={r['price']:r for r in before['selection_audit']}
        rows_after={r['price']:r for r in after['selection_audit']}
        assert set(rows_after)==set(rows_before)
        selected_before={p for p,r in rows_before.items() if r['decision']=='kept'}
        selected_after={p for p,r in rows_after.items() if r['decision']=='kept'}
        assert selected_after<=selected_before, 'No previously rejected line may return.'
        identity_keys=['price','bsu_index','bsu_time','strength_score','confirmed_inflection','type_confluence']
        unchanged=all(all(rows_before[p].get(k)==rows_after[p].get(k) for k in identity_keys)
                      for p in rows_before)
        assert unchanged,'Origin, score and type changes exceed this filter scope.'
        preserved=all(p in selected_after and all(rows_before[p].get(k)==rows_after[p].get(k)
                      for k in identity_keys) for p in protected)
        assert preserved
        assert not selected_after.intersection([119844.9,120321.,117374.5,116998.])
        pairs=assess_pairs(current)
        assert len(pairs['comparisons'])==9 and not pairs['selection_violations']
        roles=assess_roles(OUT/'role_supervision.json',current,profiles)
        # Discovery-role deficiencies remain visible. Selection-only work does not fix them.
        assert not roles['matches_all_reviewed_roles']
        result[name]=dict(candidate_count=len(rows_after),selected_before=len(selected_before),
            selected_after=len(selected_after),removed=sorted(selected_before-selected_after),
            added=sorted(selected_after-selected_before),protected_origins_preserved=preserved,
            all_origins_scores_types_unchanged=unchanged,
            pair_selection_violations=pairs['selection_violations'],unresolved_preferred=pairs['unresolved_preferred'],
            January_all_reviewed_roles_match=roles['matches_all_reviewed_roles'])
        write(f'candidate_checks/{name}_author_pairs.json',pairs)
        write(f'candidate_checks/{name}_author_roles.json',roles)
        for p in [previous,current,profiles,OUT/'source_preferences_v12.json',OUT/'role_supervision.json']:
            inputs[p.relative_to(ROOT).as_posix()]=sha(p)
        if name=='baseline':
            write('candidate_checks/baseline_working_selection.json',dict(
                schema='research_monotone_neighbor_working_selection_v1',candidate='../candidate',
                as_of_ms=after['as_of_ms'],selection_count=len(selected_after),
                selection=[r for r in after['selection_audit'] if r['decision']=='kept'],
                no_manual_price_veto=True,all_selected_origins_author_approved=False,
                research_only=True,model_retrained=False))
    assert result['baseline']['removed']==result['baseline']['added']==[]
    assert result['shadow']['removed']==[73653.6,76200.9] and result['shadow']['added']==[]
    assert result['baseline']['unresolved_preferred']==['P749_76200']
    assert result['shadow']['unresolved_preferred']==[]
    write('candidate_checks/evaluation_summary.json',dict(
        schema='integrated_neighbor_and_separate_author_roles_v1',results=result,
        baseline_selected_before=result['baseline']['selected_before'],
        baseline_selected_after=result['baseline']['selected_after'],
        baseline_added=result['baseline']['added'],baseline_removed=result['baseline']['removed'],
        shadow_selected_before=result['shadow']['selected_before'],
        shadow_selected_after=result['shadow']['selected_after'],
        shadow_added=result['shadow']['added'],shadow_removed=result['shadow']['removed'],
        protected_origins_preserved=all(x['protected_origins_preserved'] for x in result.values()),
        exact_pair_count=9,parent_removal_shadow_promoted=False,
        all_January_roles_automatically_fixed=False,input_bindings=inputs,
        limitation='Complete saved selection corpora on one historical BTC chart; not independent accuracy or profitability.'))
    print(result,flush=True)


if __name__=='__main__':main()
