"""Preserve active and rejected baselines before the next bounded trial."""
import shutil
from common import *

def main():
    assert not (OUT/'candidate').exists()
    runtime=read(PREV/'runtime_after.json')
    protected={**read(PREV/'protected_inputs.json'),**read(PREV/'manifest.json')}
    assert_bindings(runtime);assert_bindings(protected)
    save(OUT/'runtime_before.json',runtime);save(OUT/'protected_inputs.json',protected)
    for source in [ROOT/'AGENTS.md',ROOT/'TRAINING_HANDOFF.md',T/'TRAINING_STATE.json',T/'NEXT_MODEL_TASKS.json']:
        dest=OUT/'source_checkpoint'/source.name
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(source.read_bytes())
    shutil.copytree(PREV/'candidate',OUT/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(OUT/'candidate_before.json',{p.relative_to(OUT/'candidate').as_posix():sha(p) for p in (OUT/'candidate').rglob('*.py')})
    # Keep the existing evaluator contract; source artifacts stay in PREV.
    text=(PREV/'run_trial.py').read_text(encoding='utf-8')
    text=text.replace('_late_contact_trial','_qualified_boundary_trial')
    text=text.replace('Fresh701D1 late-contact trial started','Fresh701D1 qualified-boundary trial started')
    (OUT/'run_trial.py').write_text(text,encoding='utf-8')
    print('Candidate copied; active baseline, rejected trial and all194 runtime files frozen.')

if __name__=='__main__':main()
