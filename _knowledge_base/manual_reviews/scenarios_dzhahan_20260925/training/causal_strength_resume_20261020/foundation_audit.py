"""Observe saved proof clocks; do not run discovery, PN, selection or new rules.

Review prices identify examples only. The all-record observer has no price/date
branches, score changes, inferred missing proofs or author-label inputs.
"""
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
T = OUT.parent
DAY = 86_400_000
BINDINGS = {}


def bind(path):
    path = path.resolve()
    BINDINGS[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def clock(index, bars):
    return {
        "global_index": index, "bar_open": bars[index]["open_time"],
        "known_after_D1_close_UTC": utc(bars[index]["open_time_ms"] + DAY),
    }


def ordinary_events(raw, offset):
    result = []
    for event in (raw.get("structure") or {}).get("events", []):
        if not event.get("confirms_level") or event.get("entry_context_only"):
            continue
        item = dict(event)
        item["local_index"] = event["index"]
        for field in ("index", "known_index", "reaction_confirmed_index"):
            if type(event.get(field)) is int:
                item[field] = event[field] + offset
        item["indices"] = [i + offset for i in event.get("indices", [])]
        result.append(item)
    return result


def proof_inventory(record, raw, offset, bars):
    """Retained proof fields only; no final-valid flag is treated as a clock."""
    proofs = []
    omitted = []

    def add(kind, known, indices, source, payload, mirror=False,
            price_conditioned=False):
        indices = sorted(set(indices))
        if (type(known) is not int or not indices
                or any(type(i) is not int or not 0 <= i <= known for i in indices)
                or not 0 <= known < len(bars)):
            omitted.append({"kind": kind, "source": source, "reason": "missing_or_invalid_explicit_clock"})
            return
        key = (kind, known, tuple(indices))
        if any(p["_key"] == key for p in proofs):
            return
        proofs.append({
            "_key": key, "kind": kind, "known_index": known, "indices": indices,
            "source_field": source, "clock": clock(known, bars),
            "mirror": mirror, "candidate_conditioned_historical_geometry": price_conditioned,
            "evidence": payload,
        })

    profile = raw.get("structure") or {}
    evidence_sets = [("origin_evidence", record.get("origin_evidence", {}))]
    for field in ("origin_evidence_before_current_leg", "origin_evidence_before_channel_role"):
        if record.get(field):
            evidence_sets.append((field, record[field]))
    for name, evidence in evidence_sets:
        dense = evidence.get("dense_group")
        if dense:
            add("dense_group", dense.get("known_index"), dense.get("indices", []),
                name + ".dense_group", dense)
        for episode in evidence.get("own_reactions", []):
            best = episode["best"]
            add("own_ordinary_departure", best.get("known_index"), [best["index"]],
                name + ".own_reactions", episode)
        witness = evidence.get("own_mirror_witness")
        if witness:
            add("own_participating_mirror", witness.get("known_index"), witness.get("indices", []),
                name + ".own_mirror_witness", witness, mirror=True)
        if evidence.get("confirmed_PN_research_route"):
            add("confirmed_own_PN", evidence.get("PN_route_known_index"), [record["bsu_index"]],
                name + ".confirmed_PN_research_route",
                {"known_index": evidence.get("PN_route_known_index"),
                 "scope": "saved retained PN subset, not a universal PN classification"})
    for field in ("clean_limit_group", "reinforced_round_origin"):
        obj = profile.get(field)
        if obj:
            known = obj.get("known_index")
            add(field, known + offset if type(known) is int else None,
                [i + offset for i in obj.get("indices", [])], "raw.structure." + field, obj)
    held = record.get("independent_held_limit_basis")
    if held:
        add("independent_held_limit", held.get("known_index"), held.get("indices", []),
            "independent_held_limit_basis", held)
    for context in record.get("stopping_contacts", []):
        if context.get("basis") == "clean_hold":
            add("clean_hold", context.get("known_index"), context.get("hold_indices", []),
                "stopping_contacts.clean_hold", context)
    for field, obj, shift in (
        ("raw.inflection_check", raw.get("inflection_check") or {}, offset),
        ("own_current_leg_evidence", record.get("own_current_leg_evidence") or {}, 0),
        ("own_channel_origin_evidence", record.get("own_channel_origin_evidence") or {}, 0),
    ):
        if obj.get("status") == "confirmed":
            known = obj.get("confirmation_index")
            add("confirmed_own_inflection_or_channel_turn",
                known + shift if type(known) is int else None, [record["bsu_index"]],
                field, obj)

    # The profile's earlier pair need not contain the selected origin. Preserve
    # that distinction: it is quote-conditioned historical support, not a claim
    # that the later exact-price candidate was available on the pair's date.
    events = ordinary_events(raw, offset)
    for field in ("mirror_pair", "precise_mirror"):
        value = profile.get(field)
        pair = value.get("indices", []) if isinstance(value, dict) else value or []
        if len(pair) != 2:
            continue
        endpoints = [i + offset for i in pair]
        choices = [[e for e in events if e["index"] == i] for i in endpoints]
        for first in choices[0]:
            for second in choices[1]:
                if first["kind"] == second["kind"] or first["index"] >= second["index"]:
                    continue
                crosses = [
                    i for i in range(first["index"] + 1, second["index"])
                    if (bars[i]["close"] > raw["price"] if first["kind"] == "H"
                        else bars[i]["close"] < raw["price"])
                ]
                if not crosses:
                    continue
                if any(type(e.get("known_index")) is not int for e in (first, second)):
                    continue
                known = max(first["known_index"], second["known_index"], crosses[0])
                add("retained_profile_mirror_geometry", known, endpoints,
                    "raw.structure." + field,
                    {"contacts": [first, second], "ordinary_close_cross_index": crosses[0],
                     "same_existing_ordinary_contact_fields": True,
                     "not_a_new_native_admission_proof": True},
                    mirror=True, price_conditioned=record["bsu_index"] not in endpoints)
    for proof in proofs:
        proof.pop("_key")
    return proofs, omitted


def classify(record, episode, proofs, bars):
    best = episode["best"]
    contact = best["index"]
    prior = [p for p in proofs if p["known_index"] < contact and contact not in p["indices"]]
    contemporary = [
        p for p in proofs if p["mirror"] and p["known_index"] == contact
        and contact in p["indices"]
    ]
    category = ("independent-known-before-contact" if prior else
                "contemporaneous-contact-completes-mirror(no futuredeparture)" if contemporary else
                "onlylater-orunknown")
    return {
        "price": record["price"], "origin_index": record["bsu_index"],
        "origin_time": record["bsu_time"], "decision": record["decision"],
        "contact_index": contact, "contact_kind": best["kind"],
        "contact_clock": clock(contact, bars),
        "contact_context_known_index": best["stopping_context"].get("known_index"),
        "saved_best_departure_known_index": best["known_index"],
        "saved_best_departure_clock": clock(best["known_index"], bars),
        "category": category,
        "prior_proofs": [{"kind": p["kind"], "known_index": p["known_index"],
                          "indices": p["indices"], "source_field": p["source_field"]} for p in prior],
        "contemporaneous_mirrors": [
            {"kind": p["kind"], "known_index": p["known_index"], "indices": p["indices"]}
            for p in contemporary],
        "episode_predates_exact_origin": contact < record["bsu_index"],
        "actual_candidate_available_at_contact_established": False,
        "quote_conditioned_retrospective_classification": True,
        "category_is_not_strength_or_selection_decision": True,
    }


def main():
    bind(Path(__file__))
    base = T / "contact_density_review_20261020"
    raw = read(base / "result/preselection.json")
    snapshot = read(base / "result/snapshot.json")
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    read(T / "local_level_revision_20261020/source_preferences_v22.json")
    read(T / "strength_resume_20261020/Apr6_diagnosis.json")
    bind(T / "strength_resume_20261020/README.md")
    kb = read(T / "strength_resume_20261020/kb_review.json")
    primary = []
    for source in kb["primary_contexts"]:
        path = bind(ROOT / source["path"])
        lines = path.read_text(encoding="utf-8").splitlines()
        assert BINDINGS[source["path"]] == source["sha256"]
        excerpt = "\n".join(lines[source["line_start"] - 1:source["line_end"]])
        assert excerpt == source["exact_context"]
        primary.append({k: source[k] for k in
                        ("path", "sha256", "line_start", "line_end", "supports", "does_not_establish")})
    for filename in ("level_evidence_strength.py", "fresh_retest_context.py", "level_selection.py"):
        bind(base / "candidate/engine" / filename)
    bars = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    records = snapshot["selection_audit"]
    by_key = {(r["price"], r["bsu_time"]): r for r in raw}
    offsets = {r["bsu_index"] - by_key[r["price"], r["bsu_time"]]["bsu_index"] for r in records}
    assert len(offsets) == 1
    offset = offsets.pop()
    inventories, observations, unknown_clock = {}, [], []
    for record in records:
        raw_record = by_key[record["price"], record["bsu_time"]]
        proofs, omitted = proof_inventory(record, raw_record, offset, bars)
        key = (record["price"], record["bsu_index"])
        inventories[key] = proofs
        unknown_clock.extend({"price": record["price"], **item} for item in omitted)
        for proof in proofs:
            binding = proof["evidence"].get("source_binding")
            if binding:
                bind(ROOT / binding["path"])
                assert BINDINGS[binding["path"]] == binding["sha256"]
        for episode in record.get("reaction_episodes", []):
            observations.append(classify(record, episode, proofs, bars))

    examples = []
    # Review identities, not detector conditions or labels in the observer.
    for price, target in ((83774.3, 180), (90025.0, 447), (107432.6, 258), (104203.9, 387)):
        record = next(r for r in records if r["price"] == price)
        raw_record = by_key[price, record["bsu_time"]]
        proofs = inventories[price, record["bsu_index"]]
        events = ordinary_events(raw_record, offset)
        target_event = next(e for e in events if e["index"] == target)
        timeline = []
        for proof in proofs:
            timeline.append({
                **proof,
                "known_before_target_open": proof["known_index"] < target,
                "known_by_target_close": proof["known_index"] <= target,
                "uses_target_endpoint": target in proof["indices"],
                "independent_of_target_future_departure": proof["known_index"] <= target,
                "prior_independent_of_target_contact": proof["known_index"] < target
                and target not in proof["indices"],
            })
        profile = raw_record["structure"]
        examples.append({
            "price": price, "origin_index": record["bsu_index"], "origin_local_index": raw_record["bsu_index"],
            "origin_clock": clock(record["bsu_index"], bars),
            "selected": record["decision"] == "kept", "strength_score_unchanged": record["strength_score"],
            "target_contact": target_event, "target_clock": clock(target, bars),
            "contact_known_clock": clock(target_event["known_index"], bars),
            "target_ordinary_contact_available_at_target_close": target_event["known_index"] <= target,
            "classification": next(o for o in observations if o["price"] == price and o["contact_index"] == target),
            "proof_timeline": timeline,
            "final_original_foundation_valid_not_backdated": record["origin_evidence"]["original_foundation_valid"],
            "final_own_reactions": record["origin_evidence"].get("own_reactions", []),
            "final_confirmed_own_PN": record["origin_evidence"].get("confirmed_PN_research_route", False),
            "final_confirmed_inflection": record["confirmed_inflection"],
            "raw_inflection_check": raw_record["inflection_check"],
            "raw_basis_tags_not_independent_proof": raw_record["basis_tags"],
            "raw_qualified_global_index": profile["qualified_index"] + offset,
            "raw_qualified_time_not_actual_discovery_time": True,
            "stopping_contacts": record["stopping_contacts"],
            "current_body_strength_evidence_not_backdated": record["origin_evidence"]["body_strength_evidence"],
            "current_channels_not_automatically_prior_support": profile["channels"],
            "current_ordinary_contacts": events,
        })
    apr, winter, august, may = examples
    apr_witness = next(p for p in apr["proof_timeline"] if p["kind"] == "own_participating_mirror")
    aug_prior = [p for p in august["proof_timeline"] if p["known_before_target_open"]]
    may_prior_hold = [p for p in may["proof_timeline"] if p["kind"] == "clean_hold"
                      and p["known_before_target_open"]]
    held_geometry = []
    mirror_geometry = []
    for example in examples:
        for proof in example["proof_timeline"]:
            if proof["kind"] == "clean_hold":
                kind = proof["evidence"]["kind"]
                p = example["price"]
                correct = all(
                    (min(bars[i]["open"], bars[i]["close"]) >= p if kind == "L"
                     else max(bars[i]["open"], bars[i]["close"]) <= p)
                    for i in proof["indices"])
                held_geometry.append(correct)
            if proof["kind"] == "own_participating_mirror":
                w = proof["evidence"]
                mirror_geometry.append(
                    w["fresh_prefix_validated"] and not w["future_aggregate_strength_used"]
                    and w["known_at_ms"] == bars[proof["known_index"]]["open_time_ms"] + DAY
                    and all(bars[c["index"]]["high" if c["kind"] == "H" else "low"] == c["price"]
                            and c["known_index"] <= proof["known_index"] for c in w["contacts"]))
    checks = {
        "598_raw_and_598_audit_same_identities": len(raw) == len(records) == len(by_key) == 598,
        "global_local_offset_152": offset == 152,
        "701_closed_of_702_rows": len(bars) == snapshot["closed_D1_count"] == 701 and len(market["bars"]) == 702,
        "all_four_currently_kept": all(e["selected"] for e in examples),
        "Apr20_mirror_known_at_contact_close_not_future_departure": apr_witness["known_index"] == 180
            and apr_witness["uses_target_endpoint"] and apr_witness["independent_of_target_future_departure"],
        "Apr20_no_retained_prior_independent_foundation": not any(
            p["prior_independent_of_target_contact"] for p in apr["proof_timeline"]),
        "Apr20_departure_known_later_182": apr["classification"]["saved_best_departure_known_index"] == 182,
        "90025_prior_dense_known_403": any(p["kind"] == "dense_group" and p["known_index"] == 403
                                         for p in winter["proof_timeline"]),
        "104203_prior_mirror_235_and_hold_381": any(p["kind"] == "own_participating_mirror"
            and p["known_index"] == 235 for p in may["proof_timeline"])
            and any(p["known_index"] == 381 for p in may_prior_hold),
        "104203_Nov13_contact_itself_known_Nov14_close": may["target_contact"]["known_index"] == 388,
        "107432_July_episode_predates_Aug_origin": august["classification"]["episode_predates_exact_origin"],
        "107432_prior_quote_conditioned_pair_210_217": any(
            p["indices"] == [210, 217] and p["known_index"] == 217
            and p["candidate_conditioned_historical_geometry"] for p in aug_prior),
        "107432_own_inflection_only_known_324": any(
            p["source_field"] == "own_current_leg_evidence" and p["known_index"] == 324
            and not p["known_by_target_close"] for p in august["proof_timeline"]),
        "no_confirmed_own_PN_for_four_controls": not any(e["final_confirmed_own_PN"] for e in examples),
        "control_clean_holds_OHLC_side_verified": bool(held_geometry) and all(held_geometry),
        "control_saved_own_mirror_clocks_OHLC_verified": bool(mirror_geometry) and all(mirror_geometry),
        "all_saved_episodes_classified_once": len(observations) == sum(len(r.get("reaction_episodes", [])) for r in records),
        "all_contact_and_departure_clocks_closed": all(
            0 <= o["contact_index"] <= o["saved_best_departure_known_index"] < len(bars) for o in observations),
        "all_source_hashes_still_match": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                                             for p, h in BINDINGS.items()),
    }
    report = {
        "schema": "saved_foundation_clock_audit_v1",
        "scope": {
            "active_research_BASE": base.relative_to(ROOT).as_posix(),
            "preferences": "local_level_revision_20261020/source_preferences_v22.json",
            "requested_asof_ms": snapshot["as_of_ms"], "observed_closed_cutoff": utc(bars[-1]["open_time_ms"] + DAY),
            "all_report_indices_global_unless_explicitly_local": True, "local_offset": offset,
            "source_close_time_field_not_used": True,
            "read_only_saved_fields": True, "PN_graph_recomputed": False, "selection_replayed": False,
            "candidate_imported": False, "new_thresholds": False, "labels_used_as_detector_inputs": False,
            "actual_earliest_candidate_discovery_established": False,
        },
        "primary_sources_read_and_hash_checked": primary,
        "findings": [
            "Apr20 completes an own-participating ordinary mirror already valid at that day's close. It does not depend on Apr21/22 departure; calling the mirror future-derived would be wrong.",
            "That mirror includes Apr20 itself. No retained independent stop/departure, held group, confirmed PN or inflection was known before Apr20 for this own origin. Current December mirror/body credit cannot be moved back to April.",
            "90025 has independent dense/clean holding known in November before January's reaction. 104203.9 has a June own mirror and November6/7 clean holding before November13; that November13 extended ordinary contact itself is only confirmed November14 close.",
            "107432.6's July episode predates its August29 exact origin and September11 inflection confirmation. The retained May20/27 pair provides earlier quote-conditioned geometry, not actual availability of the August29 candidate in July.",
            "The sources permit a first mirror to form from a formerly plain wick. Requiring an independent pre-contact foundation universally would erase that admitted category. These observations do not authorize a veto, score change or a late-mirror ban.",
        ],
        "four_controls": examples,
        "descriptive_all_records": {
            "record_count": len(records), "records_with_saved_episodes": sum(bool(r.get("reaction_episodes")) for r in records),
            "episode_count": len(observations), "categories": dict(Counter(o["category"] for o in observations)),
            "kept_episode_categories": dict(Counter(o["category"] for o in observations if o["decision"] == "kept")),
            "episodes_predating_exact_origin": sum(o["episode_predates_exact_origin"] for o in observations),
            "scope_limit": "Only retained saved proofs are classified. Missing earlier witnesses are unknown, not disproven. No earlier best-episode search or full-prefix candidate run was done. Classification is conditioned on the current candidate quote.",
            "incoming_stop_or_rejection_tail_alone_not_treated_as_independent_confirmed_foundation": True,
            "final_original_foundation_valid_alone_not_treated_as_causal_proof": True,
            "unusable_saved_proof_clocks": unknown_clock, "episodes": observations,
        },
        "next_step": {
            "implemented_correction": None, "automatic_filter_authorized": False,
            "observable_contract": "Retain proof type, endpoint dependencies, explicit known clock, prior vs contact-completing distinction and whether the candidate quote originates later. Compare strength using those separate observations; never backdate current valid=True.",
            "unresolved_method_boundary": "What comparative working-strength evidence makes this admissible first mirror weak despite its later departure? Existing sources and fields establish timing and type, not a universal numerical or Boolean rejection boundary.",
            "do_not_repeat": ["arrival>0 three-close mask", "blanket foreign-chop mask", "blanket late-mirror ban", "revoked BTC 3.5%"],
        },
        "checks": checks, "all_checks_passed": all(checks.values()), "source_hashes": BINDINGS,
    }
    (OUT / "foundation_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "failed": [k for k, v in checks.items() if not v],
                      "categories": report["descriptive_all_records"]["categories"],
                      "source_bindings": len(BINDINGS)}, ensure_ascii=False))
    assert report["all_checks_passed"]


if __name__ == "__main__":
    main()
