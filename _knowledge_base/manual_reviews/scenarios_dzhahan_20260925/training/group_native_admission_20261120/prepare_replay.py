"""Finish isolated consumer wiring and make a source-bound replay driver."""
import shutil
from common import *

path=OUT/'candidate_channel/engine/level_selection.py'
source=path.read_text(encoding='utf-8')
source=source.replace('bars, level, profiles[level.price], records[level.price], p)',
    'bars, level, profiles[level.price], records[level.price], p, attribution=attribution)')
path.write_text(source,encoding='utf-8')
shutil.copy2(OUT/'channel_stop_quality.py',OUT/'candidate_channel/engine/channel_stop_quality.py')
source=(PREV/'replay_candidate.py').read_text(encoding='utf-8')
source=source.replace('PREV/','BASE/').replace("OUT/'candidate'","OUT/'candidate_channel'")
source=source.replace("OUT/'selector_result'","OUT/'channel_result'")
source=source.replace('_transition_stop_replay','_relational_channel_replay')
(OUT/'replay_channel.py').write_text(source,encoding='utf-8')
print('Channel replay prepared')
