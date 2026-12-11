"""Check the independent strength seam against all archived native admissions."""
from common import *


def main():
    before = read(BASE/'result/snapshot.json')
    after = read(OUT/'result/snapshot.json')
    native = {r['price']:r for r in before['selection_audit']}
    candidate = {r['price']:r for r in after['selection_audit']}
    assert set(native) == set(candidate)
    checks = dict(all687_existing_prices_preserved=len(candidate)==687,
        native_replay_reproduced_exact=read(OUT/'native_selector_replay/verification.json')['all_checks_passed'],
        selector_replay_passed=read(OUT/'result/verification.json')['all_checks_passed'])
    preserved = ('reaction_episodes','origin_evidence','stopping_contacts','clean_contact_count',
                 'confirmed_inflection','type_confluence','interaction_chopping')
    for key in preserved:
        checks['native_admission_'+key+'_unchanged'] = all(native[p].get(key)==r.get(key)
            for p,r in candidate.items())
    checks['all_strength_scores_are_own_scores'] = all(r['strength_score']==r['independent_strength']['score']
        for r in candidate.values())
    checks['foreign_masks_and_attribution_absent_in_strength'] = all(
        r['independent_strength']['foreign_automatic_context_used'] is False
        and r['independent_strength']['foreign_reaction_attribution_used'] is False
        for r in candidate.values())
    checks['manual_constraints_preserved_for_every_level'] = all(
        r['independent_strength']['manual_constraints_retained'] for r in candidate.values())
    checks['no_new_trade_authority'] = after['automatic_orders_allowed'] is False and all(
        r['independent_strength']['entry_permission'] is False for r in candidate.values())
    own = candidate[74900.]['independent_strength']
    other = candidate[76053.9]['independent_strength']
    for index in (693,694):
        checks[f'74900_{index}_ordinary_own_confirmation'] = any(
            e['index']==index and e['kind']=='L' and e.get('confirms_level')
            for e in own['profile']['events'])
        checks[f'74900_{index}_holding_context'] = any(
            c['index']==index and c['kind']=='L' and c['basis']=='clean_hold'
            for c in own['stopping_contexts'])
        checks[f'76053_{index}_not_an_ordinary_confirmation'] = not any(
            e['index']==index and e.get('confirms_level') for e in other['profile']['events'])
    checks['76053_own_two_bar_LP_preserved'] = any(e.get('role')=='false_breakout_two_bar'
        and set(e.get('indices',[]))=={693,694} for e in other['profile']['events'])
    checks['74900_round_feature_present'] = own['profile']['round_price_context'] is True
    checks['74900_preferred_by_own_strength'] = own['score']>other['score']
    checks['comparison_has_no_target_price_constants'] = not any(token in path.read_text(encoding='utf-8')
        for path in [OUT/'candidate/engine/independent_strength.py', OUT/'candidate/engine/level_selection.py']
        for token in ('74900','76053','2026-09-15'))
    for field in ('as_of_ms','observed_closed_at_ms'):
        checks[field+'_within_archive_cutoff'] = all(
            r['independent_strength'][field]<=before['as_of_ms'] for r in candidate.values())
    changed = [dict(price=p, old_score=native[p]['strength_score'], own_score=r['strength_score'],
        old_decision=native[p]['decision'], new_decision=r['decision'], reasons=r['reasons'])
        for p,r in candidate.items() if native[p]['strength_score']!=r['strength_score']
            or native[p]['decision']!=r['decision']]
    contacts = [dict(price=p, index=e['index'], kind=e['kind'], role=e['role'],
                     confirms_level=e.get('confirms_level',False))
        for p in (74900.,76053.9) for e in candidate[p]['independent_strength']['profile']['events']
        if e['index'] in (693,694)]
    paths = [Path(__file__), OUT/'author_independent_strength.json', OUT/'source_preferences_v39.json',
        OUT/'result/snapshot.json',OUT/'result/verification.json', BASE/'result/snapshot.json',
        OUT/'native_selector_replay/verification.json',
        OUT/'candidate/engine/independent_strength.py', OUT/'candidate/engine/level_selection.py']
    save(OUT/'integration_verification.json',dict(schema='independent_strength_integration_verification_v1',
        all_checks_passed=all(checks.values()),checks=checks,source_hashes={rel(p):sha(p) for p in paths},
        preferred_score=own['score'], other_score=other['score'], September_contacts=contacts,
        changed_count=len(changed), changed_rows=changed, learned_model_accuracy_measured=False,
        scope='All687 archived candidate selections, saved PN graph; own role comparison is recomputed.'))
    print('Integration:',all(checks.values()),'checks',len(checks),'changed',len(changed))
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':
    main()
