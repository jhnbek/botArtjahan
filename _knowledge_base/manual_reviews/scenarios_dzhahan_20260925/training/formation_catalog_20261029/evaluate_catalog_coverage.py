"""Source-bound formation-catalog coverage; no discovery or trading permission.

The M08 mapping is the reviewed joint signature of named ordinary contacts,
not a price lookup or an author-assigned unique formative bar. This narrow
mapping may be extended only by a separate source/geometry review.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from math import isfinite
from pathlib import Path

DAY = 86_400_000
OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in T.parents if (p / "AGENTS.md").exists())
PRIOR = T / "author_area_79423_20261029"
SOURCE = PRIOR / "source_review/report.json"
FIXTURE = PRIOR / "mechanism_review/evidence.json"
MECHANISM = PRIOR / "mechanism_review/report.json"
MARKET = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
PRIMARY = ROOT / "_knowledge_base/manual_reviews/price_consensus_20260923/review.json"
PREFERENCES = T / "author_88560_choice_20261029/source_preferences_v38.json"
WITHDRAWN = {"working_selection_withdrawn", "mandatory_author_target_superseded"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def timestamp(value):
    if type(value) is int:
        return value
    if not isinstance(value, str):
        raise ValueError("timestamp missing")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone missing")
    return int(parsed.timestamp() * 1000)


def bar_open(bar):
    return timestamp(bar.get("open_time_ms", bar.get("open_time")))


def ordinary_identity(contact):
    return (timestamp(contact.get("time")), contact.get("kind"), contact.get("price"))


def valid_number(value):
    return type(value) in (int, float) and isfinite(value)


def source_contract(source, primary, fixture, market):
    """Derive only an evaluation mapping from frozen reviewed source evidence."""
    level = next(r for r in primary["levels"] if r["id"] == "L08")
    dates = {r["date"] for r in level["touches"]}
    bars_by_time = {bar_open(b): b for b in market["bars"]}
    named = []
    for contact in fixture["certificate"]["ordinary_contacts"]:
        identity = ordinary_identity(contact)
        date = datetime.fromtimestamp(identity[0] / 1000, timezone.utc).date().isoformat()
        if date not in dates:
            continue
        field = {"H": "high", "L": "low"}[identity[1]]
        assert bars_by_time[identity[0]][field] == identity[2]
        named.append(dict(open_time_ms=identity[0], date_UTC=date, kind=identity[1],
                          observed_wick_price=identity[2], author_named_date=True,
                          exact_wick_is_observed_not_unique_author_BSU=True))
    assert named and len(named) == len({r["open_time_ms"] for r in named})
    m08 = next(r for r in source["historical_manual_rows"] if r["id"] == "M08")
    assert m08["required_origin_dates"] == []
    return dict(area_id="M08", primary_level_id="L08", author_unique_BSU_required=False,
                required_joint_source_identity=named,
                other_author_named_dates=sorted(dates - {r["date_UTC"] for r in named}),
                method="All endpoints of this already-reviewed source mapping must occur in one valid native certificate. This is not a minimum-contact detector rule or the only possible valid mapping.",
                exact_author_drawing_price_required=False,
                native_extra_members_are_not_new_author_labels=True)


def validate_record(record, bars, as_of_ms, offset, contract):
    """Check serialized proof integrity and source association, not re-run geometry."""
    checks = {}
    def ck(key, value):
        checks[key] = bool(value)
    try:
        cert = record["certificate"]
        count = len(bars)
        def index(i):
            return type(i) is int and 0 <= i < count
        def closed(i):
            if not index(i):
                raise ValueError("index out of closed history")
            return bar_open(bars[i]) + DAY
        def actual_contact(contact):
            i = contact.get("index")
            kind = contact.get("kind")
            return (index(i) and kind in ("H", "L")
                    and timestamp(contact.get("time")) == bar_open(bars[i])
                    and valid_number(contact.get("price"))
                    and contact["price"] == bars[i]["high" if kind == "H" else "low"])
        endpoint = cert["technical_price_endpoint"]
        group = cert["formation_group"]
        members = group["indices"]
        known = cert["known_index"]
        ck("record_is_proved_data_only", record.get("formation_status") == "independently_proved_group"
           and record.get("entry_status") == "not_authorized_catalog_only"
           and record.get("entry_eligibility_evaluated") is False
           and record.get("working_selection_authorized") is False
           and record.get("automatic_orders_allowed") is False)
        ck("certificate_is_bounded_group_proof", cert.get("schema") == "independent_ordinary_limit_group_under_delayed_foreign_chop_v1"
           and cert.get("existence_proof_only") is True
           and all(cert.get(k) is False for k in ("working_selection_authorized", "strength_change_authorized", "earliest_full_engine_availability_claimed")))
        ck("technical_endpoint_real_not_author_BSU", actual_contact(endpoint)
           and endpoint.get("author_BSU_assignment") is False
           and cert.get("price") == endpoint["price"] == record.get("price"))
        ck("group_members_unique_closed_and_same_kind", isinstance(members, list) and len(members) >= 2
           and len(set(members)) == len(members) and all(index(i) for i in members)
           and endpoint["index"] in members and group.get("kind") == endpoint["kind"]
           and group.get("independent_stopping_contexts_verified") is True)
        contacts = cert["ordinary_contacts"]
        ck("exact_ordinary_members_match_group", len(contacts) == len(members)
           and {e["index"] for e in contacts} == set(members)
           and all(actual_contact(e) and e.get("kind") == group["kind"]
                   and e.get("role") in ("touch", "near_touch")
                   and e.get("entry_context_only", False) is False
                   and index(e.get("known_index")) and e["index"] <= e["known_index"] <= known
                   for e in contacts))
        contexts = cert["stopping_contexts"]
        ck("closed_stopping_context_for_each_member", len(contexts) == len(members)
           and {c["index"] for c in contexts} == set(members)
           and all(c.get("kind") == group["kind"]
                   and c.get("basis") in ("clean_hold", "rejection_tail", "incoming_stop")
                   and index(c.get("known_index")) and c["index"] <= c["known_index"] <= known
                   and not c.get("continuation_context")
                   and not c.get("formation_chop")
                   and all(index(i) and i <= c["known_index"] for i in c.get("hold_indices", []))
                   for c in contexts))
        owners = cert["foreign_context_evidence"]
        owner_checks = []
        for owner in owners:
            i, parent, pk, k = (owner.get(x) for x in ("index", "origin_index", "origin_known_index", "known_index"))
            parent_kind = owner.get("origin_kind", owner.get("kind"))
            owner_checks.append(
                all(index(v) for v in (i, parent, pk, k)) and parent <= pk < i <= k <= known
                and i in members and owner.get("indices") == [i]
                and owner.get("role") == "chop" and owner.get("context_source") == "prior_origin"
                and owner.get("kind") == group["kind"] and parent_kind in ("H", "L")
                and timestamp(owner.get("time")) == bar_open(bars[i])
                and timestamp(owner.get("known_time")) == bar_open(bars[k])
                and timestamp(owner.get("origin_time")) == bar_open(bars[parent])
                and owner.get("origin_price") == bars[parent]["high" if parent_kind == "H" else "low"]
                and len(owner.get("suppressed_contacts", [])) == 1
                and all(actual_contact(c) and c["index"] == i
                        and c.get("timestamp") == bar_open(bars[i]) for c in owner["suppressed_contacts"]))
        ck("foreign_owner_identity_and_clocks_preserved", bool(owners) and all(owner_checks)
           and any(e.get("index") == endpoint["index"] and e.get("known_index", -1) > endpoint["index"] for e in owners))
        required_known = max([group["known_index"]] + [e["known_index"] for e in contacts]
                             + [c["known_index"] for c in contexts] + [e["known_index"] for e in owners])
        ck("complete_clock_is_not_backdated", index(known) and known == required_known
           and cert.get("group_known_index") == group["known_index"]
           and cert.get("foreign_known_index") == max(e["known_index"] for e in owners)
           and cert.get("known_at_ms") == closed(known) <= as_of_ms)
        prefix = cert["prefix_checks"]
        ck("prefix_and_global_coordinates_agree", type(offset) is int and offset >= 0
           and prefix.get("closed_count", -1) + offset == known + 1
           and prefix.get("scoped_native_group_reproduced") is True
           and prefix.get("all_current_owners_checked") is True
           and all(e["known_index"] + 1 - offset in prefix.get("authoritative_owner_closed_counts", []) for e in owners))
        ck("current_observation_within_requested_closed_history",
           cert.get("current_evaluated_at_index") == count - 1
           and cert.get("current_evaluated_after_close_ms") == closed(count - 1) <= as_of_ms)
        actual = {ordinary_identity(e) for e in contacts}
        required = {(e["open_time_ms"], e["kind"], e["observed_wick_price"])
                    for e in contract["required_joint_source_identity"]}
        ck("source_named_joint_signature_is_present", required <= actual)
    except (KeyError, ValueError, TypeError, IndexError, OverflowError) as exc:
        checks["well_formed_proof"] = False
        error = type(exc).__name__ + ": " + str(exc)
    else:
        error = None
    return dict(valid=all(checks.values()), checks=checks, malformed_reason=error,
                failed=[k for k, value in checks.items() if not value])


def evaluate(source, snapshot, market, contract):
    as_of = snapshot.get("as_of_ms")
    bars = [b for b in market["bars"] if bar_open(b) + DAY <= as_of]
    catalog = snapshot.get("formation_catalog", {})
    native = catalog.get("native_working_records", [])
    records = catalog.get("proved_formation_records", [])
    audit = snapshot.get("selection_audit", [])
    integrity = dict(
        catalog_schema=catalog.get("schema") == "formation_catalog_v1",
        catalog_data_only=catalog.get("data_only") is True and catalog.get("partial_coverage") is True,
        supplied_closed_bar_count=snapshot.get("closed_D1_count") == len(bars),
        catalog_uses_original_coordinates=catalog.get("index_coordinates") == "original_supplied_bar_sequence",
        source_inventory_has19=len(source["historical_manual_rows"]) == 19)
    record_reviews = [dict(record_id=r.get("record_id"), price=r.get("price"),
                           **validate_record(r, bars, as_of, catalog.get("local_window_offset"), contract)) for r in records]
    matched = [r for r, review in zip(records, record_reviews) if review["valid"]]
    rows = []
    for original in source["historical_manual_rows"]:
        row = dict(id=original["id"], source_status=original["current_status"],
                   author_area_approx=original["price"], new_unique_author_BSU_assigned=False)
        if original["current_status"] in WITHDRAWN:
            row.update(required=False, represented_in_catalog=None, represented_in_working_set=None,
                       basis="superseded_current_requirement")
        elif original["id"] == "M08":
            kept = any(a.get("price") == r["price"] and a.get("bsu_index") == r["certificate"]["technical_price_endpoint"]["index"]
                       and a.get("decision") == "kept" for r in matched for a in audit)
            row.update(required=True, represented_in_catalog=bool(matched), represented_in_working_set=kept,
                       basis="reviewed_source_contact_signature_and_complete_native_certificate" if matched else "no_valid_source_bound_catalog_proof",
                       matched_record_ids=[r.get("record_id") for r in matched],
                       current_entry_authorized=False, working_quality_validated=False)
        else:
            found_audit = [r for r in audit if r.get("price") == original["native_quote"]
                           and r.get("bsu_time") == original["native_origin_time"] and r.get("decision") == "kept"]
            found_catalog = [r for r in native if r.get("price") == original["native_quote"]
                             and r.get("bsu_time") == original["native_origin_time"]
                             and r.get("working_status") == "selected_by_existing_native_selector"]
            covered = (len(found_audit) == len(found_catalog) == 1
                       and found_audit[0].get("bsu_index") == found_catalog[0].get("bsu_index"))
            row.update(required=True, represented_in_catalog=covered, represented_in_working_set=len(found_audit) == 1,
                       basis="previously_reviewed_source_group_identity_in_current_native_working_catalog",
                       new_historical_formation_clock_proved=False,
                       mapping_basis=original["mapping_basis"])
        rows.append(row)
    required = [r for r in rows if r["required"]]
    missing_catalog = [r["id"] for r in required if not r["represented_in_catalog"]]
    missing_working = [r["id"] for r in required if not r["represented_in_working_set"]]
    return dict(schema="source_bound_formation_catalog_coverage_v1",
        all_checks_passed=all(integrity.values()), checks=integrity,
        evaluation_valid=all(integrity.values()), historical_area_count=len(rows),
        current_required_area_count=len(required), superseded_area_count=len(rows)-len(required),
        represented_catalog_area_count=len(required)-len(missing_catalog),
        missing_catalog_area_ids=missing_catalog,
        all_author_areas_represented_in_catalog=all(integrity.values()) and not missing_catalog,
        represented_working_area_count=len(required)-len(missing_working),
        missing_working_area_ids=missing_working,
        all_author_areas_present_in_working_subset=not missing_working,
        working_absence_alone_is_methodology_failure=False,
        rows=rows, M08_record_reviews=record_reviews, source_mapping_contract=contract,
        entry_authorization_evaluated=False, validates_working_quality=False,
        all_source_records_or_general_formation_coverage_complete=False,
        v38_quality_evaluation="separate_required_evaluator_not_replaced",
        no_manual_price_input_to_discovery=True, exact_author_unique_origin_required=False,
        certificate_geometry_recomputed_here=False,
        limitations=["Only the frozen reviewed L08 joint-contact identity is mapped here; other candidate groups are not given negative author labels.",
            "This evaluator verifies serialized proof/OHLC/clocks/source linkage. Native proof production remains independently tested; the evaluator is not a replacement native geometry engine.",
            "Current working source mappings establish15 existing area representations without inventing early historical formation times.",
            "Catalog representation does not resolve current chop, working quality, reaction attribution, entry eligibility, or general completeness."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=OUT / "result/snapshot.json")
    parser.add_argument("--output", type=Path, default=OUT / "source_review/catalog_coverage.json")
    args = parser.parse_args()
    source, fixture, mechanism = read(SOURCE), read(FIXTURE), read(MECHANISM)
    bindings = {}
    for artifact in (source, mechanism):
        for rel, digest in artifact["source_hashes"].items():
            assert sha(ROOT / rel) == digest, "Stale source: " + rel
            bindings[rel] = digest
    market = read(MARKET)
    contract = source_contract(source, read(PRIMARY), fixture, market)
    result = evaluate(source, read(args.snapshot), market, contract)
    for path in [SOURCE, FIXTURE, MECHANISM, MARKET, PRIMARY, PREFERENCES, Path(__file__), args.snapshot.resolve()]:
        bindings[path.relative_to(ROOT).as_posix()] = sha(path)
    result["source_hashes"] = bindings
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("evaluation_valid", "represented_catalog_area_count", "current_required_area_count", "missing_catalog_area_ids", "missing_working_area_ids")}))
    return 0 if result["all_author_areas_represented_in_catalog"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
