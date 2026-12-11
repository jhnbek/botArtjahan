"""Bind the bounded implementation evidence; does not run discovery or selection."""
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
STAGE=OUT.parent
T=STAGE.parent
ROOT=next(p for p in OUT.parents if (p/'knowledge_bot').is_dir())
hashes={}


def bind(path):
    data=path.read_bytes();hashes[path.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
    return data


def read(path):return json.loads(bind(path).decode('utf-8-sig'))


def main():
    controls=read(OUT/'independent_strength_controls.json')
    score=read(OUT/'score_contract.json')
    overlap=read(OUT/'turn_overlap_controls.json')
    direct=read(STAGE/'author_independent_strength.json')
    earlier=read(STAGE/'author_instruction.json')
    read(STAGE/'source_preferences_v39.json')
    frame=read(STAGE/'selector_input.json')
    independent=read(STAGE/'source_review/implementation_review.json')
    for name in ('independent_strength.py','level_selection.py'):
        bind(STAGE/'candidate/engine'/name)
    for name in ('independent_strength.py','independent_strength_verify.py','score_contract.py','turn_overlap.py','verify_overlap.py','late_role_clock_probe.json'):
        bind(OUT/name)
    # All previous native sources stay read-only; their saved hashes are checked.
    binding_checks={}
    for record in (controls,score,overlap):
        for name,digest in record.get('source_hashes',{}).items():
            path=ROOT/name
            actual=hashlib.sha256(path.read_bytes()).hexdigest()
            binding_checks[name]=actual==digest
            hashes[name]=actual
    kb=ROOT/'knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0001.md'
    kb_text=bind(kb).decode('utf8').splitlines()
    source_quotes=[dict(path=kb.relative_to(ROOT).as_posix(),line=n,text=kb_text[n-1])for n in (95,105,113,189,195)]
    checks=dict(independent_peer_controls=independent['all_checks_passed'],bounded_own_strength_controls=controls['all_checks_passed'],
        original_round_score_contract=score['all_checks_passed'],
        overlap_observation_controls=overlap['all_checks_passed'],
        all_bound_sources_current=all(binding_checks.values()),
        source_is_generic_independent_comparison=direct['applies_to_all_compared_levels_not_only_74900'],
        foreign_masks_do_not_suppress_own_confirmation=direct['foreign_line_roles_must_not_suppress_own_confirmations'],
        no_new_score_coefficients=controls['checks']['original_score_formula_AST_exact'],
        actual_native_archive_params_reproduced=frame['native_preselection_reproduced_exact'],
        no_PN_replay_in_bounded_controls=not controls['full_PN_replayed'])
    report=dict(schema='independent_level_strength_mechanism_review_v1',
        all_checks_passed=all(checks.values()),checks=checks,
        technical_scope_only=True,working_selection_promotion_authorized=False,
        scope='Own-level comparative strength and a separately testable ranking integration. Native admission, raw foundations and trade permissions remain distinct.',
        exact_source=dict(path=(STAGE/'author_independent_strength.json').relative_to(ROOT).as_posix(),verbatim=direct['verbatim']),
        earlier_comparison=dict(verbatim=earlier['verbatim'],round_followup_verbatim=earlier['round_followup_verbatim']),
        primary_round_sources=source_quotes,
        implementation=dict(
            entry_point='candidate.engine.independent_strength.IndependentStrengthComparator.calculate(bars, level, params, *, as_of_ms, atrs=None)',
            own_geometry='Fresh level_profile via own_geometry_params; automatic foreign exclusions/events and foreign reaction attribution absent only in the strength view.',
            own_constraints='Own LP/chop detection, explicit manual contacts/level rejection, existing numerical thresholds and ATR unchanged.',
            own_identity='Retain producer-validated own PN/inflection only with exact supplied identity and matching closed timestamp/index. No new PN or inflection is created by this view.',
            own_role_clock='A late own_role_only_no_foreign_veto classification keeps its later evidence clock and does not retime the independently observed ordinary departure.',
            native_admission='Native profile, reactions, origin_evidence, certificates, reasons and pre-feature admission score remain separate. They do not read the new strength profile.',
            comparative_consumers='strength_score, sorted numeric spacing, profile_priority, same_price_zone and exact-contact comparison use own strength. Native holding preference keeps native proof guards and receives own scores.',
            relational_channel='The existing hard eligibility classification remains. The old multiplication by 0.75 is recorded as non-applied relational context and no longer alters own strength.',
            weights='Shared strength_score copies the former expression exactly. Existing intrinsic own interaction-chop penalty retained. No new coefficient, price branch, date branch or threshold.',
            round='74900 already passes the native round producer and receives the existing +0.5 factor. No new round step or bonus is introduced.'),
        overlap_status='Historical exploratory observation only, not a new selection rule or causal ownership test.',
        bounded_controls=dict(own_strength=len(controls['checks']),round_score=len(score['checks']),overlap=len(overlap['checks']),full_PN_run=False,full_selector_run=False),
        actual_scores=controls['scores'],
        actual_confirmation=dict(price=74900.,native_origin_global=510,
            restored_own_contacts_global=[693,694],ordinary_contact_known_global=[693,694],
            own_clean_hold_group_global=[693,694],own_clean_hold_known_global=694,
            September_episode_contact_global=693,September_reaction_known_global=696,
            March_episode_global=[510,516],late_own_role_known_global=700,
            other_price=76053.9,other_Sep15_role='own LP2',other_Sep16_role='own chop',
            hindsight_permission=False),
        initial_bug=dict(status='fixed_before_final_trial',reason='Late own channel-role classification was mistakenly applied before ordinary departure computation.',
            initial_code_archived='trial_before_clock_order_fix/candidate',
            corrected_behavior='Physical March16-March22 reaction remains available at its original close. Later own-role/body proof retains its own known clock.'),
        limitations=[
            'Independent strength is a comparison feature, not a proof that every admitted raw line is a valid working choice.',
            'The first selector trial selected111950 over the stronger111968 through same-area profile priority.117896 retained its native own strength and reaction, while neighboring118900 gained priority after independent comparison. These unresolved representative/neighbor-quality effects are not grounds to restore foreign strength suppression or tune weights; the full ranking is not approved.',
            'The generic numerical score still uses inherited engineering heuristics. It is not a learned author-quality scale.',
            'Observed turn overlap is descriptive and grants no exclusive causal ownership or automatic veto of another good level.',
            'The own-strength feature does not resolve entry readiness, formation catalog admission or the full correction corpus.'],
        source_binding_checks=binding_checks,source_hashes=hashes)
    bind(Path(__file__));report['source_hashes']=hashes
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),bindings=len(hashes),bounded_controls=report['bounded_controls']),ensure_ascii=False))
    return 0 if report['all_checks_passed']else 1


if __name__=='__main__':raise SystemExit(main())
