"""Read saved OHLC and native roles; write only this source review report.

No detector, PN producer, selector, candidate, label or runtime mutation.
Named dates are evaluation inputs from the author's answer, not algorithm rules.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "knowledge_bot").is_dir())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
DAY = 86_400_000


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def main():
    paths = {
        "author": HERE.parent / "author_instruction.json",
        "independent_author_rule": HERE.parent / "author_independent_strength.json",
        "current_preferences": HERE.parent / "source_preferences_v39.json",
        "snapshot": T / "held_PN_catalog_20261030/result/snapshot.json",
        "raw": T / "held_PN_catalog_20261030/result/preselection.json",
        "market": T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json",
        "preferences": T / "author_88560_choice_20261029/source_preferences_v38.json",
        "registry": T / "author_correction_kb_alignment_20261007/levels/correction_registry.json",
        "journal": ROOT / "_knowledge_base/user_level_feedback.jsonl",
        "manual": ROOT / "_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json",
        "working_review": ROOT / "_knowledge_base/manual_reviews/working_31_feedback_20260925/review.json",
        "holding_primary": ROOT / "knowledge/catalog/lectures/59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4/source_unit-0002.md",
        "quality_primary": ROOT / "knowledge/catalog/lectures/21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",
        "LP_primary": ROOT / "knowledge/catalog/lectures/70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md",
        "september_screen": HERE / "september_screen.json",
    }
    before = {rel(p): sha(p) for p in paths.values()}
    author, snap, raw = (read(paths[k]) for k in ("author", "snapshot", "raw"))
    independent_author = read(paths["independent_author_rule"])
    screen = read(paths["september_screen"])
    bars = [b for b in read(paths["market"])["bars"] if b["open_time_ms"] + DAY <= snap["as_of_ms"]]
    dates = {utc(b["open_time_ms"])[:10]: i for i, b in enumerate(bars)}
    profiles = {q: next(p for p in raw if p["price"] == q) for q in (74900.0, 76053.9)}
    audits = {q: next(p for p in snap["selection_audit"] if p["price"] == q) for q in profiles}
    offsets = {q: audits[q]["bsu_index"] - profiles[q]["bsu_index"] for q in profiles}
    assert len(set(offsets.values())) == 1
    offset = next(iter(offsets.values()))

    def compact_event(e):
        g = e["index"] + offset
        known = e.get("known_index", e["index"]) + offset
        result = {k: e.get(k) for k in (
            "kind", "price", "role", "confirms_level", "entry_context_only",
            "contact_rule", "context_source", "gap_atr", "reaction_atr")}
        result.update(global_index=g, local_index=e["index"],
                      known_global_index=known, known_after_close_ms=bars[known]["open_time_ms"] + DAY,
                      known_after_close_UTC=utc(bars[known]["open_time_ms"] + DAY))
        if e.get("reaction_confirmed_index") is not None:
            ri = e["reaction_confirmed_index"] + offset
            result["raw_reaction_threshold_confirmed_global_index"] = ri
            result["raw_reaction_threshold_known_after_close_ms"] = bars[ri]["open_time_ms"] + DAY
        if e.get("context_source"):
            result["foreign_owner"] = {
                "price": e["origin_price"], "kind": e["origin_kind"],
                "origin_global_index": e["origin_index"] + offset,
                "origin_date": e["origin_time"][:10],
                "known_global_index": e["origin_known_index"] + offset,
                "known_after_close_ms": e["origin_known_at_ms"],
                "status": e.get("origin_status"),
                "native_source_proof": e.get("origin_provenance"),
                "native_source_proof_coordinates": "Unmodified saved local indices, with native full-prefix counts. Global owner identity is provided separately above.",
                "note": "Saved conditional native PN provenance, not a fresh historical replay or author working selection.",
            }
            result["suppressed_contact_identities"] = [
                {"global_index": x["index"] + offset, "kind": x["kind"], "price": x["price"], "time": x["time"]}
                for x in e.get("suppressed_contacts", [])]
        return result

    def events(q, i, kind=None):
        return [compact_event(e) for e in profiles[q]["structure"]["events"]
                if e["index"] + offset == i and (kind is None or e["kind"] == kind)]

    named = {
        74900.0: [("2026-03-16", "H"), ("2026-04-13", "H"), ("2026-04-21", "L"),
                  ("2026-04-29", "L"), ("2026-09-15", "L"), ("2026-09-16", "L")],
        76053.9: [("2026-03-17", "H"), ("2026-04-14", "H"), ("2026-04-22", "L"),
                  ("2026-05-18", "L"), ("2026-05-19", "L"), ("2026-05-24", "L"), ("2026-09-02", "L")],
    }
    rows = []
    for q, members in named.items():
        for date, kind in members:
            i = dates[date]
            b = bars[i]
            extreme = b["high" if kind == "H" else "low"]
            signed = extreme - q
            native = events(q, i, kind)
            interpretation = ("Автор выделяет разворот движения." if date in author["reversal_roles"] and q == 74900
                              else "Автор выделяет удержание и последующий рост." if date in author["later_holding_dates"] and q == 74900
                              else "Автор называет недоход; это не точное касание." if date == "2026-09-02"
                              else "Автор перечисляет контакт без самостоятельного разворота." if q == 76053.9
                              else "Автор перечисляет контакт; отдельный разворот не заявлен.")
            rows.append({
                "level_price": q, "date": date, "global_index": i, "local_index": i-offset,
                "kind": kind, "actual_extreme": extreme,
                "OHLC": {k: b[k] for k in ("open", "high", "low", "close")},
                "signed_extreme_minus_line": round(signed, 8),
                "absolute_distance": round(abs(signed), 8),
                "distance_percent_of_line": abs(signed) / q * 100,
                "geometry": "exact_price" if signed == 0 else "underreach" if (kind == "H" and signed < 0 or kind == "L" and signed > 0) else "past_line",
                "bar_available_after_close_ms": b["open_time_ms"] + DAY,
                "next_closes": [{"global_index": j, "date": utc(bars[j]["open_time_ms"])[:10],
                                 "close": bars[j]["close"], "known_after_close_ms": bars[j]["open_time_ms"] + DAY}
                                for j in range(i+1, min(i+4, len(bars)))],
                "native_roles_unchanged": native, "author_interpretation": interpretation,
            })

    counts = {}
    for q in profiles:
        s = profiles[q]["structure"]
        ordinary = [e for e in s["events"] if e.get("confirms_level") and not e.get("entry_context_only")]
        counts[str(q)] = {
            "author_named_dates": len(named[q]),
            "author_initial_named_dates": 4 if q == 74900 else 6,
            "native_ordinary_count": len(ordinary),
            "native_exact_price_count": s["exact_price_contact_count"],
            "native_precise_contact_count": s["precise_contact_count"],
            "ordinary_global_indices": [e["index"] + offset for e in ordinary],
            "native_ordinary_episode_count": len(audits[q]["reaction_episodes"]),
            "native_ordinary_episodes": audits[q]["reaction_episodes"],
            "current_decision": audits[q]["decision"], "current_reasons": audits[q]["reasons"],
            "current_strength_score": audits[q]["strength_score"],
            "meaning": "Author date list, native ordinary roles, exact quotes and independent scored movements are different quantities.",
        }

    journal = [json.loads(line) for line in paths["journal"].read_text(encoding="utf-8").splitlines() if line.strip()]
    registry = read(paths["registry"])
    if isinstance(registry, dict):
        registry = next(v for v in registry.values() if isinstance(v, list) and len(v) > 100)
    prior = []
    for n in (169, 172, 211, 213, 229, 230):
        reg = next(r for r in registry if r["id"] == f"LEVEL-J{n:04d}")
        prior.append({"id": f"J{n}", "journal_line": n, "source": rel(paths["journal"]),
                      "target": reg["target"], "saved_fields": reg["author_text"]["saved_fields"],
                      "direct_journal_fields": {k: journal[n-1][k] for k in ("action", "symbol", "interval", "price", "note", "reason_labels", "reason_label", "review_case_id") if k in journal[n-1]},
                      "scope": "Preserved journal wording; not necessarily verbatim original chat. J172 and J229 do not reject High 17 March 76 053.9."})

    primary = []
    for key, start, end, why, limit in [
        ("holding_primary", 275, 287, "Repeated approaches, rejection and holding provide contextual confirmation; later evidence can matter despite earlier chopping.", "No numeric count-to-strength formula or permission to rewrite foreign roles."),
        ("quality_primary", 341, 369, "The lecture distinguishes a meaningful stop and changed balance from a small local fluctuation.", "No blanket exclusion inside channels and no proof that any subsequent displacement belongs exclusively to one level."),
        ("LP_primary", 559, 607, "LP-tail restrictions have explicit exceptions; an LP role relative to another line is not an unconditional existence veto.", "This audit does not apply a new tail threshold or grant working priority from LP existence alone."),
    ]:
        lines = paths[key].read_text(encoding="utf-8").splitlines()
        primary.append({"path": rel(paths[key]), "line_start": start, "line_end": end,
                        "exact_primary_context": "\n".join(lines[start-1:end]), "support": why, "limit": limit})

    def row(q, date):
        return next(r for r in rows if r["level_price"] == q and r["date"] == date)

    apr = row(74900, "2026-04-21")["native_roles_unchanged"][0]
    sep15 = row(74900, "2026-09-15")["native_roles_unchanged"][0]
    sep16 = row(74900, "2026-09-16")["native_roles_unchanged"][0]
    march_dual = {"own_76053": events(76053.9, 511, "H"), "relative_to_74900": events(74900, 511, "H")}
    september_dual = {"74900": events(74900, 693) + events(74900, 694),
                      "76053.9": events(76053.9, 693) + events(76053.9, 694)}
    sept_window = [{"global_index": i, "date": utc(bars[i]["open_time_ms"])[:10],
                    "OHLC": {k: bars[i][k] for k in ("open", "high", "low", "close")}}
                   for i in range(691, 697)]
    checks = {
        "701_closed_bars_and_687_saved_profiles": len(bars) == 701 and len(raw) == 687,
        "local_to_global_offset_152_proved_by_both_profile_identities": offset == 152,
        "all_13_named_dates_match_direct_source": [x[0] for x in named[74900]] == author["named_preferred_dates"] and [x[0] for x in named[76053.9]] == author["named_other_dates"] and len(rows) == 13,
        "all_named_contacts_have_saved_exact_bar_kind_identity": all(r["native_roles_unchanged"] and all(e["price"] == r["actual_extreme"] for e in r["native_roles_unchanged"]) for r in rows),
        "all_observed_and_next_closes_are_closed_by_snapshot": all(r["bar_available_after_close_ms"] <= snap["as_of_ms"] and all(c["known_after_close_ms"] <= snap["as_of_ms"] for c in r["next_closes"]) for r in rows),
        "all_saved_contact_clocks_not_before_physical_bar": all(e["known_global_index"] >= r["global_index"] for r in rows for e in r["native_roles_unchanged"]),
        "native_ordinary_counts_are_4_and_5": counts["74900.0"]["native_ordinary_count"] == 4 and counts["76053.9"]["native_ordinary_count"] == 5,
        "native_exact_price_counts_are_2_and_1": counts["74900.0"]["native_exact_price_count"] == 2 and counts["76053.9"]["native_exact_price_count"] == 1,
        "native_episode_counts_are_3_and_1_not_contact_counts": counts["74900.0"]["native_ordinary_episode_count"] == 3 and counts["76053.9"]["native_ordinary_episode_count"] == 1,
        "May24_native_touch_does_not_mean_exact_quote": row(76053.9, "2026-05-24")["absolute_distance"] == 8.3 and row(76053.9, "2026-05-24")["native_roles_unchanged"][0]["role"] == "touch",
        "Apr21_own_chop_preserved_not_relabelled_ordinary": apr["role"] == "chop" and not apr["context_source"] and not apr["confirms_level"],
        "Sep15_foreign_chop_preserved_with_exact_suppressed_contact": sep15["role"] == "chop" and sep15["foreign_owner"]["price"] == 77083.5 and sep15["suppressed_contact_identities"][0]["price"] == 74919.6,
        "foreign_owner_available_before_each_three_named_suppressed_contacts": all(e["foreign_owner"]["known_global_index"] < r["global_index"] and e["foreign_owner"]["known_after_close_ms"] <= r["bar_available_after_close_ms"] for r in rows for e in r["native_roles_unchanged"] if e.get("foreign_owner")),
        "Sep16_own_ordinary_preserved": sep16["confirms_level"] is True and not sep16["entry_context_only"],
        "Mar17_ordinary_at_own_line_and_LP1_at_74900": march_dual["own_76053"][0]["confirms_level"] is True and march_dual["relative_to_74900"][0]["role"] == "false_breakout" and march_dual["relative_to_74900"][0]["entry_context_only"] is True,
        "Sep15_16_own_LP2_at_other_line_not_general_ordinary_pair": any(e["role"] == "false_breakout_two_bar" and e["known_global_index"] == 694 and e["entry_context_only"] for e in september_dual["76053.9"]),
        "Sep15_16_lows_above_74900_and_closes_recover": bars[693]["low"] > 74900 and bars[694]["low"] > 74900 and bars[693]["close"] < bars[694]["close"] < bars[695]["close"] < bars[696]["close"],
        "Sep2_is_underreach_not_penetration_or_exact_touch": row(76053.9, "2026-09-02")["geometry"] == "underreach" and row(76053.9, "2026-09-02")["absolute_distance"] == 145.2,
        "J172_and_J229_are_different_exact_origins_not_76053_negative": next(x for x in prior if x["id"] == "J172")["target"]["price"] == 76100 and next(x for x in prior if x["id"] == "J229")["target"]["price"] == 73323.9,
        "direct_source_keeps_both_geometric_levels_and_prefers_74900": author["author_existence"] == {"74900": True, "76053.9": True} and author["preferred_price"] == 74900 and not author["raw_deletion_authorized"],
        "saved_current_selection_already_prefers_74900_over_76053": audits[74900]["decision"] == "kept" and audits[76053.9]["decision"] == "rejected" and audits[76053.9]["stronger_price"] == 74900,
        "independent_own_geometry_screen_all_11_checks_pass": screen["all_checks_passed"] is True and len(screen["checks"]) == 11 and all(screen["checks"].values()),
        "latest_direct_rule_separates_strength_from_discovery_and_preserves_own_roles": independent_author["independent_strength"] is True and independent_author["native_own_LP_chop_geometry_preserved"] is True and independent_author["discovery_admission_trading_rules_not_redefined"] is True and independent_author["no_required_foreign_owner_certificate_for_strength"] is True,
        "all_bound_inputs_unchanged_during_read_only_review": before == {rel(p): sha(p) for p in paths.values()},
    }
    report = {
        "schema": "author_74900_contact_quality_source_review_v1",
        "scope": "Read saved 701-bar OHLC, two native profiles, author date lists and focused primary contexts. No PN, selector, detector or native role recomputation.",
        "all_checks_passed": all(checks.values()), "checks": checks,
        "source_hashes": {**before, rel(Path(__file__)): sha(Path(__file__))},
        "direct_source": {"path": rel(paths["author"]), "id": author["id"], "verbatim": author["verbatim"],
                          "round_followup_scope": "Recorded by root; roundness producer and general definition are reviewed by the other agent, not duplicated here."},
        "coordinates": {"raw_profile_indices": "local discovery window", "table_and_audit_indices": "full supplied closed history", "offset": offset,
                        "time_policy": "Known index names a daily bar; availability is its open_time_ms plus one day. Raw known_time/reaction_confirmed_time strings are bar labels, not claimed open-time availability."},
        "contact_table": rows, "counts_and_saved_strength": counts,
        "March17_dual_role": march_dual, "September15_16_dual_roles": september_dual,
        "new_independent_strength_comparison_rule": {
            "exact_user_instruction": independent_author["verbatim"],
            "source": rel(paths["independent_author_rule"]), "source_id": independent_author["id"],
            "current_preferences": rel(paths["current_preferences"]),
            "source_provenance": "Hash-bound latest direct user instruction. This section does not alter the earlier saved instruction or existing native roles.",
            "meaning": "For comparison of existing levels, inspect each line's own geometry without other lines' foreign LP/chop masks. Preserve its own LP/chop, closed clocks and explicit manual constraints.",
            "independent_screen": rel(paths["september_screen"]),
            "confirmed_geometry": "At Sep16 close, 74 900 has ordinary Low contacts [693, 694] with clean_hold. At 76 053.9 the same physical pair remains own LP2 and return-bar chop, not ordinary confirmation.",
            "catalog_certificate_is_not_required_for_this_layer": True,
            "missing_narrow_clean_group_does_not_forbid_own_strength_comparison": True,
            "not_inferred": ["No erasure of historical foreign PN/LP/chop roles.", "No permission to turn own LP/chop into ordinary strength.", "No new numeric threshold, scalar bonus or same-price blacklist.", "No historical use of Sep16 completion before its close."],
        },
        "September_context_OHLC": sept_window, "prior_author_evidence": prior, "primary_KB": primary,
        "findings": [
            "Автор подтвердил качество обеих линий и сравнительный приоритет 74 900. Это не новая отрицательная метка существования 76 053,9.",
            "Сырых ordinary контактов у 76 053,9 больше: 5 против 4. У 74 900 больше сохранённых самостоятельных ordinary эпизодов: 3 против 1. Ни один счётчик не заменяет авторскую оценку роли и происхождения движения.",
            "Физический спад после 17 марта есть в данных. Отсюда не следует противоречие автору: High 17 марта одновременно собственная координата 76 053,9 и LP1 относительно 74 900. Конкурирующее присвоение одного движения остаётся инженерной задачей.",
            "21 апреля у 74 900 остаётся own chop; 15 сентября остаётся foreign PN chop. Авторский список контактов не переписывает эти роли и не отменяет правило пробоя 0,03%.",
            "Удержание 15–16 сентября имеет наблюдаемую опору: оба Low выше 74 900 и последующие закрытия повышаются. Сохранённая маска 15 сентября связана с PN 77 083,5, а не с собственным проколом 74 900.",
            "Текущий рабочий отбор уже предпочитает 74 900. Новое объяснение необходимо для общей сравнительной атрибуции, а не для ручного изменения этой пары или новых весов.",
        ],
        "concrete_next_step": {
            "proposal": "Implement and independently verify the newly authorized own-line strength comparison separately from catalog admission. The existing held-PN certificate route still fails its narrow clean-group prerequisite; that failure must not gate the independent comparison layer.",
            "screen": rel(paths["september_screen"]),
            "observed_result": "All four Sep15/Sep16 screens for seeds 554 L and 693 L lack clean_limit_group. Sep16 has native clean_hold contexts [693, 694], but this alone does not satisfy the narrower clean-limit certificate conjunction.",
            "required_guards": ["Use generic own geometry and closed prefix; no source price/date as detector seed.",
                                "Validate every current and prefix owner of the exact Sep15 contact, including orphan/manual/additional associations.",
                                "Retain foreign PN 77 083,5 and its historical chop; author contact list does not erase ownership.",
                                "Require existing own ordinary or held-group proof; do not convert Sep15–16 LP2 at 76 053,9 to ordinary votes.",
                                "Group availability cannot precede Sep16 close; later reaction availability remains a separate clock.",
                                "No numeric bonus, changed tolerance, automatic working permission or full causal attribution is proved by this review."],
            "implemented": False,
            "reason": "The author now explicitly requires independent own-line comparison. Native own geometry distinguishes the preferred held pair from the other line's own LP2 without inventing a tolerance. Scalar integration and broad collateral still require separate tests."
        },
        "new_question_required": False,
        "question_reason": "The new direct answer resolves the pair's comparative quality. Small underreaches and existing role differences are implementation questions, not reasons to repeat the author question.",
        "limitations": ["Saved current native roles are conditional evidence; no fresh historical PN or earliest discovery claim.",
                        "Primary KB explains qualitative meaning, not a universal numerical formula or causal ownership of every price displacement.",
                        "No source preference, code, runtime, old artifact or LP/chop role was changed.",
                        "September holding is unavailable in March or April. Current inflection and current working selection must not be backdated.",
                        "The author's named-contact counts are not exact-price touch counts; ordinary touch can include a tolerance."]
    }
    (HERE / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks),
                      "failures": [k for k,v in checks.items() if not v], "report_sha256": sha(HERE / "report.json")}, ensure_ascii=False))
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
