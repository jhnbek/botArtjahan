"""Preserve the author correction without inventing a numeric continuation gate."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p/"knowledge_bot").is_dir())
BASE = T/"contact_density_review_20261020"
PARENT = T/"breakout_strength_attribution_20261020/may7_clarification/source_preferences_v25.json"


def read(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def write(name, value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    archive = OUT/"source_checkpoint"
    archive.mkdir(exist_ok=True)
    for p in [ROOT/"AGENTS.md",ROOT/"TRAINING_HANDOFF.md",T/"TRAINING_STATE.json",T/"NEXT_MODEL_TASKS.json"]:
        if not (archive/p.name).exists():
            shutil.copyfile(p,archive/p.name)
    active = read(T/"directional_reaction_resume_20261020/active_inputs_before.json")
    runtime = read(T/"directional_reaction_resume_20261020/runtime_before.json")
    assert all(sha(ROOT/p) == h for p,h in {**active,**runtime}.items())
    write("active_inputs_before.json",active)
    write("runtime_before.json",runtime)
    author = read(OUT/"author_reply.json")
    parent = read(PARENT)
    prefs = deepcopy(parent)
    source_id = "A20261020_POST_PN_ACCUMULATION_NOT_JULY7_STOP"
    prefs["sources"][source_id] = dict(path=rel(OUT/"author_reply.json"),
        sha256=sha(OUT/"author_reply.json"),source_type="direct_user_reply",
        verified_verbatim_chat=True)
    prefs["parent_binding"] = dict(path=rel(PARENT),sha256=sha(PARENT))
    prefs["version_note"] = "v26: author describes post-PN accumulation/continuation, rejects a separate July7 pullback-stop explanation."
    prefs["author_post_impulse_context_reviews"] = [
        dict(id=source_id+"_JULY",source_id=source_id,symbol="BTCUSDT",interval="1d",
             author_context=deepcopy(author["interpretation"]["July"]),
             observation_ending_date_UTC="2025-07-07",
             observation_end_is_review_cutoff_not_universal_duration=True,
             earliest_automatic_confirmation_not_claimed=True,
             runtime_manual_override_authorized=False),
        dict(id=source_id+"_MAY",source_id=source_id,symbol="BTCUSDT",interval="1d",
             author_context=deepcopy(author["interpretation"]["May"]),
             observation_ending_date_UTC="2025-05-07",
             earliest_automatic_confirmation_not_claimed=True,
             runtime_manual_override_authorized=False)]
    prefs["author_post_PN_continuation_rule_reviews"] = [
        dict(id=source_id+"_RULE",source_id=source_id,**deepcopy(author["interpretation"]["general_rule"]))]
    prefs["v26_extension"] = dict(
        author_source=rel(OUT/"author_reply.json"),
        rejected_assistant_hypothesis="July7 independently stopped a pullback",
        accepted_interpretation="Accumulation after July2 PN, July4 false breakout, absence of fall and continuation context.",
        May6_PN_must_be_observed_separately=True,
        direction_premise_not_automatic_strong_level=True,
        accumulation_after_PN_not_exception_for_accumulation_inside_PN=True,
        working_labels_and_existing_attributions_preserved=True)
    allowed = {"sources","parent_binding","version_note"}
    assert all(prefs[k] == value for k,value in parent.items() if k not in allowed)
    write("source_preferences_v26.json",prefs)
    questions = read(T/"directional_reaction_resume_20261020/questions.json")
    assert len(questions["pending"]) == 1
    q = questions["pending"].pop()
    assert q["id"] == "BTC_May7_vs_July7_independent_pullback_role"
    q.update(status="answered_July_post_PN_accumulation_not_independent_stop",
        answer=author["verbatim"],answer_source=rel(OUT/"author_reply.json"),
        answer_source_relative_to="repository_root",
        proposed_July7_stopped_pullback_hypothesis_confirmed=False,
        prior_level_decisions_changed=False)
    questions["resolved"].append(q)
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=0,new_questions_sent=0,new_questions_answered=1)
    write("questions.json",questions)
    print(dict(preferences="v26",previous_labels_preserved=True,pending_questions=0))


if __name__ == "__main__":
    main()
