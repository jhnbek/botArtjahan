"""Scoring-only ablation of canonical own-price chop counts, same denominator."""
from copy import deepcopy
from dataclasses import asdict
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time
from prepare import OUT, ROOT, T, BASE, PREFS, read, sha, rel, write

HASHES = {}
sys.dont_write_bytecode = True


def bind(path):
    HASHES[rel(path)] = sha(path)
    return path


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def main():
    bind(Path(__file__))
    bind(OUT / "prepare.py")
    HASHES.update(read(OUT / "active_inputs_before.json"))
    fixture = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                     "_canonical_counter_fixture")
    old_replay = module(T / "directional_reaction_resume_20261020/causal_replay/run_replay.py",
                        "_canonical_counter_display")
    old_replay.BASE = BASE
    source = inspect.getsource(fixture.fixture)
    needle = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle) == 1
    namespace = dict(fixture.__dict__, BASE=BASE, PREFS_PATH=PREFS)
    exec(compile(source.replace(needle, "PREFS_PATH"), "<counter_fixture>", "exec"), namespace)
    c = namespace["fixture"](BASE / "candidate")
    HASHES.update(c["bindings"])
    helper = module(OUT / "chop_scope/counter_helper.py", "_canonical_count_helper")
    bind(T / "level_chop_context_20261014/chop_context.py")
    bind(ROOT / "knowledge_bot/scenario_author_piercing.py")
    ledger = read(bind(T / "december_reaction_resume_20261020/historical_contacts/observations.json"))
    historical = {r["native_identity"]["price"]: r["events"] for r in ledger["profiles"]}
    market = read(bind(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"))
    full = [b for b in market["bars"] if b["open_time_ms"] + 86400000 <= c["snap"]["as_of_ms"]]
    selection = c["selection"]
    original = selection.interaction_chopping
    outcomes = {}
    for mode in ("baseline", "local_projection", "full_own_window"):
        diagnostics = {}

        def wrapper(bars, price, events, atrs, p):
            previous = original(bars, price, events, atrs, p)
            if mode == "baseline":
                return previous
            params = selection.StructureParams(atr_period=p.atr_period)
            # Exactly the denominator already used by the native selector.
            interactions = {
                i for i, bar in enumerate(bars) if atrs[i]
                and bar.low <= price + params.chop_side_atr * atrs[i]
                and bar.high >= price - params.chop_side_atr * atrs[i]}
            assert len(interactions) == previous["interaction_count"]
            if mode == "local_projection":
                support = helper.canonical_chop_support(bars, price, events)
                canonical = set(support["crossing_indices"])
            else:
                support = helper.canonical_chop_support(
                    full, price, historical[price], start_index=c["offset"])
                canonical = {i - c["offset"] for i in support["crossing_indices"]}
            # Early bars without native ATR are outside the existing denominator.
            # Record those omissions; do not enlarge or clip that denominator.
            counted = canonical & interactions
            fraction = len(counted) / max(1, len(interactions))
            assert 0 <= fraction <= 1
            diagnostics[price] = dict(
                canonical_count=len(canonical), counted_count=len(counted),
                counted_indices=sorted(counted),
                outside_native_interaction_indices=sorted(canonical - interactions),
                old_fraction=previous["fraction"], new_fraction=fraction,
                old_crossing_count=previous["crossing_count"],
                native_interaction_count=len(interactions),
                own_event_scope=mode, raw_support=support,
                raw_support_global_indices=mode == "full_own_window")
            return dict(previous, crossing_count=len(counted), fraction=fraction)

        selection.interaction_chopping = wrapper
        start = time.perf_counter()
        try:
            levels, selected, audit = fixture.replay(c, selection.select_working_levels)
        finally:
            selection.interaction_chopping = original
        outcomes[mode] = dict(
            levels=levels, selected=selected,
            audit=c["h"].rebase_bar_indices(audit, c["offset"]),
            diagnostics=diagnostics, seconds=time.perf_counter() - start)
        if mode == "baseline":
            assert outcomes[mode]["audit"] == c["snap"]["selection_audit"]
        print(json.dumps(dict(mode=mode, working=len(selected),
                              seconds=outcomes[mode]["seconds"])), flush=True)
    control = outcomes["baseline"]
    before = {a["price"]: a for a in control["audit"]}
    old_kept = {x.price for x in control["selected"]}
    reports = {}
    for mode in ("local_projection", "full_own_window"):
        trial = outcomes[mode]
        after = {a["price"]: a for a in trial["audit"]}
        kept = {x.price for x in trial["selected"]}
        shown = old_replay.native_display(c, trial["selected"])
        snap = deepcopy(c["snap"])
        snap["selection_audit"] = trial["audit"]
        snap["levels"] = c["h"].rebase_bar_indices([asdict(x) for x in shown], c["offset"])
        kept_ids = {(a["bsu_index"], a["price"]) for a in trial["audit"] if a["decision"] == "kept"}
        shown_ids = {(a["bsu_index"], a["price"]) for a in snap["levels"]}
        observation = snap["historical_mirror_observation"]
        for group in (observation["eligibility"], observation["relation_refusals"],
                      snap["historical_mirror_relations"]):
            for row in group:
                identity = (row.get("origin_index", row.get("index")), row.get("quoted_price", row.get("price")))
                row["selected_in_working_snapshot"] = identity in kept_ids
                row["returned_in_snapshot"] = identity in shown_ids
        snap["bounded_reselection"] = dict(
            method="canonical_chop_penalty_only_" + mode, all_raw598_reselected=True,
            full_discovery_rerun=False, PN_graph_recomputed=False, production_promoted=False,
            denominator_and_stopping_runs_preserved=True,
            out_of_denominator_support_explicitly_omitted=True)
        old10 = [dict(
            id=p["id"], preferred_selected=p["preferred"]["reference_price"] in kept,
            disfavored_selected=p["disfavored"]["reference_price"] in kept)
            for p in read(PREFS)["preferences"] if p.get("exact_origin_learning_eligible")]
        checks = dict(
            baseline_all598_exact=True,
            all598_prices_and_origins_preserved=len(after) == 598 and {
                (p, a["bsu_index"]) for p, a in before.items()} == {
                (p, a["bsu_index"]) for p, a in after.items()},
            raw_profiles_and_geometric_roles_unchanged=all(
                a.structure == b.structure for a, b in zip(control["levels"], trial["levels"])),
            stopping_runs_unchanged=all(
                before[p]["interaction_chopping"]["runs"] == after[p]["interaction_chopping"]["runs"]
                for p in before),
            ordinary_reactions_and_foundation_evidence_unchanged=all(
                before[p]["reaction_episodes"] == after[p]["reaction_episodes"]
                and before[p]["origin_evidence"] == after[p]["origin_evidence"]
                and before[p]["stopping_contacts"] == after[p]["stopping_contacts"] for p in before),
            native_denominator_unchanged=all(
                before[p]["interaction_chopping"]["interaction_count"]
                == after[p]["interaction_chopping"]["interaction_count"] for p in before),
            all_counted_bars_in_declared_denominator=True,
            native_hook_restored=selection.interaction_chopping is original,
            active_files_unchanged=all(sha(ROOT / p) == h for p, h in HASHES.items()))
        report = dict(
            variant=mode, scope="Only current-window own-price chop penalty; not full-history strength.",
            all_checks_passed=all(checks.values()), checks=checks,
            counts=dict(raw=598, baseline_working=len(old_kept), working=len(kept),
                        displayed=len(shown), changed_scores=sum(
                            before[p]["strength_score"] != after[p]["strength_score"] for p in before),
                        profiles_with_out_of_denominator_support=sum(
                            bool(d["outside_native_interaction_indices"]) for d in trial["diagnostics"].values())),
            selected_removed=sorted(old_kept - kept), selected_added=sorted(kept - old_kept),
            old10=old10, old10_pass=all(x["preferred_selected"] and not x["disfavored_selected"] for x in old10),
            diagnostics_local_indices=trial["diagnostics"], offset=c["offset"],
            changed_scores=[dict(price=p, before=before[p]["strength_score"], after=after[p]["strength_score"])
                            for p in before if before[p]["strength_score"] != after[p]["strength_score"]],
            examples={str(p): dict(before=before[p], after=after[p]) for p in (
                83774.3, 68839., 95700.1, 81787., 117896.7, 85211.1, 90025., 97963.2,
                107432.6, 100688., 104203.9, 80092.3)},
            seconds=trial["seconds"], source_hashes=HASHES,
            production_promoted=False, research_promoted=False, model_retrained=False)
        write(OUT / mode / "snapshot.json", snap)
        write(OUT / mode / "working_selection.json", dict(
            as_of_ms=snap["as_of_ms"], selection_count=len(kept),
            selection=sorted([a for a in trial["audit"] if a["decision"] == "kept"], key=lambda a: a["price"]),
            production_promoted=False))
        write(OUT / mode / "report.json", report)
        reports[mode] = {k: report[k] for k in (
            "counts", "selected_removed", "selected_added", "old10_pass", "all_checks_passed")}
        print(json.dumps(dict(mode=mode, **reports[mode])), flush=True)
        assert report["all_checks_passed"]
    write(OUT / "replay_summary.json", dict(
        variants=reports, source_hashes=HASHES, checks=dict(all_variant_integrity_checks_pass=True),
        all_checks_passed=True, activation_allowed=False,
        note="Technical checks do not establish author acceptance or a general strength rule."))


if __name__ == "__main__":
    main()
