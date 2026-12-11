"""Preserve the author correction and bind its exact reviewed D1 origin."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "weak_68839_continuation_20261020"
PREVIOUS = T / "remaining_strength_review_20261020"
PARENT = BASE / "source_preferences_v27.json"
PREFS = OUT / "source_preferences_v28.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md",
                 T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"):
        target = OUT / "source_checkpoint" / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert target.read_bytes() == path.read_bytes(), path
        else:
            target.write_bytes(path.read_bytes())
    for name in ("active_inputs_before.json", "runtime_before.json"):
        data = read(PREVIOUS / name)
        assert all(sha(ROOT / p) == h for p, h in data.items())
        write(OUT / name, data)
    author = read(OUT / "author_reply.json")
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    bars = read(market_path)["bars"]
    matches = [(i, b) for i, b in enumerate(bars) if b["open_time"].startswith("2026-09-20")]
    assert len(matches) == 1
    index, bar = matches[0]
    price = author["interpretation"]["reviewed_price"]
    assert bar["low"] == price and index == 698
    identity = dict(source_path=rel(market_path), source_sha256=sha(market_path),
        json_pointer=f"/bars/{index}", open_time_ms=bar["open_time_ms"],
        bar_open_UTC=bar["open_time"], actual_close_time_ms=bar["open_time_ms"] + 86400000,
        OHLC={k: bar[k] for k in ("open", "high", "low", "close")},
        wick="low", observed_wick_price=price, price_identity_exact=True)
    parent = read(PARENT)
    prefs = deepcopy(parent)
    source_id = "A20261021_SEP20_80092_NOT_INDEPENDENT_81787_BREAKOUT"
    prefs["sources"][source_id] = dict(path=rel(OUT / "author_reply.json"),
        sha256=sha(OUT / "author_reply.json"), source_kind="direct_user_reply",
        json_pointer="/verbatim", quote=author["verbatim"], verified_verbatim_chat=True)
    prefs["parent_binding"] = dict(path=rel(PARENT), sha256=sha(PARENT))
    prefs["version_note"] = "v28: Sep20/80092.3 is not an independent author working level; Sep21 growth belongs to breakout at81787 after PN/noLPresponse/near-retest-throughLP."
    label = dict(id=source_id, type="author_scoped_exact_origin_working_selection_only",
        status="author_rejects_independent_origin_and_working_line",
        symbol="BTCUSDT", exchange="bybit", market="linear", interval="1d",
        price=price, bsu_date="2026-09-20", wick="L", existence=None,
        existence_supervised=False, foundation_existence_label=None,
        independent_author_level_origin=False, working_selection=False, selection_label=0,
        author_source_ids=[source_id], observed_origin_identity=identity,
        reason_codes=["later_growth_belongs_to_breakout_at_other_established_level",
            "no_expected_pullback_after_PN", "no_good_reaction_to_LP", "near_retest_through_LP"],
        label_scope="Reject this reviewed independent origin/working level; raw geometric candidate existence is a different engineering quantity, not supervised here.",
        raw_candidate_deletion_authorized=False, runtime_price_blacklist_authorized=False,
        universal_all_context_price_rejection=False, no_new_numeric_threshold=True,
        exact_working_selection_evaluation_eligible=True,
        available_to_training_after_author_reply_only=True)
    prefs["author_scoped_origin_selection_reviews"].append(label)
    prefs["author_directional_reaction_attribution_reviews"].append(dict(
        id=source_id + "_ATTRIBUTION", source_id=source_id,
        reviewed_origin=identity, reviewed_price=price,
        independent_author_level_origin=False,
        claimed_reaction_date_UTC="2026-09-21", author_named_breakout_level=81787.0,
        author_context=deepcopy(author["interpretation"]["author_context"]),
        geometry_and_PN_computation_are_separate_verification=True,
        context_annotation_is_not_a_numeric_detector=True,
        candidate_prices_or_dates_must_not_be_detector_conditions=True,
        no_universal_foreign_LP_veto=True))
    allowed = {"sources", "parent_binding", "version_note", "author_scoped_origin_selection_reviews",
               "author_directional_reaction_attribution_reviews"}
    assert all(prefs[k] == v for k, v in parent.items() if k not in allowed)
    assert all(prefs["sources"][k] == v for k, v in parent["sources"].items())
    for key in ("author_scoped_origin_selection_reviews", "author_directional_reaction_attribution_reviews"):
        assert prefs[key][:-1] == parent[key]
    write(PREFS, prefs)
    questions = read(PREVIOUS / "questions.json")
    assert len(questions["pending"]) == 1
    q = questions["pending"].pop()
    assert q["id"] == author["question_id"]
    q.update(status="answered_not_independent_81787_breakout", author_label="working_negative",
        answer=author["verbatim"], answer_source=rel(OUT / "author_reply.json"),
        independent_author_level_origin=False, working_selection_expected=False)
    questions["resolved"].append(q)
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(), current_pending_count=0)
    write(OUT / "questions.json", questions)
    checks = dict(previous_v27_labels_preserved=True, exact_reviewed_origin_bound_to_OHLC=True,
        source_verbatim_preserved=True, one_working_negative_added=True,
        independent_origin_rejection_not_lost=label["independent_author_level_origin"] is False,
        no_manual_runtime_filter_or_raw_geometric_deletion=True, pending_question_resolved=True)
    write(OUT / "registration.json", dict(checks=checks, all_checks_passed=all(checks.values()),
        source_hashes={rel(p): sha(p) for p in (Path(__file__), PARENT, PREFS,
            OUT / "author_reply.json", OUT / "questions.json", market_path)}))
    print(json.dumps(dict(preferences="v28", reviewed_price=price, origin_index=index,
                         added_working_negative=True, pending_questions=0)))


if __name__ == "__main__":
    main()
