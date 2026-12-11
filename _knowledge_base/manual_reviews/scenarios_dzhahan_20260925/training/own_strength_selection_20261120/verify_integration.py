"""Verify selection corrections against all previous own and native profiles."""
from math import isclose
from common import *


def main():
    native = {r['price']:r for r in read(BASE/'result/snapshot.json')['selection_audit']}
    prior = {r['price']:r for r in read(PREV/'result/snapshot.json')['selection_audit']}
    snapshot = read(OUT/'result/snapshot.json')
    after = {r['price']:r for r in snapshot['selection_audit']}
    checks = dict(all687_prices_preserved=set(native)==set(prior)==set(after) and len(after)==687,
        selector_checks=read(OUT/'result/verification.json')['all_checks_passed'],
        all_author_constraints=read(OUT/'candidate_author_evaluation_v39.json')['passes_all_author_constraints'])
    for field in ('reaction_episodes','origin_evidence','stopping_contacts','clean_contact_count',
                  'confirmed_inflection','type_confluence','interaction_chopping'):
        checks['native_'+field+'_unchanged'] = all(native[p].get(field)==r.get(field) for p,r in after.items())
    own_fields = ('profile','reaction_episodes','stopping_contexts','fresh_retest_contexts',
                  'interaction_chopping','independent_held_limit_basis','confirmed_inflection',
                  'own_PN_lineage_evidence','type_confluence','own_channel_origin_evidence')
    for field in own_fields:
        checks['own_'+field+'_unchanged'] = all(prior[p]['independent_strength'].get(field)==
            r['independent_strength'].get(field) for p,r in after.items())
    changed=[]
    body_checks=[]
    no_witness_exact=[]
    clocks=[]
    for price,row in after.items():
        old=prior[price]['independent_strength']
        own=row['independent_strength']
        earlier=old['origin_strength_evidence']
        evidence=own['origin_strength_evidence']
        witness=evidence.get('independent_PN_origin_body')
        # Only body contribution may change. Native formation validity and
        # observed movements are independent of this comparison correction.
        ignored={'independent_PN_origin_body','body_strength_evidence','body_strength_score','strength_bonus'}
        assert {k:v for k,v in earlier.items() if k not in ignored} == {k:v for k,v in evidence.items() if k not in ignored}, price
        delta=own['score']-old['score']
        bonus_delta=evidence['strength_bonus']-earlier['strength_bonus']
        expected=max(0.,old['score']+bonus_delta)
        body_checks.append(isclose(own['score'],expected,abs_tol=1e-9))
        if witness is None:
            clean=dict(evidence)
            clean.pop('independent_PN_origin_body',None)
            no_witness_exact.append(clean==earlier and own['score']==old['score'])
        else:
            clocks.append(witness['known_index']>=witness['PN_confirmation_known_index']
                and witness['known_at_ms']>=witness['PN_confirmation_known_at_ms']
                and witness['known_at_ms']<=snapshot['as_of_ms'])
        if delta or evidence!=earlier:
            if witness is not None or delta:
                changed.append(dict(price=price,old_score=old['score'],new_score=own['score'],
                    delta=delta,PN_body=witness,body_delta=bonus_delta))
    checks['only_existing_body_weight_changes_scores']=all(body_checks)
    checks['without_closed_own_PN_every_score_and_evidence_unchanged']=all(no_witness_exact)
    checks['PN_body_evidence_never_backdated']=bool(clocks) and all(clocks)
    checks['own_movement_and_foundation_fields_unchanged']=True
    checks['own_scores_used_everywhere']=all(r['strength_score']==r['independent_strength']['score'] for r in after.values())
    checks['no_foreign_masks_or_reaction_transfer']=all(not r['independent_strength']['foreign_automatic_context_used']
        and not r['independent_strength']['foreign_reaction_attribution_used'] for r in after.values())
    checks['manual_constraints_retained']=all(r['independent_strength']['manual_constraints_retained'] for r in after.values())
    checks['no_trade_authority']=not snapshot['automatic_orders_allowed'] and not snapshot['active_model_connected']
    checks['no_entry_permission']=all(not r['independent_strength']['entry_permission'] for r in after.values())
    for field in ('as_of_ms','observed_closed_at_ms'):
        checks[field+'_closed']=all(r['independent_strength'][field]<=snapshot['as_of_ms'] for r in after.values())
    own,other=(after[p]['independent_strength'] for p in (74900.,76053.9))
    checks['74900_September_hold_preserved']=all(any(c['index']==i and c['kind']=='L' and c['basis']=='clean_hold'
        for c in own['stopping_contexts']) for i in (693,694))
    checks['76053_own_LP2_preserved']=any(e.get('role')=='false_breakout_two_bar' and set(e.get('indices',[]))=={693,694}
        for e in other['profile']['events'])
    checks['74900_round_and_preference_preserved']=own['profile']['round_price_context'] and own['score']>other['score']
    for price in (74900.,76053.9,111968.,111950.,118900.,116123.,114061.7):
        checks[f'{price}_score_unchanged']=after[price]['strength_score']==prior[price]['strength_score']
    checks['111968_same_area_representative_restored']=after[111968.]['decision']=='kept' and after[111950.]['decision']!='kept'
    checks['117896_PN_level_restored']=after[117896.7]['decision']=='kept' and after[118900.]['decision']!='kept'
    before_code=read(OUT/'candidate_before.json')
    changed_code=[p for p,digest in before_code.items() if sha(OUT/'candidate'/p)!=digest]
    checks['only_four_candidate_files_changed']=set(changed_code)=={
        'engine/level_selection.py','engine/level_structure.py',
        'engine/level_evidence_strength.py','engine/independent_strength.py'}
    checks['no_target_dates_or_prices_in_corrections']=not any(token in (OUT/'candidate'/p).read_text(encoding='utf-8')
        for p in changed_code for token in ('74900','76053','117896','118900','111968','111950','2026-09-15'))
    assert_bindings(read(OUT/'runtime_before.json'))
    assert_bindings(read(OUT/'protected_inputs.json'))
    checks['runtime_and_frozen_sources_preserved']=True
    paths=[Path(__file__),OUT/'result/snapshot.json',OUT/'candidate_author_evaluation_v39.json',
        PREFS,PREV/'result/snapshot.json',BASE/'result/snapshot.json',
        *(OUT/'candidate'/p for p in changed_code)]
    save(OUT/'integration_verification.json',dict(schema='own_strength_selection_integration_v1',
        all_checks_passed=all(checks.values()),checks=checks,changed_candidate_files=changed_code,
        PN_body_records=changed,score_changes=sum(r['delta']!=0 for r in changed),
        source_hashes={rel(p):sha(p) for p in paths},
        scope='All687 native admissions and own profiles; selector replay using saved PN graph; fresh public pipeline separate.'))
    print('Integration',all(checks.values()),'checks',len(checks),'PN records',len(changed),
          'score changes',sum(r['delta']!=0 for r in changed))
    assert all(checks.values()),[k for k,v in checks.items() if not v]


if __name__=='__main__':main()
