"""Publish the verified full snapshot and reevaluate it against unchanged v32."""
from prepare import *
def main():
    public=read(OUT/'public_result_monotonic/verification.json');assert public['all_checks_passed']
    result=OUT/'result_monotonic'
    (result/'snapshot.json').write_bytes((OUT/'public_result_monotonic/snapshot.json').read_bytes())
    u=module(T/'sept20_breakout_attribution_20261021/shadow/run_replay.py','_complete_public_eval')
    u.PREFS=PREFS;u.OUT=result
    baseline=u.evaluate(BASE/'result_typed/snapshot.json',BASE/'result_typed/working_selection.json',OUT/'baseline_author_evaluation.json')
    after=u.evaluate(result/'snapshot.json',result/'working_selection.json',result/'author_evaluation.json')
    assert u.failed_constraints(baseline)==['A20261023_MAR2_70066_NOISY_WEAK_WORKING']
    assert after['passes_all_author_constraints']
    r=read(result/'verification.json')
    r.update(full_public_pipeline_verified=True,public_verification='public_result_monotonic/verification.json',
        passes_all_author_constraints=True,baseline_failed_author_constraints=u.failed_constraints(baseline),
        full_public_snapshot_saved=True)
    write(result/'verification.json',r)
    print('Public snapshot and v32 evaluation complete; baseline sole failure was March2.')
if __name__=='__main__':main()
