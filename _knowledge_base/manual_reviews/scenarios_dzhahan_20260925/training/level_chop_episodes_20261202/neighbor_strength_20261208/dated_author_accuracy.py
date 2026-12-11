"""Evaluate the explicitly priced lines with an author-dated origin, separating later redraws."""
from collections import Counter
from decimal import Decimal
from candidate_validation import HERE,read,digest,jobs
from december_selection import publish_record
from combined_daily_validation import algorithm
from confirmed_neighbors_report import reserved_quotes

REFERENCE=HERE/"current_working_reference.json"


def score(scope):
    ref=read(REFERENCE)
    by_id={s["scenario"]:s for s in ref["six_reviewed_dated_scores"]}
    source={r["scenario"]:r for r in ref["lines"] if r["price_source"]=="explicit_author_price"}
    assert set(source)-set(by_id)=={sid for review in ref["additional_price_reviews"] for sid in review["scenarios"]}
    controls=[]
    price_only=[]
    for number in sorted(source):
        record = by_id.get(number)
        r=source[number]
        price = Decimal(str(r["working_price"]))
        if record is not None:
            assert price == Decimal(str(record["level"]))
        key=r["market"]+"_"+r["snapshot"][:10]
        arms={}
        for arm in ("base","trial"):
            path=HERE/("december_"+scope)/arm/(key+".json")
            if path.exists():
                row=read(path)
                assert row["configuration"]["code"]==algorithm(arm)[1]
                working=set(map(lambda v:Decimal(str(v)),row["working"]))
                published=set(map(lambda v:Decimal(str(v)),row["public"]))
                arms[arm]=dict(working=price in working,visible=price in published,source=path.relative_to(HERE).as_posix())
        proposals = {}
        for name, folder in (("visits", "mirror_visits_"), ("remaining", "confirmed_neighbors_"), ("combined", "combined_daily_"), ("confirmed_returns", "confirmed_returns_")):
            path = HERE / (folder + scope) / (key + ".json")
            if not path.exists():
                continue
            measurement = read(path)
            cfg = measurement["configuration"]
            assert cfg["key"] == key and cfg.get("algorithm", cfg.get("code")) == algorithm(name)[1]
            if name == "visits":
                assert "trial" in arms
                state = {}
                for basis, attr in (("working", "working"), ("visible", "public")):
                    added = {Decimal(str(q)) for q in measurement[attr+"_added"]}
                    removed = {Decimal(str(q)) for q in measurement[attr+"_removed"]}
                    state[basis] = price in added or (arms["trial"][basis] and price not in removed)
            else:
                state = {basis: price in {Decimal(str(q)) for q in measurement[attr]}
                         for basis, attr in (("working","working"),("visible","public"))}
            proposals[name] = dict(**state, source=path.relative_to(HERE).as_posix())
        inferred = None
        if "confirmed_returns" not in proposals and "visits" in proposals:
            screen_path = HERE / ("confirmed_reach_"+scope) / (key+".json")
            if screen_path.exists():
                screen = read(screen_path)
                cfg = screen["configuration"]
                assert cfg["code"] == algorithm("remaining")[1] and cfg["key"] == key
                mirror_path = HERE / proposals["visits"]["source"]
                mirror_cfg = read(mirror_path)["configuration"]
                assert cfg["scope"] == scope and cfg["clock"] == mirror_cfg["clock"] and cfg["sources"] == mirror_cfg["sources"]
                later = [item for item in screen["possible"] if item["later_contacts"]]
                reserved = reserved_quotes(key,scope,later,jobs()[key],algorithm("trial")[1]) if later else None
                if not later or reserved:
                    inferred = dict(working=proposals["visits"]["working"],visible=proposals["visits"]["visible"],
                        reason="all_reserved" if reserved else "no_later_confirmation_in_native_superset",
                        screen=screen_path.relative_to(HERE).as_posix(),screen_sha256=digest(screen_path),
                        mirror_sha256=digest(mirror_path),reserved=reserved)
        observation = dict(scenario=number,key=key,price=r["working_price"],chart=r["tf"],
                           measured_at_snapshot=arms,additional_research_candidates=proposals,
                           confirmed_returns_inferred_when_native_pending=inferred)
        if record is None:
            price_only.append(observation)
        else:
            controls.append(dict(**observation,originating_D1_closed_at_chart=record["snapshot_eligible"],
                                 originating_D1_closed_at_entry=record["decision_eligible"]))
    eligible=[r for r in controls if r["originating_D1_closed_at_chart"]]
    measured=[r for r in eligible if len(r["measured_at_snapshot"])==2]
    stats=dict(author_priced_lines=len(controls),origin_closed_at_snapshot=len(eligible),measured_pairs=len(measured))
    for arm in ("base","trial"):
        for basis in ("working","visible"):
            stats[arm+"_"+basis]=sum(r["measured_at_snapshot"][arm][basis] for r in measured)
    changes = {}
    for name in ("visits", "remaining", "combined", "confirmed_returns"):
        available = [r for r in eligible if name in r["additional_research_candidates"]]
        changes[name] = dict(measured_eligible=len(available),
            working=sum(r["additional_research_candidates"][name]["working"] for r in available),
            visible=sum(r["additional_research_candidates"][name]["visible"] for r in available),
            missing=[r["key"] for r in eligible if r not in available])
    determined = [r for r in eligible if "confirmed_returns" in r["additional_research_candidates"] or
                  r["confirmed_returns_inferred_when_native_pending"] is not None]
    decisions = [r["additional_research_candidates"].get("confirmed_returns", r["confirmed_returns_inferred_when_native_pending"])
                 for r in determined]
    confirmed_coverage = dict(eligible=len(eligible),assessed=len(decisions),
        direct=sum("confirmed_returns" in r["additional_research_candidates"] for r in determined),
        proved_from_native_mirror=sum(r["confirmed_returns_inferred_when_native_pending"] is not None for r in determined),
        working=sum(row["working"] for row in decisions),visible=sum(row["visible"] for row in decisions))
    return dict(scope=scope,controls=controls,counts=stats,additional_candidates=changes,
                price_confirmed_origin_uncertain=price_only,confirmed_returns_coverage=confirmed_coverage,
                missing_eligible=[r["key"] for r in eligible if r not in measured])


def main():
    report=read(REFERENCE)
    result=dict(source=digest(REFERENCE),original_chart_counts=report["counts"],
                exact_prices_with_probable_origin=report["additional_author_prices"],
                exact_price_reviews=report["additional_price_reviews"],
                as_of_by_scope={scope:score(scope) for scope in ("panel","full")},updated_BTC_57=report["revised_working_sets"],
                interpretation="The denominator contains manually priced original lines whose originating daily bar had closed. Other lines read from the chart axis remain separate. A closed source bar alone does not establish a tradable level. Repeated cutoffs of a development price are not independent out-of-sample markets.")
    publish_record(HERE/"dated_author_accuracy.json",result)
    for scope,r in result["as_of_by_scope"].items():print(scope,r["counts"],r["missing_eligible"])

if __name__=="__main__":
    main()
