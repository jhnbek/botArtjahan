"""Review selected weak channel exceptions without reviving rejected neighbors."""
from prepare import *
def main():
    dst=OUT/'candidate_monotonic'
    if dst.exists():raise RuntimeError('Do not overwrite a saved candidate')
    shutil.copytree(BASE/'candidate_typed',dst)
    (dst/'engine/channel_reaction_evidence.py').write_bytes((OUT/'candidate/engine/channel_reaction_evidence.py').read_bytes())
    path=dst/'engine/level_selection.py';text=path.read_text(encoding='utf8')
    old='    selected=retained\n    for level in levels:level.selection=records[level.price]\n'
    new='''    selected=retained
    # A stricter proof of a selected exception must not revive previously
    # rejected neighbors or displace independently selected strong boundaries.
    from .channel_reaction_evidence import weak_boundary_exception
    retained=[]
    for level in selected:
        details=records[level.price]
        review=weak_boundary_exception(profiles[level.price], details)
        if review is None:
            retained.append(level)
        else:
            details.update(decision='rejected',reasons=[*details['reasons'],'weak_channel_interior'],
                channel_boundary_exception_review=review)
    selected=retained
    for level in levels:level.selection=records[level.price]
'''
    assert text.count(old)==1;text=text.replace(old,new,1);path.write_text(text,encoding='utf8')
    path=dst/'engine/channel_reaction_evidence.py'
    with path.open('a',encoding='utf8') as f:f.write('''

def weak_boundary_exception(profile, details):
    internal=details.get('channel_context', [])
    episodes=details.get('reaction_episodes', [])
    if not internal or not episodes or len(episodes)>=2:
        return None
    if any(e['best'].get('stopping_context',{}).get('basis')=='clean_hold' for e in episodes):
        return None
    if not all(any(c['start_index']<=e['best']['index']<=c['end_index'] for c in internal) for e in episodes):
        return None
    if own_boundary_reaction(profile,episodes):
        return None
    return dict(reason='weak_local_reaction_without_recorded_own_boundary_wave',
        recorded_boundary_exception_proved=False,compressed_visits_not_all_contacts=True,
        raw_foundation_and_confirmations_unchanged=True,previously_rejected_neighbors_not_restored=True,
        scope='existing_weak_channel_interior_exception_only',new_numeric_threshold=False)
''')
    script=(OUT/'run_experiment.py').read_text(encoding='utf8')
    script=script.replace("OUT/'candidate'","OUT/'candidate_monotonic'").replace("OUT/'result'","OUT/'result_monotonic'")
    script=script.replace('original=helper.own_boundary_reaction','original=helper.weak_boundary_exception')
    script=script.replace("helper.own_boundary_reaction=legacy if mode=='control' else original",
        "helper.weak_boundary_exception=(lambda *a:None) if mode=='control' else original")
    script=script.replace('helper.own_boundary_reaction=original','helper.weak_boundary_exception=original')
    (OUT/'run_monotonic.py').write_text(script,encoding='utf8')
    script=(OUT/'verify_public.py').read_text(encoding='utf8')
    script=script.replace("OUT/'candidate'","OUT/'candidate_monotonic'").replace("OUT/'result/","OUT/'result_monotonic/").replace("OUT/'public_result/","OUT/'public_result_monotonic/")
    (OUT/'verify_public_monotonic.py').write_text(script,encoding='utf8')
    print('Prepared final selected-set review; rejected neighbors cannot return.')
if __name__=='__main__':main()
