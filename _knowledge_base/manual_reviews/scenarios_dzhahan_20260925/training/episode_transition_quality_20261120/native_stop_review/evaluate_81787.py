"""Source-bound working-identity regression gate for the accepted May5 level.

This is evaluation only: no price blacklist, selection override or requirement
that every author level use an exact price/origin. J106 explicitly preserves
this BSU; J135 rejects only the separate May15 marker. A nearby selected line
cannot substitute for this particular reviewed identity.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
T=HERE.parent.parent
ROOT=next(p for p in T.parents if (p/"knowledge_bot").is_dir())
PREFERENCES=T/"author_90597_rejection_20261120/source_preferences_v42.json"
JOURNAL=ROOT/"_knowledge_base/user_level_feedback.jsonl"
REVIEW=ROOT/"_knowledge_base/manual_reviews/strong_levels_review_20260923/review.json"
MARKET=T/"full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
REVIEW_SHA256="7e4116085adecc408881ae3adac8baea31b22e22ade06b6c499557193543096e"
DAY=86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def stamp(value):
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        return int(parsed.timestamp()*1000) if parsed.tzinfo is not None else None
    except (TypeError,ValueError,AttributeError):
        return None


def source_contract():
    preferences=read(PREFERENCES)
    lines=JOURNAL.read_text(encoding="utf-8-sig").splitlines()
    accepted,rejected=json.loads(lines[105]),json.loads(lines[134])
    review=read(REVIEW)
    source=next(r for r in review["levels"] if r["id"]=="L09")
    preference=next(r for r in preferences["preferences"] if r["id"]=="P817_80607")
    observed=preference["preferred"]["observed_OHLC_identity"]
    date=accepted["human_bsu_date"]
    opening=int(datetime(date["year"],date["month"],date["day"],tzinfo=timezone.utc).timestamp()*1000)
    bars=read(MARKET)["bars"]
    matches=[(i,b) for i,b in enumerate(bars) if b["open_time_ms"]==opening]
    if len(matches)!=1:raise ValueError("Accepted BSU date is not unique in source market")
    index,bar=matches[0]
    wick=observed["wick"]
    quote=bar[wick]
    primary=preferences["sources"]["J106"]
    primary_fields=("recorded_at","action","price","note","human_explanation","reason_codes")
    checks={
        "journal_hash_matches_frozen_author_source":sha(JOURNAL)==primary["sha256"],
        "strong_levels_original_review_hash_matches":sha(REVIEW)==REVIEW_SHA256,
        "market_hash_matches_preserved_OHLC_identity":sha(MARKET)==observed["source_sha256"]==preferences["market_source"]["sha256"],
        "J106_is_accepted_manual_update":accepted["action"]=="update_manual_level" and accepted["label"]=="human_accepted" and accepted["training_signal"]=="positive",
        "J106_source_fields_match_preserved_record":all(accepted.get(k)==primary["record"].get(k) for k in primary_fields),
        "J106_L09_BSU_and_touches_agree":source["bsu_date"]==datetime.fromtimestamp(opening/1000,timezone.utc).date().isoformat()
            and source["touches"]==accepted["human_confirmation_bars"] and source["false_breakouts"]==accepted["human_false_breakouts"]
            and source["statement"]==accepted["human_explanation"],
        "explicit_original_BSU_preserved_through_LP2":all(r.get("user_keeps_original_bsu") is True for r in accepted["human_false_breakouts"])
            and preference["preferred"]["author_explicitly_assigned_this_BSU"] is True,
        "observed_native_identity_exact":opening==observed["open_time_ms"] and observed["json_pointer"]==f"/bars/{index}"
            and observed["OHLC"]=={k:bar[k] for k in ("open","high","low","close")}
            and quote==observed["observed_wick_price"]==preference["preferred"]["reference_price"],
        "J135_is_only_other_bar_marker_rejection":rejected["action"]=="reject_robot_bsu" and rejected["scope"]=="bar_marker_only"
            and rejected["bar_open_time_ms"]!=opening and stamp(rejected["bsu"]["time"])==opening
            and rejected["bsu"]["index"]==index and rejected["price"]==quote,
        "source_market_identity_agrees":all(accepted.get(k)==rejected.get(k)==preference["preferred"].get(k) for k in ("exchange","symbol","interval")),
    }
    return {"source_checks":checks,"source_checks_passed":all(checks.values()),
        "required_identity":{"price":quote,"bsu_index":index,"bsu_open_time_ms":opening,"bsu_date":source["bsu_date"],"wick":wick,
            "exchange":accepted["exchange"],"symbol":accepted["symbol"],"interval":accepted["interval"]},
        "J106_primary_record":accepted,"J135_primary_record":rejected,"L09_primary_record":source,
        "price_semantics":"The manually drawn quote is approximate. This gate binds its explicitly named May5 BSU to the observed native wick; it does not demand the decimal drawn line81787.83988184528.",
        "source_hashes":{rel(p):sha(p) for p in (PREFERENCES,JOURNAL,REVIEW,MARKET,Path(__file__))}}


def evaluate_identity(snapshot,contract):
    required=contract["required_identity"]
    rows=snapshot.get("selection_audit",[])
    exact=[r for r in rows if r.get("price")==required["price"] and r.get("bsu_index")==required["bsu_index"]
           and stamp(r.get("bsu_time"))==required["bsu_open_time_ms"]]
    by_price=[r for r in rows if r.get("price")==required["price"]]
    kept=[r for r in rows if r.get("decision")=="kept"]
    checks={"full_selection_audit_available":isinstance(rows,list) and bool(rows),
        "accepted_BSU_closed_by_snapshot":type(snapshot.get("as_of_ms")) is int and snapshot["as_of_ms"]>=required["bsu_open_time_ms"]+DAY,
        "accepted_identity_unique":len(exact)==1,
        "accepted_identity_kept":len(exact)==1 and exact[0].get("decision")=="kept"}
    return {"selection_checks":checks,"passes_identity_selection_contract":all(checks.values()),
        "exact_identity_rows":[{k:r.get(k) for k in ("price","bsu_index","bsu_time","decision","reasons")} for r in exact],
        "same_price_other_identity_rows":[{k:r.get(k) for k in ("price","bsu_index","bsu_time","decision","reasons")} for r in by_price if r not in exact],
        "kept_prices_for_review_only":[r["price"] for r in kept],"price_tolerance_substitution_allowed":False}


def evaluate(snapshot_path):
    contract=source_contract()
    snapshot=read(snapshot_path)
    producer_paths=[snapshot_path.parent/name for name in ("verification.json","report.json")]
    producer_path=next((p for p in producer_paths if p.is_file() and read(p).get("source_hashes",{}).get(rel(MARKET))==sha(MARKET)),None)
    binding_ok=producer_path is not None
    verdict=evaluate_identity(snapshot,contract)
    source_bindings=dict(contract["source_hashes"])
    source_bindings[rel(snapshot_path)]=sha(snapshot_path)
    if producer_path:source_bindings[rel(producer_path)]=sha(producer_path)
    inputs_valid=contract["source_checks_passed"] and binding_ok
    return {"schema":"author_explicit_BSU_working_identity_regression_v1","contract_id":"J106_KEEP_MAY5_BSU_J135_MARKER_ONLY",
        "all_input_checks_passed":inputs_valid,"snapshot_producer_binds_same_market":binding_ok,
        "passes_current_review_gate":inputs_valid and verdict["passes_identity_selection_contract"],
        "source_contract":contract,**verdict,"source_hashes":source_bindings,
        "evaluation_only":True,"runtime_filter_applied":False,"production_price_blacklist":False,
        "selector_runs":0,"PN_runs":0,"candidate_or_preferences_changed":False,
        "scope":"This one explicit accepted BSU must remain in the working set. The contract does not impose exact origin/price identity on other author levels, and it does not validate the whole algorithm.",
        "future_author_revision":"A later explicit author revision needs a versioned source-contract update; no nearby substitute or inferred supersession clears this gate.",
        "source_provenance":"J106/J135 are exact preserved structured journal records, not claimed to be verified verbatim chat transcripts."}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=evaluate(args.snapshot.resolve())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"all_input_checks_passed":result["all_input_checks_passed"],"passes_current_review_gate":result["passes_current_review_gate"],
        "identity_checks":result["selection_checks"]},ensure_ascii=False))
    return 0 if result["passes_current_review_gate"] else 1


if __name__=="__main__":raise SystemExit(main())
