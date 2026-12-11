"""One-prefix diagnostic native reselection; no candidate or runtime edits.

The empty-ledger control must reproduce every saved audit row exactly.
Only the existing ordinary-departure accounting is hooked in this process.
"""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
BASE = T / "contact_density_review_20261020"
PREFS = T / "breakout_strength_attribution_20261020/may7_clarification/source_preferences_v25.json"
HASHES = {}


def bind(path):
    path = path.resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def make_departures(selection, helper, full_bars, offset, ledger, diagnostics):
    original = selection.ordinary_departures
    source = inspect.getsource(original)
    assert source.count("        entry_gain = 0.0\n") == 1
    source = source.replace("        entry_gain = 0.0\n",
                            "        entry_gain = 0.0\n        entry_gain_steps = {}\n")
    needle = "                entry_gain += max(0.0, step)\n"
    assert source.count(needle) == 1
    source = source.replace(needle, needle + "                entry_gain_steps[i] = max(0.0, step)\n")
    needle = "            ordinary_path = max(0.0, path-entry_gain)\n"
    assert source.count(needle) == 1
    source = source.replace(needle, needle +
        "            adjusted = adjust_path(event, price, i, atr, entry_gain_steps)\n"
        "            if adjusted is not None:\n"
        "                ordinary_displacement = adjusted['adjusted_displacement']\n"
        "                ordinary_path = adjusted['adjusted_path']\n"
        "                distance = ordinary_displacement/atr\n")

    def adjust_path(event, price, last, atr, excluded):
        contact = event["index"] + offset
        relevant = [item for item in ledger if item["observed_prefix_end_index"] == contact]
        if not relevant:
            return None
        # The sole ledger was derived on global historical bars. Do not rebase
        # its old origin21 to a negative local index.
        item = relevant[0]
        observations = helper.observe_next_close_cross(
            full_bars, contact, event["kind"], price, atr,
            [item["boundary"]], item["close_near_atr"])
        valid = [o for o in observations if o["eligible_for_attribution_review"]]
        if not valid:
            return None
        result = helper.breakout_path_partition(
            full_bars, contact, last + offset, event["kind"], price, atr,
            valid[0], {i + offset: gain for i, gain in excluded.items()})
        if not result["applied"]:
            return None
        key = (price, contact, event["kind"], last + offset)
        diagnostics[key] = {
            "price": price, "contact_index": contact, "contact_kind": event["kind"],
            "evaluated_through_index": last + offset, "boundary": item["boundary"],
            "partition": result,
        }
        return result

    namespace = dict(selection.__dict__)
    namespace["adjust_path"] = adjust_path
    exec(compile(source, "<isolated_april_ordinary_departures>", "exec"), namespace)
    return namespace["ordinary_departures"], source


def native_display(c, selected):
    source = (BASE / "candidate/engine/level_discovery.py").read_text(encoding="utf-8")
    start = source.index("    # nearest-level flag = closest level to current price on each side")
    end = source.index("    if observation_audit is not None:", start)
    namespace = dict(c["d"].__dict__)
    exec(compile("def display(levels,bars,p,last_price):\n" + source[start:end] + "    return levels\n",
                 "<unchanged_native_display>", "exec"), namespace)
    return namespace["display"](deepcopy(selected), c["bars"], c["params"], c["bars"][-1].close)


def main():
    bind(Path(__file__))
    candidate_hashes = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (BASE / "candidate").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    HASHES.update(candidate_hashes)
    fixture_module = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                            "_bounded_april_fixture")
    # Isolated function configuration: active BASE and active supervision.
    fixture_source = inspect.getsource(fixture_module.fixture)
    old_pref = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert fixture_source.count(old_pref) == 1
    fixture_source = fixture_source.replace(old_pref, "PREFS_PATH")
    fixture_globals = dict(fixture_module.__dict__)
    fixture_globals.update(BASE=BASE, PREFS_PATH=PREFS)
    exec(compile(fixture_source, "<active_BASE_fixture_configuration>", "exec"), fixture_globals)
    started = time.perf_counter()
    c = fixture_globals["fixture"](BASE / "candidate")
    fixture_seconds = time.perf_counter() - started
    HASHES.update(c["bindings"])
    helper = module(T / "breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py",
                    "_april_breakout_partition")
    boundary = read(STAGE / "causal_boundary/result.json")
    bind(STAGE / "causal_boundary/discover_prefix.py")
    prefix_end = boundary["scope"]["closed_bars"] - 1
    detector = read(PREFS)
    # The existing detector parameter is obtained from its implementation.
    source = (BASE / "candidate/engine/detector_prototype.py").read_text(encoding="utf-8")
    import re
    proximity = float(re.search(r"^BREAKOUT_CLOSE_NEAR_LEVEL_ATR = ([0-9.]+)", source, re.M)[1])
    ledger = [{"observed_prefix_end_index": prefix_end, "boundary": proof,
               "close_near_atr": proximity,
               "scope": "single independently discovered historical prefix, other dates unscanned"}
              for proof in boundary["explicit_boundary_contexts_for_separate_attribution_review"]]
    assert len(ledger) == 1
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    full_bars = [b for b in market["bars"] if b["open_time_ms"] + 86400000 <= c["snap"]["as_of_ms"]]
    assert len(full_bars) == 701 and c["offset"] == 152
    assert all(b.open_time == full_bars[i + c["offset"]]["open_time_ms"] for i, b in enumerate(c["bars"]))
    selection = c["selection"]
    original = selection.ordinary_departures
    empty_diagnostics = {}
    empty, hook_source = make_departures(selection, helper, full_bars, c["offset"], [], empty_diagnostics)
    selection.ordinary_departures = empty
    started = time.perf_counter()
    try:
        baseline_levels, baseline_selected, baseline_audit = fixture_module.replay(c, selection.select_working_levels)
    finally:
        selection.ordinary_departures = original
    baseline_seconds = time.perf_counter() - started
    baseline_global = c["h"].rebase_bar_indices(baseline_audit, c["offset"])
    assert baseline_global == c["snap"]["selection_audit"], "empty-ledger native audit did not exactly reproduce"
    diagnostics = {}
    treatment, source2 = make_departures(selection, helper, full_bars, c["offset"], ledger, diagnostics)
    assert source2 == hook_source
    selection.ordinary_departures = treatment
    started = time.perf_counter()
    try:
        levels, selected, audit = fixture_module.replay(c, selection.select_working_levels)
    finally:
        selection.ordinary_departures = original
    treatment_seconds = time.perf_counter() - started
    global_audit = c["h"].rebase_bar_indices(audit, c["offset"])
    before, after = ({r["price"]: r for r in rows} for rows in (baseline_global, global_audit))
    old_kept, new_kept = ({x.price for x in rows} for rows in (baseline_selected, selected))
    changes = [
        {"price": p, "origin_index": before[p]["bsu_index"], "origin_time": before[p]["bsu_time"],
         "before_score": before[p]["strength_score"], "after_score": after[p]["strength_score"],
         "before_decision": before[p]["decision"], "after_decision": after[p]["decision"],
         "changed_fields": sorted(k for k in set(before[p]) | set(after[p]) if before[p].get(k) != after[p].get(k)),
         "before": before[p], "after": after[p]}
        for p in before if before[p] != after[p]]
    old10 = []
    for pref in detector["preferences"]:
        if pref.get("exact_origin_learning_eligible"):
            good, bad = pref["preferred"]["reference_price"], pref["disfavored"]["reference_price"]
            old10.append({"id": pref["id"], "preferred_selected": good in new_kept,
                          "disfavored_selected": bad in new_kept,
                          "preferred_audit_unchanged": before.get(good) == after.get(good),
                          "disfavored_audit_unchanged": before.get(bad) == after.get(bad)})
    shown = native_display(c, selected)
    snap = deepcopy(c["snap"])
    snap["selection_audit"] = global_audit
    snap["levels"] = c["h"].rebase_bar_indices([asdict(x) for x in shown], c["offset"])
    kept_ids = {(r["bsu_index"], r["price"]) for r in global_audit if r["decision"] == "kept"}
    shown_ids = {(r["bsu_index"], r["price"]) for r in snap["levels"]}
    observation = snap["historical_mirror_observation"]
    for group in (observation["eligibility"], observation["relation_refusals"], snap["historical_mirror_relations"]):
        for row in group:
            identity = (row.get("origin_index", row.get("index")), row.get("quoted_price", row.get("price")))
            row["selected_in_working_snapshot"] = identity in kept_ids
            row["returned_in_snapshot"] = identity in shown_ids
    snap["bounded_reselection"] = {
        "method": "single_Apr20_causal_boundary_ordinary_path_partition",
        "full_discovery_rerun": False, "PN_graph_recomputed": False,
        "other_dates_unscanned": True, "general_promotion_allowed": False,
    }
    checks = {
        "empty_ledger_reproduces_all598_saved_audit_exactly": baseline_global == c["snap"]["selection_audit"] and len(audit) == 598,
        "empty_ledger_calls_no_partition": empty_diagnostics == {},
        "full_global_bars_retain_prewindow_boundary_origin": ledger[0]["boundary"]["origin_index"] == 21
            and full_bars[21]["open_time"].startswith("2024-11-12") and c["offset"] == 152,
        "only_one_supplied_causal_prefix_not_new_global_policy": len(ledger) == 1 and prefix_end == 180,
        "all_applied_partitions_match_supplied_prefix": all(d["contact_index"] == prefix_end for d in diagnostics.values()),
        "raw598_prices_and_origins_preserved": {(r["price"], r["bsu_index"]) for r in global_audit}
            == {(r["price"], r["bsu_index"]) for r in baseline_global},
        "native_profiles_and_contact_roles_unchanged": all(a.structure == b.structure for a, b in zip(baseline_levels, levels)),
        "all_old10_selection_constraints_preserved": len(old10) == 10
            and all(r["preferred_selected"] and not r["disfavored_selected"] for r in old10),
        "manual90025_remains_selected": 90025.0 in new_kept,
        "May7_record_unchanged_no_May_rule": before[95700.1] == after[95700.1],
        "candidate_files_unchanged": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                                       for p, h in candidate_hashes.items()),
        "all_bound_sources_unchanged": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                                         for p, h in HASHES.items()),
    }
    report = {
        "schema": "one_causal_prefix_native_reselection_v1",
        "scope": {"BASE": BASE.relative_to(ROOT).as_posix(), "preferences": PREFS.relative_to(ROOT).as_posix(),
                  "global_local_offset": c["offset"], "full_closed_bars": len(full_bars),
                  "only_supplied_prefix_scanned": True, "other_dates_unscanned": True,
                  "no_May_direction_rule": True, "PN_graph_recomputed": False,
                  "full_discovery_replayed": False, "candidate_or_runtime_edited": False,
                  "temporary_module_hook_only_in_this_harness": True,
                  "episodes_origin_evidence_and_complete_native_selection_recomputed": True},
        "ledger": ledger,
        "counts": {"raw": len(audit), "baseline_working": len(old_kept), "working": len(new_kept),
                   "displayed": len(shown), "changed_audit_rows": len(changes),
                   "changed_scores": sum(before[p]["strength_score"] != after[p]["strength_score"] for p in before),
                   "partitioned_contact_prices": len({d["price"] for d in diagnostics.values()})},
        "selected_removed": sorted(old_kept - new_kept), "selected_added": sorted(new_kept - old_kept),
        "changed": changes, "old10": old10,
        "reviewed_cases": {
            str(p): {"before_selected": p in old_kept, "after_selected": p in new_kept,
                     "before_score": before[p]["strength_score"], "after_score": after[p]["strength_score"],
                     "before_episodes": before[p]["reaction_episodes"], "after_episodes": after[p]["reaction_episodes"],
                     "after_reasons": after[p]["reasons"]}
            for p in (83774.3, 95700.1, 90025.0, 85211.1, 100688.0, 104203.9, 107432.6)},
        "applied_path_diagnostics": list(diagnostics.values()),
        "elapsed_seconds": {"fixture_parameters": fixture_seconds, "empty_ledger_reselection": baseline_seconds,
                            "one_prefix_reselection": treatment_seconds},
        "decision": {"general_promotion_allowed": False, "active_candidate_switch_allowed": False,
                     "complete_strength_fix_claimed": False,
                     "Apr6_still_selected": 83774.3 in new_kept,
                     "J237_still_selected": 95700.1 in new_kept,
                     "limitations": "Only the supplied April20 boundary is applied; later December reactions and all unscanned dates retain the original accounting. This is a diagnostic changed-set experiment, not a general discovery/attribution policy."},
        "checks": checks, "all_checks_passed": all(checks.values()), "source_hashes": HASHES,
    }
    write(OUT / "result/snapshot.json", snap)
    write(OUT / "result/working_selection.json", {
        "as_of_ms": snap["as_of_ms"],
        "selection": sorted([r for r in global_audit if r["decision"] == "kept"], key=lambda r: r["price"]),
        "selection_count": len(new_kept), "production_promoted": False})
    write(OUT / "result/audit_global.json", global_audit)
    write(OUT / "ledger.json", ledger)
    (OUT / "ordinary_departures_in_process.py").write_text(hook_source, encoding="utf-8")
    write(OUT / "report.json", report)
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "failed": [k for k, v in checks.items() if not v], "counts": report["counts"],
                      "removed": report["selected_removed"], "added": report["selected_added"],
                      "decision": report["decision"]}, ensure_ascii=False), flush=True)
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
