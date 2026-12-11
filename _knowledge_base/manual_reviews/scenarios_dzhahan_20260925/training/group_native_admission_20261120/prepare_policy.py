"""Use one qualified view in every existing channel-only exception."""
import shutil
from common import *

destination=OUT/'candidate_policy'
assert not destination.exists()
shutil.copytree(OUT/'candidate_channel',destination,ignore=shutil.ignore_patterns('__pycache__'))
path=destination/'engine/channel_stop_quality.py'
source=path.read_text(encoding='utf-8')
source=source.replace("excluded_stop_contacts=[])", "excluded_stop_contacts=[],filtered_origin_evidence=details['origin_evidence'],\n                    stopping_contacts=details['stopping_contacts'])")
source=source.replace("filtered_origin_evidence=evidence,removed_channel_comparison_score=max(0.,delta),",
    "filtered_origin_evidence=evidence,\n        stopping_contacts=[dict(index=i,kind=k,**c) for (i,k),c in sorted(revised_contexts.items())],\n        removed_channel_comparison_score=max(0.,delta),")
source+='''\n\ndef channel_review_details(details, view):
    """A consumer view; no mutation of native physical evidence or clocks."""
    return dict(details, reaction_episodes=view['reaction_episodes'],
                origin_evidence=view['filtered_origin_evidence'],
                stopping_contacts=view['stopping_contacts'])
'''
path.write_text(source,encoding='utf-8')
path=destination/'engine/level_selection.py'
source=path.read_text(encoding='utf-8')
source=source.replace('from .channel_stop_quality import channel_stop_quality',
                      'from .channel_stop_quality import channel_stop_quality, channel_review_details')
start=source.index('    for level in eligible:\n        details=records[level.price]\n        quality_episodes=')
end=source.index('    eligible = [v for v in eligible if records[v.price]',start)
block=source[start:end]
block=block.replace("        quality_episodes=", "        quality_details=channel_review_details(details,channel_views[level.price])\n        quality_episodes=",1)
block=block.replace('mirror_group_reinforcement(bars, profiles[level.price], details)',
                    'mirror_group_reinforcement(bars, profiles[level.price], quality_details)')
block=block.replace('limit_group_reinforcement(bars, profiles[level.price], details)',
                    'limit_group_reinforcement(bars, profiles[level.price], quality_details)')
source=source[:start]+block+source[end:]
start=source.index('    from .channel_reaction_evidence import weak_boundary_exception')
end=source.index('    selected=retained',start)
block=source[start:end]
block=block.replace('        details=records[level.price]\n',
    '        details=records[level.price]\n        quality_details=channel_review_details(details,channel_views[level.price])\n')
block=block.replace('weak_boundary_exception(profiles[level.price], details)',
                    'weak_boundary_exception(profiles[level.price], quality_details)')
block=block.replace('mirror_group_reinforcement(bars, profiles[level.price], details)',
                    'mirror_group_reinforcement(bars, profiles[level.price], quality_details)')
block=block.replace('limit_group_reinforcement(bars, profiles[level.price], details)',
                    'limit_group_reinforcement(bars, profiles[level.price], quality_details)')
source=source[:start]+block+source[end:]
path.write_text(source,encoding='utf-8')
source=(OUT/'replay_channel.py').read_text(encoding='utf-8').replace('candidate_channel','candidate_policy')
source=source.replace('channel_result','policy_result').replace('_relational_channel_replay','_relational_policy_replay')
(OUT/'replay_policy.py').write_text(source,encoding='utf-8')
print('All channel consumers use the same independent stop view')
