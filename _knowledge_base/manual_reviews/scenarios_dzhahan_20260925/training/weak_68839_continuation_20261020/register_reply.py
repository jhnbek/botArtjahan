"""Register the scoped working rejection; retain geometry and previous labels."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
BASE = T / "contact_density_review_20261020"
PARENT = T / "post_PN_continuation_20261020/source_preferences_v26.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def identity(market_path, rows, date, kind):
    found = [(i, b) for i, b in enumerate(rows) if b["open_time"].startswith(date)]
    assert len(found) == 1
    i, bar = found[0]
    return dict(
        source_path=rel(market_path), source_sha256=sha(market_path), json_pointer=f"/bars/{i}",
        open_time_ms=bar["open_time_ms"], bar_open_UTC=bar["open_time"],
        actual_close_time_ms=bar["open_time_ms"] + 86400000,
        OHLC={k: bar[k] for k in ("open", "high", "low", "close")},
        wick=kind, observed_wick_price=bar[kind], price_identity_exact=True), i


def main():
    archive = OUT / "source_checkpoint"
    archive.mkdir(exist_ok=True)
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md",
                 T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"):
        if not (archive / path.name).exists():
            shutil.copyfile(path, archive / path.name)
    for name in ("active_inputs_before.json", "runtime_before.json"):
        data = read(T / "december_reaction_resume_20261020" / name)
        assert all(sha(ROOT / p) == h for p, h in data.items())
        write(name, data)
    author = read(OUT / "author_reply.json")
    market_path = T / "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"
    bars = read(market_path)["bars"]
    origin, origin_index = identity(market_path, bars, "2026-02-08", "low")
    contact, contact_index = identity(market_path, bars, "2026-08-20", "low")
    price = author["interpretation"]["reviewed_price"]
    assert origin["observed_wick_price"] == price and origin_index == 474 and contact_index == 667
    parent = read(PARENT)
    prefs = deepcopy(parent)
    source_id = "A20261020_FEB8_68839_WEAK_CHOP_AUG20_CONTINUATION"
    prefs["sources"][source_id] = dict(
        path=rel(OUT / "author_reply.json"), sha256=sha(OUT / "author_reply.json"),
        source_type="direct_user_reply", verified_verbatim_chat=True)
    prefs["parent_binding"] = dict(path=rel(PARENT), sha256=sha(PARENT))
    prefs["version_note"] = (
        "v27: reviewed Low8Feb2026/68839 is weak and frequently chopped; "
        "Aug20 growth is uninterrupted continuation, not independent reaction strength.")
    label = dict(
        id=source_id, type="author_scoped_exact_origin_working_selection_only",
        status="author_weak_level_not_suitable_for_reviewed_strong_working_set",
        symbol="BTCUSDT", exchange="bybit", market="linear", interval="1d",
        price=price, bsu_date="2026-02-08", wick="L",
        existence=None, existence_supervised=False, foundation_existence_label=None,
        working_selection=False, selection_label=0,
        author_source_ids=[source_id], observed_origin_identity=origin,
        reason_codes=["weak_level", "frequent_chop", "later_growth_is_uninterrupted_continuation"],
        label_scope="Working selection and strength of the reviewed line; ordinary geometric contacts remain.",
        raw_candidate_deletion_authorized=False, runtime_price_blacklist_authorized=False,
        universal_all_context_price_rejection=False, no_new_numeric_threshold=True,
        exact_working_selection_evaluation_eligible=True,
        available_to_training_after_author_reply_only=True)
    prefs["author_scoped_origin_selection_reviews"].append(label)
    attribution = dict(
        id=source_id + "_REACTION", symbol="BTCUSDT", interval="1d",
        reviewed_level=dict(price=price, origin_date_UTC="2026-02-08"),
        contact_date_UTC="2026-08-20", contact_index_global=contact_index,
        contact_kind="L", source_id=source_id, observation=contact,
        author_assessment=dict(
            later_growth_is_not_sufficient_strength_at_reviewed_low=True,
            uninterrupted_continuation=True, independent_stopped_movement_explanation_rejected=True,
            frequent_chop=True, numeric_proximity_rule=None, new_continuation_threshold=None,
            blanket_low_to_long_veto=False, generic_arrival_sign_veto=False),
        runtime_manual_override_authorized=False,
        candidate_prices_or_dates_must_not_be_detector_conditions=True)
    prefs["author_directional_reaction_attribution_reviews"].append(attribution)
    allowed = {"sources", "parent_binding", "version_note",
               "author_scoped_origin_selection_reviews", "author_directional_reaction_attribution_reviews"}
    assert all(prefs[k] == v for k, v in parent.items() if k not in allowed)
    for name in ("author_scoped_origin_selection_reviews", "author_directional_reaction_attribution_reviews"):
        assert prefs[name][:-1] == parent[name]
    assert all(prefs["sources"][k] == v for k, v in parent["sources"].items())
    write("source_preferences_v27.json", prefs)
    questions = read(T / "december_reaction_resume_20261020/questions.json")
    assert len(questions["pending"]) == 1
    q = questions["pending"].pop()
    assert q["id"] == author["question_id"]
    q.update(
        status="answered_weak_frequent_chop_Aug20_continuation",
        answer=author["verbatim"], answer_source=rel(OUT / "author_reply.json"),
        answer_source_relative_to="repository_root", working_selection_expected=False)
    questions["resolved"].append(q)
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=0, new_questions_sent=0, new_questions_answered=1)
    write("questions.json", questions)
    checks = dict(
        previous_v26_fields_and_labels_preserved=True,
        exact_origin_bound_to_OHLC=origin["observed_wick_price"] == price,
        correction_only_adds_one_scoped_working_label=len(prefs["author_scoped_origin_selection_reviews"])
            == len(parent["author_scoped_origin_selection_reviews"]) + 1,
        no_existence_negative_or_manual_runtime_veto=label["existence"] is None
            and not label["runtime_price_blacklist_authorized"],
        Aug20_attribution_separate_from_geometric_contact=True,
        question_resolved=not questions["pending"])
    write("registration.json", dict(
        checks=checks, all_checks_passed=all(checks.values()),
        source_hashes={rel(p): sha(p) for p in (
            Path(__file__), PARENT, OUT / "author_reply.json", OUT / "source_preferences_v27.json",
            OUT / "questions.json", market_path)}))
    print(dict(preferences="v27", added_working_negative=price, previous_labels_preserved=True,
               pending_questions=0))


if __name__ == "__main__":
    main()
