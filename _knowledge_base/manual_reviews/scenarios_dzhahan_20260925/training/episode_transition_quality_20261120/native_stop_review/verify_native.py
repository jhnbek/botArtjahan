"""Independent native stop consumer checks; no selector/PN replay."""
from copy import deepcopy
import ast
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
sys.path.insert(0, str(STAGE))
import common


def run():
    name = "_independent_native_stop_review"
    modules = common.package(STAGE / "candidate", name)
    d, s = modules["engine.level_discovery"], modules["engine.level_selection"]
    helper = importlib.import_module(name + ".engine.native_stop_context")
    separate = helper.separate_native_stop_contexts
    previous = common.PREV / "public_result"
    market_path = common.MARKET
    raw_path = previous / "preselection.json"
    prior_path = previous / "snapshot.json"
    prior = common.read(prior_path)
    rows = [b for b in common.read(market_path)["bars"] if b["open_time_ms"] + common.DAY <= prior["as_of_ms"]]
    full = [d.Bar(b["open_time_ms"], *(b[k] for k in ("open", "high", "low", "close")), 0.) for b in rows]
    inputs_path = common.T / "own_strength_selection_20261120/selector_input.json"
    inputs = common.read(inputs_path)
    offset = inputs["working_offset"]
    params = d.DiscoveryParams(**inputs["params"])
    bars = full[offset:]
    raw = common.read(raw_path)
    byprice = {r["price"]: r for r in raw}
    source_helper = STAGE / "candidate/engine/native_stop_context.py"
    source_selector = STAGE / "candidate/engine/level_selection.py"
    source_own = STAGE / "candidate/engine/independent_strength.py"
    selector_tree = ast.parse(source_selector.read_text(encoding="utf-8"))
    consumers = [fn.name for fn in selector_tree.body if isinstance(fn, ast.FunctionDef)
                 and any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                         and n.func.id == "separate_native_stop_contexts" for n in ast.walk(fn))]
    checks = {
        "consumer_only_called_from_native_selector": consumers == ["select_working_levels"],
        "independent_comparator_source_unchanged": common.sha(source_own) == common.sha(common.PREV / "candidate/engine/independent_strength.py"),
        "shared_stopping_contexts_source_unchanged": ast.dump(next(n for n in selector_tree.body if isinstance(n, ast.FunctionDef) and n.name == "stopping_contexts")) == ast.dump(next(n for n in ast.parse((common.PREV / "candidate/engine/level_selection.py").read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == "stopping_contexts")),
    }
    # Direct contract checks with ordinary OHLC ranges, both symmetric sides.
    def frame(kind, overshoot):
        if kind == "H":
            return [SimpleNamespace(open=99., high=100.+overshoot, low=98., close=99.5),
                    SimpleNamespace(open=99.5, high=100., low=97., close=98.)]
        return [SimpleNamespace(open=101., high=102., low=100.-overshoot, close=100.5),
                SimpleNamespace(open=100.5, high=103., low=100., close=102.)]
    for kind in ("H", "L"):
        contexts = {(1, kind): {"basis": "incoming_stop", "known_index": 1, "hold_indices": [], "formation_chop": []}}
        original = deepcopy(contexts)
        result = separate(frame(kind, .04), 100., contexts)
        checks[f"{kind}_prior_piercing_rejects_only_stop_credit"] = result[1, kind]["basis"] is None and result[1, kind]["known_index"] == 1
        checks[f"{kind}_inputs_unchanged"] = contexts == original
        checks[f"{kind}_within_author_luft_keeps_incoming_stop"] = separate(frame(kind, .026), 100., contexts) == contexts
        checks[f"{kind}_exact_contact_keeps_incoming_stop"] = separate(frame(kind, 0.), 100., contexts) == contexts
        for basis in ("clean_hold", "rejection_tail", "confirmed_inflection", None):
            control = {(1, kind): {**contexts[1, kind], "basis": basis}}
            checks[f"{kind}_{basis}_retained"] = separate(frame(kind, .04), 100., control) == control
        retest = {(1, kind): {**contexts[1, kind], "basis": "rejection_tail", "fresh_retest_after_chop": {"held_since_index": 0}}}
        checks[f"{kind}_fresh_retest_retained"] = separate(frame(kind, .04), 100., retest) == retest
    first = {(0, "H"): {"basis":"incoming_stop", "known_index":0}}
    checks["first_bar_no_preceding_index_access"] = separate(frame("H", .04), 100., first) == first
    delayed = {(1, "H"): {"basis":"incoming_stop", "known_index":5}}
    delayed_frame = frame("H", .04) + [SimpleNamespace(open=98., high=99., low=97., close=98.) for _ in range(4)]
    delayed_result = separate(delayed_frame, 100., delayed)
    checks["delayed_context_main_clock_preserved"] = delayed_result[1,"H"]["known_index"] == 5
    checks["appending_future_bars_cannot_retime_refusal"] = separate(delayed_frame + [SimpleNamespace(open=98.,high=120.,low=70.,close=100.)], 100., delayed) == delayed_result
    clock_check = delayed_result[1,"H"]["native_stop_credit_refusal"]["known_index"] >= delayed[1,"H"]["known_index"]

    # Real geometry-generated contexts, retaining all source profiles/events.
    controls, delayed_actual = [], []
    role_checks = []
    for price in (115750.,114710.,117896.7,71805.2,104203.9,62216.4,74900.,88560.1,85211.1,115749.):
        level = d.Level(**deepcopy(byprice[price]))
        profile = level.structure
        atrs = importlib.import_module(name + ".engine.level_structure").atr_series(bars, params.atr_period)
        chop = s.interaction_chopping(bars, price, profile["events"], atrs, params)
        contexts = s.stopping_contexts(bars, price, profile["events"], params, chop["runs"], origin_index=level.bsu_index)
        contexts, recovered = s.recover_fresh_retests(bars, level, profile, contexts, params, chop["runs"])
        before = deepcopy((contexts,profile))
        after = separate(bars,price,contexts)
        removed = []
        for key, ctx in contexts.items():
            if after[key] != ctx:
                index, kind = key
                removed.append({"index":index+offset,"kind":kind,"old":ctx,"new":after[key],
                    "previous_OHLC":{k:getattr(bars[index-1],k) for k in ("open","high","low","close")}})
                if ctx["known_index"] > index:
                    delayed_actual.append({"price":price,"index":index+offset,"context":ctx,"refusal":after[key]["native_stop_credit_refusal"]})
        untouched = all(after[key] == ctx for key,ctx in contexts.items() if ctx.get("basis") != "incoming_stop")
        lp = {i for e in profile["events"] if e.get("entry_context_only") for i in e.get("indices",[e["index"]])}
        role_checks.append(not any(index in lp for index,kind in after))
        controls.append({"price":price,"contexts_count":len(contexts),"removed_stop_credit":removed,
            "non_incoming_contexts_unchanged":untouched,"source_inputs_unchanged":before==(contexts,profile),
            "fresh_retests_count":len(recovered),"all_fresh_retests_preserved":all(after[r["contact_index"],r["kind"]] == contexts[r["contact_index"],r["kind"]] for r in recovered)})
    checks["real_aug24_incoming_stop_removed"] = any(r["index"]==306 and r["old"]["basis"]=="incoming_stop" and r["new"]["basis"] is None for r in controls[0]["removed_stop_credit"])
    checks["all_real_nonincoming_contexts_and_freshretests_preserved"] = all(r["non_incoming_contexts_unchanged"] and r["all_fresh_retests_preserved"] and r["source_inputs_unchanged"] for r in controls)
    checks["LP_entry_only_events_not_promoted_to_native_stops"] = all(role_checks)
    checks["actual_delayed_contact_keeps_original_context_clock"] = bool(delayed_actual) and all(
        r["old"]["known_index"] == r["new"]["known_index"]
        for control in controls for r in control["removed_stop_credit"])
    result = {"schema":"native_stop_independent_controls_v1","all_behavior_checks_passed":all(checks.values()),"behavior_checks":checks,
        "metadata_clock_check_passed":clock_check,"delayed_context_counterexample":{"input":delayed[1,"H"],"output":delayed_result[1,"H"]},
        "delayed_actual_in_named_controls":delayed_actual,"real_controls":controls,
        "review_status":"bounded_native_interpretation_not_universal_author_rule",
        "author_basis":{"preferences_path":common.rel(common.T / "author_touch_entry_quality_20261120/source_preferences_v41.json"),
            "quote_lines":[1788,1795,1802,1837],"interpretation":"May19/Aug22/Aug23 distinguish a true stopped move from continuation or a smaller bar after a larger extreme. They do not cancel every later ordinary retest after a wick crossing."},
        "semantic_constraints":["Ordinary and LP confirmations are retained.","Fresh retest and clean holding/rejection proofs are retained.","Native rejection metadata must not be available before its original contact/context.","Own physical reaction/score must remain byte-identical in all687 result checks."],
        "PN_runs":0,"full_selector_runs":0,"candidate_modified":False}
    sources=[Path(__file__),source_helper,source_selector,source_own,market_path,raw_path,prior_path,inputs_path,
             common.T / "author_touch_entry_quality_20261120/source_preferences_v41.json"]
    result["source_hashes"]={common.rel(p):common.sha(p) for p in sources}
    common.save(HERE / "unit_integration.json",result)
    print(json.dumps({"behavior_pass":result["all_behavior_checks_passed"],"failed_checks":[k for k,v in checks.items() if not v],
        "metadata_clock_pass":clock_check,"delayed_actual_count":len(delayed_actual),
        "named_controls_changes":{r["price"]:[v["index"] for v in r["removed_stop_credit"]] for r in controls}},ensure_ascii=False))


if __name__ == "__main__":
    run()
