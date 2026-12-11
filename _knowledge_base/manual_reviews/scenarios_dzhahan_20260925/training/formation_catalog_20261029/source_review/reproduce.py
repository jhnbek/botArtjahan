"""Bounded source/evaluator controls against frozen proof; no native replay."""
import copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
STAGE = OUT.parent
T = STAGE.parent
ROOT = next(p for p in T.parents if (p / "AGENTS.md").exists())
API = STAGE / "evaluate_catalog_coverage.py"
spec = importlib.util.spec_from_file_location("catalog_source_evaluator", API)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
bindings = {}


def bind(path):
    bindings[path.relative_to(ROOT).as_posix()] = api.sha(path)
    return path


def read(path):
    return api.read(bind(path))


source = read(api.SOURCE)
fixture = read(api.FIXTURE)
market = read(api.MARKET)
primary = read(api.PRIMARY)
mechanism = read(api.MECHANISM)
read(api.PREFERENCES)
source_hash_checks = []
for artifact in [source, mechanism]:
    for rel, digest in artifact["source_hashes"].items():
        source_hash_checks.append(api.sha(bind(ROOT / rel)) == digest)
base_snapshot = read(T / "own_group_representative_20261029/result/snapshot.json")
independent_rule = read(T / "mirror_native_integration_20261023/author_independent_foundations.json")
separated_rule = read(T / "separated_holding_rule_20261022/author_reply.json")
kb1 = bind(ROOT / "knowledge/catalog/lectures/c7ad892004f41685886727618fae1b6c7de805fdee6b589bff89efeac594f2b7/source_unit-0001.md")
kb2 = bind(ROOT / "knowledge/catalog/lectures/86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8/source_unit-0003.md")
kb1_lines, kb2_lines = (p.read_text(encoding="utf-8").splitlines() for p in (kb1, kb2))
contract = api.source_contract(source, primary, fixture, market)


def rebase(value, offset, key=""):
    # Fixture-only coordinate transform independently checked against timestamps.
    if isinstance(value, dict):
        return {k: rebase(v, offset, k) for k, v in value.items()}
    if isinstance(value, list):
        if key == "indices" or key.endswith("_indices"):
            return [i + offset if type(i) is int and i >= 0 else i for i in value]
        return [rebase(v, offset) for v in value]
    if type(value) is int and value >= 0 and (key == "index" or key.endswith("_index")):
        return value + offset
    return value


original = fixture["certificate"]
seed_time = api.timestamp(original["technical_price_endpoint"]["time"])
seed_global = next(i for i, b in enumerate(market["bars"]) if api.bar_open(b) == seed_time)
offset = seed_global - original["technical_price_endpoint"]["index"]
certificate = rebase(original, offset)
record = dict(record_id="frozen_native_proof_fixture", price=certificate["price"],
    formation_status="independently_proved_group", certificate=certificate,
    entry_status="not_authorized_catalog_only", entry_eligibility_evaluated=False,
    observed_current_chop=True, working_selection_authorized=False, automatic_orders_allowed=False)
snapshot = copy.deepcopy(base_snapshot)
snapshot["formation_catalog"] = dict(schema="formation_catalog_v1", partial_coverage=True,
    data_only=True, index_coordinates="original_supplied_bar_sequence",
    local_window_offset=offset, count_coordinates="local_discovery_window_counts",
    native_working_records=[dict(price=r["price"], bsu_time=r["bsu_time"], bsu_index=r["bsu_index"],
        working_status="selected_by_existing_native_selector")
        for r in snapshot["selection_audit"] if r["decision"] == "kept"],
    proved_formation_records=[record], pending_candidates=[])
positive = api.evaluate(source, snapshot, market, contract)
checks = {}
observations = {}


def ck(name, value):
    checks[name] = bool(value)


def refuses(name, change):
    trial = copy.deepcopy(snapshot)
    change(trial["formation_catalog"]["proved_formation_records"][0])
    result = api.evaluate(source, trial, market, contract)
    ck(name, "M08" in result["missing_catalog_area_ids"])
    observations[name] = result["M08_record_reviews"]


ck("all_frozen_sources_current", all(source_hash_checks))
ck("frozen_proof_and_OHLC_joint_signature_valid", positive["evaluation_valid"] and positive["M08_record_reviews"][0]["valid"])
ck("historical19_current16_catalog_coverage", positive["historical_area_count"] == 19 and positive["current_required_area_count"] == 16 and positive["superseded_area_count"] == 3 and positive["represented_catalog_area_count"] == 16)
ck("working_subset_still15of16_without_failure_inference", positive["missing_working_area_ids"] == ["M08"] and positive["represented_working_area_count"] == 15 and not positive["all_author_areas_present_in_working_subset"] and positive["working_absence_alone_is_methodology_failure"] is False)
ck("existence_does_not_authorize_entry_quality_or_general_completeness", positive["entry_authorization_evaluated"] is False and positive["validates_working_quality"] is False and positive["all_source_records_or_general_formation_coverage_complete"] is False)
ck("v38_and_historical_working_gates_remain_separate", positive["v38_quality_evaluation"] == "separate_required_evaluator_not_replaced")
ck("source_signature_has_no_unique_Apr22_BSU", contract["author_unique_BSU_required"] is False and contract["exact_author_drawing_price_required"] is False)
ck("source_signature_uses_only_named_ordinary_dates", [x["date_UTC"] for x in contract["required_joint_source_identity"]] == ["2026-02-01", "2026-02-02", "2026-04-22"])
ck("May3_is_native_completion_not_new_author_contact", certificate["known_index"] == 558 and certificate["known_at_ms"] == 1777852800000 and "2026-05-03" not in [x["date_UTC"] for x in contract["required_joint_source_identity"]])
refuses("price_presence_without_certificate_fails", lambda r: r.pop("certificate"))
refuses("ordinary_wick_price_forgery_fails", lambda r: r["certificate"]["ordinary_contacts"][0].update(price=1.0))
refuses("wrong_timestamp_fails", lambda r: r["certificate"]["ordinary_contacts"][0].update(time="2026-02-03T00:00:00Z"))
refuses("missing_time_fails_closed", lambda r: r["certificate"]["ordinary_contacts"][0].pop("time"))
refuses("ownLP_is_not_ordinary_signature", lambda r: r["certificate"]["ordinary_contacts"][0].update(role="false_breakout_two_bar"))
refuses("future_context_clock_fails", lambda r: r["certificate"]["stopping_contexts"][0].update(known_index=700))
refuses("formation_chop_poisoned_stopping_context_fails", lambda r: r["certificate"]["stopping_contexts"][0].update(formation_chop=[467,468]))
refuses("formation_clock_before_last_proof_fails", lambda r: r["certificate"].update(known_index=547, known_at_ms=1776902400000))
refuses("known_timestamp_mismatch_fails", lambda r: r["certificate"].update(known_at_ms=r["certificate"]["known_at_ms"]-api.DAY))
refuses("missing_foreign_provenance_fails", lambda r: r["certificate"].update(foreign_context_evidence=[]))
refuses("foreign_price_forgery_fails", lambda r: r["certificate"]["foreign_context_evidence"][0].update(origin_price=1.0))
refuses("all_owner_claim_missing_fails", lambda r: r["certificate"]["prefix_checks"].update(all_current_owners_checked=False))
refuses("local_global_count_mismatch_fails", lambda r: r["certificate"]["prefix_checks"].update(closed_count=559))
refuses("entry_authorization_cannot_be_smuggled_in", lambda r: r.update(automatic_orders_allowed=True))
refuses("historical_earliest_claim_cannot_be_smuggled_in", lambda r: r["certificate"].update(earliest_full_engine_availability_claimed=True))


def remove_source_member(r):
    cert = r["certificate"]
    removed = cert["ordinary_contacts"][0]["index"]
    cert["ordinary_contacts"] = [c for c in cert["ordinary_contacts"] if c["index"] != removed]
    cert["stopping_contexts"] = [c for c in cert["stopping_contexts"] if c["index"] != removed]
    cert["formation_group"]["indices"].remove(removed)


refuses("different_group_cannot_reuse_reviewed_source_mapping", remove_source_member)
empty = copy.deepcopy(snapshot)
empty["formation_catalog"]["proved_formation_records"] = []
ck("empty_catalog_M08_remains_missing", api.evaluate(source, empty, market, contract)["missing_catalog_area_ids"] == ["M08"])
manual_price_only = copy.deepcopy(snapshot)
manual_price_only["formation_catalog"]["proved_formation_records"] = []
manual_price_only["formation_catalog"]["native_working_records"].append(dict(price=79423.95853741403, working_status="selected_by_existing_native_selector"))
ck("manual_drawing_price_alone_cannot_close_coverage", api.evaluate(source, manual_price_only, market, contract)["missing_catalog_area_ids"] == ["M08"])
wrong_native_index = copy.deepcopy(snapshot)
wrong_native_index["formation_catalog"]["native_working_records"][0]["bsu_index"] += 1
ck("native_same_quote_time_wrong_index_cannot_cover_area", bool(api.evaluate(source, wrong_native_index, market, contract)["missing_catalog_area_ids"]))
ck("primary_distinguishes_limit_type_and_strength", "Достаточно два удара" in kb1_lines[662] and "Но это тоже лимит" in kb1_lines[696])
ck("primary_accepts_separated_limit_contacts", "Тут нету прямо подряд" in kb1_lines[640] and "Но все равно это лимит" in kb2_lines[96])
actual_snapshot = read(STAGE / "result/snapshot.json")
actual_coverage = api.evaluate(source, actual_snapshot, market, contract)
actual_catalog = actual_snapshot["formation_catalog"]
public = read(STAGE / "public_report.json")
implementation = read(STAGE / "mechanism_review/report.json")
for path in [STAGE / 'candidate/engine/formation_catalog.py', STAGE / 'candidate/engine/level_discovery.py', STAGE / 'candidate/snapshot.py']:
    bind(path)
ck("actual_public_catalog_covers16_current_source_areas", actual_coverage["evaluation_valid"] and actual_coverage["all_author_areas_represented_in_catalog"] and actual_coverage["represented_catalog_area_count"] == 16)
ck("actual_working_M08_absence_is_separate", actual_coverage["missing_working_area_ids"] == ["M08"] and actual_coverage["working_absence_alone_is_methodology_failure"] is False)
ck("actual_proof_exact_frozen_certificate_after_global_rebase", len(actual_catalog["proved_formation_records"]) == 1 and actual_catalog["proved_formation_records"][0]["certificate"] == certificate)
ck("actual_snapshot_only_additive_catalog", {k:v for k,v in actual_snapshot.items() if k != 'formation_catalog'} == base_snapshot)
ck("actual_existing_native19_and_three_pending", len(actual_catalog["native_working_records"]) == 19 and len(actual_catalog["pending_candidates"]) == 3)
ck("actual_catalog_exports_no_profile_score_or_permission", all('profile' not in r and 'strength_score' not in r and r.get('entry_eligibility_evaluated') is False and r.get('automatic_orders_allowed') is False for r in actual_catalog['proved_formation_records'] + actual_catalog['pending_candidates'] + actual_catalog['native_working_records']))
ck("public_and_implementation_reports_pass", public['all_regression_checks_passed'] is True and implementation['all_checks_passed'] is True)
ck("reviewed_code_hashes_match_public_proof", all(public['source_hashes'][p] == digest for p,digest in bindings.items() if p.startswith((STAGE/'candidate').relative_to(ROOT).as_posix()+'/')))
bind(API)
bind(Path(__file__).resolve())
report = dict(schema="formation_catalog_source_mapping_and_evaluator_fixture_review_v1",
    all_checks_passed=all(checks.values()), checks=checks, source_hashes=bindings,
    source_scope="M08/L08/J132/J231 and the frozen19-manual-area inventory with current M02/M11/M17 supersessions. New formation proof coverage is separate from current working quality and entry permission.",
    source_mapping_contract=contract,
    fixture_evaluation=positive,
    actual_public_snapshot_evaluated=True,
    fixture_evaluation_is_distinct_from_public_result=True,
    actual_catalog_evaluation=actual_coverage,
    controls=observations,
    primary_evidence=[
        dict(path=kb1.relative_to(ROOT).as_posix(), lines=[635,641,663,669,691,697],
             meaning="Two defended contacts can identify the limit type. Precision, repeated hits and shorter gaps strengthen it; separated rebounds still form a limit. Type is not an automatic trading or working-selection instruction."),
        dict(path=kb2.relative_to(ROOT).as_posix(), lines=[97],
             meaning="Intervening bars weaken comparative limit quality without erasing the type."),
        dict(path=(T/'separated_holding_rule_20261022/author_reply.json').relative_to(ROOT).as_posix(),
             meaning="Latest author removed mandatory continuous holding; separated days and rebounds remain admissible."),
        dict(path=(T/'mirror_native_integration_20261023/author_independent_foundations.json').relative_to(ROOT).as_posix(),
             meaning="A unique strong formative bar is not required; limit/mirror/PN evidence may occur separately.")],
    conclusions=[
        "The accepted L08 area can be represented by a validated group certificate independently of whether the current selector permits it.",
        "The joint mapping is Feb1/Feb2/Apr22 ordinary wick identities already present in the frozen reviewed certificate and explicitly named in L08. No origin is declared the author's unique BSU.",
        "May3 closes the native group proof; it is not an added author-named confirmation. Group and foreign-owner availability cannot be moved earlier.",
        "Both the fixture and actual public output have16 current historical areas represented in catalog semantics, with15 in the unchanged working subset. M08 working absence is descriptive, not a source instruction to force trading or a methodology-failure label.",
        "No question about accepting79423 or assigning a unique origin is reopened. No new proximity tolerance, price whitelist, reaction bonus or chop bypass is authorized."],
    limitations=["The new source mapping is intentionally bounded to the reviewed ordinary-contact signature; other possible valid mappings require review rather than a negative author label.",
        "Serialized proof integrity/OHLC/source checks do not independently replay the native geometry producer or establish universal catalog completeness.",
        "v38, prior role checks and the older working-coverage evaluator remain required separate assessments.",
        "The public701 result was inspected without repeating native replay. Its existing snapshot fields match the old snapshot exactly; static catalog seam review confirms proof objects are not converted into Levels or forwarded to scoring/entry consumers."],
    ready_for_actual_catalog_evaluation=True)
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(all_checks_passed=report['all_checks_passed'],checks=len(checks),sources=len(bindings),
    failed=[k for k,v in checks.items() if not v],report_sha256=api.sha(OUT/'report.json'))))
if not report['all_checks_passed']:
    raise SystemExit(1)
