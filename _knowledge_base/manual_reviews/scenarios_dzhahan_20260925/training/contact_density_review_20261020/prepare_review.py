"""Bind the new author decision to OHLC without inventing spacing or density rules."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = OUT.parents[4]
DAY = 86400000


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(name, data):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    for path in [ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md", T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"]:
        target = OUT / "source_checkpoint" / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(path, target)
    runtime = read(T / "strength_resume_20261020/runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items())
    write("runtime_before.json", runtime)
    author = read(OUT / "author_reply.json")
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    bars = read(market_path)["bars"]
    by_date = {b["open_time"][:10]: (i, b) for i, b in enumerate(bars)}
    parent_path = T / "revoke_btc_spacing_20261020/source_preferences_v19.json"
    parent = read(parent_path)
    # Preserve the saved hand-drawn line independently of its rounded display.
    manual_price = parent["author_working_selection_reviews"][0]["author_preferred_comparison"]["manual_line_price"]

    def observed(date, wick, line):
        i, bar = by_date[date]
        return dict(date_UTC=date, global_index=i, source_path=rel(market_path),
                    source_sha256=sha(market_path), json_pointer=f"/bars/{i}",
                    OHLC={k: bar[k] for k in ["open", "high", "low", "close"]},
                    open_time_ms=bar["open_time_ms"], actual_close_time_ms=bar["open_time_ms"] + DAY,
                    reference_price=line, compared_wick=wick, wick_price=bar[wick],
                    signed_distance_percent=100 * (bar[wick] - line) / line,
                    exact_touch=bar[wick] == line)

    dense_dates = author["resolved"]["85211"]["author_confirmation_dates_UTC"]
    dense = [observed(date, wick, manual_price) for date, wick in
             zip(dense_dates, ["high", "low", "high", "high"])]
    sparse_dates = author["resolved"]["86099"]["compared_contact_dates_UTC"]
    sparse = [observed(date, wick, 86099.0) for date, wick in zip(sparse_dates, ["high", "low"])]

    def chronology(rows):
        times = [r["open_time_ms"] for r in rows]
        gaps = [(right - left) // DAY for left, right in zip(times, times[1:])]
        return dict(reviewed_contacts=len(rows), span_days=(times[-1] - times[0]) // DAY,
                    successive_gaps_days=gaps, mean_gap_days=sum(gaps) / len(gaps),
                    available_after_UTC=datetime.fromtimestamp(
                        rows[-1]["actual_close_time_ms"] / 1000, timezone.utc).isoformat(),
                    enumeration_is_exhaustive_detector_scan=False)

    geometry = dict(
        schema="author_confirmed_contacts_observed_geometry_v1",
        market_source=dict(path=rel(market_path), sha256=sha(market_path), closed_bars=len(bars)),
        sparse86099=dict(contacts=sparse, chronology=chronology(sparse)),
        dense85211=dict(author_display_price=85211.0, saved_manual_price=manual_price,
                       contacts=dense, chronology=chronology(dense),
                       author_confirmed=True, all_contacts_are_exact=False,
                       universal_touch_tolerance_inferred=False,
                       pre_working_window_dates=[r["date_UTC"] for r in dense if r["global_index"] < 152],
                       history_before_working_window_must_not_be_dropped=True),
        neighbor100688=dict(
            reviewed_price=100688.0,
            lower_price=97963.2, upper_price=104203.9,
            lower_gap_percent=100 * (100688.0 - 97963.2) / 97963.2,
            upper_gap_percent=100 * (104203.9 - 100688.0) / 100688.0,
            denominator="lower_price_of_each_pair", decision=None,
            numerical_minimum_rule=None),
        note="Author-accepted historical witnesses remain distinct from exact machine touches and generic LP/luft classification. No OHLC replacement, BSU reassignment, or tolerance expansion.",
        source_hashes={rel(p): sha(p) for p in [market_path, parent_path, OUT / "author_reply.json", Path(__file__)]},
    )
    assert geometry["sparse86099"]["chronology"]["span_days"] == 233
    assert geometry["dense85211"]["chronology"]["span_days"] == 49
    assert geometry["dense85211"]["chronology"]["successive_gaps_days"] == [8, 8, 33]
    write("market_audit.json", geometry)

    pref = deepcopy(parent)
    source_id = "A20261020_CONTACT_DENSITY_AND_NEIGHBORS"
    pref["sources"][source_id] = dict(path=rel(OUT / "author_reply.json"), sha256=sha(OUT / "author_reply.json"),
                                     source_type="direct_user_reply", verified_verbatim_chat=True)
    origin = sparse[0]
    pref["author_sparse_contact_selection_reviews"] = [dict(
        id="A20261020_APR13_SPARSE_MIRROR_NOT_WORKING", symbol="BTCUSDT", interval="1d",
        price=86099.0, bsu_date="2025-04-13", wick="H",
        existence=None, working_selection=False, selection_label=0,
        foundation_existence_label=None, author_source_ids=[source_id],
        observed_origin_identity=origin,
        label_scope="Reviewed Apr13 line rejected for working strength; existence and all future contexts are not relabelled.",
        reason_codes=author["resolved"]["86099"]["reason_codes"],
        compared_manual_price=manual_price,
        exact_BSU_for_preferred_manual_line_assigned=False,
        exact_pairwise_training_eligible=False,
        runtime_price_blacklist_authorized=False,
        universal_two_contact_ban=False,
        universal_maximum_contact_interval=None,
    )]
    pref["author_contact_density_reviews"] = [dict(
        id="A20261020_85211_DENSE_VS_86099_SPARSE",
        author_source_ids=[source_id],
        preferred_manual_price=manual_price,
        preferred_display_price=85211.0,
        disfavored_price=86099.0, disfavored_bsu_date="2025-04-13",
        preferred_confirmations=dense_dates,
        disfavored_reviewed_contacts=sparse_dates,
        semantic_preference="More repeated confirmations in a shorter period are stronger than the reviewed two distant possible coincidences.",
        scope="Author comparative strength example, not a universal min-count or max-age filter.",
        replaces_previous_confirmation_dates=False,
        new_numeric_threshold=None,
        machine_feature_availability_not_backdated=True,
    )]
    pref["author_neighbor_caveat_reviews"] = [dict(
        id="A20261020_100688_BOTH_NEIGHBORS", author_source_ids=[source_id],
        price=100688.0, neighbor_prices=[97963.2, 104203.9],
        working_selection=None, existence=None, numerical_minimum_rule=None,
        status="explicit_neighborhood_concern_final_selection_clarification_pending",
    )]
    pref["parent_binding"] = dict(path=rel(parent_path), sha256=sha(parent_path))
    pref["version_note"] = "v20 adds the explicit Apr13 rejection, earlier85211 confirmations and the100688 neighbor concern; v19 spacing revocation remains."
    pref["v20_extension"] = dict(source=rel(OUT / "author_reply.json"),
                                 market_audit=rel(OUT / "market_audit.json"),
                                 old_labels_preserved=True, new_binary_working_targets=1,
                                 no_new_numeric_rule=True)
    assert not pref["author_asset_spacing_rules"]
    assert all(pref[k] == value for k, value in parent.items() if k not in ["sources", "parent_binding", "version_note"])
    assert all(pref["sources"][k] == value for k, value in parent["sources"].items())
    write("source_preferences_v20.json", pref)

    questions = read(T / "strength_resume_20261020/questions.json")
    old_pending = questions.pop("pending")
    for row in old_pending:
        row = deepcopy(row)
        row.update(answer_source=rel(OUT / "author_reply.json"), answer_source_relative_to="repository_root")
        if row["id"] == "BTC_86099_April13_origin_quality":
            row.update(status="answered_not_working_sparse_contacts",
                       answer=author["verbatim"].split("\n\n")[0],
                       working_selection=False, author_label_changed=True)
        else:
            row.update(status="answered_neighbor_context_followup_selection_pending",
                       answer=author["verbatim"].split("\n\n")[1],
                       final_working_decision=None, original_reply_attribution_explicitly_resolved=False)
        questions["resolved"].append(row)
    questions["pending"] = [dict(
        id="BTC_100688_neighbor_working_decision",
        status="asked_awaiting_author_reply",
        price=100688.0, neighbor_prices=[97963.2, 104203.9],
        question="По BTC 100 688: расстояние до 97 963,2 — около 2,78%, до 104 203,9 — около 3,49%. Правильно ли, что 100 688 исключаем из рабочего набора из-за этих соседей, или пока сохраняем с замечанием о близости?",
        options=["Исключаем 100 688", "Пока сохраняем"],
        answer=None, independent_work_can_continue=True)]
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     previous_question_snapshot=rel(T / "strength_resume_20261020/questions.json"),
                     new_questions_sent=1, new_questions_answered=0,
                     earlier_pending_items_addressed=2, current_pending_count=1)
    write("questions.json", questions)
    print(json.dumps(dict(preferences_saved="v20", contacts=[233, 49], pending=1), ensure_ascii=False))


if __name__ == "__main__":
    main()
