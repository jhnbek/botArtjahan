"""Read-only audit of source decisions; writes only this source_review directory."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
T = "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/"
M = "_knowledge_base/manual_reviews/"
J = "_knowledge_base/user_level_feedback.jsonl"
RAW = T + "full_knowledge_audit_20261007/levels/current_recalculation/snapshot.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


sources = {}


def binding(path):
    sources[path] = sha((ROOT / path).read_bytes())
    return {"path": path, "sha256": sources[path]}


def at(path, pointer, authority):
    value = read(path)
    for part in pointer.strip("/").split("/") if pointer else []:
        value = value[int(part)] if isinstance(value, list) else value[part]
    return {**binding(path), "json_pointer": pointer or "/", "authority": authority,
            "record": value}


def journal(line):
    text = (ROOT / J).read_text(encoding="utf-8-sig").splitlines()[line - 1]
    row = json.loads(text)
    keep = ["recorded_at", "action", "price", "bsu", "review_mode", "scope", "note",
            "comment", "reason_codes", "reason_labels", "bar_open_time_ms",
            "human_explanation", "human_confirmation_bars", "review_case_id"]
    return {**binding(J), "line": line, "raw_line_utf8_sha256": sha(text.encode("utf-8")),
            "authority": "saved chart action and author-provided reason fields; robot geometry is not an author rule",
            "selected_original_fields": {k: row[k] for k in keep if k in row}}


raw = read(RAW)
raw_binding = binding(RAW)
bars = raw["bars"]


def identity(date, kind, price):
    hits = [(i, b) for i, b in enumerate(bars) if b["open_time"][:10] == date]
    assert len(hits) == 1, (date, len(hits))
    i, b = hits[0]
    assert b["high" if kind == "H" else "low"] == price, (date, kind, price, b)
    return {**raw_binding, "json_pointer": f"/bars/{i}", "date_UTC": date,
            "global_index": i, "kind": kind, "price": price,
            "raw_bar": b, "raw_bar_canonical_sha256": sha(canonical(b)),
            "actual_D1_close_time_ms": b["open_time_ms"] + 86_400_000}


author = "preserved structured author review; not a reconstructed verbatim message"
direct = "preserved direct author message; engineering interpretation fields remain separate"
positive = {
    "id": "June5_59081_limit_exists_but_weaker",
    "origin": identity("2026-06-05", "L", 59081.4),
    "confirmation": identity("2026-06-24", "L", 59065.8),
    "source_records": [
        at(M + "channel_review_20260922/review.json", "/cases/2", author),
        at(M + "strong_levels_review_20260923/review.json", "/levels/1", author),
        at(M + "user_corrections_20260924/review.json", "/levels/1", author),
        at(M + "spacing_and_rejections_20260924/review.json", "/levels/1", author),
        journal(115),
    ],
    "author_fact": "June5 stopped the strong decline from June1; June24 is its ordinary limit confirmation.59081.4 remains a useful weaker limit;58042.6 is the stronger final-turn/working neighbor.",
    "scope": {"limit_existence": "positive", "working_preference_against_58042_6": "disfavored",
              "final_inflection_after_June30": "negative", "earlier_inflection": "not rejected by this source"},
    "measured_piercing_percent": (59081.4 - 59065.8) / 59081.4 * 100,
    "interpretation": "Foreign crossing does not automatically erase independently established own-price support. The exact scope of a general detector is engineering work, not a newly quoted universal author exception.",
    "causality": "Second contact is not known before June24 closes,2026-06-25T00:00:00Z. The ordinary departure witness and any other dependencies require their own closed-time proof.",
}

controls = [
    {"id": "June6_is_not_a_limit_confirmation", "identity": identity("2026-06-06", "L", 59428.7),
     "sources": [journal(117)], "expected": "Do not count as confirmation of59081.4.",
     "scope": "bar_marker_only; source explicitly says too far, not a limit bar; no rejection of June5 foundation"},
    {"id": "March29_64935_LP_channel", "identity": identity("2026-03-29", "L", 64935.7),
     "sources": [journal(91), at(M + "channel_review_20260922/review.json", "/cases/0", author)],
     "expected": "No rescue as a strong independent turn/working line from a foreign-chop override.",
     "scope": "Exact March29 inflection/LP-tail rejection; not a global64935 price blacklist or proof no other type can ever exist."},
    {"id": "Dec9_94550_local_channel", "identity": identity("2025-12-09", "H", 94550.0),
     "sources": [journal(93), journal(94), journal(95), at(M + "channel_review_20260922/review.json", "/cases/4", author)],
     "expected": "Preserve final exact-origin rejection; a restore between two hides is not the last author decision.",
     "scope": "Inflection/working rejection: very local channel wave without substantial incoming long. Geometric contact or independent other type is a separate question."},
    {"id": "June16_108955_weak_start", "identity": identity("2025-06-16", "H", 108955.5),
     "sources": [journal(50), at(T + "author_reaction_priority_20261016/author_instruction.json", "", direct)],
     "expected": "Do not displace August29/107432.6; two coincident bars/later mirror do not supply the missing strong own beginning.",
     "scope": "Exact-origin inflection rejection plus later comparative working selection; not a ban on all two-contact limit/mirror structures."},
    {"id": "July28_119844_local_chop_boundary", "identity": identity("2025-07-28", "H", 119844.9),
     "sources": [journal(47), at(T + "origin_channel_role_20261015/author_instruction.json", "", direct),
                 at(T + "local_chop_neighbor_20261015/author_followup.json", "", direct)],
     "expected": "Remain excluded beside July10/117896.7 even if independent local limit geometry exists.",
     "scope": "Author explicitly recognizes a local chop boundary but rejects the working choice. Departure afterJuly30 belongs to largerJuly10 context;3ATR alone does not establish independent strength."},
    {"id": "Aug22_117374_countertrend_impulse", "identity": identity("2025-08-22", "H", 117374.5),
     "sources": [at(T + "countertrend_origin_20261014/author_instruction.json", "", direct)],
     "expected": "Do not assign main-movement-stop/turn solely from the short upward impulse inside an earlier decline; preserve strongerJuly10 choice.",
     "scope": "Movement role and reviewed working comparison; not an unlimited prohibition of all pullback/PN/limit origins."},
    {"id": "Aug23_116998_ordinary_channel_bar", "identity": identity("2025-08-23", "H", 116998.0),
     "sources": [at(T + "prior_wick_stop_20261014/author_instruction.json", "", direct)],
     "expected": "Do not manufacture own stop from prior close progression; previousHigh117374.5 already exceeded this bar.",
     "scope": "Exact rejected ordinary noise origin. Lower high alone is not a universal rejection of independently established other foundations."},
    {"id": "Apr8_76200_weaker_working_neighbor", "identity": identity("2025-04-08", "L", 76200.9),
     "sources": [journal(230), at(T + "author_97963_roles_20261015/author_neighbor_reaffirmation.json", "", direct)],
     "expected": "Remain absent from the working set beside74900; compare actual final selection, not only existence or score.",
     "scope": "Explicit comparative selection. Historical existence is not negated and does not authorize keeping both neighbors."},
    {"id": "Feb6_PN_LP_wick_not_new_origin", "identity": identity("2026-02-06", "L", 59888.0),
     "sources": [at(M + "anchor_size_review_20260925/review.json", "/examples/0", author),
                 at(M + "anchor_size_review_20260925/review.json", "/principles/2", author),
                 at(M + "anchor_size_review_20260925/review.json", "/principles/3", author)],
     "expected": "Keep LP-origin veto even if bar is PN and a later wick coincides.",
     "scope": "Saved explanation identifiesFeb6 as LP ofFeb5; no numerical PN threshold from this historical review is current."},
]

context_bars = [identity("2026-06-25", "L", 58042.6), identity("2025-07-10", "H", 117896.7),
                identity("2025-08-29", "L", 107432.6), identity("2026-03-16", "H", 74900.0),
                identity("2025-08-13", "H", 123742.2)]
for date in ["2026-06-28", "2026-06-29", "2026-06-30", "2026-07-01"]:
    b = next(b for b in bars if b["open_time"][:10] == date)
    context_bars.append(identity(date, "L", b["low"]))

primary = []


def primary_context(rel, start, end, supported, limit):
    path = "knowledge/catalog/lectures/" + rel
    lines = (ROOT / path).read_text(encoding="utf-8-sig").splitlines()
    primary.append({**binding(path), "lines": [start, end],
                    "exact_context": "\n".join(lines[start-1:end]),
                    "supported_meaning": supported, "scope_limit": limit})


primary_context("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md",99,159,
                "Held repeated contacts at their own price are different from uncontrolled crossings; a limit has at least two contacts.",
                "No claim that any two bars establish a strong working level. The5m trade-readiness example is not a newly authorized D1 entry rule.")
primary_context("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0001.md",355,405,
                "Limit is not known before its second contact; both PN edges are potential foundations. Original bar is distinct from a later false-breakout tail.",
                "PN class alone does not waive LP-origin guard or guarantee selection; PN+strong-move restrictions are this experiment's engineering subset.")
primary_context("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777/source_unit-0002.md",35,73,
                "Lecture discusses a later confirmed LP-tail exception, conditional on a subsequent independent same-price touch.",
                "Historical lecture exception is not permission to reintroduce LP origins here. Later preserved author principles forbid LP-derived origins/confirmation/positive strength; this experiment preserves the strict guard.")
primary_context("06ca3887841f9e2265955874739ec0eb31b333e5984d93298a019b65f5fba6ce/source_unit-0001.md",455,527,
                "Choose historical foundation first, inspect later confirmation separately; a later observation does not move the origin.",
                "Positive LP wording in this historical lecture is superseded by later author review. No universal foreign-chop waiver or numeric recovery threshold is stated.")
primary_context("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md",645,679,
                "Use the original stopping bar, not the subsequent LP wick; failure of subsequent close and actual reversal are distinct observations.",
                "This passage does not turn every short countertrend pulse into a significant inflection or give a fixed ATR/window threshold.")
primary_context("21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290/source_unit-0002.md",337,370,
                "A weak local level between stronger boundaries can exist while being a poor strong-level working choice.",
                "Do not infer nonexistence from selection refusal; do not reject all channel boundaries.")

general_sources = [
    at(T + "level_chop_context_20261014/author_instruction.json", "", direct),
    at(T + "foreign_contact_scope_20261014/author_instruction.json", "/exact_user_answer", direct),
    at(T + "foreign_contact_scope_20261014/author_instruction.json", "/identity", "explicit question binding, not verbatim author price/date"),
    at(T + "foreign_contact_scope_20261014/author_instruction.json", "/not_author_confirmed", "saved scope interpretation"),
    at(T + "daily_author_atr_20261008/author_instruction.json", "/piercing_author_quote", direct),
    at(T + "daily_author_atr_20261008/author_instruction.json", "/exact_boundary_author_reply", direct),
    at(M + "anchor_size_review_20260925/review.json", "/examples/8", author),
    at(M + "user_corrections_20260924/review.json", "/levels/9", author),
    journal(145),
]

history = []
for path in [J, M + "channel_review_20260922/review.json", M + "anchor_size_review_20260925/review.json"]:
    commits = subprocess.check_output(["git", "log", "--format=%H", "--", path], cwd=ROOT, text=True).splitlines()
    for commit in commits:
        data = subprocess.check_output(["git", "show", commit + ":" + path], cwd=ROOT)
        record = {"path": path, "commit": commit, "sha256": sha(data),
                  "same_as_working_file": sha(data) == binding(path)["sha256"]}
        if path == J:
            rows = [json.loads(s) for s in data.decode("utf-8-sig").splitlines()]
            record["relevant_actions"] = [{"line": i + 1, **{k: r[k] for k in
                ["recorded_at", "action", "price", "bsu", "review_mode", "scope", "note", "comment"] if k in r}}
                for i, r in enumerate(rows) if r.get("price") in {59081.4,64935.7,94550,108955.5,119844.9,76200.9}]
        history.append(record)

# Bind earlier diagnostics without treating their measured fields as fresh author statements.
for path in [T + "own_limit_scope_20261016/source_checkpoint/AGENTS.md", T + "remaining_roles_resume_20261016/README.md",
             T + "remaining_roles_resume_20261016/june_review/review.json",
             T + "level_foundation_roles_20261014/foundation_source_contract.json",
             T + "level_chop_context_20261014/author_followup.json",
             T + "author_reaction_priority_20261016/source_preferences_v13.json"]:
    binding(path)

report = {
    "schema": "own_limit_scope_independent_author_controls_v1",
    "recorded_UTC": datetime.now(timezone.utc).isoformat(),
    "scope": "Independent focused author/source audit. No algorithm, active state, preferences, model or historical-source edits. Write destination is only own_limit_scope_20261016/source_review.",
    "finding": "The author supports59081.4 as an existing weaker own limit confirmed June24; foreign-chop veto scope is an engineering recovery problem. Positive existence does not imply working selection, inflection, or blanket admission of LP/chop tails.",
    "positive_case": positive,
    "negative_and_scope_controls": controls,
    "context_bar_identities": context_bars,
    "primary_KB": primary,
    "preserved_author_scope_sources": general_sources,
    "history_check": history,
    "source_integrity_note": "level_chop_context_20261014/author_followup.json/verbatim contains question marks in the saved file; it is not recoverable verbatim here. Its English scope is a saved summary. The preceding intact author_instruction.json directly supplies theJune28–July1 distinction; current AGENTS records extension toLP1 andLP2. No re-asked question or fabricated quote.",
    "engineering_review": {
        "reviewed_path": T + "own_limit_scope_20261016/candidate/engine/independent_limit_foundation.py",
        "read_only_observation": "Current adjunct uses PN origin, pre-existing strong-move gate, ordinary held departure, later held same-side close-wick contact, singleton known foreign chop with close beyond that foreign line; LP1/2 and ownerless/explicit constraints remain vetoes.",
        "interpretation_not_author_fact": "These conjunctive gates are a conservative research subset. Neither PN nor a fixed reaction/window threshold is a universal author requirement for all limit levels.",
        "required_preservation": ["Keep foreign events and historical PN graph even when an own-price consumer receives scoped evidence.",
             "Do not revive an own-price LP/chop wick as a confirmation or enlarge0.03%.",
             "June6 remains too far; June28–July1 own-line chop remains chop, notLP2.",
             "Use full closed-prefix graph recomputation to check temporal availability; saved future graph filtering alone is not a proof.",
             "Unknown added candidates remain unknown. Any changed working line needs full selection/author-pair audit.",
             "Preserve existing accepted74900/117896.7/107432.6/58042.6 and rejection of weaker76200.9/119844.9 independently of existence admission."],
        "not_certified": "This source review is not a proof of detector quality, earliest availability, profitability, or successful full replay. Those are independent implementation/replay checks."
    },
    "identity_convention": "Source SHA hashes original file bytes. Raw bar SHA hashes the complete original /bars/i record using UTF8 json.dumps(ensure_ascii=False,sort_keys=True,separators=(',',':')). The source close_time_ms equals opening time in this snapshot; actualD1close=open_time_ms+86400000 is stored separately without rewriting raw bars. Review-local indices are not used for raw identity.",
    "source_sha256": sources,
    "no_new_author_question_required": True,
}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "source_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"positive": positive["origin"]["json_pointer"], "controls": len(controls),
                  "sources": len(sources), "historical_versions": len(history), "output": str(OUT / "source_review.json")}, ensure_ascii=False))
