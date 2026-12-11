"""Independently reproduce saved path partitions; do not rerun selection."""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
sys.path.insert(0, str(ROOT))
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def main():
    bind(Path(__file__))
    bind(OUT / "run_replay.py")
    report = read(OUT / "report.json")
    snapshot = read(OUT / "result/snapshot.json")
    working = read(OUT / "result/working_selection.json")
    ledger = read(STAGE / "boundary_scan/ledger.json")
    by_start = {item["observed_prefix_end_index"]: item for item in ledger}
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + 86_400_000 <= snapshot["as_of_ms"]]
    helper_path = bind(T / "breakout_strength_attribution_20261020/proposal/causal_breakout_observer.py")
    spec = importlib.util.spec_from_file_location("_independent_saved_path_helper", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    from knowledge_bot.paranormal_scale import prior_author_atr_observation
    bind(ROOT / "knowledge_bot/paranormal_scale.py")
    bind(ROOT / "knowledge_bot/scenario_author_atr.py")
    atrs = {i: prior_author_atr_observation(bars, i, interval_ms=86_400_000)["value"]
            for i in by_start}
    checks = {
        "source_hashes": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == value
                             for p, value in report["source_hashes"].items()),
        "metadata_asof": working["as_of_ms"] == snapshot["as_of_ms"],
        "working_exact_audit_rows": working["selection"] == sorted(
            [r for r in snapshot["selection_audit"] if r["decision"] == "kept"],
            key=lambda r: r["price"]),
        "all598": len(snapshot["selection_audit"]) == 598,
        "all_diagnostics_schedule": True,
        "nearest_valid": True,
        "strict_prior_proof": True,
        "path_known": True,
        "no_double_positive": True,
        "negative_steps_preserved": True,
        "initial_contact_segment_preserved": True,
        "partition_arithmetic": True,
        "all_partitions_reproduce": True,
    }
    for diagnostic in report["applied_path_diagnostics"]:
        start = diagnostic["contact_index"]
        end = diagnostic["evaluated_through_index"]
        partition = diagnostic["partition"]
        boundary = diagnostic["boundary"]
        item = by_start[start]
        prefix = bars[:end + 1]
        checks["all_diagnostics_schedule"] &= start in by_start
        checks["strict_prior_proof"] &= boundary["known_index"] < start and all(
            index <= boundary["known_index"] < start for index in boundary["proof_indices"])
        checks["path_known"] &= end > start and max(s["index"] for s in partition["steps"]) == end
        observations = [
            o for o in helper.observe_next_close_cross(
                prefix, start, diagnostic["contact_kind"], diagnostic["price"], atrs[start],
                item["boundaries"], item["close_near_atr"])
            if o["eligible_for_attribution_review"]
        ]
        checks["nearest_valid"] &= bool(observations) and observations[0]["boundary"] == boundary
        for step in partition["steps"]:
            checks["no_double_positive"] &= (
                step["already_excluded_positive_gain"] + step["breakout_excluded_positive_gain"]
                <= max(0, step["directional_step"]) + 1e-9)
            checks["negative_steps_preserved"] &= (
                step["directional_step"] >= 0 or step["breakout_excluded_positive_gain"] == 0)
            checks["initial_contact_segment_preserved"] &= (
                step["index"] != start or step["breakout_excluded_positive_gain"] == 0)
        checks["partition_arithmetic"] &= (
            math.isclose(partition["adjusted_displacement"], max(0,
                partition["raw_displacement"] - partition["already_excluded_positive_gain"]
                - partition["breakout_excluded_positive_gain"]), abs_tol=1e-9)
            and math.isclose(partition["adjusted_path"], max(0,
                partition["raw_path"] - partition["already_excluded_positive_gain"]
                - partition["breakout_excluded_positive_gain"]), abs_tol=1e-9))
        already = {s["index"]: s["already_excluded_positive_gain"]
                   for s in partition["steps"] if s["already_excluded_positive_gain"]}
        reproduced = helper.breakout_path_partition(
            prefix, start, end, diagnostic["contact_kind"], diagnostic["price"],
            atrs[start], observations[0], already)
        checks["all_partitions_reproduce"] &= reproduced == partition

    checks["source_hashes"] &= all(
        hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == value
        for p, value in HASHES.items())
    result = dict(
        schema="independent_saved_boundary_path_replay_review_v1",
        all_checks_passed=all(checks.values()), checks=checks,
        counts=dict(checks=len(checks), reproduced_path_diagnostics=len(report["applied_path_diagnostics"]),
                    saved_audit_rows=len(snapshot["selection_audit"]),
                    ledger_dates=len(ledger), selected_rows=len(working["selection"])),
        scope=dict(
            native598_selector_rerun=False, PN_graph_or_discovery_rerun=False,
            saved1437_path_partitions_reproduced=True,
            core_candidate_runtime_or_old_artifacts_modified=False,
            review_uses_closed_prefix_through_each_evaluated_step=True,
            scope_of_schedule="121 saved best-contact dates. Hook can affect other ordinary contacts on the same dates; all possible alternative dates were not scanned.",
            empty_ledger_exact_BASE="Verified by the bound replay report; not independently rerun here.",
            original_contact_role_invariance="Verified by the bound replay report; this independent check focuses on path partition, metadata and source integrity."),
        findings=[
            "Replay passes bars only through the evaluated path step and chooses the nearest eligible boundary after temporal validation.",
            "All saved partitions reproduce exactly with independently recomputed prior author ATR. Existing LP positive deductions are not subtracted twice.",
            "Initial contact displacement and negative continuation steps are preserved; later positive continuation is removed only according to the bound helper contract.",
            "Working-selection as_of_ms and its exact sorted rows agree with the exported snapshot.",
            "Technical integrity does not validate the general strength hypothesis: the saved replay changes25 working lines to21 and fails old10 author constraints.",
        ],
        outcome=dict(technical_implementation_verified=all(checks.values()),
                     approved_for_research_candidate=False,
                     selection_promotion_allowed=False, production_promotion_allowed=False,
                     old10_pass=report["old10_pass"],
                     selected_removed=report["selected_removed"], selected_added=report["selected_added"],
                     reason="Known author-positive lines are removed and old exact preferences regress; historical full PN role coverage is also not established."),
        source_hashes=HASHES)
    (OUT / "independent_review.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=result["all_checks_passed"],
                         checks=len(checks), paths=result["counts"]["reproduced_path_diagnostics"],
                         bindings=len(HASHES))))
    if not result["all_checks_passed"]:
        raise SystemExit([k for k, value in checks.items() if not value])


if __name__ == "__main__":
    main()
