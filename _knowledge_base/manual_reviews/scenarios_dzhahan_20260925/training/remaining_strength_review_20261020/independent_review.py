"""Read-only bounded audit of saved chop-counter ablations; no selector/PN run."""
import ast
from copy import deepcopy
from dataclasses import fields
import hashlib
import importlib.util
import inspect
import json
from math import isclose
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent
BASE = T / "weak_68839_continuation_20261020"
HASHES = {}
CHECKS = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, bind(path))
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def check(name, value):
    CHECKS[name] = bool(value)


def main():
    bind(Path(__file__))
    summary = read(OUT / "replay_summary.json")
    claimed = dict(summary["source_hashes"])
    for p, expected in claimed.items():
        assert sha(ROOT / p) == expected, p
    HASHES.update(claimed)
    check("root_replay_input_hashes_match", True)
    prefs = read(BASE / "source_preferences_v27.json")
    fixture = module(T / "confirmed_limit_strength_20261019/mechanism_experiment.py",
                     "_independent_counter_fixture")
    source = inspect.getsource(fixture.fixture)
    needle = "T/'author_reaction_priority_20261016/source_preferences_v13.json'"
    assert source.count(needle) == 1
    namespace = dict(fixture.__dict__, BASE=BASE,
                     REVIEW_PREFS=BASE / "source_preferences_v27.json")
    exec(compile(source.replace(needle, "REVIEW_PREFS"), "<capture-only>", "exec"), namespace)
    # Native discovery is intercepted before discover_strong_levels. This only
    # captures structural parameters and the window; no selector or PN recompute.
    c = namespace["fixture"](BASE / "candidate")
    HASHES.update(c["bindings"])
    selection = c["selection"]
    helper = module(OUT / "chop_scope/counter_helper.py", "_independent_counter_helper")
    bars, offset, p = c["bars"], c["offset"], c["params"]
    atrs = selection.atr_series(bars, p.atr_period)
    params = selection.StructureParams(
        atr_period=p.atr_period, paranormal_lookback=p.paranormal_lookback,
        excluded_contacts=p.excluded_contacts,
        automatic_origin_exclusions=p.automatic_origin_exclusions,
        automatic_origin_events=p.automatic_origin_events,
        independent_confirmed_PN_origins=p.research_PN_lineage_origins)
    denominator_params = selection.StructureParams(atr_period=p.atr_period)
    attrs = {f.name for f in fields(c["d"].Level)}
    levels = [c["d"].Level(**{k: deepcopy(v) for k, v in row.items() if k in attrs})
              for row in c["rows"]]
    profiles, fallbacks = {}, []
    for level in levels:
        kind = "H" if abs(bars[level.bsu_index].high-level.price) <= abs(
            bars[level.bsu_index].low-level.price) else "L"
        profile = level.structure
        if not profile:
            fallbacks.append(level.price)
            profile = selection.level_profile(bars, level.price, level.bsu_index,
                                               kind, params, atrs)
        profiles[level.price] = profile
    by_level = {x.price: x for x in levels}
    base = {r["price"]: r for r in c["snap"]["selection_audit"]}
    initial_rows = deepcopy(c["rows"])
    ledger = read(T / "december_reaction_resume_20261020/historical_contacts/observations.json")
    historical = {r["native_identity"]["price"]: r["events"] for r in ledger["profiles"]}
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    full = [b for b in market["bars"] if b["open_time_ms"]+86400000 <= c["snap"]["as_of_ms"]]
    check("scope_598_profiles_701_closed_549_local_offset152",
          len(base) == len(levels) == len(historical) == 598
          and len(full) == 701 and len(bars) == 549 and offset == 152)
    check("full_and_local_same_closed_OHLC", all(
        b.open_time == f["open_time_ms"] and all(getattr(b, k) == f[k]
        for k in ("open", "high", "low", "close"))
        for b, f in zip(bars, full[offset:])))
    tree = ast.parse(bind(OUT / "replay.py").read_text(encoding="utf-8"))
    altered = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
               for target in n.targets if isinstance(target, ast.Attribute)
               and isinstance(target.value, ast.Name) and target.value.id == "selection"]
    check("replay_only_selection_attribute_assignment_is_interaction_hook",
          len(altered) == 2 and all(n.targets[0].attr == "interaction_chopping" for n in altered))
    wrapper = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "wrapper")
    changed_returns = [n.value for n in ast.walk(wrapper) if isinstance(n, ast.Return)
                       and isinstance(n.value, ast.Call)]
    check("hook_only_replaces_crossing_count_and_fraction",
          len(changed_returns) == 1 and isinstance(changed_returns[0].func, ast.Name)
          and changed_returns[0].func.id == "dict"
          and {x.arg for x in changed_returns[0].keywords} == {"crossing_count", "fraction"})

    def score(record, profile, level):
        quality = sorted((e["best"]["quality"] for e in record["reaction_episodes"]), reverse=True)
        total = (sum(quality[:2]) + .4*min(len(quality), 4)
                 + .35*min(profile.get("precise_contact_count", 0), 4)
                 + bool(profile.get("mirror_pair")) + bool(profile.get("clean_limit_group"))
                 + bool(profile.get("reinforced_round_origin"))
                 + 4*record["confirmed_inflection"] + .5*bool(profile.get("round_price_context"))
                 + bool(level.higher_timeframe_confirmed)
                 + record["origin_evidence"]["strength_bonus"]
                 + record["type_confluence"]["strength_bonus"])
        before_channel = max(0., total-p.working_interaction_chop_penalty
                             * record["interaction_chopping"]["fraction"])
        return before_channel, before_channel*(.75 if record.get("channel_context") else 1.)

    check("all598_baseline_score_formula_reproduced", all(isclose(
        score(r, profiles[q], by_level[q])[1], r["strength_score"], abs_tol=1e-10)
        for q, r in base.items()))
    outcomes = {}
    prefix_checks = 0
    for mode in ("local_projection", "full_own_window"):
        report = read(OUT / mode / "report.json")
        snapshot = read(OUT / mode / "snapshot.json")
        working = read(OUT / mode / "working_selection.json")
        after = {r["price"]: r for r in snapshot["selection_audit"]}
        diagnostics = report["diagnostics_local_indices"]
        flags = dict(identity=True, counts=True, old_count=True, supports=True,
                     causal=True, unchanged=True, immutability=True, score=True,
                     omissions_only_ATR_warmup=True)
        for price, before in base.items():
            row, d = after[price], diagnostics[str(price)]
            local = mode == "local_projection"
            source_bars = bars if local else full
            events = profiles[price]["events"] if local else historical[price]
            source_copy = deepcopy(events)
            support = helper.canonical_chop_support(source_bars, price, events,
                                                     start_index=0 if local else offset)
            canonical = {i-(0 if local else offset) for i in support["crossing_indices"]}
            interactions = {i for i, bar in enumerate(bars) if atrs[i]
                            and bar.low <= price+denominator_params.chop_side_atr*atrs[i]
                            and bar.high >= price-denominator_params.chop_side_atr*atrs[i]}
            counted = canonical & interactions
            native = selection.interaction_chopping(bars, price, profiles[price]["events"], atrs, p)
            flags["identity"] &= all(before[k] == row[k] for k in ("price", "bsu_index", "bsu_time"))
            flags["counts"] &= (
                d["counted_indices"] == sorted(counted)
                and d["outside_native_interaction_indices"] == sorted(canonical-interactions)
                and d["canonical_count"] == len(canonical)
                and row["interaction_chopping"]["crossing_count"] == len(counted)
                and row["interaction_chopping"]["interaction_count"] == len(interactions)
                and row["interaction_chopping"]["fraction"] == len(counted)/max(1, len(interactions)))
            flags["old_count"] &= (
                native["crossing_count"] == before["interaction_chopping"]["crossing_count"]
                and native["fraction"] == before["interaction_chopping"]["fraction"]
                and native["interaction_count"] == len(interactions))
            flags["supports"] &= support == d["raw_support"]
            flags["causal"] &= all(pair["known_index"] == max(pair["indices"])
                                  and pair["known_index"] < len(source_bars)
                                  for pair in support["pair_proofs"])
            flags["immutability"] &= events == source_copy
            flags["unchanged"] &= (
                before["interaction_chopping"]["runs"] == row["interaction_chopping"]["runs"]
                and all(before.get(k) == row.get(k) for k in (
                    "reaction_episodes", "origin_evidence", "stopping_contacts",
                    "independent_held_limit_basis", "independent_limit_foundation",
                    "clean_contact_count", "confirmed_inflection", "type_confluence")))
            flags["score"] &= isclose(score(row, profiles[price], by_level[price])[1],
                                      row["strength_score"], abs_tol=1e-10)
            flags["omissions_only_ATR_warmup"] &= all(
                atrs[i] is None and i < 10 for i in canonical-interactions)
            if price in (120321., 119844.9, 83774.3, 81787., 117896.7, 85211.1):
                for known in sorted({x["known_index"] for x in support["pair_proofs"]}):
                    start = 0 if local else offset
                    a = helper.canonical_chop_support(source_bars, price, events,
                                                       start_index=start, as_of_index=known)
                    b = helper.canonical_chop_support(source_bars[:known+1], price, events,
                                                       start_index=start)
                    flags["causal"] &= a == b
                    prefix_checks += 1
        for key, value in flags.items():
            check(mode+"_"+key, value)
        kept = {q for q, r in after.items() if r["decision"] == "kept"}
        old = {q for q, r in base.items() if r["decision"] == "kept"}
        check(mode+"_working_file_matches_all_kept_rows", working["selection"] ==
              sorted((r for r in after.values() if r["decision"] == "kept"), key=lambda r:r["price"]))
        check(mode+"_only_addition_120321_and_no_removal", kept-old == {120321.} and not old-kept)
        old10 = [r for r in prefs["preferences"] if r.get("exact_origin_learning_eligible")]
        check(mode+"_old10_pass", len(old10) == 10 and all(
            r["preferred"]["reference_price"] in kept and r["disfavored"]["reference_price"] not in kept
            for r in old10))
        check(mode+"_known_rejected68839_95700_remain_absent", not {68839., 95700.1} & kept)
        check(mode+"_protected_selection_preserved", {90025., 97963.2, 107432.6, 117896.7,
              125849.7, 85211.1}.issubset(kept))
        check(mode+"_explicit_120321_failure_honestly_detected",
              any(x["price"] == 120321. and x["selection_label"] == 0
                  for x in prefs["selection_overrides"]) and 120321. in kept)
        key_cases = {}
        for price in (120321., 119844.9, 83774.3, 85211.1):
            key_cases[str(price)] = {
                phase: dict(score=r["strength_score"], before_channel_score=score(
                    r, profiles[price], by_level[price])[0], decision=r["decision"],
                    reasons=r["reasons"], stronger_price=r.get("stronger_price"),
                    channel_context=r.get("channel_context"),
                    fraction=r["interaction_chopping"]["fraction"])
                for phase, r in (("before", base[price]), ("after", after[price]))}
        outcomes[mode] = dict(counts=report["counts"], selected_added=sorted(kept-old),
                             selected_removed=sorted(old-kept), key_cases=key_cases,
                             quality_pass=False, explicit_new_failure=120321.,
                             unchanged_known_failure=83774.3)
    check("raw_input_rows_not_mutated", c["rows"] == initial_rows)
    canonical = read(OUT / "chop_scope/canonical_review.json")
    static = {r["price"]: r for r in canonical["rows"]}
    local_d = read(OUT / "local_projection/report.json")["diagnostics_local_indices"]
    mismatch = [q for q, r in static.items() if bool(
        r["counted_support_outside_native_local_denominator"]["local_native_own_events"])
        != bool(local_d[str(q)]["outside_native_interaction_indices"])]
    check("static22_native23_explained_by_one_empty_profile", mismatch == [84408.1]
          and 84408.1 in fallbacks and local_d["84408.1"]["outside_native_interaction_indices"] == [9])
    supplement = read(OUT / "selection_overrides_review.json")
    for path, expected in supplement["source_hashes"].items():
        assert sha(ROOT / path) == expected, path
    HASHES.update(supplement["source_hashes"])
    check("supplemental_evaluator_source_bindings_match", True)
    questions = read(OUT / "questions.json")
    check("80092_is_pending_unknown_no_author_label_inferred", any(
        q["exact_price"] == 80092.3 and q["author_label"] == "unknown"
        for q in questions["pending"]))
    check("all_bound_inputs_still_unchanged", all(sha(ROOT / k) == v for k, v in HASHES.items()))
    result = dict(
        schema="independent_canonical_counter_ablation_review_v1",
        scope="Saved598 audit and counter/score reconstruction; no selector, full discovery or PN replay.",
        technical_all_checks_passed=all(CHECKS.values()),
        all_checks_passed=all(CHECKS.values()), checks=CHECKS,
        prefix_counter_comparisons=prefix_checks, variants=outcomes,
        native_empty_profile_fallback_count=len(fallbacks),
        static_native_difference=dict(price=84408.1, stored_structure={},
            explanation="Native selector recomputes an empty profile; static projected-profile audit does not.",
            local_outside_denominator=[9], global_outside_denominator=[161],
            reason="Local author ATR warmup; omitted explicitly, not clipped or added to denominator."),
        findings=[
            "Only interaction crossing_count/fraction are hooked. Existing stopping runs, ordinary reactions, roles, foundation evidence and denominator remain unchanged.",
            "Local scope uses native profiles, including normal empty-profile reconstruction. Full-own-window uses full701 same-quote events but counts only indices >=152 and the unchanged local ATR denominator.",
            "Accepted support pairs use both closed bars and their actual pair-known clock. Prefix comparisons establish no OHLC read beyond that clock; they do not establish historical candidate availability.",
            "Scores change through the existing penalty and may also change the existing channel comparison and spacing outcome. This is not a monotone removal-only filter.",
            "120321 falls in score but becomes selected because 119844.9 falls further and gains an existing channel penalty. Direct120321 rejection fails; old10 passing is insufficient.",
            "83774.3 remains selected; held85211.1 remains selected. No complete strength correction is demonstrated.",
            "Canonical LP2-pair omission and existing penalty coefficient are a diagnostic engineering transfer, not a newly confirmed universal author strength formula.",
            "80092.3 remains unanswered; no rejection or approval is inferred."],
        limitations=[
            "No new native discovery or historical availability claim.",
            "Raw geometry conservation follows hook scope and saved input hashes; this review does not independently re-run the full selector.",
            "Full historical contacts are retrospective at each current quote; old prewindow contacts are not directly counted in this local-window penalty.",
            "Technical PASS records reproducibility, not author-quality PASS."],
        author_quality_pass=False, diagnostic_publication_allowed=all(CHECKS.values()),
        research_promotion_allowed=False, production_promotion_allowed=False,
        active_candidate_change_allowed=False, source_hashes=HASHES)
    (OUT / "independent_review.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(dict(checks=len(CHECKS), all_checks_passed=all(CHECKS.values()),
                         failed=[k for k,v in CHECKS.items() if not v],
                         bindings=len(HASHES), prefix_checks=prefix_checks)))


if __name__ == "__main__":
    main()
