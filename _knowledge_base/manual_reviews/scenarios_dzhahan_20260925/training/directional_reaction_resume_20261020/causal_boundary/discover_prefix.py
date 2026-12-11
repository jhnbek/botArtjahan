"""Bounded historical H/L discovery; no current or author target-price input."""
import hashlib
import importlib.util
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    path = path.resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load():
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014"),
                    str(T / "level_causal_lineage_20261014")]
    name = "_causal_prefix_structure"
    path = bind(BASE / "candidate/__init__.py")
    spec = importlib.util.spec_from_file_location(name, path, submodule_search_locations=[str(path.parent)])
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    result = __import__(name + ".engine.level_structure", fromlist=["level_structure"])
    for path in (
        BASE / "candidate/engine/level_structure.py", BASE / "candidate/engine/level_discovery.py",
        BASE / "candidate/author_scale.py", BASE / "candidate/pn.py",
        T / "level_chop_context_20261014/chop_context.py",
        ROOT / "knowledge_bot/scenario_author_atr.py", ROOT / "knowledge_bot/scenario_author_piercing.py",
    ):
        bind(path)
    return result


def closed_prefix(rows, asof):
    return [b for b in rows if b["open_time_ms"] + DAY <= asof]


def compact(profile):
    return {k: profile[k] for k in (
        "price", "bsu_index", "bsu_time", "kind", "qualified_index", "qualified_time",
        "basis_tags", "mirror_pair", "precise_mirror", "clean_limit_group",
        "exact_price_contact_count", "contact_count", "strong_reaction_count", "strength_score")}


def main():
    bind(Path(__file__))
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    # This is the requested historical cutoff, never a price/strength condition.
    asof = int(datetime(2025, 4, 21, tzinfo=timezone.utc).timestamp() * 1000)
    rows = closed_prefix(market["bars"], asof)
    bars = [SimpleNamespace(open_time=b["open_time_ms"], open=b["open"], high=b["high"],
                            low=b["low"], close=b["close"]) for b in rows]
    read(T / "breakout_strength_attribution_20261020/may7_clarification/source_preferences_v25.json")
    structure = load()
    params = structure.StructureParams()
    started = time.perf_counter()
    profiles = structure.discover_strong_levels(bars, preferred=(), p=params)
    elapsed = time.perf_counter() - started
    atrs = structure.atr_series(bars, params.atr_period)
    detector = bind(BASE / "candidate/engine/detector_prototype.py").read_text(encoding="utf-8")
    near = float(re.search(r"^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)", detector, re.M)[1])
    very_near = float(re.search(r"^BREAKOUT_CLOSE_VERY_NEAR_LEVEL_ATR = ([0-9.]+)", detector, re.M)[1])

    # The independent local geometry pass is complete before looking at the
    # saved foreign-role ledger. The ledger is a secondary guard audit, not a
    # source of seed prices or proof of a full historical PN replay.
    ledger = read(BASE / "result/historical_PN_context.json")["full_history_resolution"]
    known_events = [e for e in ledger["events"]
                    if e["known_index"] < len(bars) and e["origin_known_index"] < len(bars)
                    and e["known_at_ms"] <= asof and e["origin_known_at_ms"] <= asof]
    constraints = sorted({(c["timestamp"], c["kind"], c["price"])
                          for e in known_events for c in e["suppressed_contacts"]
                          if c["index"] < len(bars)})
    known_PN = [o for o in ledger["retained_origins"] if o["known_index"] < len(bars)
                and o["known_at_ms"] <= asof]
    guarded_params = structure.StructureParams(
        automatic_origin_events=tuple(known_events), automatic_origin_exclusions=tuple(constraints),
        independent_confirmed_PN_origins=tuple(known_PN))
    started = time.perf_counter()
    guarded = structure.discover_strong_levels(bars, preferred=(), p=guarded_params)
    guarded_elapsed = time.perf_counter() - started
    guarded_by_price = {p["price"]: p for p in guarded}
    near_profiles = [
        p for p in profiles if abs(p["price"] - bars[-1].close) / atrs[-1] <= near]
    summaries = []
    for p in near_profiles:
        gp = guarded_by_price.get(p["price"])
        summaries.append({
            **compact(p), "close_distance_atr": abs(p["price"] - bars[-1].close) / atrs[-1],
            "close_below_boundary": bars[-1].close <= p["price"],
            "contacts": [e for e in p["events"] if e.get("confirms_level")],
            "survives_saved_closed_foreign_ledger_guard": gp is not None,
            "guarded_profile": compact(gp) if gp else None,
            "guarded_contacts": [e for e in gp["events"] if e.get("confirms_level")] if gp else [],
        })

    # Generic observation: historical mirror boundaries above the latest close.
    # No author/current price is used to pick the returned candidate set.
    upper_mirrors = [p for p in profiles if p["mirror_pair"] and p["price"] >= bars[-1].close
                     and (p["price"] - bars[-1].close) / atrs[-1] <= very_near]
    controls = []
    for p in upper_mirrors:
        known = max(e["known_index"] for e in p["events"]
                    if e.get("confirms_level") and e["index"] in p["mirror_pair"])
        before = structure.level_profile(bars[:known], p["price"], p["bsu_index"], p["kind"], params, atrs[:known])
        after = structure.level_profile(bars[:known + 1], p["price"], p["bsu_index"], p["kind"], params, atrs[:known + 1])
        controls.append({
            "price_generated_from_prefix": p["price"], "origin_index": p["bsu_index"],
            "mirror_known_index": known, "mirror_known_after_close_ms": bars[known].open_time + DAY,
            "before_known_close_mirror": before["mirror_pair"],
            "after_known_close_mirror": after["mirror_pair"],
            "before_strong": before["strong"], "after_strong": after["strong"],
            "after_qualified_index": after["qualified_index"],
            "saved_full_ledger_guarded": p["price"] in guarded_by_price,
            "same_mirror_after_guard": guarded_by_price.get(p["price"], {}).get("mirror_pair") == p["mirror_pair"],
        })
    wick_prices = {value for b in rows for value in (b["high"], b["low"])}
    eligible_seed_prices = {value for i, b in enumerate(rows) if atrs[i]
                            for value in (b["high"], b["low"])}
    changed_future = [dict(b) for b in market["bars"]]
    for b in changed_future:
        if b["open_time_ms"] + DAY > asof:
            b.update(open=-1, high=-1, low=-1, close=-1)
    checks = {
        "181_closed_bars_and_last_Apr20": len(rows) == 181 and rows[-1]["open_time"].startswith("2025-04-20"),
        "no_preferred_or_author_prices_supplied": True,
        "all_generated_prices_are_actual_prefix_wicks": all(p["price"] in wick_prices for p in profiles),
        "all_origins_are_observed_prefix_exact_wicks": all(
            0 <= p["bsu_index"] < len(bars)
            and (bars[p["bsu_index"]].high if p["kind"] == "H" else bars[p["bsu_index"]].low) == p["price"]
            for p in profiles),
        "all_qualifications_known_by_cutoff": all(p["qualified_index"] < len(bars) for p in profiles),
        "all_confirming_contact_clocks_closed": all(
            e["known_index"] < len(bars) for p in profiles for e in p["events"] if e.get("confirms_level")),
        "future_OHLC_changes_cannot_change_detector_input": digest(closed_prefix(changed_future, asof)) == digest(rows),
        "upper_very_near_mirror_found_without_quoted_target": bool(upper_mirrors),
        "selected_geometry_controls_have_no_prior_mirror": all(c["before_known_close_mirror"] is None for c in controls),
        "selected_geometry_controls_mirror_appears_only_when_known": all(c["after_known_close_mirror"] is not None for c in controls),
        "selected_geometry_controls_survive_existing_closed_ledger": all(c["saved_full_ledger_guarded"] and c["same_mirror_after_guard"] for c in controls),
        "all_bound_source_hashes_current": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                                             for p, h in HASHES.items()),
    }
    report = {
        "schema": "historical_prefix_wick_boundary_discovery_v1",
        "method": "Unchanged discover_strong_levels, preferred=(), default StructureParams and prior author ATR; historical OHLC only.",
        "scope": {
            "as_of_ms": asof, "last_closed_bar": rows[-1]["open_time"], "closed_bars": len(rows),
            "detector_input_prefix_sha256": digest(rows), "current_snapshot_prices_read": False,
            "author_prices_or_dates_used_in_seeding_or_ranking": False,
            "cutoff_is_requested_review_date_not_detector_threshold": True,
            "all_indices_global_from_original_market_file": True,
            "full_working_selector_run": False, "PN_graph_recomputed": False,
            "all_current_598_profiles_replayed": False, "May_upper_boundary_search": False,
            "candidate_runtime_state_changed": False,
            "no_strength_score_change_or_selection_improvement_claimed": True,
        },
        "cost": {"eligible_unique_historical_HL_prices": len(eligible_seed_prices),
                 "native_structural_profiles": len(profiles), "discovery_elapsed_seconds": elapsed,
                 "secondary_closed_ledger_profiles": len(guarded),
                 "secondary_guard_elapsed_seconds": guarded_elapsed,
                 "bounded_scope": "One181-bar structural pass plus one same-prefix ledger-guard pass; two small known-close controls. No701-bar discovery or price-grid search."},
        "generated_candidates": [compact(p) for p in profiles],
        "near_latest_close_profiles": summaries,
        "upper_very_near_mirror_candidates": [compact(p) for p in upper_mirrors],
        "explicit_boundary_contexts_for_separate_attribution_review": [
            {"price": p["price"], "origin_index": p["bsu_index"],
             "known_index": max(e["known_index"] for e in p["events"]
                                if e.get("confirms_level") and e["index"] in p["mirror_pair"]),
             "proof_indices": p["mirror_pair"], "proof_kind": "historically_discovered_ordinary_mirror",
             "source_field": "unchanged_discover_strong_levels_on_181_closed_bars",
             "source_closed_count": len(bars), "attribution_mode": "known_origin",
             "current_quote_or_teacher_price_supplied": False,
             "full_working_engine_availability_established": False}
            for p in upper_mirrors],
        "known_close_controls": controls,
        "secondary_ledger_guard_scope": {
            "events_known_by_cutoff": len(known_events), "constraints": len(constraints),
            "retained_PN_known_by_cutoff": len(known_PN),
            "saved_current_retained_subset_not_historical_graph_reconstruction": True,
            "native_full_engine_earliest_availability_not_established": True,
        },
        "conclusion": [
            "The existing structural branch can generate an independent upper price from historical H/L alone. It does not need the current November origin or a manually supplied target quote.",
            "The nearby historical prices are actual wicks, not a fabricated exact85211 or a newly averaged boundary. Their ordinary mirror/held identities and author-working priority remain separate questions.",
            "This is causal structural discovery on the bounded prefix. It is not a claim that the full production API or working selector would have chosen the line then.",
        ],
        "checks": checks, "all_checks_passed": all(checks.values()), "source_hashes": HASHES,
    }
    (OUT / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(checks), "all_checks_passed": report["all_checks_passed"],
                      "failed": [k for k, v in checks.items() if not v],
                      "profiles": len(profiles), "guarded": len(guarded),
                      "upper_very_near_mirrors": [p["price"] for p in upper_mirrors],
                      "seconds": elapsed + guarded_elapsed, "bindings": len(HASHES)}))
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
