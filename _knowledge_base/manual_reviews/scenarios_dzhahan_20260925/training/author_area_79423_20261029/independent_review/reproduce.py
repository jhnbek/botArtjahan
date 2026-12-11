"""Independent bounded prototype review; writes only this directory.

The producer's frozen controls execute unchanged except their write() sink is
redirected into memory by AST. No native discovery/selector/PN graph replay.
"""
import ast
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in T.parents if (p / "AGENTS.md").exists())
MECHANISM = STAGE / "mechanism_review"
HARNESS = MECHANISM / "verify.py"
MODULE = STAGE / "candidate/engine/delayed_limit_group.py"
bindings = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


saved_report = read(MECHANISM / "report.json")
saved_evidence = read(MECHANISM / "evidence.json")
saved_initial_hash = sha(bind(MECHANISM / "initial_diagnostic.json"))
source_integrity = []
for rel, digest in saved_report["source_hashes"].items():
    source_integrity.append(sha(bind(ROOT / rel)) == digest)

captured = {}


def capture(name, value):
    if name not in {"initial_diagnostic.json", "evidence.json", "report.json"}:
        raise AssertionError("Unexpected producer output: " + name)
    captured[name] = copy.deepcopy(value)


tree = ast.parse(bind(HARNESS).read_text(encoding="utf-8"), filename=str(HARNESS))
writers = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "write"]
assert len(writers) == 1
writers[0].body = [ast.Expr(value=ast.Call(func=ast.Name(id="_review_capture", ctx=ast.Load()),
                                         args=[ast.Name(id="name", ctx=ast.Load()),
                                               ast.Name(id="value", ctx=ast.Load())], keywords=[]))]
ast.fix_missing_locations(tree)
environment = {"__file__": str(HARNESS), "__name__": "__independent_producer_controls__",
               "_review_capture": capture}
exit_code = None
try:
    exec(compile(tree, str(HARNESS), "exec"), environment)
except SystemExit as exc:
    exit_code = exc.code
producer_checks = environment["checks"]
helper, geometry = environment["helper"], environment["geometry"]
bars, atrs, dp, params = (environment[k] for k in ("bars", "atrs", "dp", "params"))
certificate, profile = environment["certificate"], environment["profile"]
params_before = copy.deepcopy(params)
bars_before = copy.deepcopy(bars)
known = certificate["known_index"]
seed = certificate["technical_price_endpoint"]["index"]
kind = certificate["technical_price_endpoint"]["kind"]

# Independent adverse control 1: the immediately preceding closed prefix must
# not inherit the completed group's future final member or availability.
before, _, before_diagnostic = helper.certificate_for_seed(
    bars[:known], seed, kind, params, atrs[:known], dp,
    as_of_ms=bars[known - 1].open_time + helper.DAY)
at_close, _, at_close_diagnostic = helper.certificate_for_seed(
    bars[:known + 1], seed, kind, params, atrs[:known + 1], dp,
    as_of_ms=bars[known].open_time + helper.DAY)

# Independent adverse control 2: another owner on the later group participant
# cannot disappear merely because the seed's delayed chop was reproduced.
participant = certificate["formation_group"]["indices"][-1]
actual_contact = next(e for e in certificate["ordinary_contacts"] if e["index"] == participant)
constraint = (bars[participant].open_time, kind, actual_contact["price"])
extra_owner = copy.deepcopy(certificate["foreign_context_evidence"][0])
extra_owner.update(index=participant, indices=[participant], kind=kind,
                   role="false_breakout", known_index=participant,
                   time=geometry.time_of(bars[participant]), known_time=geometry.time_of(bars[participant]),
                   suppressed_contacts=[dict(timestamp=constraint[0], kind=kind, price=constraint[2])])
with_extra_owner = replace(params,
    automatic_origin_exclusions=(*params.automatic_origin_exclusions, constraint),
    automatic_origin_events=(*params.automatic_origin_events, extra_owner))
extra_before = copy.deepcopy(with_extra_owner)
denied, _, owner_diagnostic = helper.certificate_for_seed(
    bars, seed, kind, with_extra_owner, atrs, dp)

# Direct role isolation: an ordinary-looking vote on an own LP2 return bar or
# own chop bar must not become a participant of the new ordinary group.
role_checks = {}
ordinary_event = dict(index=4, kind="H", price=10.0, role="touch", confirms_level=True,
                      entry_context_only=False, known_index=4)
for own_role, own_indices in [("false_breakout", [4]), ("false_breakout_two_bar", [3, 4]), ("chop", [4])]:
    own_event = dict(index=own_indices[0], indices=own_indices, kind="H", price=10.0,
                     role=own_role, confirms_level=False, entry_context_only=True)
    role_checks[own_role] = helper._ordinary({"events": [ordinary_event, own_event]}) == []

code_tree = ast.parse(bind(MODULE).read_text(encoding="utf-8"))
numbers = sorted({node.value for node in ast.walk(code_tree)
                  if isinstance(node, ast.Constant) and type(node.value) in (int, float)})
module_function = next(node for node in code_tree.body
                       if isinstance(node, ast.FunctionDef) and node.name == "certificate_for_seed")
checks = {
    "all_frozen_source_hashes_current": all(source_integrity),
    "producer_49_controls_reproduced": exit_code == 0 and len(producer_checks) == 49 and all(producer_checks.values()),
    "producer_check_results_equal_frozen_report": producer_checks == saved_report["checks"],
    "entire_native_evidence_reproduces_frozen_output": captured["evidence.json"] == saved_evidence,
    "producer_writes_redirected_only_to_memory": set(captured) == {"initial_diagnostic.json", "evidence.json", "report.json"},
    "immediate_pre_completion_prefix_refuses_group": before is None,
    "exact_completion_close_reproduces_group": at_close is not None and at_close["formation_group"] == certificate["formation_group"] and at_close["known_index"] == known,
    "May3_close_availability_not_backdated": known == 406 and certificate["known_at_ms"] == 1777852800000 and certificate["known_index"] >= certificate["foreign_known_index"],
    "additional_late_participant_LP_owner_refused": denied is None and any(r.get("participant_index") == participant and r.get("reason") == "unsupported_foreign_role_or_clock" for r in owner_diagnostic["refusals"]),
    "additional_owner_input_immutable": with_extra_owner == extra_before,
    "own_LP1_LP2_and_chop_not_ordinary": all(role_checks.values()),
    "baseline_params_and_market_inputs_immutable": params == params_before and bars == bars_before,
    "no_market_price_or_threshold_literal_in_module": numbers == [0, 1, 2, 3, 86400000],
    "API_has_no_author_prices_dates_or_labels": [arg.arg for arg in module_function.args.args] == ["bars", "index", "kind", "params", "atrs", "discovery_params"] and [arg.arg for arg in module_function.args.kwonlyargs] == ["as_of_ms"],
    "proof_does_not_authorize_working_strength_or_earliest_discovery": certificate["existence_proof_only"] is True and all(certificate[k] is False for k in ["working_selection_authorized", "strength_change_authorized", "earliest_full_engine_availability_claimed", "PN_required", "continuous_holding_required", "single_strong_origin_required"]),
    "frozen_producer_outputs_unchanged": sha(MECHANISM / "report.json") == bindings[(MECHANISM / "report.json").relative_to(ROOT).as_posix()] and sha(MECHANISM / "evidence.json") == bindings[(MECHANISM / "evidence.json").relative_to(ROOT).as_posix()] and sha(MECHANISM / "initial_diagnostic.json") == saved_initial_hash,
}
bind(Path(__file__).resolve())
report = dict(
    schema="independent_delayed_limit_group_prototype_review_v1",
    all_checks_passed=all(checks.values()), checks=checks,
    producer_controls=producer_checks,
    source_hashes=bindings,
    scope="Bounded independent static review and executable native proof controls. The frozen verify.py writes were redirected into memory; no discovery, selector, full PN graph, runtime, source labels or state were changed.",
    conclusion="The narrow unwired proof prototype passes these controls. It replays the pending prior-origin owner at its recorded closed prefix, scopes only the exact validated exclusion, and reproduces the native ordinary stopping group with all remaining current restrictions. This is not authorization to promote a working-level candidate.",
    required_corrections=[], prototype_review_passed=all(checks.values()),
    approved_for_native_activation=False, working_quality_validated=False,
    actual=dict(technical_quote=certificate["price"], technical_local_origin=seed,
                group_local_participants=certificate["formation_group"]["indices"],
                local_to_full_offset=152, local_known_index=known,
                known_after_close_ms=certificate["known_at_ms"],
                technical_endpoint_is_author_unique_BSU=False),
    independent_adverse_controls=dict(before_completion=before_diagnostic,
        additional_late_participant_LP=owner_diagnostic, own_role_isolation=role_checks),
    findings=[
        "A prior-origin pending owner is accepted only by exact fresh producer reproduction. Pending is not silently upgraded to confirmed PN.",
        "Manual, orphan and unsupported additional owners are preserved at both seed and other group participants; independent extra LP-owner control refuses the proposed group.",
        "Own LP1, LP2 return and chop cannot supply ordinary participants. H/L symmetry is independently rerun through the producer's reflected native fixture.",
        "No completed group is borrowed before May3 close. Geometry/event timestamps remain separate from certificate availability; the returned current profile is diagnostic and not a delayed reaction authorization.",
        "No numeric strength bonus, new ATR/price tolerance, continuous-hold requirement, PN requirement or author price/date input is introduced."
    ],
    limitations=[
        "Only singleton delayed prior-origin chop is supported. Current foreign LP1/LP2 and retained-PN-only recovery are not approved.",
        "This review covers the target proof plus adversarial controls, not an all-seed discovery/selection replay or earliest historical candidate availability.",
        "The current unresolved_chop working-quality problem remains; successful formation does not authorize bypassing it.",
        "Future integration must revalidate every current owner and propagate complete group availability to any recovered positive reaction, including existing attribution guards. Raw contact time alone is insufficient.",
        "M08 is the accepted author area; the diagnostic technical quote does not create an exact-price or unique-BSU author requirement."
    ])
(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(dict(all_checks_passed=report["all_checks_passed"], checks=len(checks),
                     producer_controls=len(producer_checks), sources=len(bindings),
                     failed=[k for k, v in checks.items() if not v], report_sha256=sha(OUT / "report.json"))))
if not report["all_checks_passed"]:
    raise SystemExit(1)
