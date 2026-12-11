"""Audit canonical same-quote event support; no scoring or selector replay."""
from collections import Counter
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent.parent
BASE = T / "weak_68839_continuation_20261020"
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def global_event(event,offset):
    result=deepcopy(event)
    for key in ("index","known_index","origin_index","origin_known_index"):
        if type(result.get(key)) is int:
            result[key]+=offset
    result["indices"]=[i+offset for i in result.get("indices",[])]
    return result


def main():
    bind(Path(__file__))
    sys.path[:0]=[str(ROOT),str(T/"level_chop_context_20261014")]
    helper_path=bind(OUT/"counter_helper.py")
    spec=importlib.util.spec_from_file_location("_canonical_chop_counter",helper_path)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    bind(T/"level_chop_context_20261014/chop_context.py")
    bind(ROOT/"knowledge_bot/scenario_author_piercing.py")
    scope_review=read(OUT/"review.json")
    for name,expected in scope_review["source_hashes"].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
        bind(ROOT/name)
    raw=read(BASE/"result/preselection.json")
    snapshot=read(BASE/"result/snapshot.json")
    full=read(T/"december_reaction_resume_20261020/historical_contacts/observations.json")
    market=read(T/"full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars=[b for b in market["bars"] if b["open_time_ms"]+86400000<=snapshot["as_of_ms"]]
    offset=full["working_window_offset"]
    scale_path=bind(BASE/"candidate/author_scale.py")
    scale_spec=importlib.util.spec_from_file_location("_canonical_chop_author_scale",scale_path)
    scale=importlib.util.module_from_spec(scale_spec);scale_spec.loader.exec_module(scale)
    local_bars=[SimpleNamespace(open_time=b["open_time_ms"],
                **{k:b[k] for k in ("open","high","low","close")}) for b in bars[offset:]]
    local_atrs=scale.author_atr_series(local_bars)
    structure_source=bind(BASE/"candidate/engine/level_structure.py").read_text(encoding="utf-8-sig")
    band=float(re.search(r"chop_side_atr:\s*float\s*=\s*([0-9.]+)",structure_source).group(1))
    historical={r["native_identity"]["price"]:r for r in full["profiles"]}
    records={r["price"]:r for r in snapshot["selection_audit"]}
    prices=(83774.3,68839.,81787.,117896.7,58042.6,85211.1,90025.)
    source_digest=hashlib.sha256(json.dumps([raw,full],sort_keys=True).encode()).hexdigest()
    rows=[];examples={};refusals=Counter();all_causal=True
    for profile in raw:
        price=profile["price"]
        local=[global_event(e,offset) for e in profile["structure"].get("events",[])]
        events=historical[price]["events"]
        observed={
            "local_native_own_events":helper.canonical_chop_support(bars,price,local,start_index=offset),
            "full_same_quote_events_in_window":helper.canonical_chop_support(bars,price,events,start_index=offset),
            "full_same_quote_events_all701":helper.canonical_chop_support(bars,price,events)}
        for name,value in observed.items():
            refusals.update(name+":"+e["reason"] for e in value["refused_event_support"])
            all_causal &= all(max(e["indices"])<=e["known_index"]<len(bars) for e in value["pair_proofs"])
        interactions={i+offset for i,b in enumerate(local_bars) if local_atrs[i]
            and b.low<=price+band*local_atrs[i] and b.high>=price-band*local_atrs[i]}
        rows.append(dict(price=price,origin_index=records[price]["bsu_index"],
            selected=records[price]["decision"]=="kept",
            previous_crossing_count=records[price].get("interaction_chopping",{}).get("crossing_count"),
            previous_interaction_count=records[price].get("interaction_chopping",{}).get("interaction_count"),
            canonical_unique_bars={k:v["crossing_count"] for k,v in observed.items()},
            unchanged_native_local_interaction_count=len(interactions),
            counted_support_outside_native_local_denominator={
                k:sorted(set(v["crossing_indices"])-interactions) for k,v in observed.items()
                if k!="full_same_quote_events_all701"},
            eligible_numerator_with_unchanged_native_denominator={
                k:len(set(v["crossing_indices"])&interactions) for k,v in observed.items()
                if k!="full_same_quote_events_all701"},
            incomplete_event_support={k:sum(e["reason"] not in (
                "foreign_parent_role_not_same_quote","same_pair_is_causal_own_LP2","outside_closed_scope",
                "support_outside_source_scope") for e in v["refused_event_support"])
                for k,v in observed.items()}))
        if price in prices:examples[str(price)]=observed
    # A valid LP2 return may also carry an opposite-side chop role. Only its
    # own two-bar support is removed; a later distinct crossing pair remains.
    synthetic=[
        dict(open=95.,high=98.,low=94.,close=96.),
        dict(open=96.,high=104.,low=95.,close=103.),
        dict(open=103.,high=104.,low=97.,close=99.),
        dict(open=99.,high=102.,low=96.,close=97.)]
    lp=dict(index=1,indices=[1,2],known_index=2,kind="H",price=104.,
            role="false_breakout_two_bar",entry_context_only=True)
    returning=dict(index=2,indices=[2],known_index=2,kind="L",price=97.,
                   role="chop",entry_context_only=False)
    later=dict(index=3,indices=[3],known_index=3,kind="H",price=102.,
               role="chop",entry_context_only=False)
    isolated=helper.canonical_chop_support(synthetic,100.,[lp,returning],as_of_index=2)
    extended=helper.canonical_chop_support(synthetic,100.,[lp,returning,later])
    reflected=[dict(open=200-b["open"],high=200-b["low"],low=200-b["high"],close=200-b["close"])
               for b in synthetic]
    mirrored_events=[{**e,"price":200-e["price"],"kind":"L" if e["kind"]=="H" else "H"}
                     for e in (lp,returning,later)]
    mirrored=helper.canonical_chop_support(reflected,100.,mirrored_events)
    dedup=helper.canonical_chop_support(synthetic,100.,[lp,returning,later,later])
    unknown=helper.canonical_chop_support(synthetic,100.,[{**later,"known_index":None}])
    foreign=helper.canonical_chop_support(synthetic,100.,[{**later,"origin_price":110.}])
    target=examples["81787.0"]["full_same_quote_events_all701"]
    own_pair=[r for r in target["refused_event_support"]
              if r["reason"]=="same_pair_is_causal_own_LP2" and r["indices"]==[565,566]]
    checks=dict(
        all598_saved_identities_audited=len(rows)==598 and len(bars)==701 and offset==152,
        source_events_and_profiles_immutable=source_digest==hashlib.sha256(
            json.dumps([raw,full],sort_keys=True).encode()).hexdigest(),
        all_pair_proofs_known_by_cutoff=all_causal,
        native_local_interaction_denominators_reproduced=all(
            r["previous_interaction_count"] is None
            or r["previous_interaction_count"]==r["unchanged_native_local_interaction_count"] for r in rows),
        own81787_May10_11_pair_preserved=len(own_pair)==1
            and not any(p["indices"]==[565,566] for p in target["pair_proofs"]),
        isolated_LP2_not_counted=isolated["crossing_count"]==0,
        later_separate_chop_pair_not_erased=extended["crossing_indices"]==[2,3],
        HL_mirror_support_equal=mirrored["crossing_indices"]==extended["crossing_indices"],
        repeated_event_records_do_not_double_count=dedup["crossing_indices"]==extended["crossing_indices"],
        missing_clock_refused_not_guessed=unknown["crossing_count"]==0
            and unknown["refused_event_support"][0]["reason"]=="unsupported_event_shape",
        foreign_parent_role_not_used=foreign["crossing_count"]==0
            and foreign["refused_event_support"][0]["reason"]=="foreign_parent_role_not_same_quote",
        future_chop_not_counted=helper.canonical_chop_support(
            synthetic,100.,[later],as_of_index=2)["crossing_count"]==0,
        no_score_or_stopping_run_replacement=all(
            not v["strength_fraction_computed"] and not v["stopping_runs_replaced"]
            for e in examples.values() for v in e.values()),
        all_bound_sources_unchanged=all(
            hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in HASHES.items()))
    result=dict(
        schema="canonical_existing_same_quote_chop_support_audit_v1",
        scope=dict(all598_saved_profiles=True,closed_count=701,local_offset=152,
            new_detector=False,new_threshold=False,PN_graph_or_discovery_or_selector_rerun=False,
            scores_or_selection_changed=False),
        helper_contract=dict(
            path=helper_path.relative_to(ROOT).as_posix(),
            callable="canonical_chop_support(bars,price,events,*,start_index=0,as_of_index=None)",
            native_own_single_endpoint_chop_known_on_same_close="support [index-1,index]",
            first_repeated_wick_chop_known_next_close="support [index,index+1]",
            proof_required="Existing shared spans_level on both adjacent closed bars, exact source endpoint, valid clock.",
            exact_own_LP2_exception="Remove only a support pair identical to a valid own LP2 with separated prebar and known return. A different later pair remains.",
            unique_bar_count_and_pair_clocks=True,refuse_unsupported_records=True,
            events_input_is_same_quote_evidence_not_author_labels=True,
            foreign_parent_records_refused=True,
            full_history_is_current_quote_conditioned_not_original_candidate_availability=True),
        score_only_shadow_plan=[
            "Choose and declare local-native-own event scope versus full-history same-quote scope; do not silently combine them.",
            "Use canonical crossing_indices only for the existing interaction penalty. Keep original chop['runs'], stopping contexts, ordinary episodes and origin evidence unchanged in this ablation.",
            "Retain the existing interaction denominator on exactly the same bars. Verify every counted bar belongs to that denominator; if not, report the mismatch instead of silently adding denominator bars or clipping the fraction.",
            "Use the existing penalty coefficient, then rerun the native selection and old/source-scoped constraints. No score, origin, LP/chop role or selection claim is made here."],
        summary=dict(refusal_counts=dict(sorted(refusals.items())),
            unsupported_support_rows=[r["price"] for r in rows if any(r["incomplete_event_support"].values())],
            local_vs_full_same_window_differ=sum(
                r["canonical_unique_bars"]["local_native_own_events"]
                !=r["canonical_unique_bars"]["full_same_quote_events_in_window"] for r in rows),
            local_numerator_denominator_scope_mismatches=sum(
                bool(r["counted_support_outside_native_local_denominator"]["local_native_own_events"]) for r in rows),
            full_window_numerator_denominator_scope_mismatches=sum(
                bool(r["counted_support_outside_native_local_denominator"]["full_same_quote_events_in_window"]) for r in rows)),
        rows=rows,examples=examples,
        limitations=[
            "Own event ledgers can be incomplete where projected foreign provenance replaced a same-quote event. Full-history observer coverage is reported separately.",
            "Concrete68839 local support530-531 lacks the ownLP2 record retained by the full observer. Full observer excludes that pair, while separate531-532chopping remains. Local projection and full own context are not interchangeable.",
            "Native local denominator excludes its first10bars without prior ATR. Canonical support may include a preceding bar there; raw unique count divided by that denominator would mix eligibility scopes. Eligible intersection counts are exported separately without applying a penalty.",
            "A pair-supported count is not a permanent weakness rule: later separated bars and holding remain distinct evidence.",
            "Merging pair supports into runs records their current known end; per-pair and per-bar clocks must be used for earlier historical cutoffs.",
            "No broad foreign LP/chop mask, no new numeric cutoff, no auto-rejection of accepted117896 or81787."],
        all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES,
        promotion_allowed=False)
    (OUT/"canonical_review.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(passed=result["all_checks_passed"],checks=len(checks),bindings=len(HASHES),
        failures=[k for k,v in checks.items() if not v],summary=result["summary"],
        controls=[r for r in rows if r["price"] in prices]),ensure_ascii=False))
    if not result["all_checks_passed"]:raise SystemExit(1)


if __name__=="__main__":
    main()
