"""Bounded native reselection for the ordinary-breakout continuation hypothesis."""
from copy import deepcopy
from dataclasses import asdict
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import time
from register_reply import OUT, T, ROOT, BASE, read, sha, rel

sys.dont_write_bytecode = True
PREFS = OUT / "source_preferences_v27.json"
HASHES = {}


def bind(path):
    HASHES[rel(path)] = sha(path)
    return path


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    bind(Path(__file__))
    fixture = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                     "_continuation_native_fixture")
    old_replay = module(T / "directional_reaction_resume_20261020/causal_replay/run_replay.py",
                        "_continuation_display_helpers")
    old_replay.BASE = BASE
    source = inspect.getsource(fixture.fixture)
    needle = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle) == 1
    namespace = dict(fixture.__dict__, BASE=BASE, PREFS_PATH=PREFS)
    exec(compile(source.replace(needle, "PREFS_PATH"), "<current_continuation_fixture>", "exec"), namespace)
    c = namespace["fixture"](BASE / "candidate")
    HASHES.update(c["bindings"])
    for path in (BASE / "candidate").rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            bind(path)
    helper = module(OUT / "geometry/proposal.py", "_ordinary_continuation_proposal")
    selection = c["selection"]
    original = selection.stopping_contexts
    outcomes = {}
    for mode in ("baseline", "continuation"):
        diagnostics = []

        def wrapper(bars, price, events, p, runs=(), *, origin_index=None):
            contexts = original(bars, price, events, p, runs, origin_index=origin_index)
            if mode == "baseline":
                return contexts
            changed, records = helper.separate_continuation_tail_contexts(bars, price, events, contexts)
            diagnostics.extend(dict(price=price, **r) for r in records)
            return changed

        selection.stopping_contexts = wrapper
        started = time.perf_counter()
        try:
            levels, selected, audit = fixture.replay(c, selection.select_working_levels)
        finally:
            selection.stopping_contexts = original
        outcomes[mode] = dict(
            levels=levels, selected=selected, audit=c["h"].rebase_bar_indices(audit, c["offset"]),
            diagnostics=diagnostics, seconds=time.perf_counter() - started)
        if mode == "baseline":
            assert outcomes[mode]["audit"] == c["snap"]["selection_audit"]
        print(json.dumps(dict(mode=mode, selected=len(selected), seconds=outcomes[mode]["seconds"])),
              flush=True)
    control, trial = outcomes["baseline"], outcomes["continuation"]
    before, after = ({a["price"]: a for a in r["audit"]} for r in (control, trial))
    old_kept, new_kept = ({x.price for x in r["selected"]} for r in (control, trial))
    prefs = read(PREFS)
    pairs = [dict(id=p["id"], preferred_selected=p["preferred"]["reference_price"] in new_kept,
                  disfavored_selected=p["disfavored"]["reference_price"] in new_kept)
             for p in prefs["preferences"] if p.get("exact_origin_learning_eligible")]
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
        method="ordinary_breakout_continuation_tail_context",
        all_raw598_reselected=True, full_discovery_rerun=False, PN_graph_recomputed=False,
        production_promoted=False)
    changes = [dict(
        price=p, before_score=before[p]["strength_score"], after_score=after[p]["strength_score"],
        before_decision=before[p]["decision"], after_decision=after[p]["decision"],
        before=before[p], after=after[p]) for p in before if before[p] != after[p]]
    checks = dict(
        baseline_all598_audits_reproduced=control["audit"] == c["snap"]["selection_audit"]
            and len(before) == len(after) == 598,
        raw_prices_and_origins_preserved={(p, a["bsu_index"]) for p, a in before.items()}
            == {(p, a["bsu_index"]) for p, a in after.items()},
        native_profiles_and_geometric_contact_roles_unchanged=all(
            a.structure == b.structure for a, b in zip(control["levels"], trial["levels"])),
        native_function_restored=selection.stopping_contexts is original,
        active_inputs_unmodified=all(sha(ROOT / p) == h for p, h in HASHES.items()))
    report = dict(
        schema="ordinary_breakout_continuation_tail_native_reselection_v1",
        counts=dict(raw=len(after), baseline_working=len(old_kept), working=len(new_kept),
                    displayed=len(shown), changed_audit_rows=len(changes),
                    changed_scores=sum(before[p]["strength_score"] != after[p]["strength_score"]
                                       for p in before)),
        selected_removed=sorted(old_kept - new_kept), selected_added=sorted(new_kept - old_kept),
        old10=pairs, old10_pass=all(p["preferred_selected"] and not p["disfavored_selected"] for p in pairs),
        changes=changes, context_diagnostics_local_indices=trial["diagnostics"],
        context_diagnostics_offset=c["offset"],
        reviewed_cases={str(p): dict(before=before[p], after=after[p])
                        for p in (68839., 95700.1, 83774.3, 81787., 107432.6,
                                  117896.7, 85211.1, 90025., 100688., 104203.9, 97963.2)},
        limitations=dict(full_discovery_recomputed=False, all_assets_retested=False,
                         profit_evaluated=False, model_retrained=False),
        promotion=dict(production_allowed=False, research_activation_requires_separate_review=True),
        seconds={k: v["seconds"] for k, v in outcomes.items()},
        checks=checks, all_checks_passed=all(checks.values()), source_hashes=HASHES)
    write(OUT / "result/snapshot.json", snap)
    write(OUT / "result/audit_global.json", trial["audit"])
    write(OUT / "result/working_selection.json", dict(
        as_of_ms=snap["as_of_ms"],
        selection=sorted([a for a in trial["audit"] if a["decision"] == "kept"], key=lambda a: a["price"]),
        selection_count=len(new_kept), production_promoted=False))
    write(OUT / "replay_report.json", report)
    print(json.dumps(dict(checks=checks, counts=report["counts"],
                          removed=report["selected_removed"], added=report["selected_added"],
                          old10_pass=report["old10_pass"])), flush=True)
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
