"""Shadow attribution across discovered historical boundaries; never activates it.

Only the close-path accounting is changed in this process. Recompute the native
episodes, origin evidence and all 598 selection decisions, including replacements.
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
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "contact_density_review_20261020"
PREFS = T / "post_PN_continuation_20261020/source_preferences_v26.json"
HASHES = {}


def bind(path):
    path = path.resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def make_departures(selection, helper, bars, offset, ledger, diagnostics):
    by_start = {r["observed_prefix_end_index"]: r for r in ledger}
    assert len(by_start) == len(ledger), "duplicate observation dates"
    source = inspect.getsource(selection.ordinary_departures)
    replacements = [
        ("        entry_gain = 0.0\n",
         "        entry_gain = 0.0\n        entry_gain_steps = {}\n"),
        ("                entry_gain += max(0.0, step)\n",
         "                entry_gain += max(0.0, step)\n"
         "                entry_gain_steps[i] = max(0.0, step)\n"),
        ("            ordinary_path = max(0.0, path-entry_gain)\n",
         "            ordinary_path = max(0.0, path-entry_gain)\n"
         "            adjusted = adjust_path(event, price, i, atr, entry_gain_steps)\n"
         "            if adjusted is not None:\n"
         "                ordinary_displacement = adjusted['adjusted_displacement']\n"
         "                ordinary_path = adjusted['adjusted_path']\n"
         "                distance = ordinary_displacement/atr\n"),
    ]
    for old, new in replacements:
        assert source.count(old) == 1
        source = source.replace(old, new)

    def adjust_path(event, price, last, atr, excluded):
        start = event["index"] + offset
        item = by_start.get(start)
        if item is None or not item["boundaries"]:
            return None
        # Use only information closed by this path step. At the contact's own
        # close no following-bar breakout can be observed.
        prefix = bars[:last + offset + 1]
        observations = helper.observe_next_close_cross(
            prefix, start, event["kind"], price, atr,
            item["boundaries"], item["close_near_atr"])
        valid = [o for o in observations if o["eligible_for_attribution_review"]]
        if not valid:
            return None
        # Observations are sorted by distance from the contact close. The first
        # independently known boundary crossed in the departure direction wins.
        chosen = valid[0]
        adjusted = helper.breakout_path_partition(
            prefix, start, last + offset, event["kind"], price, atr, chosen,
            {i + offset: value for i, value in excluded.items()})
        if not adjusted["applied"]:
            return None
        key = (price, start, event["kind"], last + offset)
        diagnostics[key] = dict(
            price=price, contact_index=start, contact_kind=event["kind"],
            evaluated_through_index=last + offset,
            boundary=chosen["boundary"], eligible_boundaries=len(valid),
            partition=adjusted)
        return adjusted

    namespace = dict(selection.__dict__, adjust_path=adjust_path)
    exec(compile(source, "<shadow_historical_boundary_departures>", "exec"), namespace)
    return namespace["ordinary_departures"], source


def main():
    bind(Path(__file__))
    fixture_module = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                            "_all_prefix_fixture")
    previous = module(T / "directional_reaction_resume_20261020/causal_replay/run_replay.py",
                      "_prior_april_replay_utilities")
    previous.BASE = BASE
    fixture_source = inspect.getsource(fixture_module.fixture)
    old_pref = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert fixture_source.count(old_pref) == 1
    namespace = dict(fixture_module.__dict__, BASE=BASE, PREFS_PATH=PREFS)
    exec(compile(fixture_source.replace(old_pref, "PREFS_PATH"), "<active_fixture>", "exec"), namespace)
    start_time = time.perf_counter()
    c = namespace["fixture"](BASE / "candidate")
    HASHES.update(c["bindings"])
    for path in (BASE / "candidate").rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            bind(path)
    helper = module(T / "breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py",
                    "_all_prefix_path_helper")
    ledger = read(STAGE / "boundary_scan/ledger.json")
    scan = read(STAGE / "boundary_scan/report.json")
    assert scan["all_checks_passed"]
    for path, digest in scan["source_hashes"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
        HASHES[path] = digest
    prefs = read(PREFS)
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + 86400000 <= c["snap"]["as_of_ms"]]
    assert len(bars) == 701 and c["offset"] == 152
    expected_starts = {e["best"]["index"] for a in c["snap"]["selection_audit"]
                       for e in a["reaction_episodes"]}
    assert expected_starts == {r["observed_prefix_end_index"] for r in ledger}
    selection = c["selection"]
    original = selection.ordinary_departures
    outcomes = {}
    hooks = {}
    for name, source_ledger in (("empty", []), ("all_observed_starts", ledger)):
        diagnostics = {}
        hook, hooks[name] = make_departures(selection, helper, bars, c["offset"],
                                            source_ledger, diagnostics)
        selection.ordinary_departures = hook
        try:
            begin = time.perf_counter()
            levels, kept, audit = fixture_module.replay(c, selection.select_working_levels)
        finally:
            selection.ordinary_departures = original
        outcomes[name] = dict(
            levels=levels, selected=kept,
            audit=c["h"].rebase_bar_indices(audit, c["offset"]),
            diagnostics=list(diagnostics.values()), seconds=time.perf_counter() - begin)
        if name == "empty":
            assert outcomes[name]["audit"] == c["snap"]["selection_audit"]
        print(json.dumps(dict(stage=name, selected=len(kept), seconds=outcomes[name]["seconds"])),
              flush=True)
    control, treatment = outcomes["empty"], outcomes["all_observed_starts"]
    before, after = ({r["price"]: r for r in value["audit"]} for value in (control, treatment))
    old_kept, new_kept = ({x.price for x in value["selected"]} for value in (control, treatment))
    changed = [
        dict(price=p, before_score=before[p]["strength_score"], after_score=after[p]["strength_score"],
             before_decision=before[p]["decision"], after_decision=after[p]["decision"],
             changed_fields=[k for k in sorted(before[p].keys() | after[p].keys())
                             if before[p].get(k) != after[p].get(k)],
             before=before[p], after=after[p])
        for p in before if before[p] != after[p]]
    old10 = [
        dict(id=p["id"], preferred_selected=p["preferred"]["reference_price"] in new_kept,
             disfavored_selected=p["disfavored"]["reference_price"] in new_kept)
        for p in prefs["preferences"] if p.get("exact_origin_learning_eligible")]
    shown = previous.native_display(c, treatment["selected"])
    snap = deepcopy(c["snap"])
    snap["selection_audit"] = treatment["audit"]
    snap["levels"] = c["h"].rebase_bar_indices([asdict(x) for x in shown], c["offset"])
    kept_ids = {(r["bsu_index"], r["price"]) for r in treatment["audit"] if r["decision"] == "kept"}
    shown_ids = {(r["bsu_index"], r["price"]) for r in snap["levels"]}
    observation = snap["historical_mirror_observation"]
    for group in (observation["eligibility"], observation["relation_refusals"],
                  snap["historical_mirror_relations"]):
        for row in group:
            key = (row.get("origin_index", row.get("index")),
                   row.get("quoted_price", row.get("price")))
            row["selected_in_working_snapshot"] = key in kept_ids
            row["returned_in_snapshot"] = key in shown_ids
    snap["bounded_reselection"] = dict(
        method="shadow_prefix_boundary_partition", full_discovery_rerun=False,
        PN_graph_recomputed=False, general_promotion_allowed=False,
        scanned_best_episode_start_dates=len(expected_starts))
    checks = dict(
        empty_ledger_reproduces_all598_audits=control["audit"] == c["snap"]["selection_audit"]
            and len(before) == len(after) == 598,
        empty_ledger_no_partition=not control["diagnostics"],
        all121_observed_best_starts_scanned=len(expected_starts) == len(ledger) == 121,
        raw_prices_and_origins_preserved={(p, r["bsu_index"]) for p, r in before.items()}
            == {(p, r["bsu_index"]) for p, r in after.items()},
        native_contact_roles_unchanged=all(a.structure == b.structure
            for a, b in zip(control["levels"], treatment["levels"])),
        native_hook_restored=selection.ordinary_departures is original,
        chosen_boundary_precedes_contact_and_has_independent_proof=all(
            d["boundary"]["origin_index"] < d["contact_index"]
            and d["boundary"]["known_index"] <= d["contact_index"]
            and d["contact_index"] not in d["boundary"]["proof_indices"]
            for d in treatment["diagnostics"]),
        partition_only_after_next_closed_bar=all(
            d["evaluated_through_index"] > d["contact_index"] for d in treatment["diagnostics"]),
        active_inputs_and_bound_sources_unchanged=all(
            hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in HASHES.items()))
    report = dict(
        schema="observed_episode_start_historical_boundary_shadow_replay_v1",
        counts=dict(raw=len(after), baseline_working=len(old_kept), working=len(new_kept),
                    displayed=len(shown), changed_audit_rows=len(changed),
                    changed_scores=sum(before[p]["strength_score"] != after[p]["strength_score"]
                                       for p in before),
                    scanned_best_start_dates=len(ledger),
                    partitioned_contact_prices=len({d["price"] for d in treatment["diagnostics"]})),
        selected_removed=sorted(old_kept - new_kept), selected_added=sorted(new_kept - old_kept),
        old10=old10, old10_pass=all(r["preferred_selected"] and not r["disfavored_selected"] for r in old10),
        changed=changed, applied_path_diagnostics=treatment["diagnostics"],
        reviewed_cases={str(p): dict(before=before[p], after=after[p])
                        for p in (83774.3, 95700.1, 85211.1, 90025., 100688.,
                                  104203.9, 107432.6, 117896.7, 68839.)},
        decision=dict(active_candidate_switch_allowed=False, production_promotion_allowed=False,
                      model_retrained=False, profit_evaluated=False,
                      reason="Structural prefix boundary experiment; full historical discovery/PN graph and "
                             "all possible non-best start dates not reconstructed. Selection changes require review."),
        seconds=dict(total=time.perf_counter() - start_time,
                     empty_replay=control["seconds"], treatment_replay=treatment["seconds"]),
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=HASHES)
    write(OUT / "result/snapshot.json", snap)
    write(OUT / "result/audit_global.json", treatment["audit"])
    write(OUT / "result/working_selection.json", dict(
        as_of_ms=snap["as_of_ms"],
        selection=sorted([r for r in treatment["audit"] if r["decision"] == "kept"],
                         key=lambda r: r["price"]),
        selection_count=len(new_kept), production_promoted=False))
    (OUT / "ordinary_departures_in_process.py").write_text(hooks["all_observed_starts"], encoding="utf-8")
    write(OUT / "report.json", report)
    print(json.dumps(dict(checks=len(checks), all_checks_passed=report["all_checks_passed"],
                          counts=report["counts"], removed=report["selected_removed"],
                          added=report["selected_added"], old10_pass=report["old10_pass"])), flush=True)
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
