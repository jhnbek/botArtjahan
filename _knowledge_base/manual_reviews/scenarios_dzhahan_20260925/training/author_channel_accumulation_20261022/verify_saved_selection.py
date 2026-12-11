"""Verify labels and expose, rather than hide, the remaining attribution gap."""
from register_reply import *
import subprocess,sys

def main():
    script=T/'remaining_strength_review_20261020/evaluate_working_targets.py'
    output=OUT/'author_evaluation.json'
    command=[sys.executable,'-X','utf8','-B',str(script),'--preferences',str(PREFS),
        '--preselection',str(BASE/'result_typed/preselection.json'),
        '--snapshot',str(BASE/'result_typed/snapshot.json'),
        '--working-selection',str(BASE/'result_typed/working_selection.json'),
        '--preselection-offset','152','--symbol','BTCUSDT','--interval','1d','--output',str(output)]
    subprocess.run(command,cwd=ROOT,check=True)
    evaluation=read(output);snapshot=read(BASE/'result_typed/snapshot.json')
    rows={r['price']:r for r in snapshot['selection_audit']}
    target=rows[64137.1];reaction=target['reaction_episodes'][0]['best']
    assert reaction['index']==666 and reaction['kind']=='L'
    origin_context=next(c for c in target['stopping_contacts'] if c['index']==653 and c['kind']=='L')
    observation=dict(price=64137.1,origin_index=653,working_decision=target['decision'],
        working_reasons=target['reasons'],own_origin_stopping_basis=origin_context['basis'],
        attributed_reaction=deepcopy(reaction),
        named_channel=dict(lower=62240.,upper=65770.,source=rel(OUT/'author_reply.json')),
        current_price_distance_is_not_causal_proof=True,
        automatic_attribution_alignment_complete=False,
        no_manual_boundary_injected_into_detector=True,
        adjacent_low64136_has_same_unresolved_attribution=True,
        new_binary_author_label_created=False)
    checks=dict(registration_passed=read(OUT/'registration.json')['all_checks_passed'],
        known_exact_selection_constraints_pass=evaluation['passes_all_author_constraints'])
    checks.update(raw_598_preserved=len(rows)==598,working_count_remains19=sum(r['decision']=='kept' for r in rows.values())==19,
        reviewed_line_already_not_selected=target['decision']=='rejected',
        own_origin_not_reported_as_stop=origin_context['basis'] is None,
        lingering_reaction_credit_reported=bool(target['origin_evidence']['body_strength_evidence']) and reaction['distance_atr']>5,
        level_inside_named_accumulation=62240<64137.1<65770,
        no_new_existence_or_working_label=read(PREFS)['author_directional_reaction_attribution_reviews'][-1]['working_selection'] is None,
        no_new_runtime_attribution_claim=True)
    paths=[Path(__file__),PREFS,output,BASE/'result_typed/snapshot.json',BASE/'result_typed/working_selection.json',
           OUT/'registration.json',OUT/'author_reply.json',script]
    write(OUT/'alignment_review.json',dict(checks=checks,all_checks_passed=all(checks.values()),
        source_hashes={rel(p):sha(p) for p in paths},observation=observation,
        automatic_general_attribution_fix_complete=False,known_exact_constraints_only=True,
        no_new_discovery_or_model_training=True))
    assert all(checks.values())
    print(dict(saved_selection_verified=True,working_count=19,attribution_gap_open=True))
if __name__=='__main__':main()
