"""Measure how closely repeated D1 confirmations cluster, keeping each alternative's own observations."""
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from candidate_validation import HERE, TRAIN, read, digest, market_input
from all_wick_scope import modules
from december_selection import publish_record
from current_BTC_pair_choices import PRICE_PREFS, FROZEN_MARKET

def cluster_summary(dates):
    ordinals = sorted({date.fromisoformat(d).toordinal() for d in dates})
    out = {}
    for count in range(2,len(ordinals)+1):
        gap,i = min((ordinals[j+count-1]-ordinals[j],j) for j in range(len(ordinals)-count+1))
        out[str(count)] = dict(days=gap, first=date.fromordinal(ordinals[i]).isoformat(),
                               last=date.fromordinal(ordinals[i+count-1]).isoformat())
    return out

@lru_cache(maxsize=32)
def market_frame(key,scope):
    raw,at,_,sources=market_input(key)
    if scope=="frozen":
        at=read(HERE/"december_frozen"/"trial"/(key.split("_")[1]+".json"))["configuration"]["cutoff"]
        raw=[b for b in read(FROZEN_MARKET)["bars"] if b["open_time_ms"]+86_400_000<=at]
        sources=[dict(file=FROZEN_MARKET.relative_to(TRAIN).as_posix(),sha256=digest(FROZEN_MARKET))]
    if scope=="panel":raw=raw[-365:]
    discovery,geo,mir,_,_,history=modules()
    raw,_=history.daily_level_history(raw,interval="1d",as_of_ms=at)
    policy=discovery.DiscoveryParams()
    params=mir.own_geometry_params(discovery.structure_params(policy))
    bars=[discovery.Bar(b["open_time_ms"],b["open"],b["high"],b["low"],b["close"],0) for b in raw]
    return raw,bars,geo,params,geo.atr_series(bars,policy.atr_period),sources

@lru_cache(maxsize=None)
def observe(key,scope,price):
    raw,bars,geo,policy,atrs,sources=market_frame(key,scope)
    contacts={}
    roles=Counter()
    for e in geo.level_events(bars,price,policy,atrs):
        roles[e["role"]]+=1
        assert e["known_index"]<len(raw)
        if e.get("confirms_level") and e["role"] in ("touch","near_touch"):
            contacts.setdefault(e["index"],set()).add(e["kind"])
    dates=[raw[i]["open_time"][:10] for i in sorted(contacts)]
    encounters=[]
    previous=None
    for i in sorted(contacts):
        # Optional diagnostic separation using a closed daily range strictly clear of this price.
        # All original contacts, including consecutive bars, remain in the ungrouped measure.
        clear = previous is None or any(b.low>price or b.high<price for b in bars[previous+1:i])
        day=raw[i]["open_time"][:10]
        if clear:encounters.append([])
        encounters[-1].append(day)
        previous=i
    return dict(raw_ordinary_days=dates,independent_encounters=encounters,
                contact_clusters=cluster_summary(dates),
                encounter_start_clusters=cluster_summary([group[0] for group in encounters]),
                roles=roles,first_D1=raw[0]["open_time"][:10],last_D1=raw[-1]["open_time"][:10],sources=sources)

def density_order(preferred,other,field):
    # Compare measured support for *every* available count. No chosen duration or minimum frequency.
    a,b=preferred[field],other[field]
    common=set(a)&set(b)
    if not common:return "insufficient_common_counts"
    better=len(a)>len(b) or any(a[k]["days"]<b[k]["days"] for k in common)
    worse=len(a)<len(b) or any(a[k]["days"]>b[k]["days"] for k in common)
    if better and worse:return "mixed"
    if better:return "preferred_denser"
    if worse:return "other_denser"
    return "same"

def summarize():
    pref=read(PRICE_PREFS)
    current=read(HERE/"current_BTC_pair_choices.json")
    groups=defaultdict(Counter)
    examples={}
    fixed = [
        ("BTCUSDT_2026-01-14","frozen",85211.1,86113.6),
        ("BTCUSDT_2026-01-14","frozen",85211.1,86099.0),
        ("BTCUSDT_2025-12-25","full",85211.1,86148.4),
        ("VIRTUALUSDT_2026-09-28","full",.6724,.678),
        ("VIRTUALUSDT_2026-09-28","full",.6724,.6642),
        ("VIRTUALUSDT_2026-09-28","full",.6724,.6603),
        ("1000PEPEUSDT_2026-05-14","full",.003952,.003984),
        ("LDOUSDT_2026-06-04","full",.3331,.3421),
        ("WLDUSDT_2024-10-30","full",2.145,2.148),
        ("WLDUSDT_2024-10-30","full",2.46,2.457)]
    observed={(r["key"],r["scope"],*r["prices"]):r["pair"] for r in current["rows"]}
    observed.update({k:observed.get(k) for k in fixed})
    for (key,scope,a,b),pair in sorted(observed.items()):
        left,right=observe(key,scope,a),observe(key,scope,b)
        ratings={f:density_order(left,right,f) for f in ("contact_clusters","encounter_start_clusters")}
        if pair:
            for field,value in ratings.items():
                groups[scope+"/"+field][value]+=1
        if (key,scope,a,b) in fixed:
            examples["/".join(map(str,(key,scope,a,b)))]=dict(left=left,right=right,ratings=ratings,
                pending_author_choice=key.startswith("VIRTUAL") and b==.6603)
    policy={k:pref[k] for k in ("author_contact_density_reviews","author_strength_comparison_policies","author_separated_holding_policy")}
    publish_record(HERE/"independent_contact_density.json",dict(study=digest(HERE/"independent_contact_density.py"),pair_source=digest(PRICE_PREFS),
            fixed_cases=examples,existing_author_pair_observations=groups,policy=policy,
            scope="All criteria here use closed D1 confirmations at each price. The k-contact window is descriptive. No minimum count or age, no continuous holding requirement, and no preference between level types is added. Repeated original dates within a pair are observational checks, not independent evidence of trading performance."))
    print(len(observed),"dated pair comparisons;",len(examples),"detailed cases",flush=True)

if __name__=="__main__":
    summarize()
