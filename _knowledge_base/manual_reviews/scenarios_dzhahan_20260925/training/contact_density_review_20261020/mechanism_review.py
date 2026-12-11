"""One bounded BASE598 replay of the archived held-boundary comparison alone.

No full discovery or PN graph; no foreign-role strength adjustment. Only this
stage's proposal outputs and this report are written.
"""
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "author_90025_review_20261019"
OLD = T / "confirmed_limit_strength_20261019"
BINDINGS = {}


def bind(path):
    path = path.resolve()
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def ast_function(path, name):
    node = next(x for x in ast.parse(path.read_text(encoding="utf-8")).body
                if isinstance(x, ast.FunctionDef) and x.name == name)
    return ast.dump(node, include_attributes=False)


def main():
    bind(Path(__file__))
    helper_path = OUT / "proposal/held_boundary_priority.py"
    helper = module("_held_boundary_only", helper_path)
    archived_helper = bind(OLD / "proposal/isolated_reaction_strength.py")
    harness = module("_existing_frozen_fixture", OLD / "mechanism_experiment.py")
    c = harness.fixture()
    BINDINGS.update(c["bindings"])
    # All source modules in the frozen BASE are bound; no live AGENTS/state.
    for path in sorted((BASE / "candidate").rglob("*.py")):
        bind(path)
    preferences = read(T / "revoke_btc_spacing_20261020/source_preferences_v19.json")
    read(OLD / "author_reply.json")
    for optional in ["author_reply.json", "source_preferences_v20.json", "author_alignment.json"]:
        path = OUT / optional
        if path.exists():
            read(path)

    oldlevels, oldselected, oldaudit = harness.replay(c, c["selection"].select_working_levels)
    baseline_global = c["h"].rebase_bar_indices(oldaudit, c["offset"])
    assert baseline_global == c["snap"]["selection_audit"], "BASE replay must exactly match saved598 audit"
    captured = {}

    def held_spacing(eligible, records, profiles, p, bars, scores):
        # This is the only substituted call. No strength adjustment is installed.
        edges = helper.holding_preference_edges(eligible, records, profiles, p, bars)
        captured.update(edges=deepcopy(edges), eligible=deepcopy(eligible),
                        records=deepcopy(records), profiles=deepcopy(profiles), scores=deepcopy(scores))
        return helper.spacing_with_holding_preference(
            eligible, p.min_level_distance_fraction, scores,
            edges=edges, original=c["selection"].enforce_minimum_spacing)

    selection_source = (BASE / "candidate/engine/level_selection.py").read_text(encoding="utf-8")
    needle = "    selected,spacing=enforce_minimum_spacing(eligible,p.min_level_distance_fraction,scores)"
    assert selection_source.count(needle) == 1
    proposed = selection_source.replace(needle, "    selected,spacing=held_spacing(eligible,records,profiles,p,bars,scores)")
    namespace = dict(c["selection"].__dict__, held_spacing=held_spacing)
    exec(compile(proposed, "<held_boundary_only_saved_profile_replay>", "exec"), namespace)
    levels, selected, audit = harness.replay(c, namespace["select_working_levels"])
    before, after = ({x["price"]: x for x in rows} for rows in [oldaudit, audit])
    previous, current = ({x.price for x in rows} for rows in [oldselected, selected])
    global_audit = c["h"].rebase_bar_indices(audit, c["offset"])
    edges_global = c["h"].rebase_bar_indices(captured["edges"], c["offset"])
    old10 = []
    for pref in c["prefs"]["preferences"]:
        if not pref.get("exact_origin_learning_eligible"):
            continue
        preferred, other = pref["preferred"]["reference_price"], pref["disfavored"]["reference_price"]
        old10.append({
            "id": pref["id"], "preferred": preferred, "other": other,
            "baseline_pass": preferred in previous and other not in previous,
            "proposal_pass": preferred in current and other not in current,
            "exact_two_audit_rows_unchanged": before.get(preferred) == after.get(preferred) and before.get(other) == after.get(other),
        })
    observations = {
        str(price): {
            "raw_exists": price in after,
            "before_selected": price in previous, "after_selected": price in current,
            "before_score": before[price]["strength_score"], "after_score": after[price]["strength_score"],
            "before_decision": before[price]["decision"], "after_decision": after[price]["decision"],
            "before_reasons": before[price]["reasons"], "after_reasons": after[price]["reasons"],
        }
        for price in [85211.1, 86099.0, 83774.3, 84244.0, 83755.3, 90025.0,
                      95700.1, 104203.9, 100688.0, 97963.2, 125849.7, 117896.7, 59081.4]
    }
    target_profile = captured["profiles"][85211.1]
    target_record = captured["records"][85211.1]
    alternative_profile = captured["profiles"][86099.0]
    alternative_record = captured["records"][86099.0]
    own_pair = [x for x in captured["eligible"] if x.price in (85211.1, 86099.0)]
    pair_edges = helper.holding_preference_edges(own_pair, captured["records"], captured["profiles"], c["params"], c["bars"])
    reverse_edges = helper.holding_preference_edges(list(reversed(own_pair)), captured["records"], captured["profiles"], c["params"], c["bars"])
    guards = {}
    for name in ["original_foundation_valid", "confirmed_PN_research_route"]:
        changed_records = deepcopy(captured["records"])
        changed_records[86099.0]["origin_evidence"][name] = True
        guards[name] = not helper.holding_preference_edges(own_pair, changed_records, captured["profiles"], c["params"], c["bars"])
    changed_records = deepcopy(captured["records"])
    changed_records[85211.1]["independent_held_limit_basis"]["known_index"] = len(c["bars"])
    guards["future_held_proof"] = not helper.holding_preference_edges(own_pair, changed_records, captured["profiles"], c["params"], c["bars"])
    changed_profiles = deepcopy(captured["profiles"])
    changed_profiles[85211.1]["channels"] = []
    guards["missing_channel"] = not helper.holding_preference_edges(own_pair, captured["records"], changed_profiles, c["params"], c["bars"])

    checks = {
        "baseline598_exact_saved_replay": len(audit) == len(oldaudit) == len(c["rows"]) == 598 and baseline_global == c["snap"]["selection_audit"],
        "archived_comparison_functions_unchanged": all(ast_function(helper_path, n) == ast_function(archived_helper, n) for n in ["holding_preference_edges", "spacing_with_holding_preference"]),
        "exactly_one_spacing_call_substituted": proposed.count("held_spacing(eligible,records,profiles,p,bars,scores)") == 1 and "adjust(bars,level,profile,details,p)" not in proposed,
        "all598_scores_unchanged": all(before[p]["strength_score"] == after[p]["strength_score"] for p in before),
        "all598_origin_evidence_and_reactions_unchanged": all(before[p]["origin_evidence"] == after[p]["origin_evidence"] and before[p]["reaction_episodes"] == after[p]["reaction_episodes"] for p in before),
        "all598_native_profiles_and_roles_unchanged": all(a.structure == b.structure for a, b in zip(oldlevels, levels)),
        "all598_raw_identities_unchanged": [(x.price, x.bsu_index) for x in oldlevels] == [(x.price, x.bsu_index) for x in levels],
        "old10_constraints_preserved": len(old10) == 10 and all(p["baseline_pass"] and p["proposal_pass"] for p in old10),
        "manual90025_preserved": 90025.0 in current,
        "Apr5_and_Dec1_working_negatives_preserved": 84244.0 not in current and 83755.3 not in current,
        "optionalMay15_preserved": 104203.9 in current,
        "confirmed85211_comparison_fulfilled_at_current_cutoff": 85211.1 in current and 86099.0 not in current,
        "existing_spacing_unchanged": c["params"].min_level_distance_fraction == .015,
        "no_revoked_BTC_floor": preferences["author_asset_spacing_rules"] == [],
        "pair_order_independent": pair_edges == reverse_edges,
        "independent_foundation_and_future_guards": all(guards.values()),
        "inputs_still_match_bound_hashes": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in BINDINGS.items()),
    }
    outputs = {
        "held_only_audit_global.json": global_audit,
        "held_only_selected.json": [
            {"price": level.price, "bsu_index": level.bsu_index + c["offset"],
             "bsu_time": level.bsu_time, "kind": level.structure.get("kind")}
            for level in selected],
        "comparison_edges_global.json": edges_global,
    }
    for filename, value in outputs.items():
        path = OUT / "proposal" / filename
        write(path, value)
        bind(path)
    changed = [
        {"price": p, "before": c["h"].rebase_bar_indices(before[p], c["offset"]),
         "after": c["h"].rebase_bar_indices(after[p], c["offset"])}
        for p in before if before[p] != after[p]
    ]
    report = {
        "schema": "independent_held_boundary_only_saved_profile_replay_v1",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "scope": {
            "active_BASE": BASE.relative_to(ROOT).as_posix(), "raw_profiles": len(audit),
            "local_offset": c["offset"], "closed_bars": len(c["bars"]) + c["offset"],
            "known_at": "current closed cutoff only; no earliest discovery or endpoint-time protection claim",
            "full_PN_graph_rerun": False, "full_discovery_rerun": False,
            "foreign_LP_or_chop_strength_consumer_enabled": False,
            "strength_score_formula_changed": False, "new_numeric_threshold": False,
            "runtime_BASE_state_or_preferences_changed": False,
            "proposal_prices_are_not_detector_inputs": True,
            "author_manual85211_is_not_a_new_exact_BSU_assignment": True,
        },
        "counts": {"baseline_selected": len(previous), "proposal_selected": len(current),
                   "edges": len(captured["edges"]), "changed_audit_rows": len(changed),
                   "changed_scores": sum(before[p]["strength_score"] != after[p]["strength_score"] for p in before)},
        "selected_added": sorted(current - previous), "selected_removed": sorted(previous - current),
        "old10": old10, "supervision_observations": observations,
        "comparison_edges_global": edges_global, "changed_audit_rows": changed,
        "85211_evidence_global": c["h"].rebase_bar_indices({
            "origin_evidence": target_record["origin_evidence"],
            "independent_held_limit_basis": target_record["independent_held_limit_basis"],
            "clean_limit_group": target_profile["clean_limit_group"], "channels": target_profile["channels"],
            "ordinary_events": [e for e in target_profile["events"] if e.get("confirms_level")],
        }, c["offset"]),
        "86099_evidence_global": c["h"].rebase_bar_indices({
            "origin_evidence": alternative_record["origin_evidence"],
            "reaction_episodes": alternative_record["reaction_episodes"],
            "channels": alternative_profile["channels"],
            "ordinary_events": [e for e in alternative_profile["events"] if e.get("confirms_level")],
        }, c["offset"]),
        "guard_controls": guards,
        "interpretation": [
            "This isolates one existing comparison mechanism, without the rejected18/23 foreign-role masks.",
            "An independently held channel boundary is compared with a nearby mirror-only foundation having exclusively later reaction episodes. This is a relative selection preference, not a global ban on two-contact mirrors.",
            "The historical author-named Feb/Mar/Apr85211 witnesses are not inputs here. The native proof is the existing Nov/Dec held boundary; the exact historical association is a separate source review.",
            "All current data is closed. This replay does not establish when the channel witness, candidate or comparison first became available in actual prefix discovery.",
            "Apr6 and95700 remain existing baseline working-label failures; this narrow comparison is not a complete strength correction.",
            "Source labels are used only after calculation to assess observations. None are passed to the helper.",
        ],
        "existing_unresolved_working_failures": [p for p in [83774.3, 95700.1] if p in current],
        "candidate_change_recommendation": "Isolated comparison is reviewable if the bounded technical and source checks pass; do not claim overall strength fixed or promote without root review.",
        "active_candidate_promoted": False, "approved_for_production": False,
        "source_hashes": BINDINGS,
    }
    write(OUT / "mechanism_review.json", report)
    print(json.dumps({
        "all_checks_passed": report["all_checks_passed"], "checks": len(checks), "counts": report["counts"],
        "added": report["selected_added"], "removed": report["selected_removed"],
        "failed_checks": [k for k, v in checks.items() if not v],
        "report_sha256": hashlib.sha256((OUT / "mechanism_review.json").read_bytes()).hexdigest(),
    }, ensure_ascii=False))
    assert report["all_checks_passed"], checks


if __name__ == "__main__":
    main()
