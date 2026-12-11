"""Read saved author sources and audits; no market/selector recomputation."""
from pathlib import Path
import hashlib
import json

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
ROOT = OUT.parents[5]
hashes = {}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(path):
    hashes[path.relative_to(ROOT).as_posix()] = sha(path)
    return path


def read(path):
    return json.loads(bind(path).read_text(encoding="utf-8"))


benchmark = read(T / "level_revision_20261013/history/benchmark.json")
manual = [r for r in benchmark["records"] if r["kind"] == "positive_manual_line"]
registry = read(T / "author_correction_kb_alignment_20261007/levels/correction_registry.json")
registry_by_id = {r["id"]: r for r in registry}
journal_path = bind(ROOT / "_knowledge_base/user_level_feedback.jsonl")
journal = [json.loads(s) for s in journal_path.read_text(encoding="utf-8").splitlines() if s.strip()]
preferences = read(T / "author_88560_choice_20261029/source_preferences_v38.json")
coverage = read(T / "bar_quality_review_20261027/coverage_review/review.json")
coverage_addendum = read(T / "bar_quality_review_20261027/coverage_review/scope_addendum.json")
july_context = read(T / "post_PN_continuation_20261020/author_reply.json")
coverage_by_price = {r["price"]: r for r in coverage["working_rows"]}
current = read(T / "own_group_representative_20261029/result/working_selection.json")
selected = {r["price"]: r for r in current["selection"]}
snapshot = read(T / "own_group_representative_20261029/result/snapshot.json")
audits = {r["price"]: r for r in snapshot["selection_audit"]}
view = read(T / "own_group_representative_20261029/author_reviewed_working_targets.json")
evaluation = read(T / "own_group_representative_20261029/legacy_author_evaluation.json")
one_atr = read(T / "author_one_ATR_spacing_20261026/author_confirmation.json")
remove120 = read(T / "level_review_resume_20261015/author_120321_removal.json")
choice = read(T / "author_88560_choice_20261029/author_reply.json")
read(T / "author_89828_revision_20261029/author_reply.json")
read(T / "author_71805_mirror_20261023/author_reply.json")

# These are existing source-group mappings, not nearest-price matching.
represented = {
    "M01": 58042.6, "M03": 62216.4, "M04": 65770.0,
    "M05": 67307.3, "M06": 71805.2, "M07": 74900.0,
    "M09": 81787.0, "M10": 85211.1, "M12": 94000.0,
    "M13": 97963.2, "M14": 107432.6, "M15": 111968.0,
    "M16": 117896.7, "M18": 123742.2, "M19": 125849.7,
}
superseded = {
    "M02": {
        "current_status": "working_selection_withdrawn",
        "source": "author_one_ATR_spacing_20261026/author_confirmation.json",
        "reason": "Direct current exclusion of59081 in favour of58042; historical foundation remains.",
    },
    "M11": {
        "current_status": "mandatory_author_target_superseded",
        "source": "author_88560_choice_20261029/author_reply.json",
        "chain": ["manual90025", "corrected89828", "withdraw89828_keep_existing_robot88560"],
        "reason": "Do not restore mandatory90025. Native90025 remains unconstrained, not newly negative or newly author-approved.",
    },
    "M17": {
        "current_status": "working_selection_withdrawn",
        "source": "level_review_resume_20261015/author_120321_removal.json",
        "reason": "Direct removal120321; M15 is the distinct accepted112000/111968 area, not this removed line.",
    },
}
source_integrity = [
    sha(bind(ROOT / path)) == expected
    for path, expected in coverage_addendum["source_hashes"].items()
]
manual_rows = []
for r in manual:
    for src in r["source_evidence"]:
        path = bind(ROOT / src["path"])
        source_integrity.append(sha(path) == src["sha256"])
    row = {k: r[k] for k in ["id", "price", "source_event_id", "required_origin_dates", "origin_dates_scope", "source_evidence"]}
    row["historical_status"] = r["status"]
    row["new_exact_unary_working_label_assigned"] = False
    if r["id"] in represented:
        quote = represented[r["id"]]
        native = selected[quote]
        old_coverage = coverage_by_price[quote]
        row.update(
            current_status="represented_by_source_named_origin_or_group",
            native_quote=quote,
            native_origin_time=native["bsu_time"],
            current_decision=native["decision"],
            mapping_basis=old_coverage["confirmed_scope"],
            mapping_limits=old_coverage["scope_limits"],
            mapping_source_ids=old_coverage["source_ids"],
            mapping_direct_source_ids=old_coverage["direct_source_ids"],
            exact_manual_price_equals_native_required=False,
            mapping_by_price_proximity_only=False,
        )
        if r["id"] == "M01":
            row.update(
                mapping_basis="Автор выбрал Low 25 июня 2026 / 58042.6. 26 октября прямо оставил более сильный 58042 вместо 59081.",
                mapping_limits="Текущая привязка не использует 30 июня как подтверждение. Автор указал недоход этого бара; отдельная новая метка его роли этим отчётом не назначается.",
                historical_coverage_wording=old_coverage["confirmed_scope"],
                historical_coverage_wording_is_current_confirmation=False,
                current_scope_addendum="bar_quality_review_20261027/coverage_review/scope_addendum.json#/source_boundary",
                June30_used_as_current_confirmation=False,
                June30_new_contact_role_label_assigned=False,
            )
        if r["id"] == "M14":
            row.update(
                mapping_limits=old_coverage["scope_limits"] + " Ответ 20 октября отдельно отвергает самостоятельную остановку отката 7 июля: это накопление/продолжение после ПН. Историческое подтверждение линии не отменено; положительный реакционный вес отсюда не следует.",
                latest_contact_role_source="post_PN_continuation_20261020/author_reply.json#/interpretation/July",
                July7_independent_pullback_stop_claimed=False,
            )
    elif r["id"] in superseded:
        row.update(superseded[r["id"]])
    else:
        assert r["id"] == "M08"
        row.update(current_status="author_positive_area_missing_from_current_working_set",
                   native_quote=None, current_decision="no_working_representative",
                   missing_exact_BSU_claimed=False,
                   required_next_step="Audit recognition/selection of the already accepted L08 group; do not ask again whether the author accepts this area.")
    manual_rows.append(row)

source_records = []
for record_id in ["LEVEL-J0132", "LEVEL-S0066", "LEVEL-S0068", "LEVEL-S0070"]:
    record = registry_by_id[record_id]
    src = record["author_source"]
    source_integrity.append(sha(bind(ROOT / src["path"])) == src["sha256"])
    source_records.append({k: record[k] for k in ["id", "target", "author_source", "author_text", "supersedes", "superseded_by"]})

primary_reviews = {}
for rel in ["price_consensus_20260923/review.json", "user_corrections_20260924/review.json", "spacing_and_rejections_20260924/review.json"]:
    obj = read(ROOT / "_knowledge_base/manual_reviews" / rel)
    primary_reviews[rel] = [
        {"pointer": f"/{category}/{i}", "record": row}
        for category in ["levels", "channels"]
        for i, row in enumerate(obj.get(category, []))
        if row.get("id") in (["L08"] if category == "levels" else ["C08", "C10"])
    ]

pair = next(r for r in preferences["preferences"] if r["id"] == "P79423_77847")
j231 = journal[230]
negative_markers = [
    {"journal_line": line, "line_price": journal[line-1]["price"],
     "scope": journal[line-1]["scope"], "comment": journal[line-1]["comment"],
     "marker": {k: journal[line-1]["marker"][k] for k in ["index", "kind", "price", "time"]},
     "not_a_line_exclusion": True}
    for line in [133, 134]
]
named_native_audits = [
    {k: audits[price].get(k) for k in ["price", "bsu_index", "bsu_time", "decision", "reasons"]}
    for price in [79388.5, 79388.0, 79461.7, 79367.5]
    if price in audits
]
checks = {
    "all19_historical_manual_rows_inventoried": len(manual_rows) == 19,
    "15_source_group_mappings_selected": len(represented) == 15 and all(v in selected for v in represented.values()),
    "three_old_requirements_superseded_not_missing": set(superseded) == {"M02", "M11", "M17"},
    "single_uncovered_old_positive_area_is_M08": [r["id"] for r in manual_rows if r["current_status"] == "author_positive_area_missing_from_current_working_set"] == ["M08"],
    "M08_no_author_unique_BSU": next(r for r in manual if r["id"] == "M08")["required_origin_dates"] == [] and pair["preferred"]["author_explicitly_assigned_this_BSU"] is False,
    "M08_J132_positive_registry_not_superseded": journal[131]["action"] == "add_manual_level" and registry_by_id["LEVEL-J0132"]["superseded_by"] == [],
    "later_J231_explicit_preference_survives_v38": pair["status"] == "explicit" and pair["pairwise_label"] == 1 and pair["author_source_ids"] == ["J231"] and j231["price"] == 77847.6,
    "J133_J134_are_marker_only": all(r["scope"] == "bar_marker_only" for r in negative_markers),
    "old_M02_withdrawal_current": one_atr["selection_decision"]["working_selection"] is False,
    "old_M17_withdrawal_current": remove120["removed_price"] == 120321 and remove120["selection_label"] == 0,
    "M11_not_reinstated_by_latest_choice": choice["remove_current_author_price"] == 89828 and all(r["author_price"] != 90025 for r in preferences["author_manual_working_level_reviews"]),
    "M01_current_origin_and_strength_only": coverage_addendum["source_boundary"]["chosen_origin_confirmed"] == {"date_UTC": "2026-06-25", "wick": "L", "price": 58042.6} and next(r for r in manual_rows if r["id"] == "M01")["June30_used_as_current_confirmation"] is False and one_atr["selection_decision"]["stronger_neighbor"] == 58042.6,
    "M01_June30_no_new_role_inferred": coverage_addendum["source_boundary"]["June30_underreach_stated_by_author"] is True and coverage_addendum["source_boundary"]["June30_current_confirmation_verdict_inferred"] is False and coverage_addendum["source_boundary"]["June30_current_nonconfirmation_verdict_inferred"] is False,
    "M14_historical_confirmation_not_stopping_reaction": july_context["interpretation"]["July"]["July7_separate_stopped_pullback_explanation_rejected"] is True and july_context["interpretation"]["July"]["July7_historical_level_confirmation_revoked"] is False,
    "represented_manual_quotes_have_no_active_scoped_working_rejection": not any(r.get("working_selection") is False and r.get("price") in represented.values() for r in preferences["author_scoped_origin_selection_reviews"]),
    "saved_author_view_omits_M08": view["target_count"] == 18 and not any(r["price"] == 79423.95853741403 for r in view["targets"]),
    "saved_evaluator_has_no_M08_or_P79423_unary_contract": all(s not in json.dumps(evaluation) for s in ['"M08"', '"P79423_77847"']),
    "cited_source_file_hashes_match": all(source_integrity),
}
bind(Path(__file__).resolve())
report = {
    "schema": "all_historical_manual_groups_and_L08_coverage_audit_v1",
    "all_checks_passed": all(checks.values()), "checks": checks,
    "scope": "All19 preserved positive manual benchmark records,385-record correction registry,246-line direct feedback journal, currentv38 and saved source coverage/current selection. Linked primary manual reviews read. No full-market price/OHLC verification, new detector, selector replay, new labels or state changes.",
    "conclusion": "M08/L08 remains a source-supported positive working area missing from the current set. Passing currentv38 and covering its18 derived context targets does not cover this older requirement. This is an evaluation-coverage gap; it is not a new author decision or a mandatory exact April22 origin.",
    "historical_manual_rows": manual_rows,
    "manual_coverage_counts": {"historical": 19, "represented_source_groups": 15, "superseded_current_requirements": 3, "uncovered_author_positive_area": 1},
    "L08_sources": source_records, "primary_manual_review_records": primary_reviews,
    "current_v38_pair": {k: pair[k] for k in ["id", "status", "relation_scope", "author_source_ids", "interpretation", "strict_pairwise_training_eligible", "exact_origin_learning_eligible", "pairwise_label", "constraints"]},
    "pair_scope": {"reference_quote": pair["preferred"]["reference_price"], "observed_quote_is_not_author_assigned_unique_BSU": True, "required_exact_origin_or_exact_pixel_price_added": False},
    "J231": {"path": journal_path.relative_to(ROOT).as_posix(), "line": 231, "action": j231["action"], "price": j231["price"], "quote_field": "note", "exact_saved_note": j231["note"], "source_kind": "preserved_journal_field_not_verified_verbatim_chat"},
    "negative_marker_scope": negative_markers,
    "saved_native_diagnostics": {"reference79423_5_in_raw_audit": 79423.5 in audits, "reference79423_5_in_working": 79423.5 in selected, "named_contact_quotes": named_native_audits, "nearby_quotes_are_not_automatic_author_group_matches": True},
    "next_case": {"id": "M08_L08_author_area79423", "question_needed_now": False, "action": "Trace discovery and unresolved_chop/current quality of the already named Feb1/2,Apr22,May7,Aug30/31,Sep1 group using existing geometry and causal clocks. Preserve J133/Aug26 and J134/Feb3 negative contact links separately.", "no_new_question_about_acceptance_or_unique_BSU": True},
    "not_inferred": ["All19 current native lines are author-approved.", "Nearby native price automatically represents a manual area.", "April22 is the unique author-assigned BSU or exact79423.5 a mandatory unary price label.", "A marker-only negative withdraws the entire L08 area.", "Source-confirmed contacts can receive future/foreign/LP reaction credit without checking their own role and clock.", "Old90025/89828 decisions should be reopened."],
    "supersession_review": {"all19_rows_rechecked_against_current_v38": True, "current_target_withdrawals": ["M02", "M11", "M17"], "contact_scope_corrections": ["M01: June25 origin and Oct26 stronger-neighbor choice; June30 is not asserted as a current confirmation.", "M14: July7 historical line confirmation survives; independent pullback-stop attribution is explicitly rejected."], "other_mappings": "The remaining represented source groups do not match a current v38 scoped working rejection. This check is not a new unary approval of their exact technical quote.", "M08_priority_unchanged": True},
    "limitations": ["Source groups covered by existing mappings are not19 fresh exact-coordinate unary working approvals.", "The current benchmark and registry predate later direct supersessions; this report explicitly appliesM02/M11/M17 overrides and M01/M14 contact-scope qualifications without altering historical files.", "The bound M01 scope addendum has damaged Cyrillic in its source quote and corrected prose. This report uses its readable structured source_boundary and the separately bound Oct26 direct reply; it does not reconstruct or present the damaged text as a verbatim quote.", "No claim to have searched every prior git blob or inaccessible conversation. No price proximity threshold introduced."],
    "source_hashes": hashes,
}
(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"all_checks_passed": report["all_checks_passed"], "checks": len(checks), "sources": len(hashes), "failed": [k for k,v in checks.items() if not v], "sha256": sha(OUT / "report.json")}))
if not report["all_checks_passed"]:
    raise SystemExit(1)
