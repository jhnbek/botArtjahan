"""Read-only spacing/clock analysis and two bounded postfilter counterfactuals."""
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timezone
import copy
import hashlib
import importlib.util
import json
import subprocess
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(ROOT))
from knowledge_bot.scenario_author_atr import closed_author_atr

BASE = T / "foundation_quality_20261027"
DAY = 86400000
ATR_REASON = "nearby_stronger_level_within_snapshot_author_ATR"
bound = set()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p):
    return p.relative_to(ROOT).as_posix()


def read(p):
    bound.add(p)
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stamp(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


snapshot = read(BASE / "result/snapshot.json")
raw_path = BASE / "result/preselection.json"
raw = read(raw_path)
working = read(BASE / "result/working_selection.json")
market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
market = read(market_path)["bars"]
reply = read(STAGE / "author_reply.json")
both_neighbors = read(STAGE / "author_114710_both_neighbors.json")
prefs_path = STAGE / "source_preferences_v35.json"
read(prefs_path)
one_atr = read(T / "author_one_ATR_spacing_20261026/author_confirmation.json")
old_spacing_review = read(T / "author_one_ATR_spacing_20261026/independent_review/review.json")
journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
bound.add(journal_path)
journal = [json.loads(s) for s in journal_path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
audit = {r["price"]: r for r in snapshot["selection_audit"]}
kept = [r for r in snapshot["selection_audit"] if r["decision"] == "kept"]
current_atr = audit[114710.0]["neighbor_ATR_postfilter"]["author_ATR"]
bars_for_spacing = [SimpleNamespace(open_time=b["open_time_ms"]) for b in market]


def atr_trace(subject, include_subject=False):
    end = subject + int(include_subject)
    rows = [dict(open_time_ms=b["open_time_ms"], close_time_ms=b["open_time_ms"] + DAY,
                 **{k: b[k] for k in ("open", "high", "low", "close")}) for b in market[end-10:end]]
    trace = closed_author_atr(rows, rows[-1]["close_time_ms"], interval_ms=DAY)
    trace.update(subject_global_ordinal=subject, subject_open_UTC=market[subject]["open_time"],
                 includes_subject=include_subject, known_at_UTC=stamp(trace["as_of_close_time_ms"]))
    return trace


traces = {}
for index in (162, 276, 329, 330, 700):
    traces[f"{index}_prior"] = atr_trace(index)
    traces[f"{index}_after_close"] = atr_trace(index, True)
latest_closed_atr = traces["700_after_close"]["value"]
save(OUT / "ATR_clock_traces.json", traces)
bound.add(OUT / "ATR_clock_traces.json")

# Journal replay is a historical list, not a claim that every old manual line
# survives later direct answers (59081 and120321 are explicit counterexamples).
manual = {}
for number, row in enumerate(journal, 1):
    if tuple(row.get(k) for k in ("exchange", "symbol", "interval")) != ("bybit", "BTCUSDT", "1d"):
        continue
    if row["action"] == "clear_manual_levels":
        manual.clear()
    elif row["action"] == "add_manual_level":
        manual[row["price"]] = dict(price=row["price"], journal_line=number, source_record=row)
    elif row["action"] == "remove_manual_level":
        manual.pop(row["price"], None)
    elif row["action"] == "update_manual_level" and row["price"] in manual:
        manual[row["price"]] = dict(price=row["price"], journal_line=number, source_record=row)


def distances(price, other, origin_atr):
    gap = abs(price-other)
    return dict(gap_price=gap, gap_percent_of_lower_price=100*gap/min(price, other),
                gap_current_native_prior_ATR=gap/current_atr,
                gap_ATR_at_subject_origin_prior=gap/origin_atr,
                gap_latest_closed_ATR=gap/latest_closed_atr)


observations = []
for price in (114710.0, 88560.1):
    row = audit[price]
    i = row["bsu_index"]
    prior = traces[f"{i}_prior"]["value"]
    native = next(r for r in raw if r["price"] == price)
    nearest = sorted((r for r in kept if r["price"] != price), key=lambda r: abs(r["price"]-price))[:3]
    nearest_manual = sorted(manual.values(), key=lambda r: abs(r["price"]-price))[:2]
    observations.append(dict(
        price=price, date_UTC=row["bsu_time"][:10], global_ordinal=i,
        native_decision=row["decision"], native_reasons=row["reasons"],
        native_strength_score=row["strength_score"], origin_prior_ATR=prior,
        stored_origin_ATR=native["structure"]["atr_at_bsu"],
        current_ATR=current_atr, latest_closed_ATR=latest_closed_atr,
        nearest_current_working=[dict(price=r["price"], date_UTC=r["bsu_time"][:10],
            native_strength_score=r["strength_score"],
            strictly_stronger_in_current_native_score=r["strength_score"] > row["strength_score"],
            **distances(price, r["price"], prior)) for r in nearest],
        nearest_saved_manual=[dict(price=r["price"], journal_line=r["journal_line"],
            saved_note=r["source_record"].get("note"), **distances(price, r["price"], prior)) for r in nearest_manual],
        author_resolved_comparison_prices=([111968.0, 117896.7] if price == 114710.0 else []),
        other_geometric_neighbors_not_author_assigned=True,
        historical_ATR_ratios_are_not_historical_admission=True,
    ))

helper_path = BASE / "candidate/engine/neighbor_spacing.py"
bound.add(helper_path)
spec = importlib.util.spec_from_file_location("_independent_spacing_sensitivity", helper_path)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
input_rows = [r for r in snapshot["selection_audit"]
              if r["decision"] == "kept" or r["reasons"] == [ATR_REASON]]
allowed_prices = {r["price"] for r in input_rows}
actual_later_rejects = [dict(price=r["price"], reasons=r["reasons"])
    for r in snapshot["selection_audit"]
    if r["decision"] == "rejected" and r.get("neighbor_ATR_postfilter", {}).get("decision") == "kept"]
evaluator = T / "remaining_strength_review_20261020/evaluate_working_targets.py"
bound.add(evaluator)
variants = []
for name, value in (("native_prior", current_atr), ("latest_closed", latest_closed_atr)):
    records = {r["price"]: copy.deepcopy(r) for r in input_rows}
    levels = [SimpleNamespace(price=r["price"], bsu_index=r["bsu_index"], bsu_time=r["bsu_time"]) for r in input_rows]
    for record in records.values():
        record.update(decision="kept", reasons=[])
        for key in ("stronger_price", "gap_percent", "neighbor_ATR_postfilter"):
            record.pop(key, None)
    result = helper.prune_nearby_selected_levels(bars_for_spacing, levels, records, value)
    selected = {r.price for r in result}
    diagnostic_snapshot = copy.deepcopy(snapshot)
    diagnostic_snapshot["selection_audit"] = [records.get(r["price"], r) for r in diagnostic_snapshot["selection_audit"]]
    diagnostic_snapshot["levels"] = [r for r in diagnostic_snapshot["levels"] if r["price"] in selected]
    diagnostic_working = dict(as_of_ms=working["as_of_ms"],
        selection=[r for r in diagnostic_snapshot["selection_audit"] if r["decision"] == "kept"],
        selection_count=len(selected))
    folder = OUT / name
    save(folder / "snapshot.json", diagnostic_snapshot)
    save(folder / "working_selection.json", diagnostic_working)
    command = [sys.executable, "-X", "utf8", "-B", str(evaluator), "--preferences", str(prefs_path),
               "--preselection", str(raw_path), "--snapshot", str(folder / "snapshot.json"),
               "--working-selection", str(folder / "working_selection.json"), "--preselection-offset", "152",
               "--symbol", "BTCUSDT", "--interval", "1d", "--output", str(folder / "author_evaluation_v35.json")]
    proc = subprocess.run(command, cwd=ROOT, text=True, encoding="utf-8", capture_output=True)
    evaluated = read(folder / "author_evaluation_v35.json")
    for source, digest in evaluated["source_hashes"].items():
        source_path = ROOT / source
        assert sha(source_path) == digest
        bound.add(source_path)
    assert proc.returncode == (0 if evaluated["passes_all_author_constraints"] else 1), proc.stderr
    legacy = evaluated["legacy_evaluation"]
    failures = {k: v for k, v in legacy.items() if k.startswith("failed_")}
    failures["failed_selection_override_ids"] = evaluated["selection_overrides_evaluation"]["failed_selection_override_ids"]
    variants.append(dict(name=name, ATR=value, selected_count=len(selected),
        selected_prices=sorted(selected),
        removed_from_native=[dict(price=r["price"], stronger_price=records[r["price"]].get("stronger_price")) for r in kept if r["price"] not in selected],
        added_to_native=sorted(selected-{r["price"] for r in kept}),
        all_v35_constraints_pass=evaluated["passes_all_author_constraints"], v35_failures=failures,
        all687_scores_unchanged=all(r["strength_score"] == audit[r["price"]]["strength_score"] for r in diagnostic_snapshot["selection_audit"]),
        noninput_audit_rows_exact=all(r == audit[r["price"]] for r in diagnostic_snapshot["selection_audit"] if r["price"] not in allowed_prices),
        output_scope="Diagnostic copies only. Other native rejections stay fixed; full selector/discovery/PN not rerun."))

role_evaluator = T / "foundation_roles_resume_20261023/evaluate_known_roles.py"
bound.add(role_evaluator)
role_folder = OUT / "latest_closed/role_evaluation"
role_command = [sys.executable, "-X", "utf8", "-B", str(role_evaluator),
                "--snapshot", str(OUT / "latest_closed/snapshot.json"),
                "--preselection", str(raw_path),
                "--working-evaluation", str(OUT / "latest_closed/author_evaluation_v35.json"),
                "--output-dir", str(role_folder)]
role_proc = subprocess.run(role_command, cwd=ROOT, text=True, encoding="utf-8", capture_output=True)
role_report = read(role_folder / "report.json")
assert role_proc.returncode == (0 if role_report["all_checks_passed"] else 1), role_proc.stderr
for source, digest in role_report["source_hashes"].items():
    source_path = ROOT / source
    assert sha(source_path) == digest
    bound.add(source_path)
group_role_report = read(role_folder / "71805_source_group.json")

# Minimal counterfactual of the strength-order trap. These pairs are not
# statements that J53 passed the earlier same-area/admission filters.
pair_probes = []
for pair in ((114710.0, 111968.0), (88560.1, 90025.0)):
    for tag, scale in (("native_current", current_atr), ("subject_origin_prior", observations[0 if pair[0] == 114710 else 1]["origin_prior_ATR"]), ("latest_closed", latest_closed_atr)):
        records = {p: dict(price=p, decision="kept", reasons=[], strength_score=audit[p]["strength_score"]) for p in pair}
        levels = [SimpleNamespace(price=p, bsu_index=audit[p]["bsu_index"], bsu_time=audit[p]["bsu_time"]) for p in pair]
        result = helper.prune_nearby_selected_levels(bars_for_spacing, levels, records, scale)
        pair_probes.append(dict(pair=pair, scale=tag, ATR=scale, survivors=[x.price for x in result],
                               hypothetical_pair_only=True, J53_native_admission_not_claimed=True))

bound.update([Path(__file__).resolve(), BASE / "candidate/engine/level_selection.py",
              BASE / "candidate/engine/held_boundary_priority.py", BASE / "candidate/author_scale.py",
              ROOT / "knowledge_bot/scenario_author_atr.py",
              T / "context_and_signal_resume_20261008/author_ATR_Tradingview.txt",
              T / "author_one_ATR_spacing_20261026/README.md"])
checks = dict(
    native_working20_and_raw687=len(kept) == 20 and len(raw) == 687,
    exact_requested_input23=len(input_rows) == 23,
    only3_original_ATR_rejections_reintroduced={r["price"] for r in input_rows if r["decision"] == "rejected"} == {73653.6, 76200.9, 59081.4},
    native_prior_ATR_recomputed=traces["700_prior"]["value"] == current_atr,
    origin_ATRs_match_native_profiles=all(x["origin_prior_ATR"] == x["stored_origin_ATR"] for x in observations),
    latest_closed_ATR_is_known_before_snapshot=traces["700_after_close"]["as_of_close_time_ms"] <= snapshot["as_of_ms"],
    current_scale_reproduces_native_selected_prices=variants[0]["selected_prices"] == sorted(r["price"] for r in kept),
    no_other_filter_rejections_resurrected=all(not x["added_to_native"] for x in variants),
    all_scores_and_noninput_audit_preserved=all(x["all687_scores_unchanged"] and x["noninput_audit_rows_exact"] for x in variants),
    latest_closed_sensitivity14=variants[1]["selected_count"] == 14,
    current_v35_detects114710=not variants[0]["all_v35_constraints_pass"],
    latest_closed_role_evaluator_detects71805_loss=not role_report["all_checks_passed"] and not group_role_report["checks"]["accepted_working_group_selected"],
    author_did_not_name_rival_or_change_threshold=not reply["stronger_neighbor_named"] and not reply["numeric_threshold_changed"],
    later114710_reply_resolves_both_sides_without_threshold=both_neighbors["resolved_interpretation"]["lower_neighbor"] == 111968.0 and both_neighbors["resolved_interpretation"]["upper_neighbor"] == 117896.7 and not both_neighbors["resolved_interpretation"]["new_global_spacing_threshold_supplied"],
)
report = dict(
    schema="independent_neighbor_spacing_clock_review_v1", date="2026-10-28",
    scope="Read-only source/code/saved-result review plus cheap postfilter and evaluator calls. No full OHLC discovery, selector, PN, training, candidate edits, or activation.",
    author_reply=reply, later114710_both_neighbors=both_neighbors, current_one_ATR_source=one_atr,
    source_boundary="Both current working exclusions are explicit. The later answer resolves114710 comparison against BOTH111968 and117896.7 from the exact question context. The88560 rival remains unnamed. No new distance threshold, ATR reference date, universal price blacklist, or geometric nonexistence was supplied.",
    native_observations=observations,
    explanation_114710="No earlier native rejection. Lower working111968 is stronger, but2742 exceeds current1370.58ATR and the old1.5-percent screen (2.4489percent); upper117896.7 is3186.7 away. Therefore kept under existing code. The author now explicitly compares BOTH sides. Its exclusion is a real v35 behavior mismatch, not evidence of wrong subtraction/comparison. The<1ATR rule is a sufficient weaker-neighbor exclusion, not universal permission to keep every candidate at greater distances.",
    explanation_88560="Rejected by same_area_qualified_origin in favor of88539.9/20Dec2025. That representative passes spacing then is rejected as mirror_alignment_without_salient_own_foundation. Rejected competitors are not restored. Current rejection is not proof that the author's proximity reason is implemented.",
    representative_88539={k: v for k, v in audit[88539.9].items() if k in ("price", "bsu_time", "decision", "reasons", "strength_score", "neighbor_ATR_postfilter", "origin_salience_review")},
    ATR_clock_analysis=dict(
        implemented="prior/exclude-subject: author_atr_series[-1] uses ten bars BEFORE the last closed subject22Sep2026; cutoff22Sep00UTC;1370.58.",
        latest_closed_alternative="The same Pine formula on the last ten closed bars THROUGH22Sep has cutoff23Sep00UTC;3179.1 is available before saved asof23Sep06UTC.",
        evidence_clock="Current quality scores use the full closed history; their availability is23Sep00UTC. They are not available at the historical origin date or ATR prior cutoff.",
        historical_values_are_diagnostics_only="Jul25 prior3048.7 gives2742/3048.7<1, but the Sep17 group prior1769.96 gives>1. Apr2 prior2721.6 puts88560/90025 within1, yet90025's technical Nov27 origin lies in the future relative to Apr2. No historical admissibility inferred.",
        proven_arithmetic_bug=False,
        unresolved_contract="The implementation explicitly preserves a prior/exclude-subject convention. The new answer does not identify a replacement clock. Calling the latest-closed alternative a correction requires a separate justified scope decision and regression review.",
        existing_source_provenance=old_spacing_review.get("ATR_and_scope_provenance"),
        stale_metadata_scope="The preserved helper calls the rule an engineering transfer/universal_author_numeric_rule=False; the Oct26 direct source confirms the1ATR rule. Frozen descriptions are historical provenance, not a revocation of that later confirmation."),
    sensitivity_input=dict(count=len(input_rows), prices=sorted(allowed_prices),
        definition="Native final kept plus rows whose complete reason is the native ATR proximity rejection. All other native rejections held fixed.",
        full_historical_prepostfilter_input_reconstructed=False,
        reason_not_complete="The actual selector applies salience/channel filters after spacing. Their rejected rows were in the historical spacing input but are deliberately NOT restored in this requested diagnostic.",
        withheld_later_rejections=actual_later_rejects),
    sensitivity=variants, pair_only_strength_probes=pair_probes,
    latest_closed_known_role_evaluation=dict(all_checks_passed=role_report["all_checks_passed"], checks=role_report["checks"],
        group71805_checks=group_role_report["checks"], report=rel(role_folder / "report.json")),
    full_v35_limit="The complete existing v35 evaluator passes the14-line diagnostic, but the separate known-role evaluator FAILS accepted71805 working selection. Thus combined source controls reject this simple clock substitution; v35 alone does not cover every accepted group.",
    recommendation=dict(
        immediate_source_action="Keep both exact current working exclusions in v35; do not ask the author to repeat whether to remove them.",
        deterministic_behavior_fix_supported_by_saved_sources=False,
        no_threshold_or_clock_patch_proposed=True,
        why="A broad latest-closed ATR substitution also removes100688,125849.7,67307.3,63770 and71805.2. For88560/90025 the existing numerical strength ranks88560 higher, so clock expansion alone would eliminate90025 in a hypothetical admitted pair.",
        missing_information=["Which other level the88560 exclusion refers to;114710 rivals are now resolved as111968 and117896.7 and must not be asked again.",
                             "Whether proximity is judged for the current closed-history working map or on a particular historical chart/formation clock.",
                             "A reusable qualitative or measurable rule for insufficient room between both accepted neighbors; approximate equality alone supplies no universal tolerance and does not reject every middle level.",
                             "If90025 is the intended J53 rival, which qualitative strength evidence makes it preferable despite the current native scalar ordering."],
        bounded_next_engineering_step="After source scope is settled, test a generic neighbor comparison using the specified clock and independently justified strength ordering. Preserve source-specific existence, strict<1ATR, equal-strength nonremoval, and no revival of unrelated rejected origins."),
    checks=checks, all_checks_passed=all(checks.values()),
    all_checks_passed_meaning="Integrity/source and bounded diagnostic checks only; active native v35 compliance is false.",
    native_matches_all_v35=False, proposed_for_activation=False,
    source_hashes={rel(p): sha(p) for p in sorted(bound)},
)
save(OUT / "review.json", report)
print(json.dumps(dict(all_checks_passed=report["all_checks_passed"], checks=len(checks),
                     source_bindings=len(bound), sensitivity=variants, report_sha256=sha(OUT / "review.json")), ensure_ascii=False))
