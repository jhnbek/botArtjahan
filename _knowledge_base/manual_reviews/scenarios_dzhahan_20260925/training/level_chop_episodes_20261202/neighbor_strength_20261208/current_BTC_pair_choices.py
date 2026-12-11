"""Trace the author's existing BTC pair decisions against the prices actually selected by each D1 version."""
from collections import Counter, defaultdict
from functools import lru_cache
from candidate_validation import HERE, TRAIN, read, digest, jobs, market_input
from december_selection import algorithm, publish_record
import confirmed_neighbor_validation
import combined_daily_validation  # Registers both components and the restricted return comparison.
from december_controls import MARKET as FROZEN_MARKET
from all_wick_scope import modules

PRICE_PREFS = TRAIN / "contact_LP_credit_20261202" / "source_preferences_v53.json"
PREVIOUS = HERE.parent / "independent_level_checks_20261204" / "historical_pair_validation.json"
SUPPLEMENTAL = {"BTCUSDT_2025-12-17", "BTCUSDT_2025-12-19", "BTCUSDT_2025-12-25",
                "BTCUSDT_2026-01-14", "BTCUSDT_2026-09-23"}

def state(prices, good, other):
    if good in prices:
        return "both" if other in prices else "preferred_only"
    return "other_only" if other in prices else "neither"

@lru_cache(maxsize=1)
def verified_quiet_panel():
    from confirmed_return_panel import plan
    path=HERE/"confirmed_return_panel_summary_panel.json"
    if not path.is_file():
        return set()
    r=read(path)
    versions={n:algorithm(n)[1] for n in ("trial","remaining","visits","confirmed_returns")}
    if r["version"]!=versions["confirmed_returns"] or r["missing"] or r["pending_expected_native"]:
        return set()
    _,active,quiet,unscreened,_=plan("panel",versions)
    assert not unscreened and r["native_active_dates"]==len(active) and r["covered"]==len(active|quiet)
    return quiet


@lru_cache(maxsize=None)
def daily_inputs(key, scope):
    if scope == "frozen":
        day = key.split("_")[1]
        path = HERE/"december_frozen"/"trial"/(day+".json")
        row = read(path)
        cfg = row["configuration"]
        assert cfg["market"] == digest(FROZEN_MARKET) and cfg["version"] == algorithm("trial")[1]
        bars = [b for b in read(FROZEN_MARKET)["bars"] if b["open_time_ms"]+86_400_000 <= cfg["cutoff"]]
        assert len(bars) == cfg["bars"]
        active, _ = modules()[-1].daily_level_history(bars, interval="1d", as_of_ms=cfg["cutoff"])
        arms = {"base": {"working": set(row["baseline"])},
                "trial": {"working": set(row["selected"]), "public": set(row["public"])}}
        paths = {arm: path.relative_to(HERE).as_posix() for arm in arms}
        for arm in ("visits", "confirmed_returns"):
            receipt = HERE/"december_frozen"/arm/(day+".json")
            if not receipt.is_file():
                continue
            result = read(receipt)
            measured = result["configuration"]
            assert (measured["day"], measured["arm"], measured["version"], measured["base_receipt"]) == (
                day, arm, algorithm(arm)[1], digest(path))
            assert all(measured[field] == cfg[field] for field in ("market", "bars", "cutoff", "reference"))
            arms[arm] = {area: set(result[area]) for area in ("working", "public")}
            assert arms[arm]["public"] <= arms[arm]["working"]
            paths[arm] = receipt.relative_to(HERE).as_posix()
        return {b["open_time"][:10]: b for b in active}, arms, paths, cfg["cutoff"]

    bars, at, _, sources = market_input(key)
    if scope == "panel":
        bars = bars[-365:]
    active, _ = modules()[-1].daily_level_history(bars, interval="1d", as_of_ms=at)
    data = {b["open_time"][:10]: b for b in active}
    prefix = HERE / ("december_"+scope)
    arms = {}
    paths = {}
    for arm in ("base", "trial"):
        path = prefix / arm / (key+".json")
        if not path.exists():
            continue
        row = read(path)
        cfg = row["configuration"]
        assert (cfg["key"], cfg["scope"], cfg["sources"], cfg["days"], cfg["code"]) == (key,scope,sources,len(bars),algorithm(arm)[1])
        arms[arm] = {area:set(row[area]) for area in ("working","public")}
        paths[arm] = path.relative_to(HERE).as_posix()
    path = HERE / ("mirror_visits_"+scope) / (key+".json")
    if path.exists():
        row = read(path)
        cfg = row["configuration"]
        assert cfg["baseline"] == algorithm("trial")[1] and cfg["algorithm"] == algorithm("visits")[1] and cfg["clock"] == at
        arms["visits"] = {}
        for area in ("working","public"):
            before = arms["trial"][area]
            added,removed = set(row[area+"_added"]),set(row[area+"_removed"])
            assert not (before & added) and removed <= before
            arms["visits"][area] = (before-removed)|added
        paths["visits"] = path.relative_to(HERE).as_posix()
    path = HERE / ("confirmed_neighbors_"+scope) / (key+".json")
    if path.exists():
        row=read(path)
        cfg=row["configuration"]
        assert (cfg["key"], cfg["scope"], cfg["sources"], cfg["days"], cfg["clock"], cfg["code"]) == (
            key,scope,sources,len(bars),at,algorithm("remaining")[1])
        assert cfg["baseline"]==algorithm("trial")[1]
        arms["remaining"]={area:set(row[area]) for area in ("working","public")}
        paths["remaining"]=path.relative_to(HERE).as_posix()
    for arm, folder in (("combined", "combined_daily_"), ("confirmed_returns", "confirmed_returns_")):
        path = HERE / (folder + scope) / (key + ".json")
        if not path.exists():
            continue
        row = read(path)
        cfg = row["configuration"]
        assert (cfg["key"], cfg["scope"], cfg["sources"], cfg["days"], cfg["clock"], cfg["algorithm"]) == (
            key, scope, sources, len(bars), at, algorithm(arm)[1])
        arms[arm] = {area: set(row[area]) for area in ("working", "public")}
        paths[arm] = path.relative_to(HERE).as_posix()
    if scope=="panel" and "confirmed_returns" not in arms and key in verified_quiet_panel():
        assert "visits" in arms and key in jobs()
        arms["confirmed_returns"]=arms["visits"]
        paths["confirmed_returns"]="confirmed_return_panel_summary_panel.json"
    return data,arms,paths,at

@lru_cache(maxsize=4)
def archived_details(day):
    report = read(TRAIN/"contact_LP_credit_20261202"/"report.json")["cases"][day]
    source = TRAIN/report["files"]["all_contacts"]
    checked = read(HERE/"december_frozen"/"trial"/(day+".json"))
    assert digest(source)==report["sha256"]["all_contacts"]==checked["configuration"]["reference"]
    original = read(source)
    raw = {r["price"]:r for r in original["audit"]}
    assert len(raw)==checked["raw_identities_reproduced"] and original["no_teacher_inputs"]
    return raw

def frozen_diagnostics(rows, labels):
    stats = Counter()
    direct = []
    missing = Counter()
    for r in rows:
        if r["scope"]!="frozen":continue
        p,q=r["prices"]
        label=labels[r["pair"]]
        raw=archived_details(r["key"].split("_")[1])
        sides={}
        for role,price,neighbor in (("preferred",p,q),("disfavored",q,p)):
            orig=label[role]["observed_OHLC_identity"]["bar_open_UTC"][:10]
            item=raw.get(price)
            if item is None:
                sides[role]=dict(raw_quote=False,exact_origin=False)
            else:
                sides[role]=dict(raw_quote=True,exact_origin=item["origin"][:10]==orig,
                    actual_origin=item["origin"][:10],prior_decision=item["decision"],prior_reasons=item["reasons"],
                    prior_own_score=item["score"],prior_native_score=item["native_score"],
                    prior_stronger=item["stronger"],direct_prior_spacing_to_other=item["stronger"]==neighbor)
            if not sides[role]["raw_quote"]:missing[(role,price)]+=1
        stats["pair_date_observations"]+=1
        stats["both_source_origins_in_raw"]+=all(x["exact_origin"] for x in sides.values())
        stats["both_prices_in_raw"]+=all(x["raw_quote"] for x in sides.values())
        if any(x.get("direct_prior_spacing_to_other") for x in sides.values()):
            direct.append(dict(pair=r["pair"],key=r["key"],sides=sides))
        r["frozen_prior_audit"]=sides
    return dict(counts=stats,known_direct_spacing=direct,
                missing_raw_price_dates=[dict(role=k[0],price=k[1],date_observations=v) for k,v in sorted(missing.items())],
                scope="The December controls exactly reproduced the frozen raw identities. Scores and reasons are attributed to the actual archived audit; an absent stronger-price field does not prove that no geometric comparison occurred.")

def summarize():
    source,previous = read(PRICE_PREFS),read(PREVIOUS)
    assert previous["prefs_sha256"] == digest(PRICE_PREFS)
    pairs = {p["id"]:p for p in source["preferences"] if p["strict_pairwise_training_eligible"] and p["status"]=="explicit"}
    history = {p["id"]:p for p in previous["pairs"]}
    assert pairs.keys() == history.keys()
    original = {key for key in jobs() if key.startswith("BTCUSDT_")}
    repo = next(parent for parent in TRAIN.parents if (parent/"knowledge"/"catalog").is_dir())
    checked = {}
    for field, pool in (("primary_context_ids","primary_contexts"), ("author_source_ids","sources")):
        checked[pool] = {}
        for ref in sorted({k for p in pairs.values() for k in p[field]}):
            item = source[pool][ref]
            assert digest(repo/item["path"]) == item["sha256"]
            checked[pool][ref] = {k:item[k] for k in ("path","sha256","line_start","line_end") if k in item}
    rows = []
    summary = defaultdict(Counter)
    skipped = Counter()
    coverage = defaultdict(set)
    refs = {}
    pending = defaultdict(set)
    inferred_dates=set()
    for ident,pair in pairs.items():
        wicks = [pair[side].get("observed_OHLC_identity") for side in ("preferred","disfavored")]
        if not all(wicks):
            skipped["no_exact_wick_identity_on_both_sides"]+=1
            continue
        preferred,alternative = [w["observed_wick_price"] for w in wicks]
        historical = history[ident]
        assert [preferred,alternative]==[historical[k]["price"] for k in ("preferred","disfavored")]
        supporting_dates=[b["date"] for side in ("preferred","disfavored")
                          for b in pair[side]["other_author_observed_bars"] if b.get("date")]
        last = max([historical["last_listed_support_day"],*supporting_dates])
        for key in sorted(original | SUPPLEMENTAL):
            if last >= key.split("_")[1]:
                continue
            frozen = (HERE / "december_frozen" / "trial" / (key.split("_")[1]+".json")).exists()
            for scope in (("panel","full","frozen") if frozen else ("panel","full")):
                data,arms,paths,at = daily_inputs(key,scope)
                if not all(w["bar_open_UTC"][:10] in data for w in wicks):
                    skipped[scope+"_wick_outside_history"]+=1
                    continue
                same_source = all(data[w["bar_open_UTC"][:10]][w["wick"]] == w["observed_wick_price"] for w in wicks)
                if not same_source:
                    skipped[scope+"_quoted_wick_different_in_snapshot_source"]+=1
                    continue
                source_kind = "original" if key in original else "additional"
                record = {}
                for arm in (("base","trial","visits","confirmed_returns") if scope=="frozen" else ("base","trial","visits","remaining","combined","confirmed_returns")):
                    group = scope+"/"+source_kind+"/"+arm
                    if arm not in arms:
                        pending[group].add(key)
                        continue
                    refs[paths[arm]] = True
                    if arm=="confirmed_returns" and paths[arm]=="confirmed_return_panel_summary_panel.json":
                        inferred_dates.add(key)
                        refs[paths["visits"]]=True
                        refs["confirmed_reach_panel/"+key+".json"]=True
                    cube = {area:state(prices,preferred,alternative) for area,prices in arms[arm].items()}
                    for area,outcome in cube.items():
                        summary[group+"/"+area][outcome]+=1
                    coverage[group].add(key)
                    record[arm] = cube
                if record:
                    rows.append(dict(pair=ident,prices=[preferred,alternative],key=key,scope=scope,calendar=source_kind,
                                     last_listed_support_day=last,decision_utc_ms=at,arms=record))
    changes = []
    for r in rows:
        for a,b in (("base","trial"),("trial","visits"),("trial","remaining"),("trial","combined"),("trial","confirmed_returns"),("visits","combined"),("visits","confirmed_returns"),("combined","confirmed_returns")):
            if a in r["arms"] and b in r["arms"] and any(r["arms"][a][area]!=r["arms"][b][area] for area in r["arms"][a].keys() & r["arms"][b].keys()):
                changes.append(dict(pair=r["pair"],prices=r["prices"],key=r["key"],scope=r["scope"],
                                    before=a,after=b,states=[r["arms"][a],r["arms"][b]]))
    changed_cases = sorted({(r["pair"],r["key"],r["scope"]) for r in changes})
    frozen = frozen_diagnostics(rows,pairs)
    result=dict(frozen_price_origin_diagnostics=frozen,source_preferences_sha256=digest(PRICE_PREFS),historical_references_sha256=digest(PREVIOUS),
                verified_knowledge_and_author_sources=checked,strict_pairs=len(pairs),origin_dates=len(original),additional_dates=sorted(SUPPLEMENTAL-original),
                pair_dates_by_selection=summary,measured_date_counts={k:len(v) for k,v in sorted(coverage.items())},
                pending_market_dates={k:sorted(v) for k,v in sorted(pending.items())},skips=skipped,rows=rows,
                differences_on_matched_inputs=changes,distinct_pair_date_window_changes=[dict(pair=p,key=k,scope=s) for p,k,s in changed_cases],
                dated_source_files=sorted(refs),
                verified_panel_dates_without_second_native_replay=sorted(inferred_dates),
                scope="Only explicit pair judgements with both exact source wicks inside the active D1 window and their listed support bars closed. These counts describe the selected quotes on dated inputs. A missing quote can have failed discovery, quality or spacing. Repeated cutoffs and shared prices are not independent forecasts. The separate dated discretionary chart exceptions retain their own scope.")
    publish_record(HERE/"current_BTC_pair_choices.json",result)
    print(len(pairs),"explicit pairs;",len(rows),"recorded price-pair/date/window entries;",len(changed_cases),"distinct changes across",len(changes),"version comparisons",flush=True)

if __name__=="__main__":
    summarize()
