"""Keep explicit touch/LP evidence; reject the regressive numeric trial."""
import shutil
from common import *

assert not (OUT/'candidate_features').exists()
trial=read(OUT/'candidate_author_evaluation_v41.json')
assert trial['legacy_evaluation']['failed_scoped_selection_ids']==['A20261020_APR13_SPARSE_MIRROR_NOT_WORKING']
shutil.copytree(PREV/'candidate',OUT/'candidate_features',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
source=(OUT/'candidate/engine/touch_entry_strength.py').read_text(encoding='utf-8')
source=source.replace("        existing_contact_coefficient=0.35,experimental_strength_component=0.35*count,\n        coefficient_is_engineering_transfer_not_author_specified=True,\n", "        ranking_weight=None,not_connected_to_numeric_ranking=True,\n")
(OUT/'candidate_features/engine/touch_entry_strength.py').write_text(source,encoding='utf-8')
path=OUT/'candidate_features/engine/independent_strength.py'
source=path.read_text(encoding='utf-8')
anchor="        raw_score = strength_score(quality, episodes, profile, own_inflection, own_level, evidence, confluence)"
assert source.count(anchor)==1
source=source.replace(anchor,"        from .touch_entry_strength import touch_entry_evidence\n        touch_evidence = touch_entry_evidence(bars, profile)\n"+anchor)
anchor="            score=score,existing_score_coefficients_unchanged=True,exact_origin_wick=exact_origin_wick,"
assert source.count(anchor)==1
source=source.replace(anchor,anchor+"\n            touch_entry_evidence=touch_evidence,")
path.write_text(source,encoding='utf-8')
save(OUT/'numeric_trial_decision.json',dict(promote_numeric_trial=False,
    candidate=rel(OUT/'candidate'),evaluation=rel(OUT/'candidate_author_evaluation_v41.json'),
    reason='Uncapped uniform ordinary/LP confirmation count restores explicitly rejected sparse86099 and displaces85211.1. No fit to this single pair is allowed.',
    original_two_author_failures_remain=True,numeric_weights_author_confirmed=False,
    next_variant='Expose the verified own-touch/LP evidence without altering comparison weights or selection.'))
print('Evidence-only variant prepared; regressive numeric trial preserved as rejected.')
