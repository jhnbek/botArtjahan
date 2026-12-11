"""Carry all existing frozen gates forward under the new author preference."""
from common import *

source=(PREV/'evaluate_public.py').read_text(encoding='utf-8')
source=source.replace('from common import *', "from common import *\nBASE=T/'origin_group_quality_20261120'\nFEEDBACK=T/'author_90597_rejection_20261120'\nEPISODE=T/'episode_transition_quality_20261120'")
source=source.replace("PREV/'native_stop_review", "EPISODE/'native_stop_review")
source=source.replace('author_evaluation_v42.json','author_evaluation_v43.json').replace('v42_pass=','v43_pass=')
(OUT/'evaluate_public.py').write_text(source,encoding='utf-8')
print('Six existing evaluators prepared for v43; new group gate remains separate')
