"""Supersede the withdrawn exclusion, bind the weak neighbor and re-evaluate."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

OUT=Path(__file__).resolve().parent
T=OUT.parent
ROOT=OUT.parents[4]
BASE=T/"contact_density_review_20261020"
DAY=86400000


def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def write(name,data):
    p=OUT/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def load(name,path):
    old_prepare=sys.modules.pop("prepare",None)
    sys.path.insert(0,str(path.parent))
    try:
        spec=importlib.util.spec_from_file_location(name,path)
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)
        sys.modules.pop("prepare",None)
        if old_prepare is not None: sys.modules["prepare"]=old_prepare


def main():
    for p in [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",T/"TRAINING_STATE.json",T/"NEXT_MODEL_TASKS.json"]:
        dest=OUT/"source_checkpoint"/p.name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists(): shutil.copyfile(p,dest)
    runtime=read(BASE/"runtime_before.json")
    assert len(runtime)==191 and all(sha(ROOT/p)==h for p,h in runtime.items())
    write("runtime_before.json",runtime)
    author_path=OUT/"author_reply.json"
    author=read(author_path)
    parent_path=BASE/"source_preferences_v21.json"
    parent=read(parent_path)
    prefs=deepcopy(parent)
    source_id="A20261020_LOCAL100688_AND_WEAK101333"
    prefs["sources"][source_id]=dict(path=rel(author_path),sha256=sha(author_path),
                                    source_type="direct_user_reply",verified_verbatim_chat=True)
    old_id="A20261020_100688_CONTEXTUAL_EXCLUSION"
    old=next(x for x in parent["author_scoped_origin_selection_reviews"] if x["id"]==old_id)
    prefs["author_scoped_origin_selection_reviews"]=[
        deepcopy(x) for x in parent["author_scoped_origin_selection_reviews"] if x["id"]!=old_id]
    prefs.setdefault("superseded_author_scoped_origin_selection_reviews",[]).append(dict(
        review=deepcopy(old),active=False,superseded_by=source_id,
        reason="Author now retains100688 as a local level for more cautious trading."))
    # Both are Low identities, but the May15 weak line is a separate origin.
    market=ROOT/prefs["market_source"]["path"]
    bars=read(market)["bars"]
    index,bar=next((i,b) for i,b in enumerate(bars) if b["open_time"][:10]=="2025-05-15")
    assert bar["low"]==101333.0
    weak=deepcopy(old)
    weak.update(id="A20261020_MAY15_LOW101333_WEAK",price=101333.0,bsu_date="2025-05-15",
                author_source_ids=[source_id],reason="Author assesses the reviewed lower May15 line as weak.",
                tentative_contact_count_not_encoded_as_fact=True)
    weak["observed_origin_identity"]=dict(
        source_path=rel(market),source_sha256=sha(market),json_pointer=f"/bars/{index}",
        open_time_ms=bar["open_time_ms"],bar_open_UTC=bar["open_time"],
        actual_close_time_ms=bar["open_time_ms"]+DAY,
        OHLC={k:bar[k] for k in ["open","high","low","close"]},
        wick="low",observed_wick_price=bar["low"],price_identity_exact=True)
    prefs["author_scoped_origin_selection_reviews"].append(weak)
    local=dict(
        id="A20261020_MAY12_LOCAL100688_RETAINED",
        symbol="BTCUSDT",interval="1d",price=100688.0,bsu_date="2025-05-12",wick="L",
        author_source=dict(path=rel(author_path),sha256=sha(author_path)),
        observed_origin_identity=deepcopy(old["observed_origin_identity"]),
        foundation_accepted=True,working_selection_permitted=True,working_selection_required=False,
        author_requested_local_retention=True,author_rejected=False,usage_role="local",
        major_level_required=False,tradeability_caveat="Для более аккуратной торговли.",
        caution_execution_rule_defined=False,new_binary_required_selection_label=None,
        new_risk_stop_target_or_numeric_spacing_rule=None,
        supersedes_active_label_id=old_id,runtime_override_authorized=False)
    prefs["author_optional_working_level_reviews"].append(local)
    prefs.setdefault("superseded_author_neighbor_caveat_resolution_reviews",[]).extend(
        deepcopy(parent.get("author_neighbor_caveat_resolution_reviews",[])))
    prefs["author_neighbor_caveat_resolution_reviews"]=[dict(
        price=100688.0,source_id=source_id,status="resolved_local_permitted",
        working_selection=None,working_selection_permitted=True,usage_role="local",
        neighbor_caveat_still_applicable=True,numeric_spacing_threshold=None)]
    prefs["author_neighbor_caveat_reviews"]=[
        dict(row,status="resolved_by_latest_local_retention",resolved_by=source_id)
        if row.get("price")==100688.0 else deepcopy(row)
        for row in parent.get("author_neighbor_caveat_reviews",[])]
    prefs["parent_binding"]=dict(path=rel(parent_path),sha256=sha(parent_path))
    prefs["version_note"]="v22 withdraws100688 working exclusion, retains it as local optional and registers weak101333; no detector/score change."
    prefs["v22_extension"]=dict(
        source=rel(author_path),superseded_label=old_id,
        new_selection_only_label=weak["id"],local_usage_role=local["id"],
        historical_versions_preserved=True,unrelated_labels_preserved=True,
        no_new_numeric_rule=True,no_measured_algorithm_quality_gain_claimed=True)
    changed_keys={"sources","author_scoped_origin_selection_reviews","author_optional_working_level_reviews",
                  "author_neighbor_caveat_resolution_reviews","author_neighbor_caveat_reviews","parent_binding","version_note"}
    assert all(prefs[k]==v for k,v in parent.items() if k not in changed_keys)
    assert all(prefs["sources"][k]==v for k,v in parent["sources"].items())
    assert prefs["author_optional_working_level_reviews"][:-1]==parent["author_optional_working_level_reviews"]
    assert not any(r.get("price")==100688.0 and r.get("working_selection") is False
                   for r in prefs["author_scoped_origin_selection_reviews"])
    assert not prefs["author_asset_spacing_rules"]
    write("source_preferences_v22.json",prefs)

    evaluator_path=T/"confirmed_limit_strength_20261019/evaluate_working_targets.py"
    evaluator=load("_local_working_targets",evaluator_path)
    sources=evaluator.Sources(ROOT)
    inputs=[OUT/"source_preferences_v22.json"]+[BASE/"result"/name for name in
             ["preselection.json","snapshot.json","working_selection.json"]]
    preferences,raw,snapshot,working=[sources.read(p) for p in inputs]
    result=evaluator.evaluate(preferences,raw,snapshot,working,sources)
    assert result["failed_unary_ids"]==["A20261019_APR6_EXISTS_WEAK_LOCAL"]
    assert not result["failed_scoped_selection_ids"]
    assert result["exact_pairs_pass"] and len(result["exact_pairs"])==10
    current=next(r for r in snapshot["selection_audit"] if r["price"]==100688.0 and r["bsu_time"][:10]=="2025-05-12")
    new_review=next(r for r in result["scoped_selection_reviews"] if r["id"]==weak["id"])
    assert current["decision"]=="kept" and new_review["passes"]
    result.update(source_bindings=sources.bindings,
                  comparison_scope="Same automatic output, updated author supervision. A withdrawn negative is not an algorithmic accuracy improvement.",
                  active_algorithm_changed=False,full_selection_rerun=False,
                  local100688_observed=dict(selected=True,author_usage_role="local",
                      usage_role_source=rel(author_path),automatic_local_classification_learned=False),
                  known_extra_failures_not_hidden=["95700.1/J237 working exclusion","97963.2 ordinary Nov13 confirmation role"])
    result["source_bindings"][rel(evaluator_path)]=sha(evaluator_path)
    result["source_bindings"][rel(Path(__file__))]=sha(Path(__file__))
    write("author_evaluation.json",result)
    write("author_level_usage_roles.json",dict(
        schema="author_reviewed_usage_role_annotations_v1",
        scope="Explicit author annotation, not learned classification, execution authorization or a position-sizing policy.",
        automatic_working_selection_source=rel(BASE/"result/working_selection.json"),
        automatic_working_selection_sha256=sha(BASE/"result/working_selection.json"),
        roles=[dict(price=100688.0,origin_date_UTC="2025-05-12",wick="L",
                    usage_role="local",selected_by_current_candidate=True,
                    author_requested_local_retention=True,tradeability_caveat="Для более аккуратной торговли.",
                    source=rel(author_path),source_sha256=sha(author_path))],
        unlisted_levels_not_inferred_to_be_major=True,
        new_risk_stop_target_or_spacing_rule=None))
    questions=read(T/"neighbor_context_resume_20261020/questions.json")
    row=questions["pending"].pop()
    assert row["id"]=="BTC_101333_May15_lower_origin_vs_104203_upper"
    row.update(status="answered_weak101333_and_local100688_restored",
               answer=author["verbatim"],answer_source=rel(author_path),answer_source_relative_to="repository_root")
    questions["resolved"].append(row)
    for item in questions["resolved"]:
        if item["id"]=="BTC_100688_neighbor_working_decision":
            item.update(status="historical_exclusion_superseded_by_local_retention",
                        active=False,superseded_by=rel(author_path))
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),current_pending_count=0,
                     new_questions_sent=0,new_questions_answered=1,
                     prior_question_answer_source=rel(T/"neighbor_context_resume_20261020/questions.json"))
    write("questions.json",questions)
    print(dict(preferences="v22",selected100688=True,rejected101333=True,old_pairs=10,
               algorithm_changed=False,pending=0,failed_unary=result["failed_unary_ids"]))


if __name__=="__main__":
    main()
