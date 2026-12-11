"""Reuse existing gates and append the source-bound Dec29 group review."""
from common import *

s=(PREV/'evaluate_public.py').read_text(encoding='utf-8')
s=s.replace('Seven saved source gates','Eight saved source gates').replace('v43','v44')
old="[OUT/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author91227_group_evaluation.json']]"
new="[PREV/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author91227_group_evaluation.json'],\n        [OUT/'source_review/evaluate.py','--snapshot',snapshot,'--output',folder/'author90422_group_evaluation.json']]"
assert s.count(old)==1;s=s.replace(old,new)
old="    new_group=read(folder/'author91227_group_evaluation.json')"
s=s.replace(old,old+"\n    dec_group=read(folder/'author90422_group_evaluation.json')")
old="new91227_group_pass=new_group['pass'])"
s=s.replace(old,"new91227_group_pass=new_group['pass'],\n        new90422_group_input_valid=dec_group['evaluation_valid'],new90422_group_pass=dec_group['pass'])")
old="        selected_91227_group_conflicts=new_group['selected_historical_group_conflicts'],"
s=s.replace(old,old+"\n        selected_90422_group_conflicts=dec_group['selected_historical_group_conflicts'],")
target=OUT/'evaluate_public.py';assert not target.exists();target.write_text(s,encoding='utf-8')
print('Eight source evaluators ready; no evaluation run yet')
