from common import *

snapshot=read(OUT/'public_result/snapshot.json')
prev=read(PREV/'public_result/snapshot.json')
row=next(r for r in snapshot['selection_audit'] if r['price']==90422.0)
old=next(r for r in prev['selection_audit'] if r['price']==90422.0)
save(OUT/'new90422_row.json',dict(current=row,previous=old))
print('keys',list(row))
for k,v in row.items():
    if k in ('structure_profile','independent_strength','breakout_attribution'):continue
    if isinstance(v,(list,dict)):print(k,json.dumps(v,ensure_ascii=False)[:5000])
    else:print(k,v)
p=row.get('structure_profile',{})
print('profilekeys',list(p))
for k in ('bsu_index','kind','price','events','independent_mirror_formation','later_ordinary_contact_certificates'):
    print(k,json.dumps(p.get(k),ensure_ascii=False)[:6500])
print('changed', [k for k in row if row.get(k)!=old.get(k)])
print('snapshotkeys',list(snapshot))
