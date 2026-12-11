"""Preserve failed experiment and test current working strength tie-break."""
import shutil
from prepare import OUT,sha,save,rel

def main():
    stage=OUT/'priority_experiment'
    shutil.copytree(OUT/'candidate',stage/'candidate',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    p=stage/'candidate/engine/level_selection.py'
    text=p.read_text(encoding='utf-8')
    old="    representatives = []\n    for level in sorted(eligible, key=lambda v: profile_priority(profiles[v.price])):"
    new='''    # Once an origin is independently eligible, compare its fully assessed
    # working strength at the strength tie-break. Exact-price support, round
    # foundation, clean groups and early mirrors keep their existing priority.
    # A structural preselection score omits channel attribution and cannot
    # replace that current assessment merely because a late contact recovered.
    def working_priority(level):
        order = profile_priority(profiles[level.price])
        return (*order[:7], -scores[level.price], *order[8:])
    representatives = []
    for level in sorted(eligible, key=working_priority):'''
    assert text.count(old)==1
    p.write_text(text.replace(old,new),encoding='utf-8')
    save(stage/'scope.json',dict(
        previous_experiment_report=rel(OUT/'public_report.json'),
        previous_report_sha256=sha(OUT/'public_report.json'),
        change='Replace only raw structural strength tie-break with current assessed working strength.',
        exact_round_clean_group_mirror_priorities_preserved=True,
        new_numeric_threshold=False,new_price_filter=False,
        no_author_confirmation_claimed_for_implementation_details=True,
        production_promoted=False))
    print('Failed experiment preserved; isolated priority experiment created.')

if __name__=='__main__':main()
