"""Positive and adversarial controls for the source-specific regression gate."""
from copy import deepcopy
import json
from pathlib import Path

import evaluate_81787 as gate


def main():
    contract=gate.source_contract()
    paths={"active":gate.T/"author_touch_entry_quality_20261120/confirmations_result/snapshot.json",
        "previous":gate.T/"origin_group_quality_20261120/public_result/snapshot.json",
        "failed_candidate":gate.T/"episode_transition_quality_20261120/selector_result/snapshot.json"}
    results={}
    for name,path in paths.items():
        result=gate.evaluate(path)
        results[name]=result
        (gate.HERE/f"author81787_{name}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    source=gate.read(paths["active"])
    identity=contract["required_identity"]
    index=next(i for i,r in enumerate(source["selection_audit"]) if r["price"]==identity["price"] and r["bsu_index"]==identity["bsu_index"])
    original=deepcopy(source)
    checks={"source_contract_primary_checks_pass":contract["source_checks_passed"],
        "active_PASS":results["active"]["passes_current_review_gate"],
        "previous_full_result_PASS":results["previous"]["passes_current_review_gate"],
        "failed_candidate_inputs_valid":results["failed_candidate"]["all_input_checks_passed"],
        "failed_candidate_selection_FAIL":not results["failed_candidate"]["passes_current_review_gate"],
        "selected_neighbor_does_not_clear_failed_identity":82276.6 in results["failed_candidate"]["kept_prices_for_review_only"]
            and not results["failed_candidate"]["selection_checks"]["accepted_identity_kept"]}
    def reject(name,change):
        edited=deepcopy(source)
        change(edited)
        checks[name]=not gate.evaluate_identity(edited,contract)["passes_identity_selection_contract"]
    reject("same_price_wrong_BSU_date_refused",lambda s:s["selection_audit"][index].update(bsu_time="2026-05-15T00:00:00Z"))
    reject("same_date_wrong_wick_price_refused",lambda s:s["selection_audit"][index].update(price=82276.6))
    reject("same_price_date_wrong_market_index_refused",lambda s:s["selection_audit"][index].update(bsu_index=570))
    reject("rejected_exact_identity_not_substituted",lambda s:s["selection_audit"][index].update(decision="rejected"))
    reject("missing_identity_refused",lambda s:s["selection_audit"].pop(index))
    reject("duplicate_identity_refused",lambda s:s["selection_audit"].append(deepcopy(s["selection_audit"][index])))
    reject("future_BSU_cannot_pass_before_close",lambda s:s.update(as_of_ms=identity["bsu_open_time_ms"]+gate.DAY-1))
    equivalent=deepcopy(source)
    equivalent["selection_audit"][index]["bsu_time"]="2026-05-05T05:00:00+05:00"
    checks["equivalent_UTC_timestamp_accepted"]=gate.evaluate_identity(equivalent,contract)["passes_identity_selection_contract"]
    checks["evaluated_input_unchanged"]=source==original
    checks["J135_is_not_treated_as_level_rejection"]=contract["source_checks"]["J135_is_only_other_bar_marker_rejection"] and results["active"]["passes_current_review_gate"]
    sources=[Path(__file__),Path(gate.__file__),*paths.values(),*(gate.HERE/f"author81787_{name}.json" for name in paths)]
    report={"schema":"author81787_identity_regression_checks_v1","all_checks_passed":all(checks.values()),"checks":checks,
        "source_contract":contract,"actual_outcomes":{name:{"all_input_checks_passed":r["all_input_checks_passed"],
            "passes_current_review_gate":r["passes_current_review_gate"],"identity_rows":r["exact_identity_rows"]} for name,r in results.items()},
        "assessment_only_not_algorithm_improvement":True,"universal_exact_level_identity_rule":False,
        "scope":"Close the missed regression for one explicitly accepted BSU. Preserve every other existing evaluator and author constraint.",
        "source_hashes":{gate.rel(p):gate.sha(p) for p in sources}}
    path=gate.HERE/"author81787_regression_checks.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"all_checks_passed":report["all_checks_passed"],"checks":checks,"report_sha256":gate.sha(path)},ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__=="__main__":raise SystemExit(main())
