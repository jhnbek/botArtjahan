"""Concise all-profile diff and newly selected source evidence."""
from common import *

before=read(BASE/'public_result/snapshot.json')
after=read(OUT/'final_selector_result/snapshot.json')
old={(r['price'],r['bsu_index']):r for r in before['selection_audit']}
new={(r['price'],r['bsu_index']):r for r in after['selection_audit']}
changes=[]
for k,row in new.items():
    previous=old[k]
    if row['decision']!=previous['decision']:
        print(json.dumps({f:row.get(f) for f in ('price','bsu_index','bsu_time','decision','reasons','native_admission_strength_score','strength_score','channel_context')},ensure_ascii=False))
    if row['reaction_episodes']!=previous['reaction_episodes']:
        changes.append(dict(price=k[0],origin=k[1],old=previous['reaction_episodes'],new=row['reaction_episodes']))
save(OUT/'replay_native_changes.json',changes)
print('native episode changes:',[c['price'] for c in changes])
attribution=read(OUT/'final_selector_result/attribution.json')
print('historical wrappers:',len(attribution.get('historical_mirror_second_crossing',[])))
for wrapper in attribution.get('historical_mirror_second_crossing',[]):
    if wrapper['applied']:
        print('applied:',wrapper['price'],len(wrapper['applied']))
target=next(r for r in new.values() if r['price']==91227.7)
save(OUT/'new91227_profile.json',target)
print('91227 keys:',list(target))
