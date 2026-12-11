"""Read-only scope comparison of native strength chopping and historical roles."""
from collections import Counter
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent.parent
BASE = T / "weak_68839_continuation_20261020"
HISTORY = T / "december_reaction_resume_20261020/historical_contacts"
DAY = 86_400_000
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def rebase(value, offset, key=""):
    if isinstance(value, dict):
        return {k: rebase(v, offset, k) for k,v in value.items()}
    if isinstance(value, list):
        if key == "indices":
            return [v + offset for v in value]
        return [rebase(v, offset, key) for v in value]
    if type(value) is int and (key == "index" or key.endswith("_index")):
        return value + offset
    return value


def main():
    bind(Path(__file__))
    snap = read(BASE / "result/snapshot.json")
    raw = read(BASE / "result/preselection.json")
    observed = read(HISTORY / "observations.json")
    history_review = read(HISTORY / "review.json")
    bind(HISTORY / "observer.py")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    rows = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snap["as_of_ms"]]
    bars = [SimpleNamespace(open_time=b["open_time_ms"],
            **{k:b[k] for k in ("open", "high", "low", "close")}) for b in rows]
    offset = observed["working_window_offset"]
    raw_by_price = {r["price"]:r for r in raw}
    audit = {r["price"]:r for r in snap["selection_audit"]}
    historical = {r["native_identity"]["price"]:r for r in observed["profiles"]}
    author = read(T / "author_local_strength_20261019/author_reply.json")
    rule = read(T / "level_chop_context_20261014/author_instruction.json")
    followup = read(T / "level_chop_context_20261014/author_followup.json")
    sources = read(T / "level_chop_context_20261014/source_chop_context.json")
    prefs = read(BASE / "source_preferences_v27.json")
    for source in sources["primary_sources"]:
        bind(ROOT / source["path"]).read_text(encoding="utf-8-sig")
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014"),
                   str(T / "level_causal_lineage_20261014")]
    package = "_remaining_chop_scope"
    spec = importlib.util.spec_from_file_location(package, bind(BASE / "candidate/__init__.py"),
        submodule_search_locations=[str(BASE / "candidate")])
    module = importlib.util.module_from_spec(spec)
    sys.modules[package] = module
    spec.loader.exec_module(module)
    structure = importlib.import_module(package + ".engine.level_structure")
    selection = importlib.import_module(package + ".engine.level_selection")
    shared = importlib.import_module("chop_context")
    for name in ("engine/level_structure.py", "engine/level_selection.py",
                 "engine/level_history.py", "author_scale.py", "pn.py"):
        bind(BASE / "candidate" / name)
    bind(T / "level_chop_context_20261014/chop_context.py")
    bind(ROOT / "knowledge_bot/scenario_author_atr.py")
    bind(ROOT / "knowledge_bot/scenario_author_piercing.py")
    params = structure.StructureParams()
    atrs = structure.atr_series(bars, params.atr_period)
    local_atrs = structure.atr_series(bars[offset:], params.atr_period)
    cases = {}
    for price in (83774.3, 68839., 81787., 117896.7, 58042.6, 85211.1):
        saved, full = audit[price], historical[price]
        raw_events = raw_by_price[price]["structure"].get("events", [])
        recalculated = selection.interaction_chopping(
            bars[offset:], price, raw_events, local_atrs, SimpleNamespace(atr_period=params.atr_period))
        local_runs = rebase(structure.chopping_runs(
            bars[offset:], price, params, local_atrs), offset)
        full_runs = structure.chopping_runs(bars, price, params, atrs)
        local_counted = {i for r in local_runs for i in r["indices"]}
        full_counted = {i for r in full_runs for i in r["indices"]}
        all_chops = [e for e in full["events"] if e["role"] == "chop"]
        local_chops = [e for e in all_chops if e["index"] >= offset]
        lp_pairs = {tuple(e["indices"]) for e in full["events"]
                    if e["role"] == "false_breakout_two_bar"}
        adjacent_pairs = []
        for i in range(1, len(bars)):
            if shared.continues_crossing(bars, i, price):
                adjacent_pairs.append(dict(indices=[i-1, i], observed_after_close_index=i,
                    known_at_ms=rows[i]["open_time_ms"] + DAY,
                    exact_native_LP2_pair=(i-1,i) in lp_pairs,
                    before_working_window=i < offset))
        intervals = [(126, 150), (158, 177)] if price == 83774.3 else (
            [(474, 483), (496, 498)] if price == 68839. else
            [(564, 567)] if price == 81787. else [(330, 331)] if price == 117896.7
            else [(611, 617)] if price == 58042.6 else [(127, 149), (419, 423)])
        examples = []
        for start, end in intervals:
            block = []
            for i in range(start, end+1):
                b = bars[i]
                native_body_cross = bool(atrs[i] and
                    min(b.open,b.close) < price - params.chop_side_atr*atrs[i]
                    and max(b.open,b.close) > price + params.chop_side_atr*atrs[i])
                block.append(dict(index=i, date=rows[i]["open_time"],
                    OHLC={k:rows[i][k] for k in ("open","high","low","close")},
                    prior_author_ATR=atrs[i], historical_shared_cross=shared.spans_level(b,price),
                    previous_and_current_cross=shared.continues_crossing(bars,i,price),
                    native_body_cross_beyond_008ATR=native_body_cross,
                    counted_in_active_interaction_chopping=i in local_counted,
                    counted_by_same_definition_on_full_history=i in full_counted,
                    roles=[deepcopy(e) for e in full["events"] if e["index"] == i],
                    earlier_LP2_cover=[deepcopy(e) for e in full["events"]
                        if e["role"] == "false_breakout_two_bar" and i in e["indices"]]))
            examples.append(dict(start_index=start,end_index=end, bars=block))
        cases[str(price)] = dict(
            selected=saved["decision"] == "kept", origin_index=saved["bsu_index"],
            active_counter=saved["interaction_chopping"],
            active_counter_exactly_reproduced=rebase(recalculated,offset)==saved["interaction_chopping"],
            full_history_native_counter_runs=full_runs,
            same_quote_chop_events_full=len(all_chops),
            same_quote_chop_events_before_window=sum(e["index"]<offset for e in all_chops),
            same_quote_chop_events_in_window=len(local_chops),
            in_window_same_quote_chop_events_not_counted=[
                dict(index=e["index"],kind=e["kind"],known_index=e["known_index"],
                     date=rows[e["index"]]["open_time"],
                     own_LP2_same_bar=any(e["index"] in pair for pair in lp_pairs))
                for e in local_chops if e["index"] not in local_counted],
            shared_adjacent_crossing_pairs=adjacent_pairs,
            native_LP2_pairs=sorted(map(list,lp_pairs)), examples=examples)
    # Existing all598 observations only: no discovery, PN graph or scoring replay.
    coverage = []
    for price, full in historical.items():
        chop = [e for e in full["events"] if e["role"] == "chop"]
        coverage.append(dict(price=price,selected=audit[price]["decision"]=="kept",
            before_window_chop_events=sum(e["index"]<offset for e in chop),
            in_window_chop_events=sum(e["index"]>=offset for e in chop),
            current_counter=audit[price]["interaction_chopping"]["crossing_count"]
                if "interaction_chopping" in audit[price] else None))
    target_range = [e for e in historical[83774.3]["events"]
                    if 126 <= e["index"] <= 150 and e["role"] == "chop"]
    lp817 = next(e for e in historical[81787.]["events"]
                 if e["role"] == "false_breakout_two_bar" and e["indices"] == [565,566])
    checks = dict(
        closed701_and_same_asof=len(rows)==701 and observed["requested_as_of_ms"]==snap["as_of_ms"],
        full_observer_all598_identities_current=len(historical)==len(raw_by_price)==598
            and set(historical)==set(raw_by_price)
            and all(historical[p]["native_identity"]["origin_index"]==audit[p]["bsu_index"] for p in audit),
        unchanged_native_classifier_since_observer=all(
            (BASE/"candidate"/name).read_bytes()
            ==(T/"contact_density_review_20261020/candidate"/name).read_bytes()
            for name in ("engine/level_structure.py","author_scale.py","pn.py")),
        all_six_active_counters_exactly_reproduced=all(c["active_counter_exactly_reproduced"] for c in cases.values()),
        actual_native_band008_not015=params.chop_side_atr==.08 and params.merge_atr==.15,
        Apr6_named_history_is_before_window=150<offset==152 and rows[152]["open_time"].startswith("2025-03-23"),
        Apr6_14_chop_roles_in_author_range_and15_before_window=len(target_range)==14
            and cases["83774.3"]["same_quote_chop_events_before_window"]==15,
        Apr6_postwindow_chop_coverage_gap=cases["83774.3"]["same_quote_chop_events_in_window"]==17
            and len(cases["83774.3"]["in_window_same_quote_chop_events_not_counted"])>0,
        Feb68839_local_chop_coverage_gap=cases["68839.0"]["same_quote_chop_events_in_window"]==17
            and len(cases["68839.0"]["in_window_same_quote_chop_events_not_counted"])>0,
        exact_or_allowed_luft_not_crossing=not shared.spans_level(bars[130],83774.3),
        positive81787_LP2_prebar_clear=not shared.spans_level(bars[564],81787.)
            and shared.qualifying_two_bar_return(bars,565,81787.,True,end=567)
            and lp817["known_index"]==566,
        positive81787_LP2_pair_also_spans_two_bars=shared.continues_crossing(bars,566,81787.),
        positive81787_later_ordinary_contact_preserved=any(
            e["index"]==567 and e["kind"]=="H" and e["confirms_level"]
            for e in historical[81787.]["events"]) and audit[81787.]["decision"]=="kept",
        positive117896_has_chop_history_and_later_accepted_ordinary=cases["117896.7"]["same_quote_chop_events_full"]>0
            and any(e["index"]==331 and e["kind"]=="H" and e["confirms_level"]
                    for e in historical[117896.7]["events"])
            and audit[117896.7]["decision"]=="kept",
        author_two_crossing_bars_and_prebar_rule_preserved=
            rule["rules"]["minimum_consecutive_crossing_bars_for_chop"]==2
            and "preceding bar not to cross" in followup["scope"],
        no_future_events=all(e["known_index"]<701 and e["geometry_known_at_ms"]<=rows[-1]["open_time_ms"]+DAY
            for p in historical.values() for e in p["events"]),
        all_bound_files_unchanged=all(
            hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in HASHES.items()))
    result = dict(
        schema="native_chop_strength_counter_and_full_history_scope_review_v1",
        scope=dict(active_candidate=(BASE/"candidate").relative_to(ROOT).as_posix(),
            full_closed_count=701,window_offset=152,active_raw=598,active_working=23,
            historical_observer_current_quote_conditioned=True,
            historical_candidate_availability_claimed=False,
            PN_graph_or_discovery_or_selector_rerun=False,
            six_native_counter_reproductions_only=True,
            scores_roles_labels_or_active_files_modified=False),
        exact_Apr6_author_answer=author["exact_user_answer"],
        author_Apr6_range_is_weak_reaction_assessment_not_every_bar_chop_label=True,
        findings=[
            "The contact classifier already uses shared author crossing context at the existing0.03% price rule. The strength counter independently counts consecutive bodies beyond0.08ATR or repeated same-side wick returns.",
            "The0.15 value is merge_atr, not the active chop_side_atr. No threshold was changed.",
            "At83774.3 the named Feb25-Mar21 range is entirely before the Mar23 working-window start. The full quote-conditioned ledger retains14chop-role events inside that range and15before the window includingMar22; the active counter cannot see that history.",
            "Even inside the window, native chop roles and the strength counter differ. Mixed body/wick sequences and bodies ending inside the ATR band can be classified chop without entering the separate run counter.",
            "Counting all adjacent range crossings as a destructive chop rule would misclassify the positive81787 May10-May11 LP2. Its priorMay9bar is separated and the laterMay12ordinary contact remains valid; the returnbar also has an opposite-side chop annotation.",
            "Positive117896.7 has substantial earlier chopping but preserves its author-confirmed Sep18 ordinary contact. A historical chop count is not a permanent line veto.",
            "The full observer retains evidence with causal role clocks but is not connected to strength. Merely connecting a larger count requires a separate strength/recovery contract; source rules do not authorize a new blacklist or universal history veto."],
        source_scope=dict(primary_sources=[{k:v for k,v in s.items() if k!="text"} for s in sources["primary_sources"]],
            latest_two_bar_rule=rule, LP1_followup_scope=followup["scope"],
            LP1_followup_verbatim_encoding_unrecoverable_in_saved_file=True,
            primary_recovery="A whole bar must separate from the line after chopping; subsequent holding/ordinary contact must be evaluated causally.",
            consecutive_crossing_is_not_any_HL_overlap=True,
            existing_003_percent_luft_preserved=True,
            valid_LP2_before_pattern_clear_exception_preserved=True,
            foreign_parent_roles_never_transferred=True),
        cases=cases,
        all598_saved_ledger_summary=dict(
            profiles_with_pre_window_chop=sum(r["before_window_chop_events"]>0 for r in coverage),
            selected_profiles_with_pre_window_chop=sum(r["selected"] and r["before_window_chop_events"]>0 for r in coverage),
            profiles_with_in_window_chop=sum(r["in_window_chop_events"]>0 for r in coverage),
            in_window_chop_but_zero_counter_prices=[r["price"] for r in coverage
                if r["in_window_chop_events"] and r["current_counter"]==0],
            no_new_selection_counterfactual=True,rows=coverage),
        proposed_next_step="Keep separate full-history same-quote contextual chopping, recoveries and current working reaction support. Before any strength consumer, specify LP2 endpoint precedence and recovery after a genuinely separated bar; replay known positives. This audit introduces no consumer.",
        promotion_allowed=False,all_checks_passed=all(checks.values()),checks=checks,source_hashes=HASHES)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"review.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=result["all_checks_passed"],checks=len(checks),bindings=len(HASHES),
        failed=[k for k,v in checks.items() if not v],
        cases={p:{k:v for k,v in c.items() if k in (
            "same_quote_chop_events_full","same_quote_chop_events_before_window","same_quote_chop_events_in_window")}
            for p,c in cases.items()})))
    if not result["all_checks_passed"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
