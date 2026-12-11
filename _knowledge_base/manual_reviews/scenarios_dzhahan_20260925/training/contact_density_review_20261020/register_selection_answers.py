"""Register both new selection-only answers in the existing evaluator schema."""
from copy import deepcopy
from datetime import datetime, timezone
from prepare_review import OUT, T, ROOT, DAY, read, sha, rel, write


def main():
    parent_path = OUT / "source_preferences_v20.json"
    parent = read(parent_path)
    pref = deepcopy(parent)
    reply = read(OUT / "author_100688_exclusion.json")
    new_source_id = "A20261020_100688_CONTEXTUAL_EXCLUSION"
    pref["sources"][new_source_id] = dict(
        path=rel(OUT / "author_100688_exclusion.json"),
        sha256=sha(OUT / "author_100688_exclusion.json"),
        source_type="direct_user_reply", verified_verbatim_chat=True)
    market_path = ROOT / pref["market_source"]["path"]
    bars = read(market_path)["bars"]

    def selection_label(identifier, price, date, field, source_id, reason):
        i, b = next((i, b) for i, b in enumerate(bars) if b["open_time"][:10] == date)
        assert b[field] == price
        identity = dict(
            source_path=rel(market_path), source_sha256=sha(market_path),
            json_pointer=f"/bars/{i}", open_time_ms=b["open_time_ms"],
            bar_open_UTC=b["open_time"], actual_close_time_ms=b["open_time_ms"] + DAY,
            OHLC={k: b[k] for k in ["open", "high", "low", "close"]},
            wick=field, observed_wick_price=price, price_identity_exact=True)
        return dict(
            id=identifier, type="author_scoped_exact_origin_working_selection_only",
            status="explicit_author_working_rejection",
            symbol="BTCUSDT", exchange="bybit", market="linear", interval="1d",
            price=price, bsu_date=date, wick="H" if field == "high" else "L",
            existence=None, existence_supervised=False, foundation_existence_label=None,
            working_selection=False, selection_label=0,
            author_source_ids=[source_id], observed_origin_identity=identity,
            reason=reason, raw_candidate_deletion_authorized=False,
            runtime_price_blacklist_authorized=False, universal_all_context_price_rejection=False,
            no_new_numeric_threshold=True,
            available_to_training_after_author_reply_only=True)

    pref["author_scoped_origin_selection_reviews"] += [
        selection_label("A20261020_APR13_SPARSE_MIRROR_NOT_WORKING",
                        86099.0, "2025-04-13", "high", "A20261020_CONTACT_DENSITY_AND_NEIGHBORS",
                        "Two distant reviewed contacts are weaker than the repeated85211 confirmations."),
        selection_label("A20261020_100688_CONTEXTUAL_EXCLUSION",
                        100688.0, "2025-05-12", "low", new_source_id,
                        "Author explicitly excludes the line near97963.2 and104203.9."),
    ]
    pref["author_neighbor_caveat_resolution_reviews"] = [dict(
        supersedes_pending_review_id="A20261020_100688_BOTH_NEIGHBORS",
        source_id=new_source_id, price=100688.0, working_selection=False,
        history_retained=True, numeric_spacing_threshold=None)]
    pref["parent_binding"] = dict(path=rel(parent_path), sha256=sha(parent_path))
    pref["version_note"] = "v21 resolves100688 as a contextual working exclusion and makes both new selection-only labels consumable by the existing v16 evaluator."
    pref["v21_extension"] = dict(
        source=rel(OUT / "author_100688_exclusion.json"),
        changes=["100688_working_rejection", "86099_selection_only_evaluator_binding"],
        prior_labels_preserved=True, new_existence_labels=0,
        minimum_spacing_still_revoked=True)
    for k, v in parent.items():
        if k not in ["sources", "parent_binding", "version_note", "author_scoped_origin_selection_reviews"]:
            assert pref[k] == v
    assert pref["author_scoped_origin_selection_reviews"][:-2] == parent["author_scoped_origin_selection_reviews"]
    assert all(pref["sources"][k] == v for k, v in parent["sources"].items())
    assert not pref["author_asset_spacing_rules"]
    write("source_preferences_v21.json", pref)
    questions = read(OUT / "questions.json")
    assert len(questions["pending"]) == 1
    row = questions["pending"].pop()
    row.update(status="answered_exclude_in_reviewed_neighborhood",
               answer=reply["verbatim_answer"],
               answer_source=rel(OUT / "author_100688_exclusion.json"),
               answer_source_relative_to="repository_root",
               working_selection=False)
    questions["resolved"].append(row)
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=0, new_questions_answered=1)
    write("questions.json", questions)
    print({"preferences": "v21", "new_selection_only_labels": 2, "pending": 0})


if __name__ == "__main__":
    main()
