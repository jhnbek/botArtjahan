"""Read-only full-history geometry for already supplied native level identities.

This is a quote-conditioned observation, not historical candidate discovery.
The existing native contact and LP/chop classifier owns all numerical rules.
Foreign PN events are linked separately and cannot change a same-quote role.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import importlib
import importlib.util
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = HERE.parent.parent
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    path = Path(path).resolve()
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def load_native(candidate=BASE / "candidate"):
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014")]
    name = "_historical_contacts_native"
    spec = importlib.util.spec_from_file_location(
        name, bind(candidate / "__init__.py"), submodule_search_locations=[str(candidate)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    module = importlib.import_module(name + ".engine.level_structure")
    for path in [candidate / "engine/level_structure.py",
                 candidate / "engine/historical_PN_context.py",
                 candidate / "engine/level_history.py",
                 candidate / "engine/level_discovery.py",
                 candidate / "author_scale.py", candidate / "pn.py",
                 T / "level_chop_context_20261014/chop_context.py",
                 ROOT / "knowledge_bot/scenario_author_atr.py",
                 ROOT / "knowledge_bot/scenario_author_piercing.py"]:
        bind(path)
    return module


def closed_bars(raw, cutoff):
    """Use actual daily close=open+DAY; the saved close field is open-labelled."""
    if type(cutoff) is not int or cutoff < 0:
        raise ValueError("invalid_cutoff")
    result = []
    for row in raw:
        opening = row.get("open_time_ms")
        if type(opening) is not int:
            raise ValueError("invalid_open_time")
        if opening + DAY > cutoff:
            continue
        ohlc = {key: row[key] for key in ("open", "high", "low", "close")}
        if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in ohlc.values()):
            raise ValueError("invalid_closed_price")
        if ohlc["low"] > min(ohlc["open"], ohlc["close"]) or ohlc["high"] < max(ohlc["open"], ohlc["close"]):
            raise ValueError("invalid_closed_OHLC")
        if result and opening != result[-1].open_time + DAY:
            raise ValueError("history_gap_or_order")
        result.append(SimpleNamespace(open_time=opening, **ohlc))
    return result


def geometry_signature(event):
    """Only evidence used for a role, excluding future reaction-size metadata."""
    return (event["index"], event["kind"], event["price"], event["role"],
            tuple(event["indices"]), event["known_index"], event["contact_rule"],
            event["confirms_level"], event["entry_context_only"])


def observe_quote(structure, bars, price, atrs, *, verify_prefixes=True):
    """Classify a supplied price without foreign-parent masks or score output."""
    if type(price) not in (int, float) or not math.isfinite(price) or price <= 0:
        raise ValueError("invalid_quote")
    params = structure.StructureParams()
    native = structure.level_events(bars, price, params, atrs)
    prefix_cache = {}
    events, refusals = [], []
    for event in native:
        index, known = event["index"], event["known_index"]
        if not (0 <= index <= known < len(bars)):
            refusals.append({"native_signature": list(geometry_signature(event)),
                             "reason": "invalid_or_future_geometry_known_index"})
            continue
        if verify_prefixes:
            if known not in prefix_cache:
                prefix_cache[known] = {
                    geometry_signature(e) for e in structure.level_events(
                        bars[:known + 1], price, params, atrs[:known + 1])}
            if geometry_signature(event) not in prefix_cache[known]:
                refusals.append({"native_signature": list(geometry_signature(event)),
                                 "reason": "not_reproduced_on_own_claimed_closed_prefix"})
                continue
        out = {k: deepcopy(event[k]) for k in (
            "index", "time", "kind", "price", "role", "indices", "known_index",
            "contact_rule", "distance_limit_atr", "distance_limit_price_fraction",
            "confirms_level", "entry_context_only", "gap_atr", "atr")}
        out.update(
            geometry_known_at_ms=bars[known].open_time + DAY,
            geometry_known_after_close_UTC=utc(bars[known].open_time + DAY),
            subject_open_time_ms=bars[index].open_time,
            subject_close_time_ms=bars[index].open_time + DAY,
            ATR_known_at_ms=bars[index].open_time,
            ATR_subject_bar_excluded=True,
            own_claimed_prefix_reproduced=verify_prefixes,
            role_category=("ordinary_contact" if event["confirms_level"] else
                           "LP2" if event["role"] == "false_breakout_two_bar" else
                           "LP1" if event["role"] == "false_breakout" else "chop"),
            distance_price=abs(event["price"] - price),
            distance_percent=abs(event["price"] - price) / price * 100,
            positive_strength_contribution=0,
        )
        # Extended near-contact admission can require an ordinary departure.
        # Its first qualifying close is already included in geometry_known.
        # The full-prefix maximum reaction is deliberately not exported.
        if event["contact_rule"] in ("tail_and_confirmed_reaction", "held_contact_and_ordinary_departure"):
            out["admission_reaction_known_index"] = event["reaction_confirmed_index"]
        if event.get("held_contact_support"):
            out["held_contact_support"] = deepcopy(event["held_contact_support"])
        events.append(out)
    return events, refusals, len(prefix_cache)


def foreign_references(full, bars):
    """Reuse saved endpoint-specific PN roles without role transfer or graph run."""
    ledger, by_endpoint = [], defaultdict(list)
    retained = {(o["index"], o["kind"], o["price"]) for o in full["retained_origins"]}
    for number, event in enumerate(full["events"]):
        origin_kind = event.get("origin_kind")
        origin_id = (event["origin_index"], origin_kind, event["origin_price"])
        known = event["known_index"]
        origin_known = event["origin_known_index"]
        if not (0 <= event["origin_index"] <= origin_known < len(bars)
                and 0 <= event["index"] <= known < len(bars)):
            raise ValueError("invalid_saved_foreign_clock")
        proof_known = max(known, origin_known)
        item = {k: deepcopy(event[k]) for k in (
            "index", "kind", "role", "indices", "known_index", "origin_index",
            "origin_price", "origin_known_index")}
        item.update(
            id=number, origin_kind=origin_kind,
            retained_parent_identity_matches=origin_id in retained,
            saved_event_known_at_ms=bars[known].open_time + DAY,
            parent_known_at_ms=bars[origin_known].open_time + DAY,
            combined_proof_known_at_ms=bars[proof_known].open_time + DAY,
            parent_already_known_before_subject=origin_known < event["index"],
            same_quote_role_override=False, positive_strength_contribution=0,
        )
        endpoints = []
        for endpoint in event.get("suppressed_contacts", []):
            index, kind = endpoint["index"], endpoint["kind"]
            if not (0 <= index < len(bars)) or kind not in ("H", "L"):
                raise ValueError("invalid_saved_foreign_endpoint")
            value = bars[index].high if kind == "H" else bars[index].low
            if endpoint["price"] != value:
                raise ValueError("saved_foreign_endpoint_OHLC_mismatch")
            endpoints.append({"index": index, "kind": kind, "price": value})
            by_endpoint[index, kind].append(number)
        item["endpoints"] = endpoints
        ledger.append(item)
    return ledger, by_endpoint


def observe_profiles(structure, bars, rows, offset, full_pn, *, progress=None):
    """Every current native identity is retained; no selector/discovery is called."""
    atrs = structure.atr_series(bars, structure.StructureParams().atr_period)
    ledger, foreign = foreign_references(full_pn, bars)
    profiles, prefix_count = [], 0
    for number, row in enumerate(rows, 1):
        index = row["bsu_index"] + offset
        if not (0 <= index < len(bars)) or row["bsu_time"] != utc(bars[index].open_time):
            raise ValueError("native_origin_time_mismatch")
        kind = row["structure"].get("kind")
        if kind is None:
            matches = [k for k, value in (("H", bars[index].high), ("L", bars[index].low))
                       if row["price"] == value]
            if len(matches) != 1:
                raise ValueError("empty_profile_origin_endpoint_not_unique")
            kind = matches[0]
        if row["price"] != (bars[index].high if kind == "H" else bars[index].low):
            raise ValueError("native_origin_price_mismatch")
        events, refusals, checks = observe_quote(structure, bars, row["price"], atrs)
        prefix_count += checks
        for event in events:
            event["before_working_window"] = event["index"] < offset
            event["relative_to_native_origin"] = (
                "before_origin" if event["index"] < index else
                "origin" if event["index"] == index else "after_origin")
            event["foreign_PN_endpoint_context_refs"] = list(foreign[event["index"], event["kind"]])
            event["native_local_events_at_same_endpoint"] = [
                {"role": e["role"], "known_index_global": e["known_index"] + offset,
                 "confirms_level": e["confirms_level"],
                 "protected_origin_price": e.get("protected_origin_price", e.get("origin_price"))}
                for e in row["structure"].get("events", [])
                if e["index"] + offset == event["index"] and e["kind"] == event["kind"]]
        profiles.append({
            "native_identity": {"price": row["price"], "origin_index": index,
                                "origin_index_local": row["bsu_index"], "origin_kind": kind,
                                "origin_time": row["bsu_time"], "source": row["source"],
                                "empty_native_structure": not bool(row["structure"]),
                                "origin_kind_read_from_exact_source_OHLC_when_structure_empty":
                                    not bool(row["structure"])},
            "candidate_first_full_engine_availability_known_at_ms": None,
            "conditional_on_current_native_quote": True,
            "origin_not_backdated": True,
            "events": events, "refused_events": refusals,
            "ordinary_contacts_before_working_window": sum(
                e["before_working_window"] and e["confirms_level"] for e in events),
        })
        if progress and number % 50 == 0:
            progress(number, len(rows))
    return profiles, ledger, atrs, prefix_count


def main():
    structure = load_native()
    raw_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    raw = read(raw_path)["bars"]
    rows = read(BASE / "result/preselection.json")
    snapshot = read(BASE / "result/snapshot.json")
    pn = read(BASE / "result/historical_PN_context.json")
    market = read(BASE / "market_audit.json")
    author = read(BASE / "author_reply.json")
    before_hashes = dict(HASHES)
    bars = closed_bars(raw, snapshot["as_of_ms"])
    offset = pn["diagnostics"]["full_closed_count"] - pn["diagnostics"]["working_window_count"]
    profiles, ledger, atrs, prefix_count = observe_profiles(
        structure, bars, rows, offset, pn["full_history_resolution"],
        progress=lambda a, b: print(f"historical contacts {a}/{b}", flush=True))
    observed = {
        "schema": "existing_native_quotes_full_history_geometry_v1",
        "requested_as_of_ms": snapshot["as_of_ms"],
        "last_observed_closed_at_ms": bars[-1].open_time + DAY,
        "closed_count": len(bars), "working_window_offset": offset,
        "native_profile_count": len(rows),
        "scope": "Same-quote native geometry only; existing foreign PN ledger linked separately.",
        "price_set": "current native preselection only, conditional retrospective observations",
        "native_contact_parameters": asdict(structure.StructureParams()),
        "ordinary_contact_does_not_imply_working_strength": True,
        "candidate_historical_discovery_or_availability_claimed": False,
        "scores_or_selection_modified": False,
        "future_reaction_maxima_not_exported": True,
        "ATR_before_subject_at_open": True,
        "first_ten_source_bars_have_no_ATR_and_are_not_classified": True,
        "profiles": profiles, "foreign_PN_context_ledger": ledger,
    }
    write(HERE / "observations.json", observed)

    # Author examples are evaluated only AFTER the generic all-profile observer.
    # The manual quote is a separate diagnostic; it is never injected into rows.
    example = market["dense85211"]
    manual = example["saved_manual_price"]
    native = min(profiles, key=lambda p: abs(p["native_identity"]["price"] - manual))
    price = native["native_identity"]["price"]
    manual_events, manual_refusals, _ = observe_quote(structure, bars, manual, atrs)
    from knowledge_bot.scenario_author_piercing import classify_level_piercing
    from knowledge_bot.scenario_author_atr import closed_author_atr, SOURCE_PATH
    bind(ROOT / SOURCE_PATH)
    examples = []
    for witness in example["contacts"]:
        index = witness["global_index"]
        kind = "H" if witness["compared_wick"] == "high" else "L"
        event = next((e for e in native["events"] if e["index"] == index and e["kind"] == kind), None)
        manual_event = next((e for e in manual_events if e["index"] == index and e["kind"] == kind), None)
        direction = "long" if kind == "H" else "short"
        trace_rows = [{"open_time_ms": b.open_time, "close_time_ms": b.open_time + DAY,
                       **{k: getattr(b, k) for k in ("open", "high", "low", "close")}}
                      for b in bars[index - 10:index]]
        atr_trace = closed_author_atr(trace_rows, bars[index].open_time, interval_ms=DAY)
        manual_contact = structure.confirming_contact(
            bars[:index + 1], index, manual, kind, structure.StructureParams(), atrs[:index + 1])
        examples.append({
            "author_date": witness["date_UTC"], "global_index": index, "kind": kind,
            "OHLC": witness["OHLC"], "actual_extreme": witness["wick_price"],
            "before_working_window": index < offset,
            "author_confirmation": True,
            "native_quote": price, "native_geometry_event": event,
            "native_ordinary_contact": bool(event and event["confirms_level"]),
            "native_piercing": classify_level_piercing(price, witness["wick_price"], direction),
            "saved_manual_quote": manual, "manual_geometry_event": manual_event,
            "manual_ordinary_contact_on_own_close": manual_contact is not None,
            "manual_piercing": classify_level_piercing(manual, witness["wick_price"], direction),
            "ATR_trace": atr_trace,
            "author_label_not_overridden_by_numeric_geometry": True,
        })
    all_events = [e for p in profiles for e in p["events"]]
    all_refusals = [e for p in profiles for e in p["refused_events"]]
    selected = {(r["bsu_index"], r["price"]) for r in snapshot["selection_audit"] if r["decision"] == "kept"}
    covered = [p for p in profiles if p["ordinary_contacts_before_working_window"]]
    # Check causal exclusion of the unfinished source row, including poison OHLC.
    poisoned = deepcopy(raw)
    for row in poisoned:
        if row["open_time_ms"] + DAY > snapshot["as_of_ms"]:
            row.update(open=None, high=None, low=None, close=None)
    same_closed = [vars(b) for b in closed_bars(poisoned, snapshot["as_of_ms"])] == [vars(b) for b in bars]
    checks = {
        "all_598_native_profiles_observed": len(profiles) == len(rows) == 598,
        "701_closed_bars_offset152": len(bars) == 701 and offset == 152,
        "native_origin_identities_unchanged": all(
            p["native_identity"]["price"] == r["price"] and
            p["native_identity"]["origin_index_local"] == r["bsu_index"] and
            p["native_identity"]["origin_time"] == r["bsu_time"]
            for p, r in zip(profiles, rows)),
        "saved_inputs_and_candidate_code_bytes_unchanged": all(
            hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
            for path, digest in before_hashes.items()),
        "all_emitted_events_reproduced_at_their_claimed_closed_prefix": all(e["own_claimed_prefix_reproduced"] for e in all_events),
        "all_event_clocks_within_cutoff": all(
            e["subject_close_time_ms"] <= e["geometry_known_at_ms"] <= bars[-1].open_time + DAY
            for e in all_events),
        "all_contact_ATR_pre_subject": all(e["ATR_known_at_ms"] == e["subject_open_time_ms"] for e in all_events),
        "ordinary_contact_own_wick_never_exceeds_author_piercing_limit": all(
            not classify_level_piercing(p["native_identity"]["price"], e["price"], "long" if e["kind"] == "H" else "short")["breakout_confirmed"]
            for p in profiles for e in p["events"] if e["confirms_level"]),
        "LP_and_chop_not_confirmations": all(not e["confirms_level"] for e in all_events if e["role_category"] != "ordinary_contact"),
        "observer_zero_strength_contribution": all(e["positive_strength_contribution"] == 0 for e in all_events + ledger),
        "future_unfinished_OHLC_ignored": same_closed,
        "foreign_ledger_reused_without_parent_role_transfer": len(ledger) == len(pn["full_history_resolution"]["events"])
        and all(not e["same_quote_role_override"] for e in ledger),
        "all_four_author_dates_match_source": [e["author_date"] for e in examples] ==
        author["resolved"]["85211"]["author_confirmation_dates_UTC"],
        "all_four_native_quote_contacts_pass_without_widening": len(examples) == 4
        and all(e["native_ordinary_contact"] for e in examples),
        "three_author_witnesses_precede_working_window": sum(e["before_working_window"] for e in examples) == 3,
        "manual_quote_is_separate_not_snapped_to_native": manual != price
        and sum(e["manual_ordinary_contact_on_own_close"] for e in examples) == 3,
        "all_four_ATR_traces_exact_native_scale": all(e["ATR_trace"]["value"] == e["native_geometry_event"]["atr"] for e in examples),
    }
    bind(Path(__file__))
    bind(HERE / "observations.json")
    report = {
        "schema": "full_history_contacts_observer_review_v1",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "existing_coverage_audit": {
            "full_PN_retained_count": len(pn["full_history_resolution"]["retained_origins"]),
            "full_PN_event_count": len(ledger),
            "full_PN_event_roles": sorted({e["role"] for e in ledger}),
            "full_PN_contact_audit_count": len(pn["full_history_resolution"]["contact_role_audit"]),
            "native_example_quote_in_retained_PN": any(o["price"] == price for o in pn["full_history_resolution"]["retained_origins"]),
            "missing_scope": pn["full_history_resolution"]["excluded_from_scope"],
            "existing_PN_ledger_is_not_all_native_quotes_contact_registry": True,
            "PN_graph_recomputed": False,
        },
        "counts": {
            "profiles": len(profiles), "closed_bars": len(bars), "native_working_lines_unchanged": len(selected),
            "geometry_events": len(all_events), "geometry_roles": dict(Counter(e["role_category"] for e in all_events)),
            "prewindow_events": sum(e["before_working_window"] for e in all_events),
            "prewindow_ordinary_contacts": sum(e["before_working_window"] and e["confirms_level"] for e in all_events),
            "profiles_with_prewindow_ordinary_contacts": len(covered),
            "working_profiles_with_prewindow_ordinary_contacts": sum(
                (p["native_identity"]["origin_index"], p["native_identity"]["price"]) in selected for p in covered),
            "distinct_native_prefix_reproductions": prefix_count,
            "events_refused_causal_validation": len(all_refusals),
        },
        "refused_native_geometry_events": all_refusals,
        "author_witness_comparison": {
            "native_identity": native["native_identity"],
            "native_origin_time_not_replaced": True,
            "author_manual_quote": manual, "examples": examples,
            "manual_event_refusals": manual_refusals,
            "conclusion": "All four contacts pass at native85211.1. At the distinct saved manual quote, March8 slightly exceeds 0.03%; the author confirmation remains an independent label. No price snapping or tolerance change.",
        },
        "scope_and_limits": [
            "All 598 current native prices and origins are inputs. Earlier contact clocks describe geometry conditional on those prices, not actual historical discovery or availability of these candidates.",
            "Existing level_events owns ordinary, LP1, LP2 and chop classification. All emitted final roles are replayed using only their own claimed closed prefix; a mismatch is refused, not retimed by guess.",
            "Own-quote geometry is separate from native local contextual suppression and from saved foreign-PN endpoint roles. Neither is transferred to a different quote or wick side.",
            "The first ten supplied bars cannot receive a prior author ATR. No earlier missing history or fallback ATR is invented.",
            "Native reaction maxima are omitted. Extended-contact admission clocks include the required departure; there is no strength, score, foundation, density, selection, permission or runtime change.",
            "A complete historical all-foundation discovery/retirement graph is still outside scope. This observer does not supply it.",
        ],
        "integration_or_selection_promotion_allowed": False,
        "diagnostic_observer_only": True,
        "source_hashes": HASHES,
    }
    write(HERE / "review.json", report)
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "counts": report["counts"],
                      "review_sha256": hashlib.sha256((HERE / "review.json").read_bytes()).hexdigest()}), flush=True)


if __name__ == "__main__":
    main()
