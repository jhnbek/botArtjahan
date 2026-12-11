"""Supplement the frozen working evaluator with explicit selection overrides.

Evaluation only. Exact quoted prices are scoped by instrument and timeframe;
no runtime filter, new BSU label or raw-foundation rejection is introduced.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=next(p for p in OUT.parents if (p/"knowledge_bot").is_dir())
BASE=T/"weak_68839_continuation_20261020"
HASHES={}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path,expected=None):
    path=Path(path)
    if not path.is_absolute():
        path=ROOT/path
    digest=sha(path)
    if expected is not None and digest!=expected:
        raise ValueError("source_hash_mismatch:"+path.relative_to(ROOT).as_posix())
    HASHES[path.relative_to(ROOT).as_posix()]=digest
    return json.loads(path.read_text(encoding="utf-8-sig"))


def bind(path,expected=None):
    digest=sha(path)
    if expected is not None and digest!=expected:
        raise ValueError("source_hash_mismatch:"+path.relative_to(ROOT).as_posix())
    HASHES[path.relative_to(ROOT).as_posix()]=digest


def verify_override_source(preferences,label):
    source=preferences["sources"][label["source_id"]]
    actual=read(source["path"],source["sha256"])
    if source.get("json_pointer") and "quote" in source:
        part=actual
        for key in source["json_pointer"].strip("/").split("/"):
            part=part[key.replace("~1","/").replace("~0","~")]
        if part!=source["quote"]:
            raise ValueError("source_quote_mismatch")
    for key in ("question","answer"):
        if key in source and actual.get(key)!=source[key]:
            raise ValueError("source_"+key+"_mismatch")
    return source


def evaluate(preferences,snapshot,working,*,symbol,interval):
    """Evaluate only explicit overrides; caller must supply instrument scope."""
    if not isinstance(symbol,str) or not isinstance(interval,str):
        raise ValueError("explicit_symbol_and_interval_required")
    labels=[label for label in preferences.get("selection_overrides",[])
            if label.get("symbol")==symbol and label.get("interval")==interval]
    if not labels:
        raise ValueError("no_selection_overrides_in_requested_scope")
    identity=lambda row:(row["price"],row["bsu_index"],row["bsu_time"])
    audit=snapshot["selection_audit"]
    kept=[row for row in audit if row["decision"]=="kept"]
    selected=working["selection"]
    integrity=dict(
        working_identities_match_kept_audit=Counter(map(identity,selected))==Counter(map(identity,kept)),
        working_rows_exactly_match_kept_audit=sorted(selected,key=identity)==sorted(kept,key=identity),
        working_count_matches=working.get("selection_count")==len(selected)==len(kept),
        working_asof_matches=working.get("as_of_ms")==snapshot.get("as_of_ms")
            and type(snapshot.get("as_of_ms")) is int)
    rows=[]
    for label in labels:
        if (type(label.get("selection_label")) is not int or label["selection_label"] not in (0,1)
                or label.get("foundation_existence_label") is not None
                or label.get("origin_BSU_relabelled") is not False
                or not isinstance(label.get("price"),(float,int))
                or not math.isfinite(label["price"]) or label["price"]<=0):
            raise ValueError("unsupported_selection_only_override")
        source=verify_override_source(preferences,label)
        price=label["price"]
        audit_matches=[row for row in audit if row["price"]==price]
        kept_matches=[row for row in kept if row["price"]==price]
        working_matches=[row for row in selected if row["price"]==price]
        expected=bool(label["selection_label"])
        passed=bool(kept_matches)==expected and bool(working_matches)==expected
        rows.append(dict(
            id=label["source_id"],symbol=symbol,interval=interval,price=price,
            expected_working_selection=expected,foundation_existence_label=None,
            foundation_existence_evaluated=False,origin_BSU_relabelled=False,
            source_path=source["path"],source_sha256=source["sha256"],
            matching_policy="exact_quote_working_selection_no_origin_requirement_no_tolerance",
            source_contains_observed_origin_metadata=bool(label.get("observed_origin_identity")),
            observed_origin_used_as_matching_requirement=False,
            observed=dict(audit_present=bool(audit_matches),audit_selected=bool(kept_matches),
                working_file_selected=bool(working_matches),
                diagnostic_native_identities=[dict(price=r["price"],bsu_index=r["bsu_index"],
                    bsu_time=r["bsu_time"],decision=r["decision"]) for r in audit_matches]),
            passes=passed,reasons=[] if passed else ["explicit_working_selection_override_failed"]))
    return dict(schema="explicit_author_selection_overrides_evaluation_v1",
        symbol=symbol,interval=interval,working_count=len(selected),integrity=integrity,
        selection_override_reviews=rows,
        failed_selection_override_ids=[r["id"] for r in rows if not r["passes"]],
        selection_overrides_pass=all(r["passes"] for r in rows),
        passes=all(integrity.values()) and all(r["passes"] for r in rows),
        labels_used_only_for_evaluation=True,foundation_existence_rejected=False,
        runtime_blacklist_created=False,new_BSU_labels_created=False)


def main():
    bind(Path(__file__))
    preferences=read(BASE/"source_preferences_v27.json")
    legacy_paths=[
        T/"confirmed_limit_strength_20261019/evaluate_working_targets.py",
        T/"author_90025_review_20261019/evaluate_working_targets.py",
        T/"author_local_strength_20261019/evaluate_author_working_labels.py"]
    for path in legacy_paths:bind(path)
    variants=[
        ("baseline23",BASE/"result/snapshot.json",BASE/"result/working_selection.json",
         BASE/"candidate_author_evaluation.json"),
        ("local_projection",OUT/"local_projection/snapshot.json",
         OUT/"local_projection/working_selection.json",OUT/"local_projection/author_evaluation.json"),
        ("full_own_window",OUT/"full_own_window/snapshot.json",
         OUT/"full_own_window/working_selection.json",OUT/"full_own_window/author_evaluation.json")]
    results={};baseline=None
    for name,snap_path,working_path,legacy_path in variants:
        snapshot,working,legacy=read(snap_path),read(working_path),read(legacy_path)
        for path,digest in legacy["source_bindings"].items():bind(ROOT/path,digest)
        if legacy["source_bindings"].get(snap_path.relative_to(ROOT).as_posix())!=sha(snap_path):
            raise ValueError("legacy_snapshot_not_bound_to_this_result")
        if legacy["source_bindings"].get(working_path.relative_to(ROOT).as_posix())!=sha(working_path):
            raise ValueError("legacy_working_selection_not_bound_to_this_result")
        if legacy["source_bindings"].get((BASE/"source_preferences_v27.json").relative_to(ROOT).as_posix())!=sha(BASE/"source_preferences_v27.json"):
            raise ValueError("legacy_v27_not_bound")
        extra=evaluate(preferences,snapshot,working,symbol="BTCUSDT",interval="1d")
        legacy_failed=[label for key in (
            "failed_unary_ids","failed_pair_ids","failed_manual_target_ids","failed_scoped_selection_ids")
            for label in legacy.get(key,[])]
        results[name]=dict(supplemental_evaluation=extra,
            combined_quality=dict(
                legacy_evaluation_path=legacy_path.relative_to(ROOT).as_posix(),
                legacy_passes_all_author_constraints=legacy["passes_all_author_constraints"],
                legacy_failed_ids=legacy_failed,
                selection_overrides_pass=extra["passes"],
                failed_selection_override_ids=extra["failed_selection_override_ids"],
                all_failed_ids=legacy_failed+extra["failed_selection_override_ids"],
                passes_all_evaluated_author_constraints=bool(
                    legacy["passes_all_author_constraints"] and extra["passes"]),
                unknown80092_not_evaluated_or_labelled=True))
        if name=="baseline23":baseline=(snapshot,working)
    negatives=[]
    for label in preferences["selection_overrides"]:
        if label["symbol"]!="BTCUSDT" or label["interval"]!="1d":continue
        snapshot,working=deepcopy(baseline)
        row=next(r for r in snapshot["selection_audit"] if r["price"]==label["price"])
        row["decision"],row["reasons"]="kept",[]
        working["selection"].append(deepcopy(row))
        working["selection"].sort(key=lambda r:r["price"])
        working["selection_count"]=len(working["selection"])
        tested=evaluate(preferences,snapshot,working,symbol="BTCUSDT",interval="1d")
        negatives.append(dict(source_id=label["source_id"],price=label["price"],
            in_memory_only=True,existing_native_origin_used_without_author_relabelling=True,
            source_and_result_files_modified=False,
            returned_override_fails=label["source_id"] in tested["failed_selection_override_ids"]
                and not tested["passes"] and all(tested["integrity"].values())))
    snapshot,working=deepcopy(baseline)
    working["selection"].pop()
    working["selection_count"]=len(working["selection"])
    incoherent=evaluate(preferences,snapshot,working,symbol="BTCUSDT",interval="1d")
    checks=dict(
        two_v27_selection_only_overrides=len(preferences["selection_overrides"])==2,
        frozen_legacy_evaluator_chain_has_no_override_consumer=all(
            "selection_overrides" not in path.read_text(encoding="utf-8-sig") for path in legacy_paths),
        all_three_working_files_match_kept_audit=all(
            all(r["supplemental_evaluation"]["integrity"].values()) for r in results.values()),
        baseline23_override_pass=results["baseline23"]["supplemental_evaluation"]["passes"]
            and results["baseline23"]["supplemental_evaluation"]["working_count"]==23,
        both_trials24_fail_exact120321_override=all(
            results[n]["supplemental_evaluation"]["working_count"]==24
            and results[n]["supplemental_evaluation"]["failed_selection_override_ids"]
                ==["A20261015_REMOVE120321"]
            and not results[n]["supplemental_evaluation"]["passes"]
            for n in ("local_projection","full_own_window")),
        both_combined_trials_report_Apr6_and120321=all(
            results[n]["combined_quality"]["all_failed_ids"]
                ==["A20261019_APR6_EXISTS_WEAK_LOCAL","A20261015_REMOVE120321"]
            for n in ("local_projection","full_own_window")),
        baseline_combined_quality_still_fails_only_Apr6=
            results["baseline23"]["combined_quality"]["all_failed_ids"]
                ==["A20261019_APR6_EXISTS_WEAK_LOCAL"]
            and not results["baseline23"]["combined_quality"]["passes_all_evaluated_author_constraints"],
        each_override_return_negative_control_fails=len(negatives)==2
            and all(n["returned_override_fails"] for n in negatives),
        working_audit_disagreement_fails_even_when_overrides_absent=
            not incoherent["passes"] and not all(incoherent["integrity"].values()),
        no_origin_or_foundation_negative_inferred=all(
            not q["foundation_existence_evaluated"] and not q["origin_BSU_relabelled"]
            and not q["observed_origin_used_as_matching_requirement"]
            for r in results.values() for q in r["supplemental_evaluation"]["selection_override_reviews"]),
        all_sources_and_frozen_artifacts_unchanged=all(sha(ROOT/p)==h for p,h in HASHES.items()))
    report=dict(
        schema="selection_override_evaluator_gap_and_combined_quality_v1",
        scope="Evaluation-only supplement for explicit BTCUSDT D1 quote-selection overrides in frozen v27.",
        finding="The frozen legacy evaluator does not consume selection_overrides; its old10 and scoped checks therefore missed the restored120321 line in both chopping trials.",
        matching_scope=dict(exact_working_quote=True,BSU_required=False,
            author120321_BSU_not_assigned=True,raw_foundation_existence_not_rejected=True,
            no_runtime_price_blacklist=True,unknown80092_not_evaluated=True),
        variants=results,negative_controls=negatives,
        previous_stages_modified=False,selector_or_PN_rerun=False,
        promotion_allowed=False,all_checks_passed=all(checks.values()),checks=checks,
        source_hashes=HASHES)
    (OUT/"selection_overrides_review.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=report["all_checks_passed"],checks=len(checks),
        bindings=len(HASHES),combined={n:r["combined_quality"]["all_failed_ids"] for n,r in results.items()})))
    if not report["all_checks_passed"]:raise SystemExit(1)


if __name__=="__main__":
    main()
