"""Prepare one fresh full run; never mutate the archived accepted controls."""
import shutil
from common import *

candidate=OUT/'candidate'
assert not candidate.exists()
shutil.copytree(PREV/'candidate_validated',candidate,ignore=shutil.ignore_patterns('__pycache__'))
source=(PREV/'run_public.py').read_text(encoding='utf-8')
source=source.replace('from replay_final import params_from_dict','from params_adapter import params_from_dict')
source=source.replace("BASE/'public_result", "PREV/'public_result")
source=source.replace("OUT/'candidate_validated'", "OUT/'candidate'")
source=source.replace("name='_group_native_public'", "name='_author91227_public'")
source=source.replace("OUT/'replay_final.py'", "OUT/'params_adapter.py'")
start=source.index('    frame_paths=[')
end=source.index('    sources=',start)
source=source[:start]+"    frame_paths=[PREV/'public_result/guarded_frames.json']\n"+source[end:]
source=source.replace("        OUT/'final_selector_result/snapshot.json',*frame_paths,", "        *frame_paths,")
source=source.replace("        selector_replay_equal=after['selection_audit']==read(OUT/'final_selector_result/snapshot.json')['selection_audit'],\n",'')
source=source.replace("schema='group_native_full_pipeline_v1'", "schema='late_reaction_full_pipeline_v1'")
(OUT/'run_public.py').write_text(source,encoding='utf-8')
params=(PREV/'replay_final.py').read_text(encoding='utf-8')
start=params.index('def params_from_dict');end=params.index('\n\ndef main():',start)
(OUT/'params_adapter.py').write_text('from copy import deepcopy\n\n'+params[start:end]+'\n',encoding='utf-8')
print('Isolated candidate and one fresh-pipeline runner ready; no run yet')
