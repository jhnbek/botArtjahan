"""Historical-H/L ordinary-mirror boundary diagnostic for saved reaction dates.

No teacher or current-level quote seeds. Native profile work is restricted by
the existing close-near/next-close-cross geometry before evaluating each quote.
The next closed bar selects a review condition, never an earlier trading signal.
"""
import hashlib
import importlib
import importlib.util
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent.parent
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def load(name, path, package=False):
    spec = importlib.util.spec_from_file_location(name, bind(path),
        **({"submodule_search_locations": [str(path.parent)]} if package else {}))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def geometry_matches(price, contact_close, next_close, atr, near):
    """An exact necessary condition of the existing observation helper."""
    if not atr or atr <= 0 or abs(price - contact_close) / atr > near:
        return False
    return (contact_close <= price < next_close or next_close < price <= contact_close)


def seeded_profile(structure, prefix, price, seed, params, atrs):
    """Same per-price admission/reanchor branch as discover_strong_levels."""
    index, kind = seed
    profile = structure.level_profile(prefix, price, index, kind, params, atrs)
    exact = [e for e in profile["events"] if e["confirms_level"]
             and structure.exact_price(e["price"], price)]
    if not exact:
        return None
    first = exact[0]
    if (index, kind) != (first["index"], first["kind"]):
        profile = structure.level_profile(prefix, price, first["index"], first["kind"], params, atrs)
    return profile if profile["strong"] else None


def independent_boundary(profile, end, bars):
    """Use an already completed native mirror and strong-profile witness.

    Every footprint witness predates the disputed contact. No native strength
    score, channel annotation or current working decision enters this proof.
    """
    if not profile or not profile["mirror_pair"] or profile["qualified_index"] is None:
        return None
    contacts = [e for e in profile["events"] if e.get("confirms_level")
                and not e.get("entry_context_only")]
    pair = profile["mirror_pair"]
    endpoints = [next(e for e in contacts if e["index"] == i) for i in pair]
    if endpoints[0]["kind"] == endpoints[1]["kind"]:
        return None
    strong = [e for e in contacts if e.get("reaction_confirmed_index") is not None]
    if not strong:
        return None
    witness = min(strong, key=lambda e: (e["reaction_confirmed_index"], e["known_index"], e["index"], e["kind"]))
    known = max(profile["qualified_index"], *(e["known_index"] for e in endpoints),
                witness["known_index"], witness["reaction_confirmed_index"])
    indices = sorted(set([profile["bsu_index"], *pair, witness["index"],
                          witness["known_index"], witness["reaction_confirmed_index"]]))
    if not (profile["bsu_index"] < end and known < end and all(0 <= i <= known for i in indices)):
        return None
    direction = 1 if endpoints[0]["kind"] == "H" else -1
    crosses = [i for i in range(pair[0] + 1, pair[1] + 1)
               if direction * (bars[i].close - profile["price"]) > 0]
    if not crosses:
        return None
    indices = sorted(set(indices + [crosses[0]]))
    return dict(price=profile["price"], origin_index=profile["bsu_index"],
                known_index=known, proof_indices=indices,
                source_field="native_level_profile_of_historical_HL_on_closed_prefix",
                source_closed_count=end + 1, attribution_mode="known_origin",
                proof_kind="independent_ordinary_mirror_with_native_profile_qualification",
                mirror_indices=pair, origin_kind=profile["kind"],
                native_qualified_index=profile["qualified_index"],
                mirror_known_index=max(e["known_index"] for e in endpoints),
                native_qualification_reaction=dict(index=witness["index"], kind=witness["kind"],
                    known_index=witness["reaction_confirmed_index"]),
                actual_historical_candidate_availability_established=False,
                full_PN_role_coverage_established=False)


def main():
    started = time.perf_counter()
    bind(Path(__file__))
    snapshot = read(BASE / "result/snapshot.json")
    # Only episode indices determine the scan schedule. Current prices are
    # accessed later, after the ledger is complete, for observer coverage.
    episodes = [e for record in snapshot["selection_audit"] for e in record["reaction_episodes"]]
    starts = sorted({e["best"]["index"] for e in episodes})
    cluster_starts = sorted({e["index"] for e in episodes})
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    rows = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    bars = [SimpleNamespace(open_time=b["open_time_ms"],
            **{k: b[k] for k in ("open", "high", "low", "close")}) for b in rows]
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014")]
    package = "_all_reaction_prefix_boundaries"
    load(package, BASE / "candidate/__init__.py", package=True)
    structure = importlib.import_module(package + ".engine.level_structure")
    observer = load("_all_reaction_breakout_observer",
        T / "breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py")
    for path in [BASE / "candidate/engine/level_structure.py",
                 BASE / "candidate/author_scale.py", BASE / "candidate/pn.py",
                 T / "level_chop_context_20261014/chop_context.py",
                 ROOT / "knowledge_bot/scenario_author_atr.py",
                 ROOT / "knowledge_bot/paranormal_scale.py",
                 ROOT / "knowledge_bot/scenario_author_piercing.py"]:
        bind(path)
    code = bind(BASE / "candidate/engine/detector_prototype.py").read_text(encoding="utf-8-sig")
    near = float(re.search(r"^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)", code, re.M)[1])
    params = structure.StructureParams()
    atrs = structure.atr_series(bars, params.atr_period)
    seeds = {}
    seed_cursor = 0
    ledger, diagnostics, profiles_by_end = [], [], {}
    for number, end in enumerate(starts, 1):
        while seed_cursor <= end:
            if atrs[seed_cursor] and atrs[seed_cursor] > 0:
                for kind, price in (("H", bars[seed_cursor].high), ("L", bars[seed_cursor].low)):
                    seeds.setdefault(price, (seed_cursor, kind))
            seed_cursor += 1
        prefix, scales = bars[:end + 1], atrs[:end + 1]
        eligible_seeds = {price: seed for price, seed in seeds.items()
            if end + 1 < len(bars) and geometry_matches(
                price, bars[end].close, bars[end + 1].close, atrs[end], near)}
        profiles = [p for price, seed in eligible_seeds.items()
                    if (p := seeded_profile(structure, prefix, price, seed, params, scales)) is not None]
        boundaries = [b for p in profiles if (b := independent_boundary(p, end, bars)) is not None]
        boundaries.sort(key=lambda b: (abs(b["price"] - bars[end].close), b["price"], b["origin_index"]))
        ledger.append(dict(observed_prefix_end_index=end, boundaries=boundaries, close_near_atr=near))
        profiles_by_end[end] = profiles
        diagnostics.append(dict(end_index=end, bar_open_UTC=rows[end]["open_time"],
            prefix_closed_count=end + 1, prefix_cutoff_ms=rows[end]["open_time_ms"] + DAY,
            cross_observation_known_at_ms=rows[end + 1]["open_time_ms"] + DAY if end + 1 < len(rows) else None,
            historical_unique_seed_prices=len(seeds), geometrically_eligible_seed_prices=len(eligible_seeds),
            native_strong_profiles=len(profiles), independent_boundaries=len(boundaries),
            current_close=bars[end].close, next_close=bars[end + 1].close if end + 1 < len(bars) else None,
            prior_author_ATR=atrs[end]))
        if number % 20 == 0 or number == len(starts):
            print(json.dumps(dict(progress=number, total=len(starts),
                profile_calls_so_far=sum(d["geometrically_eligible_seed_prices"] for d in diagnostics),
                boundaries=sum(d["independent_boundaries"] for d in diagnostics),
                seconds=time.perf_counter() - started)), flush=True)

    # Three representative validation cutoffs only; Apr20 is an explicitly
    # requested evaluation control and never a price/eligibility branch.
    april = next(i for i, b in enumerate(rows) if b["open_time"].startswith("2025-04-20"))
    validation_ends = sorted(set([starts[0], april, starts[len(starts) // 2]]))
    comparisons = []
    structural_fields = ["price", "bsu_index", "kind", "qualified_index", "mirror_pair",
                         "precise_mirror", "clean_limit_group", "events", "strong",
                         "rejection_reasons", "contact_count", "exact_price_contact_count"]
    for end in validation_ends:
        began = time.perf_counter()
        full = structure.discover_strong_levels(bars[:end + 1], preferred=(), p=params)
        wanted = [p for p in full if geometry_matches(
            p["price"], bars[end].close, bars[end + 1].close, atrs[end], near)]
        slow_boundaries = [b for p in wanted if (b := independent_boundary(p, end, bars)) is not None]
        slow_boundaries.sort(key=lambda b: (abs(b["price"] - bars[end].close), b["price"], b["origin_index"]))
        fast = profiles_by_end[end]
        compact = lambda ps: {p["price"]: {k: p[k] for k in structural_fields} for p in ps}
        comparisons.append(dict(end_index=end, bar_open_UTC=rows[end]["open_time"],
            full_structural_profiles=len(full), filtered_full_profiles=len(wanted),
            optimized_profiles=len(fast), structural_fields_equal=compact(wanted) == compact(fast),
            boundary_ledger_equal=slow_boundaries == next(e["boundaries"] for e in ledger if e["observed_prefix_end_index"] == end),
            compared_fields=structural_fields,
            excluded_annotations=["strength_score with channels", "channels", "price_selection"],
            reason_excluded="Cross-price channel/neighbor annotations are not used by independent mirror proof; no claim of score or full-engine selection equivalence.",
            seconds=time.perf_counter() - began))
        print(json.dumps(dict(validation_end=end, equal=comparisons[-1]["boundary_ledger_equal"],
                              seconds=comparisons[-1]["seconds"])), flush=True)

    # This is coverage evaluation after discovery. It cannot affect seeds.
    by_end = {e["observed_prefix_end_index"]: e for e in ledger}
    coverage = []
    for record in snapshot["selection_audit"]:
        for episode in record["reaction_episodes"]:
            best = episode["best"]
            end = best["index"]
            observations = observer.observe_next_close_cross(rows, end, best["kind"], record["price"],
                atrs[end], by_end[end]["boundaries"], near)
            accepted = [o for o in observations if o["eligible_for_attribution_review"]]
            coverage.append(dict(current_record_price=record["price"],
                current_origin_index=record["bsu_index"], current_decision=record["decision"],
                cluster_index=episode["index"], contact_index=end, kind=best["kind"],
                eligible_boundaries=len(accepted),
                first_boundary=accepted[0]["boundary"] if accepted else None))

    all_boundaries = [b for e in ledger for b in e["boundaries"]]
    check_sources = lambda: all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in HASHES.items())
    checks = {
        "598_saved_profiles359_episodes121_best_contact_dates": len(snapshot["selection_audit"]) == 598 and len(episodes) == 359 and len(starts) == 121,
        "all121_dates_including_empty_preserved": [e["observed_prefix_end_index"] for e in ledger] == starts,
        "all_requested_next_bars_closed": all(i + 1 < len(rows) for i in starts),
        "existing_close_near_05_unchanged": near == .5,
        "every_boundary_from_historical_exact_HL": all(
            (bars[b["origin_index"]].high if b["origin_kind"] == "H" else bars[b["origin_index"]].low) == b["price"] for b in all_boundaries),
        "every_boundary_known_strictly_before_contact": all(
            b["origin_index"] <= b["known_index"] < e["observed_prefix_end_index"]
            for e in ledger for b in e["boundaries"]),
        "no_disputed_contact_or_future_in_proof": all(
            all(0 <= i <= b["known_index"] < e["observed_prefix_end_index"] for i in b["proof_indices"])
            for e in ledger for b in e["boundaries"]),
        "mirror_endpoints_both_before_contact": all(
            len(b["mirror_indices"]) == 2 and max(b["mirror_indices"]) < e["observed_prefix_end_index"]
            for e in ledger for b in e["boundaries"]),
        "all_boundary_quotes_pass_existing_cross_proximity": all(
            geometry_matches(b["price"], bars[e["observed_prefix_end_index"]].close,
                bars[e["observed_prefix_end_index"] + 1].close,
                atrs[e["observed_prefix_end_index"]], near) for e in ledger for b in e["boundaries"]),
        "full_native_validation_structural_fields_equal": all(c["structural_fields_equal"] for c in comparisons),
        "full_native_validation_ledger_equal": all(c["boundary_ledger_equal"] for c in comparisons),
        "Apr20_control_in_native_validation": april in validation_ends,
        "Apr20_original85150_boundary_reproduced": any(b["price"] == 85150.0 and b["origin_index"] == 21 and b["known_index"] == 129 for b in by_end[april]["boundaries"]),
        "all359_saved_episode_observer_checks_included": len(coverage) == 359,
        "no_author_preferences_or_current_PN_ledger_read": not any("preferences" in p or "historical_PN_context" in p for p in HASHES),
        "all_bound_inputs_unchanged": check_sources(),
    }
    ledger_path = OUT / "ledger.json"
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bind(ledger_path)
    report = dict(
        schema="all_saved_reaction_dates_historical_mirror_boundary_scan_v1",
        scope=dict(active_BASE=BASE.relative_to(ROOT).as_posix(), closed_market_count=len(rows),
            schedule="121 unique best.index contacts from359 saved episodes;122 cluster starts are a different field",
            raw_boundary_diagnostic_not_full_engine=True, historical_working_availability_established=False,
            native_profile_admission_preserved=True, native_channel_or_neighbor_annotation_reproduced=False,
            old_current_PN_retained_subset_used=False, full_foreign_role_coverage_established=False,
            author_or_current_level_prices_as_seeds=False,
            next_closed_bar_only_selects_cross_review_condition=True,
            boundary_proof_uses_only_contact_closed_prefix=True,
            disputed_contact_not_used_by_boundary_proof=True,
            score_selection_or_candidate_changed=False, active_promotion_allowed=False),
        method="Enumerate prefix H/L with native ATR availability; geometrically filter by unchanged0.5ATR and directional next-close crossing; native per-price level_profile with first-exact-ordinary reanchor; retain prior ordinary mirrors with prior native profile qualification.",
        output_contract=dict(path=ledger_path.relative_to(ROOT).as_posix(), all_indices_full_global=True,
            source_field="native_level_profile_of_historical_HL_on_closed_prefix",
            attribution_mode="known_origin", close_near_atr=near,
            sorted="distance from contact close, then quote, then historical origin",
            current_quote_only_in_post_discovery_coverage=True),
        counts=dict(raw_profiles=len(snapshot["selection_audit"]), episodes=len(episodes),
            unique_best_contacts=len(starts), unique_cluster_starts=len(cluster_starts),
            requested_dates_with_boundaries=sum(bool(e["boundaries"]) for e in ledger),
            empty_dates=sum(not e["boundaries"] for e in ledger), boundaries=len(all_boundaries),
            historical_seed_candidates_before_geometry=sum(d["historical_unique_seed_prices"] for d in diagnostics),
            native_profile_seeds_after_geometry=sum(d["geometrically_eligible_seed_prices"] for d in diagnostics),
            episodes_with_observer_match=sum(c["eligible_boundaries"] > 0 for c in coverage),
            records_with_observer_match=len({(c["current_record_price"],c["current_origin_index"]) for c in coverage if c["eligible_boundaries"]}),
            selected_records_with_observer_match=len({(c["current_record_price"],c["current_origin_index"]) for c in coverage if c["eligible_boundaries"] and c["current_decision"] == "kept"})),
        prefix_diagnostics=diagnostics, full_native_validations=comparisons,
        episode_observer_coverage=coverage,
        total_seconds=time.perf_counter() - started,
        limitations=[
            "This is historical native structural geometry, not historical full PN graph or working selection.",
            "No cross-level role guard is inferred from the current retained PN graph. Boundaries can have unreviewed foreign LP/chop context.",
            "Only121 saved best-contact dates are scanned; alternate contact starts outside that schedule have no ledger evidence.",
            "Next-bar crossing is observable only after the next close. It is not a signal available at the contact open or close.",
            "The ledger is diagnostic input to a separately bounded replay; no strength improvement or promotion is claimed.",
        ], checks=checks, all_checks_passed=all(checks.values()), source_hashes=HASHES)
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=report["all_checks_passed"], counts=report["counts"],
                         seconds=report["total_seconds"], bindings=len(HASHES))), flush=True)
    if not report["all_checks_passed"]:
        raise SystemExit([k for k, v in checks.items() if not v])


if __name__ == "__main__":
    main()
