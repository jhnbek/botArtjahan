"""Bounded source-consistency experiment, not a claimed J0242 fix."""
from common import *
import shutil

dest=OUT/'candidate_own_compare'
assert not dest.exists()
shutil.copytree(BASE/'candidate',dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
p=dest/'engine/level_selection.py'
body=p.read_text(encoding='utf-8')
old="    base_scores={price:channel_views[price]['native_admission_score'] for price in scores}\n"
new="""    # Symmetric own strength for comparison only. Native eligibility,
    # quality episodes, channel observations and exceptions stay unchanged.
    base_scores={price:scores[price] for price in scores}
    for price, value in base_scores.items():
        records[price]['channel_comparison'] = {
            'schema': 'symmetric_own_channel_comparison_v1',
            'score': value, 'score_scope': 'independent_own_level_comparison',
            'native_quality_score': channel_views[price]['native_admission_score'],
            'as_of_ms': bars[-1].open_time+86_400_000,
            'native_eligibility_and_witnesses_unchanged': True,
            'new_numeric_threshold': False}
"""
assert body.count(old)==1
p.write_text(body.replace(old,new),encoding='utf-8')
p=dest/'engine/side_channel_quality.py'
body=p.read_text(encoding='utf-8')
old="""are the existing pre-channel admissible set / channel quality scores, not a
new fitted ranking. `channels` retains recorded availability and visits."""
new="""are the existing pre-channel admissible set / symmetric own-strength scores.
Native witnesses and eligibility remain separate. `channels` retains recorded
availability and visits; no ranking coefficients are fitted here."""
assert body.count(old)==1;body=body.replace(old,new)
old="""            opposite_boundary_price=other_price, subject_native_score=subject_score,
            same_side_native_score=side_score, opposite_native_score=other_score,"""
new="""            opposite_boundary_price=other_price, subject_comparison_score=subject_score,
            same_side_comparison_score=side_score, opposite_comparison_score=other_score,
            comparison_score_scope='independent_own_level_comparison',"""
assert body.count(old)==1;body=body.replace(old,new)
body=body.replace("schema='current_same_side_channel_quality_review_v1'", "schema='current_same_side_channel_quality_review_v2'")
p.write_text(body,encoding='utf-8')
changed=[p.relative_to(dest).as_posix() for p in dest.rglob('*.py') if sha(p)!=sha(BASE/'candidate'/p.relative_to(dest))]
assert sorted(changed)==['engine/level_selection.py','engine/side_channel_quality.py']
save(OUT/'own_comparison_experiment.json',dict(
    schema='source_consistent_comparison_only_experiment_v1',changed_files=changed,
    candidate=rel(dest),source_contract=rel(OUT/'source_review/contract.json'),
    source_contract_sha256=sha(OUT/'source_review/contract.json'),
    J0242_fix_expected=False,reason='Pure score comparison already shows the subject exceeds at least one boundary; this run measures collateral behavior.',
    own_chop_reaction_rule_changed=False,pending_author_answer_used=False,
    source_hashes={rel(p):sha(p) for p in dest.rglob('*.py')}))
print(json.dumps({'candidate':dest.name,'changed':changed,'J0242_fix_claimed':False}))
