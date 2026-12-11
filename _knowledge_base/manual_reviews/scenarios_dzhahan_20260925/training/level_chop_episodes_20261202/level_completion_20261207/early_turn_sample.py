"""Run the first, median, and last qualifying closing clocks for every previously unexplored early origin."""
import argparse
from collections import Counter,defaultdict
from early_turns import MARKETS,FOLDER,HERE,digest,one,read,save

def selected(rows):
    groups=defaultdict(list)
    for j in rows:
        for o in j['subjects']:
            groups[o['origin'],o['price']].append(j)
    keys={g[i]['key'] for g in groups.values() for i in (0,len(g)//2,len(g)-1)}
    return [j for j in rows if j['key'] in keys]

def sample(m):
    p=FOLDER/(m+'_plan.json');cfg=read(p)
    out=FOLDER/(m+'_stratified.json')
    records=read(out) if out.exists() else dict(plan_sha256=digest(p),rows=[])
    assert records['plan_sha256']==digest(p)
    keys={r['key'] for r in records['rows']}
    for j in selected(cfg['jobs']):
        if j['key'] not in keys:
            row=one(cfg['source'],j);records['rows'].append(row);save(out,records)
            print(j['key'],row['phase'],flush=True)
    save(out,records)

def summary():
    origins=set();all_clocks=Counter();phases=Counter();positive=[];refs={}
    for m in MARKETS:
        p=FOLDER/(m+'_plan.json');out=FOLDER/(m+'_stratified.json');cfg=read(p);r=read(out)
        assert r['plan_sha256']==digest(p) and {j['key'] for j in selected(cfg['jobs'])}=={j['key'] for j in r['rows']}
        all_clocks.update(cfg['counts']);all_clocks['eligible_clocks']+=len(cfg['jobs'])
        origins.update((m,a['origin'],a['price']) for j in cfg['jobs'] for a in j['subjects'])
        refs[m]=dict(source=cfg['source'],plan_sha256=digest(p),result_sha256=digest(out),available_ranges=cfg['segments'])
        for j in r['rows']:
            phases[j['phase']]+=1
            positive.extend(dict(market=m,clock=j['key'],**v) for v in j['target_or_positive_pairs'] if v['verdict'])
    save(HERE/'early_turn_sample.json',dict(clocks=all_clocks,distinct_eligible_origins=len(origins),markets=refs,stages=phases,
         actual_overrides=positive,sampling='First, middle and last eligible cutoff in every distinct market/origin/price group.'))
    print(all_clocks,phases,len(positive))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('market',choices=(*MARKETS,'all','summary'));m=p.parse_args().market
    if m=='summary':summary()
    else:
        for mk in (MARKETS if m=='all' else [m]):sample(mk)
