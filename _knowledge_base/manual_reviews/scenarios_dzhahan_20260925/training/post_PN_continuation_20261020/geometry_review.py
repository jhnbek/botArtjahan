"""Bounded, read-only geometry audit; no discovery, selection or new detector."""
import hashlib
import importlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    bind(Path(__file__))
    answer = read(HERE / "author_reply.json")
    read(HERE / "source_preferences_v26.json")
    raw = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    active = read(BASE / "result/snapshot.json")
    bars = [b for b in raw["bars"] if b["open_time_ms"] + DAY <= active["as_of_ms"]]
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014")]
    package = "_post_pn_geometry_review"
    spec = importlib.util.spec_from_file_location(
        package, BASE / "candidate/__init__.py",
        submodule_search_locations=[str(BASE / "candidate")])
    module = importlib.util.module_from_spec(spec)
    sys.modules[package] = module
    spec.loader.exec_module(module)
    pn = importlib.import_module(package + ".pn")
    structure = importlib.import_module(package + ".engine.level_structure")
    from chop_context import separated_prebar, spans_level
    from knowledge_bot.scenario_author_piercing import classify_level_piercing

    for path in [
        BASE / "candidate/__init__.py", BASE / "candidate/pn.py",
        BASE / "candidate/author_scale.py",
        BASE / "candidate/engine/level_structure.py",
        T / "level_chop_context_20261014/chop_context.py",
        ROOT / "knowledge_bot/paranormal_scale.py",
        ROOT / "knowledge_bot/scenario_author_atr.py",
        ROOT / "knowledge_bot/scenario_author_piercing.py",
        ROOT / "knowledge_bot/detector_prototype.py",
    ]:
        bind(path)

    indices = {b["open_time"][:10]: i for i, b in enumerate(bars)}
    rows = []
    pn_observations = {}
    dates = ["2025-05-06", "2025-05-07"] + [f"2025-07-{d:02}" for d in range(2, 9)]
    for date in dates:
        i = indices[date]
        b = bars[i]
        observation = pn.paranormal_observation(bars[:i + 1], i, interval_ms=DAY)
        atr = observation["scale"]["value"]
        pn_observations[date] = observation
        rows.append(dict(date_UTC=date, global_index=i, current_local_index=i - 152,
            **{k: b[k] for k in ("open", "high", "low", "close")},
            body=b["close"] - b["open"], close_change=b["close"] - bars[i - 1]["close"],
            range=b["high"] - b["low"], prior_author_ATR=atr,
            range_prior_ATR=(b["high"] - b["low"]) / atr,
            body_prior_ATR=(b["close"] - b["open"]) / atr,
            numeric_PN=observation["confirmed"],
            ATR_known_at_ms=b["open_time_ms"], ATR_known_at_UTC=utc(b["open_time_ms"]),
            complete_OHLC_and_PN_known_at_ms=b["open_time_ms"] + DAY,
            complete_OHLC_and_PN_known_at_UTC=utc(b["open_time_ms"] + DAY),
            prior_ATR_evidence=observation["scale"]))

    # An explicit quote-conditioned audit, not an input to a discovery algorithm.
    quote = float(answer["interpretation"]["July"]["reference_level"])
    lp_i = indices["2025-07-04"]
    historical = [SimpleNamespace(open_time=b["open_time_ms"],
        **{k: b[k] for k in ("open", "high", "low", "close")}) for b in bars[:lp_i + 1]]
    events = structure.level_events(historical, quote)
    lp = next(e for e in events if e["index"] == lp_i and e["kind"] == "L")
    before = structure.level_events(historical[:-1], quote)
    pierce = classify_level_piercing(quote, bars[lp_i]["low"], "short")
    lp_review = dict(
        quote=quote, quote_source="Explicit July reference in this author reply; audit input only.",
        mode="quote_conditioned_closed_prefix_geometry",
        actual_historical_candidate_availability_established=False,
        later_Aug29_origin_backdated=False,
        closed_prefix_count=len(historical),
        prefix_cutoff_ms=bars[lp_i]["open_time_ms"] + DAY,
        prefix_cutoff_UTC=utc(bars[lp_i]["open_time_ms"] + DAY),
        prebar_global_index=lp_i - 1, prebar_date_UTC="2025-07-03",
        prebar_low=bars[lp_i - 1]["low"],
        prebar_low_above_quote=bars[lp_i - 1]["low"] - quote,
        prebar_crosses=spans_level(historical[-2], quote),
        separated_prebar=separated_prebar(historical, lp_i, quote),
        piercing=pierce, native_event=lp,
        event_known_at_ms=bars[lp["known_index"]]["open_time_ms"] + DAY,
        event_known_at_UTC=utc(bars[lp["known_index"]]["open_time_ms"] + DAY),
        native_known_time_semantics="Opening timestamp identifies the known_index bar; availability is its close, +1 D1.",
        prefix_before_July4_contains_event=any(e["index"] == lp_i for e in before),
        ordinary_confirmation_credit=False, strength_credit_from_LP=False)

    searched = [ROOT / "knowledge_bot", BASE / "candidate"]
    pattern = re.compile(r"no_pullback_after|no_fall_after|post_PN|post_paranormal", re.I)
    scan_hits, scanned = [], 0
    for directory in searched:
        for path in sorted(directory.rglob("*.py")):
            scanned += 1
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            hits = [{"line": i + 1, "text": line.strip()} for i, line in enumerate(lines) if pattern.search(line)]
            if hits:
                bind(path)
                scan_hits.append(dict(path=path.relative_to(ROOT).as_posix(), hits=hits))
    inspected = [
        "knowledge_bot/scenario_no_reaction_review.py",
        "knowledge_bot/scenario_no_reaction_breakout.py",
        "knowledge_bot/scenario_author_direction_review.py",
        "knowledge_bot/scenario_prerequisites.py",
        "knowledge_bot/scenario_author_daily_geometry.py",
        "knowledge_bot/scn002_spec_driven_backtest.py",
    ]
    for relative in inspected:
        bind(ROOT / relative)
    review_code = (ROOT / inspected[0]).read_text(encoding="utf-8-sig")
    breakout_code = (ROOT / inspected[1]).read_text(encoding="utf-8-sig")
    primary = []
    for relative, start, end, meaning in [
        ("knowledge/catalog/lectures/01119c2a773e33bc22201b1b3aa9e35449d3ab56a43f49320281a6b1dd8785f6/source_unit-0001.md",
         141, 163, "An uncompleted retracement after PN is a contextual continuation premise; an example of two days/half a bar is not a new universal threshold."),
        ("knowledge/catalog/lectures/13e08c14172fffa52f4a71dbbf49c1aee059a4b7a69a754834ded7958ee646ec/source_unit-0002.md",
         85, 95, "Absence of pullback after a strong/PN move is considered with retest context, rather than creating independent origin strength for each wick."),
    ]:
        bind(ROOT / relative)
        primary.append(dict(path=relative, start_line=start, end_line=end, supports=meaning))

    july = [r for r in rows if r["date_UTC"].startswith("2025-07-") and r["global_index"] > indices["2025-07-02"]]
    pn2 = bars[indices["2025-07-02"]]
    checks = {
        "only_closed_market_rows_used": all(b["open_time_ms"] + DAY <= active["as_of_ms"] for b in bars),
        "July2_numeric_PN": pn_observations["2025-07-02"]["confirmed"] is True,
        "May6_numeric_non_PN": pn_observations["2025-05-06"]["confirmed"] is False,
        "May6_not_explicit_author_PN_label": answer["interpretation"]["May"]["May6_PN_label_explicitly_supplied_by_author"] is None,
        "PN_scale_excludes_subject_and_uses_ten_prior_closed_bars": all(
            r["prior_ATR_evidence"]["subject_bar_excluded"] is True
            and len(r["prior_ATR_evidence"]["source_close_times_ms"]) == 10
            and max(r["prior_ATR_evidence"]["source_close_times_ms"]) <= r["ATR_known_at_ms"] for r in rows),
        "PN_observations_unchanged_by_future_append": all(
            pn.paranormal_observation(bars, indices[d], interval_ms=DAY) == pn_observations[d] for d in dates),
        "complete_bar_known_one_day_after_ATR_scale": all(
            r["complete_OHLC_and_PN_known_at_ms"] == r["ATR_known_at_ms"] + DAY for r in rows),
        "July3_separated_full_bar_above_quote": not lp_review["prebar_crosses"] and lp_review["prebar_low_above_quote"] > 0,
        "July4_native_single_bar_LP": lp["role"] == "false_breakout" and lp["indices"] == [lp_i] and lp["known_index"] == lp_i,
        "July4_body_returns_above_quote": bars[lp_i]["open"] > quote and bars[lp_i]["close"] > quote,
        "July4_piercing_exceeds_existing_003_percent": pierce["breakout_confirmed"] is True and pierce["author_breakout_percent"] == 0.03,
        "July4_LP_not_ordinary_confirmation": lp["confirms_level"] is False and lp["entry_context_only"] is True and lp["reaction_atr"] == 0,
        "July4_event_not_present_before_closed_bar": not lp_review["prefix_before_July4_contains_event"],
        "red_bars_exist_in_author_accumulation": any(r["body"] < 0 for r in july),
        "not_every_post_PN_bar_inside_PN_range": any(r["high"] > pn2["high"] or r["low"] < pn2["low"] for r in july),
        "existing_no_pullback_route_explicitly_manual": "automatic_PN_context_detector_implemented=False" in review_code and "explicit_author_supervision" in review_code,
        "existing_adhesion_route_explicitly_manual": "automatic_adhesion_detector_implemented=False" in breakout_code,
        "bound_inputs_unchanged": all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha for path, sha in HASHES.items()),
    }
    report = dict(
        schema="post_PN_closed_geometry_review_v1",
        scope="Read-only D1 observations and existing-code inspection. No PN graph, discovery, selection replay, core edit or proposed threshold.",
        formula=dict(PN="High-Low >= 1.8 * prior closed author ATR", body_used=False,
                     ATR_subject_bar_excluded=True, current_window_global_offset=152),
        temporal_contract=dict(
            market_source_close_field_not_used="The saved raw close_time_ms is not the D1 closing boundary; normalize availability as open_time_ms + 86400000.",
            prior_ATR_known_at_subject_open=True,
            complete_PN_status_known_only_after_subject_close=True,
            author_accumulation_label_earliest_automatic_detection_not_established=True),
        observations=rows, July4_LP=lp_review,
        interpretation=dict(
            July2="Numeric PN agrees with author. PN can be known July3 00UTC; July4 LP can be known July5 00UTC.",
            May6="Good upward move, numeric non-PN under the current 1.8 prior-ATR rule. The author did not explicitly call this May bar PN.",
            July_red_bar_dates=[r["date_UTC"] for r in july if r["body"] < 0],
            July_dates_not_contained_in_PN_range=[r["date_UTC"] for r in july if r["high"] > pn2["high"] or r["low"] < pn2["low"]],
            zero_adverse_motion_test_allowed=False,
            containment_inside_PN_range_required=False,
            intraday_accumulation_proven_from_D1=False,
            July7_separate_pullback_stop_rejected_by_author=True,
            July7_historical_confirmation_or_Aug29_origin_revoked=False,
            May7="The bar's close rose 189.1 while its low traded below its open. Neither fact alone defines a new reversal or disproves the author's continuation context.",
            no_pullback_threshold_or_duration_invented=False),
        existing_detector_review=dict(
            searched_roots=[p.relative_to(ROOT).as_posix() for p in searched],
            scanned_python_files=scanned, search_pattern=pattern.pattern, matching_files=scan_hits,
            additional_functions_inspected=inspected,
            automatic_general_post_PN_continuation_detector_found=False,
            available_components=["Causal prior-author-ATR PN classification", "Closed-prefix quote-conditioned LP geometry", "Explicitly supervised D1 no-pullback premise and H1 adhesion route"],
            missing_contract="Automatic contextual recognition of absent independent pullback/continued accumulation, with observation horizon and allowable internal fluctuation unspecified by this answer.",
            related_helpers_not_equivalent="SCN002 approach/compression observations, manual direction review and input continuation_without_new_setup flags do not independently detect this general post-PN context.",
            scope_limit="Conclusion is limited to the listed active candidate and knowledge_bot Python sources; not a claim that every archived experiment was searched."),
        primary_sources=primary, algorithm_change_proposed=False,
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=HASHES)
    (HERE / "geometry_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=report["all_checks_passed"], checks=len(checks),
                         bindings=len(HASHES), rows=len(rows), July4_role=lp["role"])))
    if not report["all_checks_passed"]:
        raise SystemExit("Geometry audit check failed")


if __name__ == "__main__":
    main()
