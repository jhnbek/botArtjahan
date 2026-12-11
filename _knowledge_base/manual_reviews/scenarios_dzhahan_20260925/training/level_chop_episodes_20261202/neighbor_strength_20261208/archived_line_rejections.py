"""Trace author-chart bands through each archived D1 decision and the latest verified working set."""
from collections import Counter, defaultdict
from pathlib import Path
from candidate_validation import HERE, get_frame, jobs, read, digest
from confirmed_return_panel import plan
from combined_daily_validation import algorithm
from december_selection import publish_record
from later_neighbor_trial import PROXIMITY


def current_sets(key, quiet, revisions):
    native = HERE / "confirmed_returns_panel" / (key + ".json")
    if native.exists():
        r = read(native)
        assert r["configuration"]["algorithm"] == revisions["confirmed_returns"]
        return {f:set(r[f]) for f in ("working","public")}
    assert key in quiet
    prior = read(HERE / "december_panel" / "trial" / (key + ".json"))
    mirror = read(HERE / "mirror_visits_panel" / (key + ".json"))
    assert prior["configuration"]["code"] == revisions["trial"]
    assert mirror["configuration"]["algorithm"] == revisions["visits"] and mirror["same_original_raw_identities"]
    assert prior["configuration"]["key"] == mirror["configuration"]["key"] == key
    assert prior["configuration"]["sources"] == mirror["configuration"]["sources"]
    return {f:set(prior[f]).difference(mirror[f+"_removed"]).union(mirror[f+"_added"]) for f in ("working","public")}


def rejection(row):
    reasons = set(row["reasons"])
    if reasons and reasons <= PROXIMITY:
        return "only_spacing_or_area"
    if reasons == {"no_fast_strong_reaction"}:
        return "only_missing_qualifying_reaction"
    if reasons and reasons <= {"no_fast_strong_reaction","weak_price_origin"}:
        return "reaction_or_origin_quality"
    return "additional_or_other_selection_condition"


def trace(quote, rows):
    chain = []
    while quote in rows and quote not in chain:
        chain.append(quote)
        row = rows[quote]
        if row["decision"] == "kept" or rejection(row) != "only_spacing_or_area":
            break
        quote = row["representative"] or row["stronger"]
    return chain


def main():
    source = HERE/"daily_chart_price_coverage.json"
    verification = HERE/"confirmed_return_panel_summary_panel.json"
    coverage = read(source)
    checked = read(verification)
    versions = {a:algorithm(a)[1] for a in ("confirmed_returns","remaining","visits","trial")}
    assert checked["covered"] == checked["original_dates"] and not checked["pending_expected_native"]
    assert checked["version"] == versions["confirmed_returns"]
    quiet = plan("panel",versions)[2]
    all_jobs = jobs()
    by_key = defaultdict(list)
    for r in coverage["lines"]:
        by_key[r["key"]].append(r)
    counts, records, versions_seen = defaultdict(Counter), [], set()
    quotes, origins = Counter(), set()
    anchor_counts = Counter()
    category_sets = defaultdict(set)
    reason_counts = Counter()
    for key, bands in sorted(by_key.items()):
        job = all_jobs[key]
        frame = get_frame(key, [key] if job["shared"] else [])
        assert frame["job"]["source_sha256"] == job["job"]["source_sha256"]
        versions_seen.add(frame["version"])
        audited = {r["price"]:r for r in frame["rows"]}
        assert len(audited) == len(frame["rows"])
        current = current_sets(key,quiet,versions)
        assert current["public"] <= current["working"]
        for line in bands:
            lo,hi = line["band"]
            candidates = [r for q,r in audited.items() if lo<=q<=hi]
            assert len(candidates) == line["archived_origin_count"]
            working = sorted(p for p in current["working"] if lo<=p<=hi)
            public = sorted(p for p in current["public"] if lo<=p<=hi)
            groups = ("all",line["split"],key.partition("_")[0])
            for group in groups:
                counts[group].update(original_bands=1,current_working=bool(working),current_public=bool(public))
            if line["stage"] != "archived_origin_not_kept":
                continue
            assert candidates and all(r["decision"]!="kept" for r in candidates)
            options, families, peer_hit = [], set(), False
            for r in sorted(candidates,key=lambda x:x["price"]):
                price = r["price"]
                identity = key.partition("_")[0],price,r["origin"]
                cat = rejection(r)
                families.add(cat)
                origins.add(identity)
                category_sets[cat].add(identity)
                quotes[cat] += 1
                reason_counts.update(r["reasons"])
                path = trace(price,audited)
                peer = path[-1] if len(path)>1 and audited[path[-1]]["decision"]=="kept" else None
                peer_hit |= peer is not None and peer in current["working"]
                options.append(dict(price=price,origin=r["origin"],archived_reasons=r["reasons"],category=cat,
                    archived_decision_chain=path,final_archived_rival=peer,
                    final_rival_still_working=peer in current["working"],archived_origin_still_working=price in current["working"],
                    ordinary_dates=r["touches"],ordinary_exact_dates=r["exact"],native_rebounds=r["rebounds"],
                    structural_tags=r["tags"],mirror_pair=r["mirror_pair"]))
            order=("only_spacing_or_area","only_missing_qualifying_reaction","reaction_or_origin_quality","additional_or_other_selection_condition")
            closest=next(k for k in order if k in families)
            for group in groups:
                c=counts[group]
                c.update(archived_not_kept=1,now_working=bool(working),still_missing=not working)
                if not working:
                    c["missing_with_"+closest]+=1
                    c["at_least_one_rival_still_working"]+=peer_hit
                    for family in families:
                        c["contains_"+family]+=1
            if not working:
                anchor_counts.update({(key.partition("_")[0],r["price"],r["origin"]) for r in candidates})
            records.append(dict(key=key,scenario=line["scenario"],split=line["split"],band=line["band"],
                                working=working,public=public,categories=sorted(families),first_review_stage=closest,alternatives=options))
    assert counts["all"]["original_bands"]==833 and counts["all"]["archived_not_kept"]==240
    for group in ("all","train","validation","test"):
        c=counts[group]; ref=checked["original_chart_comparisons"]
        assert c["current_working"]==ref[group+"/1D/working"]["new_matches"] and c["current_public"]==ref[group+"/1D/public"]["new_matches"]
        assert c["still_missing"]==sum(n for k,n in c.items() if k.startswith("missing_with_"))
    result=dict(source_sha256=digest(source),panel_sha256=digest(verification),source_frame_versions=sorted(versions_seen),
                study=digest(Path(__file__)),counts=counts,price_occurrences_by_reason=reason_counts,price_occurrences_by_category=quotes,
                distinct_market_price_origin=len(origins),distinct_by_category={k:len(v) for k,v in category_sets.items()},
                still_missing_distinct_origins=len(anchor_counts),records=records,
                scope="All original D1 bands. Archived reasons refer to the archived native selector. Current working and display come from the verified 403-date December panel. The diagnostic categories order the possible next investigations; one band can contain several alternative quotes. A quote inside a screenshot band is not an exact teacher label.")
    publish_record(HERE/"archived_line_rejections.json",result)
    print(dict(counts["all"]),dict(quotes),len(origins),flush=True)


if __name__=="__main__":
    main()
