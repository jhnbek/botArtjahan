"""Validate narrowed admission on every original date reachable by the new condition."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter, defaultdict
from candidate_validation import HERE, jobs, read, digest
from combined_daily_validation import components, evaluate
from confirmed_neighbors_report import reserved_quotes
from december_selection import publish_record

REVIEWED = ("XRPUSDT_2025-05-31","XRPUSDT_2025-06-13","XRPUSDT_2025-07-08",
    "1000PEPEUSDT_2026-05-14","LDOUSDT_2026-06-04","ADAUSDT_2026-02-19",
    "AVAXUSDT_2025-06-20","AVAXUSDT_2025-06-27","BTCUSDT_2025-12-25")


def plan(scope, versions):
    original = jobs()
    active, quiet, controls, unscreened = set(), set(), {}, set()
    existing = {}
    for key in sorted(original):
        file = HERE / ("confirmed_reach_"+scope) / (key+".json")
        if not file.exists():
            unscreened.add(key)
            continue
        screened = read(file)
        assert screened["configuration"]["code"] == versions["remaining"]
        later = [p for p in screened["possible"] if p["later_contacts"]]
        reserved = reserved_quotes(key, scope, later, original[key], versions["trial"]) if later else None
        if later and not reserved:
            active.add(key)
        else:
            if reserved:
                existing[key] = reserved
            quiet.add(key)
            market = key.partition("_")[0]
            controls.setdefault(market, key)
    checks = active | set(controls.values()) | set(REVIEWED)
    def priority(key):
        heldout = any(tag["split"]=="test" for tag in original.get(key,{}).get("labels",[]))
        return key not in active, not heldout, key
    return sorted(checks, key=priority), active, quiet, unscreened, existing


def summarize(scope, versions):
    original = jobs()
    required, active, quiet, unscreened, existing = plan(scope, versions)
    metrics = defaultdict(Counter)
    skipped, reached, observations = [], [], []
    mirror_dates = 0
    mirror_metrics, mirror_price_changes, mirror_chart_changes = defaultdict(Counter), [], []
    actual, no_change_controls, informative_dates = 0, 0, 0
    for key in sorted(original):
        original_file = HERE/("december_"+scope)/"trial"/(key+".json")
        mirror_file = HERE/("mirror_visits_"+scope)/(key+".json")
        data_file = HERE/("confirmed_returns_"+scope)/(key+".json")
        if not original_file.exists() or not (data_file.exists() or key in quiet and mirror_file.exists()):
            skipped.append(key)
            continue
        prior = read(original_file)
        assert prior["configuration"]["code"] == versions["trial"]
        if data_file.exists():
            tested = read(data_file)
            assert tested["configuration"]["algorithm"] == versions["confirmed_returns"]
            sets = {k:set(tested[k]) for k in ("working","public")}
            actual += 1
            informative_dates += key in active
        else:
            sets = None
        mirror_sets = None
        if mirror_file.exists():
            mirror = read(mirror_file)
            cfg = mirror["configuration"]
            assert cfg["algorithm"] == versions["visits"] and cfg["baseline"] == versions["trial"]
            assert cfg["key"] == key and cfg["scope"] == scope and cfg["clock"] == original[key]["job"]["at"] and cfg["sources"] == prior["configuration"]["sources"]
            assert mirror["same_original_raw_identities"]
            mirror_sets = {k:(set(prior[k])-set(mirror[k+"_removed"])) | set(mirror[k+"_added"]) for k in ("working","public")}
            if key in quiet:
                if sets is None:
                    sets = mirror_sets
                else:
                    assert sets == mirror_sets and tested["raw_sha256"] == prior["complete_raw_identities_sha256"], key
                    no_change_controls += 1
            if sets is not None:
                mirror_dates += 1
                if sets != mirror_sets:
                    changes = {field:dict(added=sorted(sets[field]-mirror_sets[field]),
                                          removed=sorted(mirror_sets[field]-sets[field])) for field in sets}
                    from independent_contact_density import market_frame
                    from own_contact_cycles import describe
                    raw, _, _, _, _, refs = market_frame(key, scope)
                    assert refs == cfg["sources"] and raw[-1]["close_time_ms"] == cfg["clock"]
                    own_evidence = {}
                    for q in sorted(sets["working"] ^ mirror_sets["working"]):
                        own = describe(raw,q)
                        own_evidence[q] = dict(ordinary_days=own["distinct_contact_days"],
                            completed_departures=len(own["ordinary_movements"]),event_roles=own["roles"],
                            exact_wicks=[(b["open_time"][:10],field) for b in raw for field in ("high","low") if b[field]==q])
                    mirror_price_changes.append(dict(key=key,changes=changes,own_D1_evidence=own_evidence,
                        cutoff=cfg["clock"],candidate_sha256=digest(data_file),previous_sha256=digest(mirror_file)))
        assert sets is not None and sets["public"] <= sets["working"]
        for line in prior["chart_lines"]:
            lo,hi=line["pixel_band"]
            for kind, old in (("working",line["selected"]),("public",line["public"])):
                match = any(lo<=p<=hi for p in sets[kind])
                for split in (line["case_split"],"all"):
                    cnt=metrics[split+"/"+line["timeframe"]+"/"+kind]
                    cnt["lines"] += 1
                    cnt["original_matches"] += old
                    cnt["new_matches"] += match
                    cnt["gained"] += match and not old
                    cnt["lost"] += old and not match
                if mirror_sets is not None:
                    before_mirror = any(lo <= q <= hi for q in mirror_sets[kind])
                    for split in (line["case_split"], "all"):
                        count = mirror_metrics[split+"/"+line["timeframe"]+"/"+kind]
                        count["lines"] += 1
                        count["mirror_matches"] += before_mirror
                        count["candidate_matches"] += match
                        count["gained"] += match and not before_mirror
                        count["lost"] += before_mirror and not match
                    if before_mirror != match:
                        mirror_chart_changes.append(dict(key=key,scenario=line["scenario"],timeframe=line["timeframe"],
                            split=line["case_split"],kind=kind,band=[lo,hi],before=before_mirror,after=match))
                if match != old:
                    observations.append(dict(key=key,scenario=line["scenario"],split=line["case_split"],kind=kind,
                        tf=line["timeframe"],band=[lo,hi],before=old,after=match))
        reached.append(key)
    expected = {"panel":{
        "XRPUSDT_2025-05-31":(2.3613,2.3539),"XRPUSDT_2025-06-13":(2.3613,2.3539),"XRPUSDT_2025-07-08":(2.3613,2.3539),
        "1000PEPEUSDT_2026-05-14":(.003952,.003984),"LDOUSDT_2026-06-04":(.3331,None)},
        "full":{"BTCUSDT_2025-12-25":(85211.1,None),"WLDUSDT_2024-10-30":(2.145,2.148)}}
    verifications = {}
    for key, (wanted, rejected) in expected[scope].items():
        path = HERE / ("confirmed_returns_"+scope) / (key+".json")
        if not path.exists():
            continue
        row=read(path)
        assert row["configuration"]["algorithm"] == versions["confirmed_returns"]
        ok=wanted in row["working"] and wanted in row["public"] and rejected not in row["working"]
        if key=="BTCUSDT_2025-12-25":
            ok = ok and row["working_added"] == row["public_added"] == [wanted] and not row["working_removed"] and not row["public_removed"]
        verifications[key]=dict(wanted=wanted,prior_rejected=rejected,passed=bool(ok),receipt=digest(path))
    out = dict(scope=scope, version=versions["confirmed_returns"], original_dates=len(original), covered=len(reached),
        focused_normal_controls=verifications,focused_controls_expected=len(expected[scope]),
        native_original_dates=actual, native_active_dates=informative_dates, independently_replayed_inactive=no_change_controls,
        original_necessary_condition_possible=len(active), original_necessary_condition_absent=len(quiet)-len(existing), later_prices_already_reserved=existing, not_screened=len(unscreened),
        missing=skipped, original_chart_comparisons=metrics, changed_lines=observations,
        independent_mirror_reference=dict(version=versions["visits"],paired_dates=mirror_dates,
            chart_metrics=mirror_metrics,changed_dates=mirror_price_changes,changed_charts=mirror_chart_changes),
        pending_expected_native=[k for k in required if not (HERE/("confirmed_returns_"+scope)/(k+".json")).is_file()],
        controls=sorted(set(required)-active), method_sha256=digest(Path(__file__)),
        interpretation="When later independently confirmed contacts are absent, or all their exact quotes are already reserved by baseline discovery, the new foreign-chop admission is impossible. Use the already observed mirror selector result in that case, and check one negative per market through the normal entry point. Every positive requires a normal replay. The charts can repeat the same authored price.")
    publish_record(HERE/("confirmed_return_panel_summary_"+scope+".json"),out)
    print(scope, "coverage",len(reached),"/",len(original),"native",actual,"active",informative_dates,"/",len(active),flush=True)


if __name__ == "__main__":
    p=ArgumentParser()
    p.add_argument("--scope",choices=("panel","full"),default="panel")
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    version=components()
    if args.run:
        required=plan(args.scope,version)[0]
        for i,k in enumerate(required,1):
            evaluate(k,args.scope,version,"confirmed_returns")
            if i%20 == 0:
                summarize(args.scope,version)
    summarize(args.scope,version)
