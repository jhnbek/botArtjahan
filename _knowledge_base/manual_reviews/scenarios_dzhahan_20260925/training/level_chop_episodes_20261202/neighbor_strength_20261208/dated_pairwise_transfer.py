"""Test whether a D1-only comparison learned on explicit BTC origin pairs transfers to the reviewed markets."""
from collections import Counter
from functools import lru_cache
from math import log1p
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from independent_contact_density import market_frame,observe,density_order
from current_BTC_pair_choices import PRICE_PREFS,PREVIOUS
from candidate_validation import HERE,read,digest
from december_selection import publish_record

FEATURES=("ordinary_days","exact_days","separate_rebounds","largest_rebound_ATR","origin_rebound","PN_with_origin_rebound","round_price","cluster_density_vote")
CONTROLS={
    "1000PEPEUSDT_2026-05-14":(.003952,[.003984],"neighbor_PEPE_218_december_departure"),
    "LDOUSDT_2026-06-04":(.3331,[.3421],"neighbor_LDO_359_03421"),
    "VIRTUALUSDT_2026-09-28":(.6724,[.6642,.678],"neighbor_VIRTUAL_06642_06780"),
}

@lru_cache(maxsize=None)
def measured(key,price,origin):
    raw,bars,g,params,atrs,_=market_frame(key,"full")
    dates={v["open_time"][:10]:i for i,v in enumerate(raw)}
    if origin not in dates or not atrs[dates[origin]]:return None
    i=dates[origin]
    sides=[s for s,v in (("H",bars[i].high),("L",bars[i].low)) if g.exact_price(price,v)]
    if len(sides)!=1:return None
    events=[e for e in g.level_events(bars,price,params,atrs) if e.get("confirms_level") and e["role"] in ("touch","near_touch")]
    contacts=set();exact=set();moves=[];own=False
    for e in events:
        j=e["index"];contacts.add(j)
        if g.exact_price(e["price"],price):exact.add(j)
        dep=g.ordinary_held_departure(bars,j,price,e["kind"],params,atrs)
        if dep:
            moves.append((j,max(e["known_index"],dep["known_index"]),dep["ordinary_reaction_atr"]))
            if j==i and e["kind"]==sides[0] and g.exact_price(price,e["price"]):own=True
    groups=[]
    for start,end,_ in sorted(moves):
        if groups and start<=groups[-1][1]:groups[-1][1]=max(groups[-1][1],end)
        else:groups.append([start,end])
    assert all(0<=a<=b<len(bars) for a,b in groups)
    pn=bool(g.paranormal_bar(bars,i,atrs[i]))
    return dict(values=[log1p(len(contacts)),log1p(len(exact)),log1p(len(groups)),log1p(max((m[2] for m in moves),default=0.)),
                        float(own),float(own and pn),float(g.round_price_context(price))],
                origin=origin,side=sides[0],ordinary_days=len(contacts),exact_days=len(exact),completed_episodes=len(groups),
                source_start=raw[0]["open_time"][:10],closed_through=raw[-1]["close_time"])

def difference(key,p,day_a,q,day_b):
    a,b=measured(key,p,day_a),measured(key,q,day_b)
    if a is None or b is None:return None
    relation=density_order(observe(key,"full",p),observe(key,"full",q),"encounter_start_clusters")
    vote={"preferred_denser":1.,"other_denser":-1.}.get(relation,0.)
    return [x-y for x,y in zip(a["values"],b["values"])]+[vote]

def training(clock,prefs,hist):
    samples=[]
    key="BTCUSDT_"+clock
    for p in prefs:
        if not (p["strict_pairwise_training_eligible"] and p["exact_origin_learning_eligible"] and p["status"]=="explicit"):continue
        if p["relation_scope"].startswith("retain_original_BSU"):continue
        sides=[p[s]["observed_OHLC_identity"] for s in ("preferred","disfavored")]
        dates=[x["bar_open_UTC"][:10] for x in sides]
        support=[b["date"] for s in ("preferred","disfavored") for b in p[s]["other_author_observed_bars"] if b.get("date")]
        last=max([*dates,*support,hist[p["id"]]["last_listed_support_day"]])
        if last>=clock:continue
        a,b=[x["observed_wick_price"] for x in sides]
        v=difference(key,a,dates[0],b,dates[1])
        if v is not None:samples.append(dict(id=p["id"],prices=[a,b],origins=dates,last_listed_support=last,features=v))
    # Keep shared source wicks and shared origin days within the same training group.
    components=[]
    for row in samples:
        identity={("price",v) for v in row["prices"]}|{("day",d) for d in row["origins"]}
        adjacent=[g for g in components if g&identity]
        for group in adjacent:identity|=group;components.remove(group)
        components.append(identity)
    for row in samples:row["group"]=next(i for i,group in enumerate(components) if ("price",row["prices"][0]) in group)
    return samples

def fit(rows):
    x=np.asarray([r["features"] for r in rows],dtype=float)
    freq=Counter(r["group"] for r in rows)
    weight=np.asarray([1/(len(freq)*freq[r["group"]]) for r in rows])
    scale=np.sqrt(weight@(x*x));scale=np.where(scale>1e-12,scale,1.)
    z=x/scale
    def objective(w):
        s=z@w
        return float(weight@np.logaddexp(0.,-s)+.5*(w@w)),w-z.T@(weight*expit(-s))
    out=minimize(objective,np.zeros(x.shape[1]),method="L-BFGS-B",jac=True,bounds=[(0,None)]*x.shape[1],
                 options=dict(maxiter=1200,ftol=1e-12,gtol=1e-9))
    assert out.success and np.isfinite(out.x).all() and (out.x>=0).all()
    return out.x/scale

def grade(score):
    return "correct" if score>1e-10 else "reversed" if score< -1e-10 else "tie"

def main():
    source=read(PRICE_PREFS);history=read(PREVIOUS);assert history["prefs_sha256"]==digest(PRICE_PREFS)
    hist={r["id"]:r for r in history["pairs"]}
    origin_file=HERE.parent/"author_replies_20261208"/"author_replies.json"
    answers={r["id"] for r in read(origin_file)["answers"]}
    studies={}
    totals=Counter()
    for key,(preferred,others,source_id) in CONTROLS.items():
        assert source_id in answers
        rows=training(key.split("_")[1],source["preferences"],hist)
        groups={r["group"] for r in rows}
        assert len(groups)>=2
        w=fit(rows)
        withheld=[]
        for group in groups:
            train=[r for r in rows if r["group"]!=group]
            local=fit(train)
            for r in rows:
                if r["group"]==group:withheld.append(dict(pair=r["id"],group=group,result=grade(float(local@r["features"]))))
        snapshot=read(HERE/"december_full"/"trial"/(key+".json"))
        named=snapshot["named"];evaluated=[]
        for other in others:
            a,b=named[str(preferred)],named[str(other)]
            assert a["decision"]!="absent" and b["decision"]!="absent"
            v=difference(key,preferred,a["origin"],other,b["origin"])
            assert v is not None
            score=float(w@v)
            evaluated.append(dict(preferred=preferred,alternative=other,origins=[a["origin"],b["origin"]],
                result=grade(score),margin=score,feature_differences=v,
                signed_contributions=dict(zip(FEATURES,(w*np.asarray(v)).tolist()))))
            totals[grade(score)]+=1
        studies[key]=dict(author_choice_source=source_id,training_pairs=rows,training_groups=len(groups),
                          weights=dict(zip(FEATURES,w.tolist())),leave_group_out_BTC=withheld,other_market=evaluated)
    publish_record(HERE/"dated_pairwise_transfer.json",dict(studies=studies,source_BTC=digest(PRICE_PREFS),
        source_cross_market=digest(origin_file),study=digest(HERE/"dated_pairwise_transfer.py"),cross_market_counts=totals,
        scope="Retrospective conditional comparisons of two quoted D1 origins. Only BTC explicit origin-strength pairs train the scorer. At each test date all D1 inputs, support dates and before-origin ATRs precede the cutoff. Shared BTC prices and source days have equal group weight. The four named comparisons on three other markets never train weights. They were already known to the research project. Price levels, source labels and H1 outcomes are excluded from the input features; this experiment changes no selections."))
    print(totals,[(k,len(v["training_pairs"]),v["training_groups"]) for k,v in studies.items()],flush=True)

if __name__=="__main__":
    main()
