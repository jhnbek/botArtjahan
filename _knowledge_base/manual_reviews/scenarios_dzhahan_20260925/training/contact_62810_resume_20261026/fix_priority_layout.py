"""Keep research candidate at the existing loader's supported folder depth."""
import shutil
from prepare import OUT,save

if __name__=='__main__':
    shutil.copytree(OUT/'priority_experiment/candidate',OUT/'candidate_priority')
    source=(OUT/'run_public.py').read_text(encoding='utf-8')
    source=source.replace('BOUND={}',"STAGE = OUT\nOUT = STAGE/'priority_experiment'\nBOUND={}")
    source=source.replace("(OUT/'candidate')", "(STAGE/'candidate_priority')")
    source=source.replace("OUT/'candidate/__init__.py'", "STAGE/'candidate_priority/__init__.py'")
    (OUT/'run_priority.py').write_text(source,encoding='utf-8')
    save(OUT/'priority_experiment/loader_note.json',dict(
        initial_run_failed_before_discovery=True,
        reason='Existing historical_PN_lineage loader resolves training from candidate folder depth.',
        corrected_candidate_folder='candidate_priority',
        original_nested_copy='priority_experiment/candidate',
        nested_copy_not_active=True,algorithm_code_changed_for_loader=False))
    print('Candidate depth corrected; original failed experiment untouched.')
