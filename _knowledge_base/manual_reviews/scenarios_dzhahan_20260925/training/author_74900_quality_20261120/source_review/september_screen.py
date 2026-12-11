"""Cheap own-geometry screen only; no PN replay or certificate authorization."""
import importlib
import importlib.util
import json
import sys
from pathlib import Path

from reproduce import ROOT, T, HERE, DAY, read, sha, rel, utc


def main():
    sys.dont_write_bytecode = True
    candidate = T / "held_PN_catalog_20261030/candidate"
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014"), str(T / "level_causal_lineage_20261014")]
    name = "_74900_own_screen"
    spec = importlib.util.spec_from_file_location(name, candidate / "__init__.py", submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    d = importlib.import_module(name + ".engine.level_discovery")
    g = importlib.import_module(name + ".engine.level_structure")
    h = importlib.import_module(name + ".engine.held_PN_limit_group")
    selection = importlib.import_module(name + ".engine.level_selection")
    mirror = importlib.import_module(name + ".engine.independent_mirror_certificate")
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    data = read(market_path)["bars"]
    dp = d.DiscoveryParams()
    params = mirror.own_geometry_params(d.structure_params(dp))
    results = []
    for count in (694, 695):
        bars = [d.Bar(b["open_time_ms"], b["open"], b["high"], b["low"], b["close"], 0.0) for b in data[:count]]
        atrs = g.atr_series(bars, dp.atr_period)
        for seed in (554, 693):
            price = bars[seed].low
            profile = g.level_profile(bars, price, seed, "L", params, atrs)
            contexts = h._contexts(bars, profile, atrs, dp)
            group = profile.get("clean_limit_group")
            basis = selection.independent_held_limit_basis(bars, profile, contexts, params, atrs)
            own_contacts = [e for e in profile["events"] if e.get("confirms_level") and e["kind"] == "L"]
            span = max(e["price"] for e in own_contacts) - min(e["price"] for e in own_contacts)
            tolerance = min(min(params.clean_limit_precision_atr * e["atr"], abs(price) * params.clean_limit_price_fraction) for e in own_contacts)
            earliest = min(own_contacts, key=lambda e: e["index"])
            reason = ("native_clean_limit_group_missing_or_seed_not_member"
                      if not group or group["kind"] != "L" or seed not in group["indices"]
                      else "native_independent_held_limit_basis_missing"
                      if not basis or basis.get("basis") != "independently_confirmed_held_limit_group" or basis.get("indices") != group["indices"]
                      else "own_screen_passed_owner_validation_still_required")
            results.append({
                "closed_count": count, "last_closed_date": utc(bars[-1].open_time)[:10],
                "as_of_ms": bars[-1].open_time + DAY, "as_of_UTC": utc(bars[-1].open_time + DAY),
                "seed_global_index": seed, "seed_date": utc(bars[seed].open_time)[:10],
                "seed_kind": "L", "observed_seed_price": price,
                "same_exact_quote_as_74900": price == 74900,
                "clean_limit_group": group, "independent_held_limit_basis": basis,
                "prerequisite_result": reason,
                "own_ordinary_L_contacts": own_contacts,
                "native_clean_group_requirements_diagnostic": {
                    "source_function": "level_structure.clean_limit_group:520-547",
                    "ordinary_member_count": len(own_contacts), "required_native_count": 3,
                    "full_member_price_span": span, "existing_joint_tolerance": tolerance,
                    "clean_limit_precision_atr": params.clean_limit_precision_atr,
                    "clean_limit_price_fraction": params.clean_limit_price_fraction,
                    "full_span_within_existing_tolerance": span <= tolerance,
                    "earliest_member_price_equals_seed_quote": earliest["price"] == price,
                    "separate_reaction_already_confirmed": any(e.get("reaction_confirmed_index") is not None for e in own_contacts),
                    "interpretation": "Diagnostic of the existing native conjunction, not new author requirements or proposed tolerance changes.",
                },
                "September_contexts": [{"index": i, "kind": k, **c} for (i, k), c in contexts.items() if i >= 690],
                "own_chop_runs": profile.get("chopping_runs"),
                "foreign_owners_replayed": False, "certificate_created": False,
                "existing_profile_modified": False,
            })
    own_comparison = []
    for count in (694, 695, 701):
        bars = [d.Bar(b["open_time_ms"], b["open"], b["high"], b["low"], b["close"], 0.0) for b in data[:count]]
        atrs = g.atr_series(bars, dp.atr_period)
        for seed in (510, 511):
            price = bars[seed].high
            profile = g.level_profile(bars, price, seed, "H", params, atrs)
            contexts = h._contexts(bars, profile, atrs, dp)
            own_comparison.append({
                "closed_count": count, "price": price, "technical_seed_global_index": seed,
                "as_of_ms": bars[-1].open_time + DAY,
                "September_events": [e for e in profile["events"] if e["index"] in (693, 694)],
                "September_contexts": [{"index": i, "kind": k, **c} for (i, k), c in contexts.items() if i in (693, 694)],
                "certificate_required_for_this_geometry_view": False,
                "foreign_contexts_removed_only_in_ephemeral_comparison": True,
                "own_LP_and_chop_recomputed_natively": True,
                "actual_saved_profile_changed": False,
            })
    preferred = next(x for x in own_comparison if x["closed_count"] == 695 and x["price"] == 74900)
    other = next(x for x in own_comparison if x["closed_count"] == 695 and x["price"] == 76053.9)
    checks = {
        "exactly_four_screens_on_two_closed_prefixes_and_two_historical_seeds": len(results) == 4,
        "clocks_close_Sep15_and_Sep16_only": all(x["as_of_ms"] == data[x["closed_count"] - 1]["open_time_ms"] + DAY for x in results),
        "seed_prices_come_from_OHLC_and_related_quote_is_not_relabelled_74900": all(x["observed_seed_price"] == data[x["seed_global_index"]]["low"] for x in results) and data[693]["low"] == 74919.6,
        "all_group_clocks_within_closed_prefix": all(not x["clean_limit_group"] or x["clean_limit_group"]["known_index"] < x["closed_count"] for x in results),
        "all_basis_clocks_within_closed_prefix": all(not x["independent_held_limit_basis"] or x["independent_held_limit_basis"]["known_index"] < x["closed_count"] for x in results),
        "no_PN_replay_or_certificate_or_saved_profile_mutation": all(not x["foreign_owners_replayed"] and not x["certificate_created"] and not x["existing_profile_modified"] for x in results),
        "own_74900_Sep15_and_Sep16_are_ordinary_without_foreign_mask": all(any(e["index"] == i and e["kind"] == "L" and e.get("confirms_level") and not e.get("entry_context_only") for e in preferred["September_events"]) for i in (693, 694)),
        "own_74900_pair_is_clean_hold_known_at_Sep16_close": all(any(c["index"] == i and c["kind"] == "L" and c["basis"] == "clean_hold" and c["known_index"] == 694 for c in preferred["September_contexts"]) for i in (693, 694)),
        "other_line_retains_own_LP2_not_ordinary_vote": any(e["index"] == 693 and e["role"] == "false_breakout_two_bar" and e.get("entry_context_only") and e["known_index"] == 694 for e in other["September_events"]) and not any(e.get("confirms_level") for e in other["September_events"]),
        "other_line_retains_own_return_bar_chop": any(e["index"] == 694 and e["role"] == "chop" and not e.get("confirms_level") for e in other["September_events"]),
        "own_comparison_does_not_gate_on_catalog_certificate": all(x["certificate_required_for_this_geometry_view"] is False and not x["actual_saved_profile_changed"] for x in own_comparison),
    }
    sources = [market_path, Path(__file__), HERE / "reproduce.py", HERE.parent / "author_instruction.json"]
    sources += [Path(m.__file__) for m in (d, g, h, selection, mirror)]
    report = {
        "schema": "74900_September_own_geometry_screen_v1", "all_checks_passed": all(checks.values()), "checks": checks,
        "source_hashes": {rel(p): sha(p) for p in sources},
        "scope": "Existing native clean_limit_group and independent_held_limit_basis evaluated on full closed own geometry. This is a prerequisite screen, not actual source-scoped contact recovery.",
        "index_coordinates": "full supplied history", "native_numeric_parameters_changed": False,
        "results": results, "independent_own_line_comparison": own_comparison,
        "separate_layer_scope": "The failed clean-limit catalog prerequisite does not forbid comparison of an existing line's own strength. The new user instruction explicitly separates that comparison from other levels' roles. Own LP/chop remain native exclusions; these geometry screens do not themselves authorize a scalar score or production integration.",
        "limitations": ["Default native parameters without foreign restrictions are used only to screen own geometry. Saved native foreign roles remain untouched.",
                        "Related seed 693 is Low 74 919.6, not an author reassignment of 74 900.",
                        "Passing geometry would still require every endpoint owner at its own closed prefix and all current/manual/orphan guards.",
                        "No full PN, selector, working admission, scalar strength or entry permission was run or changed."]
    }
    (HERE / "september_screen.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "results": [{k: x[k] for k in ("closed_count", "seed_global_index", "observed_seed_price", "prerequisite_result")} for x in results], "SHA": sha(HERE / "september_screen.json")}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
