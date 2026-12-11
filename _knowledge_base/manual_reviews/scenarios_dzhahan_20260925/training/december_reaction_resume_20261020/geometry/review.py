"""Read-only December/Sep18 attribution comparison; no new selection policy."""
import hashlib
import importlib
import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = OUT.parent.parent
BASE = T / "contact_density_review_20261020"
DAY = 86_400_000
HASHES = {}


def bind(path):
    HASHES[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8-sig"))


def load(name, path, package=False):
    spec = importlib.util.spec_from_file_location(name, bind(path),
        **({"submodule_search_locations": [str(path.parent)]} if package else {}))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    bind(Path(__file__))
    snapshot = read(BASE / "result/snapshot.json")
    raw = read(BASE / "result/preselection.json")
    history = read(BASE / "result/historical_PN_context.json")
    full = history["full_history_resolution"]
    market = read(T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"] + DAY <= snapshot["as_of_ms"]]
    prefs = read(T / "post_PN_continuation_20261020/source_preferences_v26.json")
    answers = {name: read(T / relative) for name, relative in {
        "Apr6": "author_local_strength_20261019/author_reply.json",
        "Dec1": "confirmed_limit_strength_20261019/author_reply.json",
        "Sep18": "foreign_contact_scope_20261014/author_instruction.json",
        "Sep18_question": "own_stop_selection_20261014/foreign_LP_question_context.json",
    }.items()}
    replay = read(T / "directional_reaction_resume_20261020/causal_replay/report.json")
    replay_snapshot = read(T / "directional_reaction_resume_20261020/causal_replay/result/snapshot.json")
    sys.path[:0] = [str(ROOT), str(T / "level_chop_context_20261014")]
    observer = load("_december_saved_proof_observer", T / "causal_strength_resume_20261020/foundation_audit.py")
    package = "_december_geometry_candidate"
    load(package, BASE / "candidate/__init__.py", package=True)
    structure = importlib.import_module(package + ".engine.level_structure")
    from chop_context import separated_prebar, spans_level
    from knowledge_bot.scenario_author_piercing import classify_level_piercing
    for path in [BASE / "candidate/engine/level_structure.py", BASE / "candidate/engine/level_selection.py",
                 BASE / "candidate/author_scale.py", BASE / "candidate/pn.py",
                 T / "level_chop_context_20261014/chop_context.py",
                 ROOT / "knowledge_bot/scenario_author_piercing.py",
                 ROOT / "knowledge_bot/scenario_author_atr.py"]:
        bind(path)
    local_offset = 152

    def row(price):
        return next(r for r in snapshot["selection_audit"] if r["price"] == price)

    def profile(price):
        return next(r for r in raw if r["price"] == price)

    def stamp(index):
        return dict(global_index=index, local_index=index - local_offset,
                    bar_open_UTC=bars[index]["open_time"],
                    known_after_close_ms=bars[index]["open_time_ms"] + DAY,
                    known_after_close_UTC=utc(bars[index]["open_time_ms"] + DAY))

    def matching(index, kind, collection=None, shift=0):
        return [e for e in (full["events"] if collection is None else collection)
                if any(c.get("index") + shift == index and c.get("kind") == kind
                       for c in e.get("suppressed_contacts", []) if type(c.get("index")) is int)]

    def event_geometry(index, kind, price):
        b, pre = bars[index], bars[index - 1]
        bs = [SimpleNamespace(open_time=x["open_time_ms"],
              **{k: x[k] for k in ("open", "high", "low", "close")}) for x in bars[:index + 1]]
        direction = "long" if kind == "H" else "short"
        value = b["high"] if kind == "H" else b["low"]
        sign = 1 if kind == "H" else -1
        return dict(quote=price, wick=value,
            signed_piercing=classify_level_piercing(price, value, direction),
            prebar=pre, prebar_crosses=spans_level(bs[index - 1], price),
            separated_prebar=separated_prebar(bs, index, price),
            body_on_own_side=sign * (b["open"] - price) < 0 and sign * (b["close"] - price) < 0,
            known_after_close=stamp(index))

    def case(price, index, kind):
        record, original = row(price), profile(price)
        proofs, omitted = observer.proof_inventory(record, original, local_offset, bars)
        own_event = next(e for e in original["structure"]["events"]
                         if e["index"] + local_offset == index and e["kind"] == kind)
        all_roles = matching(index, kind)
        enriched = []
        for event in all_roles:
            origins = [o for o in full["retained_origins"]
                       if o["index"] == event["origin_index"] and o["kind"] == event["origin_kind"]
                       and o["price"] == event["origin_price"]]
            enriched.append(dict(full_retained_event=event, source_parent=origins,
                source_parent_clock=stamp(event["origin_known_index"]),
                event_clock=stamp(event["known_index"]),
                parent_known_before_contact=event["origin_known_index"] < index,
                geometry=event_geometry(index, kind, event["origin_price"])))
        pfields = [dict(proof=p, relation_to_contact=(
            "known_before_contact" if p["known_index"] < index else
            "contact_completes_proof" if p["known_index"] == index else "only_later"),
            same_endpoint_foreign_roles=[dict(index=i, roles=matching(
                i, next((e["kind"] for e in observer.ordinary_events(original, local_offset)
                         if e["index"] == i), kind))) for i in p["indices"]])
            for p in proofs]
        return dict(price=price, contact=stamp(index), kind=kind,
            origin=stamp(record["bsu_index"]), native_decision=record["decision"],
            native_strength_score=record["strength_score"],
            native_event=own_event, own_geometry=event_geometry(index, kind, price),
            native_episode=[e for e in record["reaction_episodes"] if e["best"]["index"] == index],
            saved_proof_inventory=pfields, omitted_unclocked_proofs=omitted,
            original_foundation_valid=record["origin_evidence"]["original_foundation_valid"],
            confirmed_own_PN=record["origin_evidence"]["confirmed_PN_research_route"],
            own_mirror=record["origin_evidence"]["own_mirror_witness"],
            full_same_endpoint_roles=enriched,
            projected_same_endpoint_roles=matching(index, kind, history["events"], local_offset),
            full_contact_role_audit=[a for a in full["contact_role_audit"]
                if a["contact_index"] == index and a["contact_kind"] == kind],
            role_audit_is_current_reconciliation_not_earliest_discovery=True)

    dec = case(83774.3, 405, "L")
    sep = case(117896.7, 331, "H")
    upper = case(85211.1, 405, "L")
    manual = prefs["author_limit_confirmation_reviews"][0]["manual_price"]
    manual_geometry = event_geometry(405, "L", manual)
    manual_prefix = [SimpleNamespace(open_time=b["open_time_ms"],
                     **{k: b[k] for k in ("open", "high", "low", "close")}) for b in bars[:406]]
    manual_events = structure.level_events(manual_prefix, manual)
    manual_event = next(e for e in manual_events if e["index"] == 405 and e["kind"] == "L")
    changed = next(r for r in replay_snapshot["selection_audit"] if r["price"] == 83774.3)
    atr = dec["native_event"]["atr"]
    segments = [
        dict(from_value=83774.3, to_value=bars[405]["close"], end_index=405,
             magnitude_ATR=(bars[405]["close"] - 83774.3) / atr, meaning="Quote to contact-bar close"),
        *[dict(from_value=bars[i - 1]["close"], to_value=bars[i]["close"], end_index=i,
               magnitude_ATR=(bars[i]["close"] - bars[i - 1]["close"]) / atr,
               meaning="Subsequent close-to-close rise") for i in (406, 407)]]
    for segment in segments:
        segment["known_after_close"] = stamp(segment["end_index"])
    decomposition = dict(
        prior_author_ATR=atr, ATR_known_at_ms=bars[405]["open_time_ms"],
        ATR_known_at_UTC=utc(bars[405]["open_time_ms"]),
        ATR_subject_bar_excluded=True,
        actual_lower_tail_points=min(bars[405]["open"], bars[405]["close"]) - bars[405]["low"],
        actual_lower_tail_ATR=(min(bars[405]["open"], bars[405]["close"]) - bars[405]["low"]) / atr,
        wick_to_quote_luft_points=83774.3 - bars[405]["low"],
        wick_to_quote_luft_ATR=(83774.3 - bars[405]["low"]) / atr,
        native_quote_to_contact_close_ATR=segments[0]["magnitude_ATR"],
        native_next_close_steps_ATR=sum(x["magnitude_ATR"] for x in segments[1:]),
        native_total_distance_ATR=sum(x["magnitude_ATR"] for x in segments),
        raw_wick_to_final_close_ATR=(bars[407]["close"] - bars[405]["low"]) / atr,
        native_quality_cap=dec["native_episode"][0]["best"]["quality"],
        explanation="Native distance starts at the level quote, not the exact lower wick. The actual1.04222ATR tail includes19 points of tolerated piercing; the credited initial segment is1.03426ATR. Later steps are observed on their own closes, not knownDec1.",
        segments=segments)

    primary = []
    for rel, start, end, scope in [
        ("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md", 653, 697,
         "Keep an existing origin rather than manufacture a new one on an LP tail; not a universal ban of an ordinary retest of a different line."),
        ("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0003.md", 77, 99,
         "A later opposite-side touch can establish a mirror at a previously plain wick. A prior mirror cannot be dismissed merely because it is not a PN."),
        ("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md", 599, 633,
         "LP-tail exceptions include an additional later contact. Existence/admission and independent working strength remain distinct.")]:
        path = bind(ROOT / "knowledge/catalog/lectures" / rel)
        primary.append(dict(path=path.relative_to(ROOT).as_posix(), line_start=start, line_end=end, scope=scope))

    prior_dec = [p for p in dec["saved_proof_inventory"] if p["relation_to_contact"] == "known_before_contact"]
    prior_sep = [p for p in sep["saved_proof_inventory"] if p["relation_to_contact"] == "known_before_contact"]
    checks = {
        "active598_raw_and25_selected": len(raw) == len(snapshot["selection_audit"]) == 598 and sum(r["decision"] == "kept" for r in snapshot["selection_audit"]) == 25,
        "all598_origin_offsets152": all(row(r["price"])["bsu_index"] - r["bsu_index"] == 152 for r in raw),
        "retained_ledger_matches_closed_count": full["closed_count"] == len(bars) == 701,
        "Dec1_ordinary_touch_own83774": dec["native_event"]["role"] == "touch" and dec["native_event"]["confirms_level"] is True,
        "Dec1_own_piercing_is_luft": dec["own_geometry"]["signed_piercing"]["luft_confirmed"] is True,
        "Dec1_two_full_foreign_LP1_sources": len(dec["full_same_endpoint_roles"]) == 2 and {r["full_retained_event"]["origin_price"] for r in dec["full_same_endpoint_roles"]} == {85007.7, 86055.5},
        "Dec1_both_foreign_parents_prewindow": all(r["full_retained_event"]["origin_index"] < 152 for r in dec["full_same_endpoint_roles"]),
        "Dec1_projected_roles_absent": dec["projected_same_endpoint_roles"] == [],
        "all_full_role_sources_causal_and_retained": all(
            r["source_parent"] and r["parent_known_before_contact"]
            and r["full_retained_event"]["indices"] == [c["contact"]["global_index"]]
            and r["full_retained_event"]["known_index"] == c["contact"]["global_index"]
            and r["geometry"]["separated_prebar"] and r["geometry"]["body_on_own_side"]
            and r["geometry"]["signed_piercing"]["breakout_confirmed"] is True
            for c in (dec, sep) for r in c["full_same_endpoint_roles"]),
        "full_events_explicit_close_clocks_match_market": all(
            r["full_retained_event"]["known_at_ms"] == r["event_clock"]["known_after_close_ms"]
            and r["full_retained_event"]["origin_known_at_ms"] == r["source_parent_clock"]["known_after_close_ms"]
            for c in (dec, sep) for r in c["full_same_endpoint_roles"]),
        "Dec1_has_prior_own_mirror_not_future_reaction": any(p["proof"]["kind"] == "own_participating_mirror" and p["proof"]["known_index"] == 180 for p in prior_dec),
        "Dec1_has_no_confirmed_own_PN": dec["confirmed_own_PN"] is False,
        "Sep18_has_prior_own_PN": any(p["proof"]["kind"] == "confirmed_own_PN" and p["proof"]["known_index"] == 291 for p in prior_sep),
        "Sep18_ordinary_and_foreign_LP_coexist": sep["native_event"]["confirms_level"] is True and len(sep["full_same_endpoint_roles"]) == 1 and len(sep["projected_same_endpoint_roles"]) == 1,
        "Sep18_source_explicit_confirmation": "повторно подтвердил уровень (усилил его)" in answers["Sep18"]["exact_user_answer"],
        "manual85211_quote_prefix_LP1": manual_event["role"] == "false_breakout" and manual_event["known_index"] == 405 and manual_event["confirms_level"] is False,
        "native85211_same_Dec1_LP1": upper["native_event"]["role"] == "false_breakout" and upper["native_event"]["confirms_level"] is False,
        "held85211_group_only_later": row(85211.1)["independent_held_limit_basis"]["known_index"] == 421 > 405,
        "Dec1_native_best_available_only_Dec3close": dec["native_episode"][0]["best"]["known_index"] == 407,
        "native_best_distance_reproduced_from_close_path": math.isclose(sum(s["magnitude_ATR"] for s in segments), dec["native_episode"][0]["best"]["distance_atr"], abs_tol=1e-12),
        "saved_tail_equals_OHLC_tail": math.isclose(decomposition["actual_lower_tail_ATR"], dec["native_episode"][0]["best"]["stopping_context"]["tail_atr"], abs_tol=1e-12),
        "native_ATR_equals_prior_author_formula": math.isclose(atr, structure.atr_series(manual_prefix, 14)[405], abs_tol=1e-12),
        "Apr20_replay_leaves_only_Dec1_and_keeps_Apr6": changed["decision"] == "kept" and len(changed["reaction_episodes"]) == 1 and changed["reaction_episodes"][0]["best"]["index"] == 405,
        "Apr20_breakout_cross_contract_not_directly_applicable_Dec1": bars[405]["close"] > manual and bars[405]["close"] > 85211.1,
        "full_ledger_does_not_claim_all_foundation_scope": full["global_foundation_scope_complete"] is False,
        "all_bound_inputs_unchanged": all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in HASHES.items()),
    }
    result = dict(
        schema="December_ordinary_foreign_LP_causal_geometry_review_v1",
        scope=dict(active_BASE=BASE.relative_to(ROOT).as_posix(), closed_count=len(bars),
                   full_retained_PN_ledger_scanned=True, local_window_offset=152,
                   all_foundation_types_or_earliest_discovery_claimed=False,
                   PN_graph_or_discovery_or_selection_replayed=False,
                   candidate_runtime_labels_modified=False, prices_and_dates_are_review_identifiers_only=True),
        author_sources={k: {"exact_answer": v.get("exact_user_answer"), "question": v.get("question")}
                        for k, v in answers.items()},
        market_windows={name: [{**stamp(i), **{k: bars[i][k] for k in ("open", "high", "low", "close")}}
                             for i in indices]
                        for name, indices in {"December": range(402, 408), "September": range(330, 337)}.items()},
        December=dec, September_control=sep, native85211=upper,
        manual85211=dict(geometry=manual_geometry, prefix_event=manual_event,
                        no_automatic_manual_quote_injection=True,
                        historical_candidate_selection_or_discovery_availability_established=False),
        December_positive_path=decomposition,
        bounded_Apr20_replay_current_result=dict(strength_score=changed["strength_score"],
            decision=changed["decision"], remaining_episodes=changed["reaction_episodes"],
            source_scope=replay["scope"]),
        findings=[
            "Dec1 is a native ordinary contact of83774.3, but LP1 of both retained older85007.7 and86055.5. Both parents lie before the configured local window, so these roles were not projected into this profile.",
            "Sep18 is an author-approved ordinary confirmation and strengthening of117896.7 while simultaneously a foreign LP1 at117374.5. Therefore same-endpoint foreign LP alone cannot justify a global zero-strength rule.",
            "A generic absence-of-preknown-own-foundation gate does not distinguish these examples:83774.3 already has the Apr6/Apr20 ordinary mirror knownApr20;117896.7 has own PN confirmation knownAug9.",
            "The Apr20 mirror witness itself has older85007.7 foreign chop provenance. This is a retained scope conflict, not proof that all mirrors relying on foreign chop must lose their strength; that broad rule was already rejected.",
            "Native85211.1 has earlier quote-conditioned mirror geometry byNov24, but its current held group and working-origin evidence are completed onlyDec17. That held proof cannot be backdated toDec1.",
            "Dec1 closes above85211; the existing Apr20 helper's next-bar crossing from below an upper boundary is absent. Removing all later gain here would require a different, justified LP-recovery attribution contract, not reuse of the April condition.",
            "The direct Dec1 answer rejects sufficiency of the new LP-tail origin and one strong bar. It does not establish a universal veto of ordinary confirmation at every older mirror.",
        ],
        proposed_algorithm_change=None, automatic_strength_veto_supported=False,
        narrow_observation_contract="Preserve exact (bar,wick,own quote,foreign quote,parent proof clock) co-occurrence and pre-contact own proof type. Keep foreign LP strength at its own line zero without automatically deleting ordinary confirmation at another line.",
        unresolved_general_condition="Which independently established own structure may receive incremental strength from an ordinary endpoint that is also a foreign LP, and which part of the later close path belongs to that structure? Prior-mirror existence versus prior-PN existence is a real distinction here, but this source set does not make it a universal strength rule.",
        next_step="No additional ablation justified by this comparison alone. Use this paired causal ledger when designing the parent's general reaction-attribution observation; preserve the explicit Sep18 control.",
        primary_sources=primary, checks=checks, all_checks_passed=all(checks.values()),
        source_hashes=HASHES)
    (OUT / "review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(all_checks_passed=result["all_checks_passed"], checks=len(checks), bindings=len(HASHES))))
    if not result["all_checks_passed"]:
        raise SystemExit([k for k, value in checks.items() if not value])


if __name__ == "__main__":
    main()
