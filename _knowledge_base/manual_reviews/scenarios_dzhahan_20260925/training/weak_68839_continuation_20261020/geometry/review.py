"""Bounded saved-geometry audit and pure-context hypothesis controls."""
import ast
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys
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


def module(name, path, package=False):
    spec = importlib.util.spec_from_file_location(name, bind(path),
        **({"submodule_search_locations": [str(path.parent)]} if package else {}))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def global_events(profile):
    result = []
    for event in profile["structure"].get("events", []):
        copy = deepcopy(event)
        for field in ("index", "known_index", "reaction_confirmed_index"):
            if type(copy.get(field)) is int:
                copy[field] += 152
        copy["indices"] = [i + 152 for i in event.get("indices", [event["index"]])]
        result.append(copy)
    return result


def main():
    bind(Path(__file__))
    answer = read(OUT.parent / "author_reply.json")
    prefs = read(OUT.parent / "source_preferences_v27.json")
    snap = read(BASE / "result/snapshot.json")
    raw = read(BASE / "result/preselection.json")
    rows = [b for b in read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")["bars"]
            if b["open_time_ms"] + DAY <= snap["as_of_ms"]]
    records = {r["price"]: r for r in snap["selection_audit"]}
    profiles = {r["price"]: r for r in raw}
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014"),
                   str(T / "level_causal_lineage_20261014")]
    package = "_weak68839_geometry"
    module(package, BASE / "candidate/__init__.py", True)
    selection = importlib.import_module(package + ".engine.level_selection")
    history = importlib.import_module(package + ".engine.level_history")
    pn = importlib.import_module(package + ".pn")
    helper = module("_continuation_context_proposal", OUT / "proposal.py")
    source_files = ["engine/level_selection.py", "engine/level_discovery.py",
                    "engine/level_evidence_strength.py", "engine/level_structure.py",
                    "engine/level_history.py",
                    "author_scale.py", "pn.py"]
    for relative in source_files:
        bind(BASE / "candidate" / relative)
    for relative in ("knowledge_bot/scenario_author_atr.py", "knowledge_bot/paranormal_scale.py",
                     "knowledge_bot/scenario_author_piercing.py", "knowledge_bot/detector_prototype.py"):
        bind(ROOT / relative)
    july_answer = read(T / "post_PN_continuation_20261020/author_reply.json")
    sep_answer = read(T / "foreign_contact_scope_20261014/author_instruction.json")
    historical_answer = read(T / "btc_historical_confirmations_20261013/author_instruction.json")
    code = (BASE / "candidate/engine/level_discovery.py").read_text(encoding="utf-8-sig")
    values = {name: float(value) for name, value in re.findall(r"^\s+(working_\w+):\s*(?:int|float)\s*=\s*([0-9.]+)", code, re.M)}
    params = SimpleNamespace(**{k: int(v) if k in (
        "working_stop_lookback", "working_hold_max_gap", "working_formation_chop_bars",
        "working_reaction_bars", "working_reaction_start_bars") else v for k, v in values.items()})
    bars = [SimpleNamespace(open_time=b["open_time_ms"],
            **{k: b[k] for k in ("open", "high", "low", "close")}) for b in rows]
    observations = []
    for index in [474, 492, 664, 665, 666, 667, 668]:
        p = pn.paranormal_observation(rows[:index + 1], index, interval_ms=DAY)
        b, atr = rows[index], p["scale"]["value"]
        observations.append(dict(global_index=index, local_index=index - 152,
            date_UTC=b["open_time"], **{k: b[k] for k in ("open", "high", "low", "close")},
            prior_author_ATR=atr, range_ATR=(b["high"] - b["low"]) / atr,
            body_ATR=abs(b["close"] - b["open"]) / atr, numeric_PN=p["confirmed"],
            ATR_known_at_ms=b["open_time_ms"], complete_OHLC_known_at_ms=b["open_time_ms"] + DAY,
            prior_scale_evidence=p["scale"]))
    controls = {}
    before_inputs = {}
    for price, index, kind in [(68839., 667, "L"), (95700.1, 197, "L"),
                               (107432.6, 258, "L"), (117896.7, 331, "H"), (81787., 567, "H")]:
        record, profile = records[price], profiles[price]
        events = global_events(profile)
        contexts = {(c["index"], c["kind"]): {k: deepcopy(v) for k, v in c.items() if k not in ("index", "kind")}
                    for c in record["stopping_contacts"]}
        before = deepcopy((events, contexts))
        changed, diagnostics = helper.separate_continuation_tail_contexts(bars, price, events, contexts)
        before_inputs[price] = before == (events, contexts)
        prior_roles = [e for e in events if index - 1 in e["indices"]]
        controls[str(price)] = dict(
            origin_index=record["bsu_index"], contact_index=index, kind=kind,
            contact_bar=rows[index], previous_bar=rows[index - 1],
            descriptive_predicate=helper.body_cross_continuation(rows, index, kind, price),
            before_context=contexts[index, kind], after_context=changed[index, kind],
            prior_bar_native_roles=prior_roles,
            diagnostics_for_contact=[d for d in diagnostics if d["contact_index"] == index and d["kind"] == kind],
            baseline_episode=[e for e in record["reaction_episodes"] if e["best"]["index"] == index],
            origin_evidence=record["origin_evidence"],
            inflection_known_later_not_backdated=profile.get("inflection_check"),
            baseline_selected=record["decision"] == "kept")
    target = records[68839.]
    event = next(e for e in global_events(profiles[68839.]) if e["index"] == 667 and e["kind"] == "L")
    atr = event["atr"]
    contexts = {(c["index"], c["kind"]): {k: deepcopy(v) for k, v in c.items() if k not in ("index", "kind")}
                for c in target["stopping_contacts"]}
    reproduced = selection.ordinary_departures(bars, 68839., global_events(profiles[68839.]), params, contexts=contexts)
    closed_events = [e for e in global_events(profiles[68839.]) if e["known_index"] <= 667]
    first_close = selection.ordinary_departures(bars[:668], 68839., closed_events, params, contexts=contexts)
    decomposition = dict(
        prior_author_ATR=atr, level_to_low_underreach_points=rows[667]["low"] - 68839.,
        level_to_low_underreach_ATR=(rows[667]["low"] - 68839.) / atr,
        low_to_open_tail_points=rows[667]["open"] - rows[667]["low"],
        low_to_open_tail_ATR=(rows[667]["open"] - rows[667]["low"]) / atr,
        open_to_close_body_points=rows[667]["close"] - rows[667]["open"],
        open_to_close_body_ATR=(rows[667]["close"] - rows[667]["open"]) / atr,
        level_to_close_ATR=(rows[667]["close"] - 68839.) / atr,
        prior_three_close_arrival_ATR=(rows[664]["close"] - rows[666]["close"]) / atr,
        initial_close_path_efficiency=1.0, capped_quality=target["reaction_episodes"][0]["best"]["quality"],
        best_known_index=667, best_known_after_close_ms=rows[667]["open_time_ms"] + DAY,
        body_strength_bonus=target["origin_evidence"]["body_strength_score"],
        body_bonus_formula="2.5 * body_ATR / (body_ATR + 1.5)",
        native_arrival_strength_bonus=target["origin_evidence"]["arrival_strength_score"],
        full_native_episode_reproduced=reproduced,
        episode_already_present_on_contact_closed_prefix=first_close)
    hits = []
    for record in snap["selection_audit"]:
        events = global_events(profiles[record["price"]])
        for episode in record["reaction_episodes"]:
            best, price = episode["best"], record["price"]
            index, kind = best["index"], best["kind"]
            if not helper.body_cross_continuation(rows, index, kind, price):
                continue
            own_return = [e for e in events if e["role"] == "false_breakout_two_bar"
                and e["kind"] == kind and e["known_index"] == index - 1
                and e["indices"][-1] == index - 1 and "origin_price" not in e]
            hits.append(dict(price=price, origin_index=record["bsu_index"], contact_index=index, kind=kind,
                contact_date_UTC=rows[index]["open_time"], selected=record["decision"] == "kept",
                basis=best["stopping_context"]["basis"], quality=best["quality"],
                best_known_index=best["known_index"], prior_own_LP2_return=own_return))
    # Small symmetric contract controls; values are artificial, never market seeds.
    synthetic_bars = [dict(open=101., close=99., high=102., low=98.),
                      dict(open=99., close=101., high=102., low=98.),
                      dict(open=101., close=104., high=105., low=100.5)]
    synthetic_event = dict(index=2, indices=[2], known_index=2, kind="L",
                           confirms_level=True, entry_context_only=False, role="near_touch")
    synthetic_context = {(2, "L"): dict(basis="rejection_tail", known_index=2, tail_atr=.3)}
    own_lp = dict(index=0, indices=[0, 1], known_index=1, kind="L",
                  role="false_breakout_two_bar", entry_context_only=True)
    run = lambda es, cs=synthetic_context, bs=synthetic_bars: helper.separate_continuation_tail_contexts(bs, 100., es, cs)
    long_result, _ = run([synthetic_event])
    mirror_bars = [dict(open=200.-b["open"], close=200.-b["close"],
                       high=200.-b["low"], low=200.-b["high"]) for b in synthetic_bars]
    short_result, _ = helper.separate_continuation_tail_contexts(mirror_bars, 100.,
        [{**synthetic_event, "kind": "H"}], {(2, "H"): synthetic_context[2, "L"]})
    source_path = bind(ROOT / "knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md")
    selection_code = (BASE / "candidate/engine/level_selection.py").read_text(encoding="utf-8-sig")
    evidence_code = (BASE / "candidate/engine/level_evidence_strength.py").read_text(encoding="utf-8-sig")
    source_locations = []
    for filename, text, names in [
        ("engine/level_selection.py", selection_code, {"stopping_contexts", "ordinary_departures"}),
        ("engine/level_evidence_strength.py", evidence_code, {"body_strength_evidence", "origin_evidence"})]:
        for node in ast.parse(text).body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                source_locations.append(dict(path=(BASE / "candidate" / filename).relative_to(ROOT).as_posix(),
                                             function=node.name, line_start=node.lineno, line_end=node.end_lineno))
    checks = {
        "source_reply_exact68839_and_continuation": answer["interpretation"]["reviewed_price"] == 68839. and answer["interpretation"]["working_selection"] is False,
        "closed_market701": len(rows) == 701,
        "unchanged_baseline598_and25": len(raw) == len(records) == 598 and sum(r["decision"] == "kept" for r in records.values()) == 25,
        "Aug17to21_closes_rise": all(rows[i]["close"] > rows[i-1]["close"] for i in range(665, 669)),
        "Aug19_prior_body_crosses68839": rows[666]["open"] < 68839. < rows[666]["close"],
        "Aug20_underreaches_not_pierces68839": rows[667]["low"] > 68839.,
        "Aug20_prior_author_ATR_matches_saved_contact": math.isclose(atr, observations[-2]["prior_author_ATR"], abs_tol=1e-12),
        "Aug20_numeric_PN_without_using_it_as_gate": observations[-2]["numeric_PN"] is True,
        "Feb8_origin_numeric_nonPN": observations[0]["numeric_PN"] is False,
        "all_scales_exclude_subject_and_future": all(o["prior_scale_evidence"]["subject_bar_excluded"] and max(o["prior_scale_evidence"]["source_close_times_ms"]) <= o["ATR_known_at_ms"] for o in observations),
        "full_native_target_episode_reproduced": reproduced == target["reaction_episodes"],
        "same_capped_episode_already_at_contact_close": first_close == target["reaction_episodes"],
        "initial_gain_identity": math.isclose(sum(decomposition[k] for k in ("level_to_low_underreach_ATR", "low_to_open_tail_ATR", "open_to_close_body_ATR")), decomposition["level_to_close_ATR"], abs_tol=1e-12),
        "body_bonus_matches_existing_formula": math.isclose(2.5*decomposition["open_to_close_body_ATR"]/(decomposition["open_to_close_body_ATR"]+1.5), decomposition["body_strength_bonus"], abs_tol=1e-12),
        "native_arrival_bonus_already_zero": decomposition["native_arrival_strength_bonus"] == 0.,
        "raw_predicate41of359_and_three_selected": len(hits) == 41 and sum(h["selected"] for h in hits) == 3,
        "raw_predicate_known_positive81787_counterexample": any(h["price"] == 81787. and h["selected"] and h["prior_own_LP2_return"] for h in hits),
        "nine_own_LP2_returns_distinguished": sum(bool(h["prior_own_LP2_return"]) for h in hits) == 9,
        "target_hypothesis_changes_only_basis_and_explanation": controls["68839.0"]["after_context"] == {
            **controls["68839.0"]["before_context"], "basis": None,
            "continuation_context": dict(reason="ordinary_body_breakout_then_continuation",
                prior_index=666, known_index=667, removed_basis="rejection_tail")},
        "nested_explanation_indices_rebase": history.rebase_bar_indices(
            {"continuation_context": long_result[2, "L"]["continuation_context"]}, 152
        )["continuation_context"] == dict(reason="ordinary_body_breakout_then_continuation",
            prior_index=153, known_index=154, removed_basis="rejection_tail"),
        "May7_context_matches_hypothesis": controls["95700.1"]["after_context"]["basis"] is None,
        "July7_and_Sep18_contexts_preserved": all(controls[str(p)]["before_context"] == controls[str(p)]["after_context"] for p in (107432.6, 117896.7)),
        "81787_incoming_stop_preserved": controls["81787.0"]["after_context"] == controls["81787.0"]["before_context"],
        "all_input_objects_immutable": all(before_inputs.values()),
        "helper_HL_symmetry": long_result[2, "L"]["basis"] is None and short_result[2, "H"]["basis"] is None,
        "own_LP2_protects_even_rejection_tail": run([synthetic_event, own_lp])[0] == synthetic_context,
        "future_own_LP_cannot_supply_current_protection": run([synthetic_event, {**own_lp, "known_index": 3}])[0][2, "L"]["basis"] is None,
        "foreign_LP_not_misread_as_own": run([synthetic_event, {**own_lp, "origin_price": 110.}])[0][2, "L"]["basis"] is None,
        "missing_own_entry_clock_preserves_unresolved_context": run([synthetic_event, {**own_lp, "known_index": None}])[0] == synthetic_context,
        "clean_hold_and_incoming_stop_untouched": all(run([synthetic_event], {(2, "L"): {**synthetic_context[2, "L"], "basis": basis}})[0][2, "L"]["basis"] == basis for basis in ("clean_hold", "incoming_stop")),
        "future_contact_not_reclassified_as_current": run([{**synthetic_event, "known_index": 3}])[0] == synthetic_context,
        "all_bound_sources_unchanged": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p,h in HASHES.items()),
    }
    result = dict(schema="68839_continuation_geometry_and_context_hypothesis_v1",
        scope=dict(active_BASE=BASE.relative_to(ROOT).as_posix(), local_offset=152,
                   PN_graph_or_discovery_rerun=False, selector598_rerun=False,
                   native_target_ordinary_departures_only_reproduced=True,
                   pure_context_hypothesis_only=True, candidate_runtime_state_modified=False),
        exact_author_reply=answer["verbatim"], observations=observations,
        target=dict(price=68839., raw_origin=profiles[68839.], saved_record=target,
                    displacement_decomposition=decomposition),
        mechanism_findings=[
            "stopping_contexts assigns rejection_tail whenever tail>=existing0.2ATR unless clean_hold/chop logic takes priority; incoming direction is required only by the separate incoming_stop branch.",
            "Aug20 tail0.47358ATR passes that branch although three-close arrival is-5.29406ATR. The current ordinary contact is a36-point underreach, not a false breakout of68839.",
            "ordinary_departures starts its close path at the level quote. On the contact's own close,4.57422ATR displacement with efficiency1 already reaches the quality4 cap; later larger movement cannot replace an equal capped best.",
            "origin_evidence already sets negative arrival strength to zero, but it still adds the entire4.06099ATR continuation body's1.82566 weight because an ordinary reaction episode exists.",
            "The Feb8/Feb26 mirror is admitted independently of Aug20 and is not erased by this hypothesis. The raw contact, foundation proof and PN class remain separate from working reaction strength.",
            "Raw previous-body-cross/current-continuation geometry alone also matches author-positive81787/May12. Its previous bar is the known return of an own LP2; that is materially different from an ordinary directional breakout.",
            "The saved interaction-chopping count measures its configured body/wick run definitions, not every visual crossing. Its fraction is not evidence against the author's frequently-chopped assessment; mixed body/wick sequences may be omitted. This proposal does not alter that detector.",
        ],
        chopping_counter_scope=dict(saved_interaction_chopping=target["interaction_chopping"],
            exhaustive_visual_chopping_claimed=False, mixed_body_wick_coverage_not_established=True,
            detector_modified=False, separate_followup_only=True),
        source_functions=source_locations,
        primary_source=dict(path=source_path.relative_to(ROOT).as_posix(), line_start=593, line_end=637,
            meaning="A meaningful turn stops an incoming movement; not every small interruption is a trend reversal.",
            limitation="Does not define this exact two-body predicate, a universal tail ban, or a PN requirement."),
        controls=controls,
        author_control_scope=dict(July7_confirmation_preserved=historical_answer["exact_text"],
            July7_stop_claim_rejected_later=july_answer["verbatim"],
            Sep18_ordinary_foreign_LP_confirmation=sep_answer["exact_user_answer"],
            positive81787_preferences=[p for p in prefs["preferences"] if p["preferred"]["reference_price"] == 81787.]),
        all_saved_episode_predicate_scan=dict(total_episodes=359, raw_geometry_matches=len(hits),
            matching_records=len({h["price"] for h in hits}), selected_matches=sum(h["selected"] for h in hits),
            own_LP2_return_matches=sum(bool(h["prior_own_LP2_return"]) for h in hits), rows=hits,
            no_score_or_selection_counterfactual_claimed=True),
        hypothesis=dict(path=(OUT / "proposal.py").relative_to(ROOT).as_posix(),
            contract="Remove only copied rejection_tail basis on the two-body continuation predicate if no causal own entry context covers the previous bar.",
            no_new_numeric_threshold=True, PN_not_required=True, no_arrival_veto=True,
            no_foreign_role_mask=True, raw_contact_and_foundation_untouched=True,
            clean_hold_and_incoming_stop_preserved=True,
            interpretation_not_verbatim_author_algorithm=True,
            next_required_validation="Root must recalculate episodes, origin evidence and all598 decisions, then test v27 and old controls. This report does not approve promotion."),
        approved_for_active_candidate=False, checks=checks,
        all_checks_passed=all(checks.values()), source_hashes=HASHES)
    (OUT / "review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=result["all_checks_passed"], checks=len(checks), bindings=len(HASHES))))
    if not result["all_checks_passed"]:
        raise SystemExit([k for k,v in checks.items() if not v])


if __name__ == "__main__":
    main()
