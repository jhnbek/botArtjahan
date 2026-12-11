"""Independent audit of saved all687 replay. No selector or PN execution."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
STAGE=HERE.parent
sys.path.insert(0,str(STAGE))
import common


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--result",type=Path,default=STAGE/"selector_result")
    parser.add_argument("--output",type=Path,default=HERE/"replay_review_preclock.json")
    args=parser.parse_args()
    paths=[common.PREV/"public_result/snapshot.json",args.result/"snapshot.json",args.result/"report.json",common.MARKET]
    before,after,producer,market=map(common.read,paths)
    old={(r["price"],r["bsu_index"]):r for r in before["selection_audit"]}
    new={(r["price"],r["bsu_index"]):r for r in after["selection_audit"]}
    changes=[];refusals=[];unexpected_context_changes=[]
    for ident,a in old.items():
        b=new[ident]
        fields=sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k))
        if fields:changes.append({"price":ident[0],"origin":ident[1],"old_decision":a["decision"],"new_decision":b["decision"],"changed_fields":fields})
        oa={(r["index"],r["kind"]):r for r in a["stopping_contacts"]}
        nb={(r["index"],r["kind"]):r for r in b["stopping_contacts"]}
        for key,ctx in oa.items():
            if nb.get(key)!=ctx:
                value=nb.get(key,{})
                if ctx.get("basis")!="incoming_stop" or value.get("basis") is not None or not value.get("native_stop_credit_refusal"):
                    unexpected_context_changes.append({"price":ident[0],"key":key,"old":ctx,"new":value})
                else:
                    refusal=value["native_stop_credit_refusal"]
                    refusals.append({"price":ident[0],"contact_index":key[0],"kind":key[1],"old_known_index":ctx["known_index"],
                        "new_known_index":value["known_index"],"refusal_known_index":refusal["known_index"],
                        "clock_backdated":refusal["known_index"]<ctx["known_index"]})
    oldkept={r["price"] for r in old.values() if r["decision"]=="kept"}
    newkept={r["price"] for r in new.values() if r["decision"]=="kept"}
    saved={(r["price"],r["origin"]):r for r in producer["changed"]}
    producer_match=len(saved)==len(changes) and all(
        set(saved[r["price"],r["origin"]]["changed_fields"])==set(r["changed_fields"])
        and all(saved[r["price"],r["origin"]][f]==r[f] for f in ("old_decision","new_decision")) for r in changes)
    technical={"all687_exact_identities":len(old)==len(new)==len(after["selection_audit"])==687 and old.keys()==new.keys(),
        "all687_independent_evidence_byte_equivalent":all(a["independent_strength"]==new[k]["independent_strength"] for k,a in old.items()),
        "all687_own_scores_exact":all(a["strength_score"]==new[k]["strength_score"] for k,a in old.items()),
        "all687_clean_contact_counts_preserved":all(a["clean_contact_count"]==new[k]["clean_contact_count"] for k,a in old.items()),
        "all687_origin_identities_preserved":all(a["bsu_time"]==new[k]["bsu_time"] for k,a in old.items()),
        "native_only_incoming_contexts_changed":not unexpected_context_changes,
        "all_original_context_knowledge_preserved":all(r["old_known_index"]==r["new_known_index"] for r in refusals),
        "producer_changed_rows_complete":producer_match,
        "producer_added_removed_complete":producer["added"]==sorted(newkept-oldkept) and producer["removed"]==sorted(oldkept-newkept),
        "no_orders_model_or_promotion":after["automatic_orders_allowed"] is False and after["active_model_connected"] is False and producer["active_promoted"] is False}
    controls=[]
    for price in (71805.2,104203.9,62216.4,74900.,88560.1,85211.1,117896.7,81787.,114710.,90597.,115750.):
        a=next(r for r in old.values() if r["price"]==price);b=new[price,a["bsu_index"]]
        controls.append({"price":price,"old_decision":a["decision"],"new_decision":b["decision"],
            "new_reasons":b["reasons"],"native_reactions_before":a["reaction_episodes"],"native_reactions_after":b["reaction_episodes"],
            "own_strength_exact":a["independent_strength"]==b["independent_strength"]})
    collateral=[]
    for price,index in ((81787.,567),(115750.,306)):
        b=market["bars"][index];prev=market["bars"][index-1]
        collateral.append({"price":price,"contact_index":index,"UTC":datetime.fromtimestamp(b["open_time_ms"]/1000,timezone.utc).isoformat(),
            "previous_bar_index":index-1,"previous_OHLC":{k:prev[k] for k in ("open","high","low","close")},
            "contact_OHLC":{k:b[k] for k in ("open","high","low","close")},
            "prior_own_LP2_indices":[index-2,index-1]})
    semantic={"source_retained81787_still_kept":81787. in newkept,
        "delayed_proof_refusal_clocks_not_backdated":not any(r["clock_backdated"] for r in refusals),
        "historically_rejected115750_removed":115750. not in newkept,
        "other_six_named_author_controls_retained":{71805.2,104203.9,62216.4,74900.,88560.1,85211.1}<=newkept}
    sources=[Path(__file__),*paths,STAGE/"native_stop_review/unit_integration.json",
             common.T/"author_touch_entry_quality_20261120/source_preferences_v41.json"]
    report={"schema":"saved_native_stop_replay_independent_review_v1","technical_checks_passed":all(technical.values()),"technical_checks":technical,
        "semantic_checks_passed":all(semantic.values()),"semantic_checks":semantic,"candidate_acceptable":False,
        "full_changed_rows":changes,"changed_row_count":len(changes),"added":sorted(newkept-oldkept),"removed":sorted(oldkept-newkept),
        "native_stop_refusals":refusals,"unexpected_context_changes":unexpected_context_changes,"named_controls":controls,
        "collateral81787_and_target115750_priorLP2_comparison":collateral,
        "finding":"The broad later-contact incoming-stop veto removes a source-retained81787 together with rejected115750. Both affected reactions follow their own LP2; exempting LP2 alone restores both.",
        "source_binding81787":{"file":"author_touch_entry_quality_20261120/source_preferences_v41.json","lines":[3425,3513,3519],
            "facts":["J106 retains81787 withMay5 origin.","J135 rejectsMay15 confirmation only, not81787 origin.","Author later explicitly names81787 breakout inSeptember."]},
        "metadata_failure_is_separate_from_selection_failure":True,
        "PN_runs":0,"selector_runs":0,"runtime_changed":False,"source_hashes":{common.rel(p):common.sha(p) for p in sources}}
    if args.output.exists():raise SystemExit("Preserve existing review; choose a new --output filename")
    common.save(args.output,report)
    print(json.dumps({"technical":report["technical_checks_passed"],"semantic":semantic,"changed":len(changes),
        "refusals":len(refusals),"delayed_clock_failures":sum(r["clock_backdated"] for r in refusals),"sha256":common.sha(args.output)},ensure_ascii=False))


if __name__=="__main__":main()
