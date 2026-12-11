"""Apply verified author corrections to the frozen chart register used for evaluation."""
from decimal import Decimal
from candidate_validation import HERE, TRAIN, get_frame, jobs, market_input, read, digest
from december_selection import publish_record
from later_wick_availability import older_repository_history


def opening_evidence(key, author, base_plan):
    current, clock, _, refs = market_input(key)
    extra, earlier = older_repository_history(author["symbol"], current[0]["open_time_ms"])
    bars = extra + current
    assert bars[-1]["close_time_ms"] == clock
    frame = get_frame(key, [key] if base_plan[key]["shared"] else [])
    price = Decimal(str(author["price"]))
    extremes = [(b["open_time"][:10], side, Decimal(str(b[side]))) for b in bars for side in ("high","low")]
    exact = [(day, side) for day, side, q in extremes if q == price]
    origin = author.get("candidate_origin")
    if origin:
        assert (origin["day"], origin["field"]) in exact
    gap = min(abs(q-price) for _,_,q in extremes)
    nearest = [(day,side,float(q)) for day,side,q in extremes if abs(q-price) == gap]
    selections = {}
    for scope in ("panel","full"):
        path = HERE / ("december_"+scope) / "trial" / (key+".json")
        if path.is_file():
            native = read(path)
            assert native["configuration"]["sources"] == refs
            quotes = native["working"]
            selections[scope] = dict(working=float(price) in quotes,public=float(price) in native["public"],
                nearest_working=min(quotes,key=lambda q: abs(q-float(price))) if quotes else None,
                source=path.relative_to(HERE).as_posix(),sha256=digest(path))
    return dict(exact_historical_D1_wicks=exact,history_start=bars[0]["open_time"],history_end=bars[-1]["close_time"],
        D1_count=len(bars),nearest_historical_wicks=nearest,historical_source=earlier,scope_inputs=refs,
        selected_by_frozen_selector=float(price) in frame["variants"]["native"],current_selector=selections)


def apply_review(ref, feedback, frozen, base_plan):
    author = read(feedback)
    seen, dates = set(), {}
    for line in ref["lines"]:
        sid = line["scenario"]
        if sid not in author["scenarios"] or line["tf"] != "1D":
            continue
        assert line["market"] == author["symbol"] and sid not in seen
        assert digest(TRAIN.parent/line["chart"]) == line["chart_sha256"]
        assert line["price_source"] == "chart_axis_estimate"
        seen.add(sid)
        date = line["snapshot"][:10]
        if author.get("corrected_scenario_date"):
            assert date == author["corrected_scenario_date"] and author["chart_sha256"] == line["chart_sha256"]
            line["scenario_date_source"] = author["date_source"]
            line["date_on_original_caption"] = author["caption_date"]
        key = line["market"]+"_"+date
        if key not in dates:
            dates[key] = opening_evidence(key,author,base_plan)
        present = dates[key]["selected_by_frozen_selector"]
        counts = ref["counts"]["1D"]
        counts["estimate_only"] -= 1
        counts["exact_author_evaluable"] += 1
        counts["native_exact_author_matches"] += present
        line.update(price_source="explicit_author_price",working_price=author["price"],native_at_exact_price=present,
            author_price_source=feedback.relative_to(TRAIN).as_posix(),possible_origin=author.get("candidate_origin"),
            origin_certainty=author["origin_label"],eligible_as_dated_target_at_snapshot=None,
            eligible_as_dated_target_at_entry=None)
    assert seen == set(author["scenarios"])
    return dict(confirmed_price=author["price"],symbol=author["symbol"],scenarios=sorted(seen),
        distinct_original_dates=len(dates),author_reply_sha256=digest(feedback),prior_reference_sha256=digest(frozen),
        probable_origin_is_training_label=False,origin_certainty=author["origin_label"],dates=dates)


def main():
    source = HERE.parent/"author_replies_20261208"/"working_reference.json"
    ref = read(source)
    base_plan = jobs()
    reviews = [apply_review(ref,HERE/name,source,base_plan) for name in ("AVAX_17335_author.json","SOL_12018_author.json")]
    ref["additional_author_prices"] = reviews[0]  # December 9 AVAX record used by earlier exports.
    ref["additional_price_reviews"] = reviews
    ref["scenario_calendar_corrections"] = {"78": dict(caption="2026-12-26",confirmed="2025-12-26",
        source="SOL_12018_author.json",source_sha256=reviews[1]["author_reply_sha256"])}
    ref["latest_author_source_sha256"] = reviews[-1]["author_reply_sha256"]
    publish_record(HERE/"current_working_reference.json",ref)
    print([(r["symbol"],r["confirmed_price"],r["scenarios"]) for r in reviews],len(ref["lines"]),"registered lines")


if __name__ == "__main__":
    main()
