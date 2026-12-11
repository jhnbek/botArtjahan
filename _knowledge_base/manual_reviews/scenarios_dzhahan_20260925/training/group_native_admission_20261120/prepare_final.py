"""Keep physical channel location separate from independent stop support."""
import shutil
from common import *

destination=OUT/'candidate_final'
assert not destination.exists()
shutil.copytree(OUT/'candidate_policy',destination,ignore=shutil.ignore_patterns('__pycache__'))
path=destination/'engine/level_selection.py'
source=path.read_text(encoding='utf-8')
old="and any(start<=e['best']['index']<=end for e in quality_episodes)"
assert source.count(old)==1
source=source.replace(old,"and any(start<=e['best']['index']<=end for e in details['reaction_episodes'])")
path.write_text(source,encoding='utf-8')
path=destination/'engine/channel_stop_quality.py'
source=path.read_text(encoding='utf-8')
source=source.replace("known_index=max(x['known_index'] for x in excluded),",
    "refusal_known_index=max(x['known_index'] for x in excluded),\n        evaluation_known_index=len(bars)-1, earliest_historical_policy_availability_claimed=False,")
path.write_text(source,encoding='utf-8')
path=destination/'engine/channel_reaction_evidence.py'
source=path.read_text(encoding='utf-8')
source=source.replace('    if not internal or not episodes or len(episodes)>=2:\n        return None\n',
'''    if not internal or len(episodes)>=2:
        return None
    if not episodes:
        return dict(reason='local_channel_has_no_independent_stop_witness',
            recorded_boundary_exception_proved=False,
            raw_foundation_and_confirmations_unchanged=True,
            previously_rejected_neighbors_not_restored=True,
            scope='existing_weak_channel_interior_exception_only',new_numeric_threshold=False)
''')
path.write_text(source,encoding='utf-8')
source=(OUT/'replay_channel.py').read_text(encoding='utf-8').replace('candidate_channel','candidate_final')
source=source.replace('channel_result','final_selector_result').replace('_relational_channel_replay','_group_native_final_replay')
(OUT/'replay_final.py').write_text(source,encoding='utf-8')
print('Final channel consumer prepared; historical adapter not yet installed')
