"""Independent bounded artifact review; never invokes full PN or discovery.

Replays one saved-profile selector in memory and exercises the standalone
observer. Writes only independent_review.json beside this script.
"""
from copy import deepcopy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").exists())
T = HERE.parent
BASE = T / "author_90025_review_20261019"
TRIAL = T / "confirmed_limit_strength_20261019"
DAY = 86400000
hashes = {}
checks = {}

def rel(p): return p.relative_to(ROOT).as_posix()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    hashes[rel(p)] = sha(p)
    return json.loads(p.read_text(encoding="utf-8-sig"))
def load_module(name, p):
    hashes[rel(p)] = sha(p)
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod
def valid_bindings(d):
    pairs = d.get("source_hashes", {})
    return bool(pairs) and all((ROOT / p).is_file() and sha(ROOT / p) == h for p, h in pairs.items())

source = read(HERE / "source_review.json")
mechanism = read(HERE / "mechanism_review.json")
ablation = read(HERE / "proposal/no_foreign_chop_ablation.json")
saved_audit = read(HERE / "proposal/no_foreign_chop_audit_global.json")
observer = load_module("_independent_collateral_observer", HERE / "proposal/foreign_context_observer.py")
harness = load_module("_independent_collateral_harness", TRIAL / "mechanism_experiment.py")
checks["all_source_review_bindings_current"] = valid_bindings(source)
checks["all_mechanism_bindings_current"] = valid_bindings(mechanism)
checks["all_ablation_bindings_current"] = valid_bindings(ablation)
checks["no_variant_promoted"] = not mechanism["promotion_allowed"] and not ablation["accepted_fix"] and not ablation["selection_promotion_allowed"]

# The harness intercepts discovery before discover_strong_levels; it supplies
# saved PN context solely to recover the original structural parameters.
c = harness.fixture()
fn, _, _, _ = harness.experiment_selector(c, False, True)
levels, selected, audit = harness.replay(c, fn)
global_audit = c["h"].rebase_bar_indices(audit, c["offset"])
checks["bounded_reselection_all598_exact_saved_ablation"] = len(audit) == 598 and global_audit == saved_audit
checks["all598_raw_structures_unchanged"] = len(levels) == 598 and all(x.structure == r["structure"] for x, r in zip(levels, c["rows"]))
keep = {x.price for x in selected}
original = {x["price"] for x in c["snap"]["selection_audit"] if x["decision"] == "kept"}
old_working = read(TRIAL / "result/working_selection.json")
old_keep = {x["price"] for x in old_working["selection"]}
checks["counts_BASE25_trial18_LP_without_foreign_chop23"] = (len(original), len(old_keep), len(keep)) == (25, 18, 23)
checks["saved_ablation_membership_changes_exact"] = sorted(original - keep) == ablation["removed_from_baseline"] and sorted(keep - original) == ablation["added_to_baseline"] and sorted(keep - old_keep) == ablation["restored_relative_to_restricted_trial"]
checks["old10_constraints_and90025_preserved"] = len(ablation["old10"]) == 10 and all(x["passes"] for x in ablation["old10"]) and 90025.0 in keep and all(p["preferred"]["reference_price"] in keep and p["disfavored"]["reference_price"] not in keep for p in c["prefs"]["preferences"] if p.get("exact_origin_learning_eligible"))
checks["known_Apr6_J237_failures_reported_honestly"] = 83774.3 in keep and 95700.1 in keep and ablation["known_author_negative_checks"]["Apr6_absent"] is False and ablation["known_author_negative_checks"]["J237_May3_absent"] is False
checks["Apr5_Dec1_not_selected"] = 84244.0 not in keep and 83755.3 not in keep
checks["five_removals_stay_unknown_in_source_review"] = len(source["findings"]) == 5 and all(x["author_working_label"] is None for x in source["findings"].values())

market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")["bars"]
fullbars = [SimpleNamespace(open_time=b["open_time_ms"], **{k:b[k] for k in ("open", "high", "low", "close")}) for b in market if b["open_time_ms"] + DAY <= c["snap"]["as_of_ms"]]
structure = importlib.import_module(c["selection"].__package__ + ".level_structure")
atrs = structure.atr_series(fullbars, 14)
raw = {x["price"]:x for x in c["rows"]}
full = c["lineage"]["full_history_resolution"]
actual_matches = 0
causal = True
exact_observers = True
chop_checks = True
observed_source_objects_immutable = True
for case in mechanism["cases"]:
    r = raw[case["price"]]
    frozen = deepcopy((r["structure"]["events"], full))
    observed = observer.observe_foreign_contact_roles(c["bars"], case["price"], r["bsu_index"], r["structure"]["events"], full, c["offset"])
    exact_observers &= observed == case["safe_readonly_observer"]
    observed_source_objects_immutable &= frozen == (r["structure"]["events"], full)
    actual_matches += len(observed["matches"])
    for contact in case["blocked_contacts"]:
        i = contact["index"]
        runs = structure.chopping_runs(fullbars[:i+1], case["price"], structure.StructureParams(), atrs[:i+1])
        recent = [x for x in runs if i-5 <= x["indices"][-1] <= i]
        chop_checks &= recent == contact["same_quote_full_prefix_recent_chop_runs"] == []
        causal &= contact["bar"]["open"] == fullbars[i].open and contact["bar"]["high"] == fullbars[i].high and contact["bar"]["low"] == fullbars[i].low and contact["bar"]["close"] == fullbars[i].close
        for role in contact["full_roles"]:
            causal &= role["parent_origin_index"] < c["offset"] and role["parent_known_index"] < i and role["parent_known_before_contact_open"] and role["known_index"] >= i
checks["actual_five_observers_exact11matches"] = exact_observers and actual_matches == 11
checks["actual_OHLC_and_parent_event_causality"] = causal
checks["actual_observer_inputs_immutable"] = observed_source_objects_immutable
checks["all11_same_quote_closed_prefix_chop_checks_reproduced"] = chop_checks

# Synthetic endpoint guards are intentionally independent of the five quotes.
def fixture(kind):
    bars = [SimpleNamespace(open_time=(i+2)*DAY, open=100., high=110., low=90., close=101.) for i in range(6)]
    quote = bars[0].high if kind == "H" else bars[0].low
    parent = {"index":0,"kind":kind,"price":120. if kind=="H" else 80.,"known_index":1,"known_at_ms":2*DAY}
    endpoint = {"index":4,"kind":kind,"price":110. if kind=="H" else 90.,"timestamp":4*DAY}
    ev = {"role":"chop","origin_index":0,"origin_kind":kind,"origin_price":parent["price"],"origin_known_index":1,"origin_known_at_ms":2*DAY,"known_index":4,"known_at_ms":5*DAY,"suppressed_contacts":[endpoint]}
    full = {"closed_count":8,"as_of_ms":8*DAY,"retained_origins":[parent],"events":[ev]}
    events = [{"index":2,"kind":kind,"confirms_level":True}]
    return bars, quote, events, full

def observe(args):
    b, p, e, f = args
    return observer.observe_foreign_contact_roles(b,p,0,e,f,2)

all_synthetic_outputs = []
for kind in ("H", "L"):
    args = fixture(kind)
    base = observe(args)
    all_synthetic_outputs.append(base)
    checks[f"{kind}_valid_exact_endpoint_observed"] = len(base["matches"]) == 1
    opposite = deepcopy(args); opposite[2][0]["kind"] = "L" if kind == "H" else "H"
    checks[f"{kind}_same_index_opposite_wick_does_not_match"] = not observe(opposite)["matches"]
    future = deepcopy(args)
    future[3]["retained_origins"][0].update(known_index=4,known_at_ms=5*DAY)
    future[3]["events"][0].update(origin_known_index=4,origin_known_at_ms=5*DAY)
    checks[f"{kind}_future_parent_refused"] = not observe(future)["matches"]
    event_future = deepcopy(args); event_future[3]["events"][0]["known_at_ms"] = 9*DAY
    checks[f"{kind}_future_role_refused"] = not observe(event_future)["matches"]
    missing = deepcopy(args); missing[3]["retained_origins"] = []
    checks[f"{kind}_missing_retained_parent_refused"] = not observe(missing)["matches"]
    stale = deepcopy(args); stale[3]["closed_count"] = 9
    checks[f"{kind}_mismatched_full_cutoff_refused"] = observe(stale)["status"] == "unavailable_context"
    changed = deepcopy(args); changed[3]["events"][0]["suppressed_contacts"][0]["price"] += 1.
    checks[f"{kind}_wrong_OHLC_endpoint_refused"] = not observe(changed)["matches"]
    local = deepcopy(args); local[3]["events"][0]["origin_index"] = 2
    checks[f"{kind}_local_parent_not_reinterpreted"] = not observe(local)["matches"]
    ordinary_missing = deepcopy(args); ordinary_missing[2][0]["confirms_level"] = False
    checks[f"{kind}_nonordinary_endpoint_refused"] = not observe(ordinary_missing)["matches"]
    all_synthetic_outputs.extend(observe(x) for x in (opposite,future,event_future,missing,stale,changed,local,ordinary_missing))
checks["every_synthetic_observer_output_score_neutral"] = all(x["strength_score_delta"] == 0 and not x["strength_consumer_enabled"] and not x["changes_native_contacts"] and not x["changes_admission"] and not x["changes_selection"] for x in all_synthetic_outputs)

runtime = read(HERE / "runtime_before.json")
checks["runtime191_files_unchanged"] = len(runtime) == 191 and all((ROOT/p).is_file() and sha(ROOT/p) == h for p,h in runtime.items())
v16 = T / "confirmed_limit_strength_20261019/source_preferences_v16.json"
hashes[rel(v16)] = sha(v16)
checks["v16_unchanged_from_source_freeze"] = source["source_hashes"][rel(v16)] == sha(v16)
for p in [Path(__file__), HERE / "review_mechanism.py", HERE / "proposal/no_foreign_chop_ablation.py", BASE / "candidate/engine/level_selection.py", BASE / "candidate/engine/level_structure.py", TRIAL / "proposal/isolated_reaction_strength.py"]:
    hashes[rel(p)] = sha(p)
hashes.update(c["bindings"])

report = {
    "schema":"collateral_independent_mechanism_review_v1", "checks":checks, "all_checks_passed":all(checks.values()),
    "approved_for_research_candidate":False,"production_promotion_allowed":False,
    "assessment":"The diagnostic accurately demonstrates an unsupported transfer of foreign chop into own-quote strength and honestly rejects both the18-line broad trial and23-line ablation. The standalone observer is suitable as non-consumed research metadata for the tested saved engine contexts; it is not an integrated selector fix.",
    "method":"One independent in-memory re-selection of all598 saved profiles, exact full-audit comparison; five observed contexts/11 endpoints;11 closed-prefix same-quote geometry calculations; H/L adversarial endpoint and cutoff controls. No full PN graph or native candidate discovery rerun.",
    "counts":{"raw":598,"active_BASE_working":25,"unpromoted_broad_trial_working":18,"unpromoted_no_foreign_chop_working":23,"observer_matched_events":actual_matches,"runtime_files":len(runtime)},
    "findings":[
        "The broad trial consumes foreign-line classification as strength at another quote; zeroing those contacts is not implied by their native same-quote formation-chop status.",
        "Removing that foreign-chop consumer restores68839 and104203.9, but also known negatives83774.3 and95700.1; old10 and90025 passing does not make this ablation acceptable.",
        "The ablation also adds101333 and displaces100688 through spacing despite a surviving later Jun21 ordinary episode. This is a secondary selection consequence, not a direct author decision.",
        "80092.3's isolated short own LP has a stronger source rationale for restricting LP movement than the broad chop veto; exact author working approval/rejection remains unknown.",
        "88539.9's dominant historical Apr2 LP2 reaction predates the current December origin. Parent context, historical endpoint decisions, admission and current working selection must stay separate.",
        "Observer uses exact(index,kind), preserves source-event identities and returns zero score change. It has no runtime/candidate integration. Its input contract is the supplied engine ledger; arbitrary malformed external ledgers have not been certified.",
        "Prefix geometry is retrospective conditional on the supplied current quote; it proves neither earliest full-engine discovery nor availability of the eventual origin at an earlier endpoint.",
    ],
    "required_corrections":[],
    "promotion_blockers":["No validated general strength attribution rule yet.","Five exact-origin author working labels remain unknown; two new questions are pending.","The23-line ablation violates known Apr6 andJ237 constraints."],
    "source_review_independence":"The source_review.json was authored by this reviewer; its bindings were checked here, but it is not claimed independently peer-reviewed. The mechanism and observer/ablation were produced by another agent and independently checked.",
    "source_hashes":hashes,"candidate_runtime_state_or_old_artifacts_modified":False,
}
(HERE / "independent_review.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"all_checks_passed":report["all_checks_passed"],"checks":len(checks),"failed":[k for k,v in checks.items() if not v],"counts":report["counts"],"sha256":sha(HERE/"independent_review.json")}))
