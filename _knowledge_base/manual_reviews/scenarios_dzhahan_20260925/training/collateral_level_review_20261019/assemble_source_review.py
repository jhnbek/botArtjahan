"""Assemble the manually assessed source audit; read-only outside this folder."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").exists())
T = OUT.parent

def rel(p):
    return p.relative_to(ROOT).as_posix()

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

scan = read(OUT / "source_scan.json")
journal_path = ROOT / "_knowledge_base/user_level_feedback.jsonl"
rows = [json.loads(x) for x in journal_path.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
hashes = dict(scan["source_hashes"])
for p in [OUT / "source_scan.json", OUT / "review_sources.py", Path(__file__), T / "confirmed_limit_strength_20261019/additional_removals.json", ROOT / "_knowledge_base/manual_reviews/user_corrections_20260924/comparison.json"]:
    hashes[rel(p)] = digest(p)

def journal_record(n, relation):
    r = rows[n - 1]
    return {
        "source": rel(journal_path), "line": n, "source_sha256": digest(journal_path),
        "price": r.get("price"), "symbol": r.get("symbol"), "action": r.get("action"),
        "bsu": r.get("bsu"), "review_mode": r.get("review_mode"), "reason_codes": r.get("reason_codes"),
        "exact_note": r.get("note"), "relation_to_target": relation,
        "transfer_label_to_target": False,
    }

primary = []
def source(lecture, unit, first, last, claim, limit):
    p = ROOT / "knowledge/catalog/lectures" / lecture / f"source_unit-{unit:04}.md"
    lines = p.read_text(encoding="utf-8").splitlines()
    hashes[rel(p)] = digest(p)
    primary.append({"path": rel(p), "sha256": digest(p), "line_start": first, "line_end": last,
                    "context_read": "\n".join(lines[first - 1:last]), "supports": claim, "does_not_establish": limit})

source("44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8", 3, 23, 107,
       "Two opposing contacts can create a mirror; an earlier plain wick need not already be a strong own origin.",
       "Does not make every matching price a working strong line or override later source-specific LP exclusions.")
source("21d38b9e3b54815ad42193fe4b7ef0437173784546ab0fb9c778d19d15958290", 2, 337, 405,
       "A small local turn trapped between stronger movement boundaries differs from a level that changes the balance of forces; sometimes local crypto levels remain tradable.",
       "No universal ban on every internal price, no formula assigning the five targets negative labels.")
source("59bd9099ece6a803e2f1460c815f6c98c1efb10611fa54e0dbfb7dd89a368ed4", 2, 251, 299,
       "A former LP wick can support a level after additional confirmation; later repeated holding matters even after earlier chop.",
       "No grant of LP event strength at the parent line, no unconditional future confirmation credit at the earlier cutoff.")
source("70ed711006c5d8f5a994be9450227b5e47ba37417760d0a24e7be5c841b35777", 1, 549, 639,
       "The usual refusal to draw on an LP tail has explicit exceptions: a long tail (distance from the original level greater than 50% ATR in this passage) or a later same-price contact.",
       "Permission to draw an origin is not proof of current comparative working strength. It does not authorize universal LP credit or a new tuned threshold.")
source("d2af887d151ae7ce0efdca090f3c9c1cdc71200e6afa760f64582f1b57e3fcdf", 1, 205, 267,
       "Separates historical existence, ongoing chop/tradability, and later clean confirmation. Also describes a long-LP-tail exception at 30–40% ATR and later same-price contact.",
       "The numerical wording differs from the 50% passage; this review does not select or average thresholds. Neither passage supplies exact working labels for these BTC origins.")

old = read(T / "confirmed_limit_strength_20261019/additional_removals.json")
old_by_price = {r["identity"]["price"]: r for r in old["records"]}
manual_path = ROOT / "_knowledge_base/manual_reviews/spacing_and_rejections_20260924/review.json"
manual = read(manual_path)
channels = {x["id"]: x for x in manual["channels"]}

findings = {
    "68839": {
        "related_direct_records": [journal_record(162, "Different Low22Feb2026 / 68224.4; nested automatic alternatives include target68839 but the author rejected the top-level line."), journal_record(163, "Different Low12Mar2026 / 69150; nearby line explicitly weak within channel."), journal_record(164, "Different Low10Feb2026 / 70508.8; not target Feb8."), journal_record(227, "Later reiteration for68224.4, not a new label for68839."), journal_record(228, "Later reiteration for70508.8, not a new label for68839.")],
        "author_channel_context": [channels["C07"]],
        "important_limit": "The historical C07 upper73768 was later removed from the working set in favour of74900 for trade space; the source explicitly keeps the historical channel boundaries. Price inside a historical channel alone does not prove the entire origin bar is chop or negate a later independent mirror.",
        "remaining_question": "Does Low8Feb2026 / 68839 with the later March and August contacts represent a working boundary, or only an internal local line relative to the already explained stronger boundaries? Identify which ordinary stopping/holding event supplies or fails to supply its own strength.",
    },
    "80092.3": {
        "related_direct_records": [journal_record(179, "Different origin10May2026 /80206.3; target Sep20 appears only in nested automatic price alternatives."), journal_record(180, "Different origin27Aug2026 /80819; nearby negative is not target Sep20."), journal_record(4, "Price-only robot80600 rejection with no BSU; cannot resolve exact Sep20."), journal_record(11, "Price-only robot80607.9 rejection with no BSU; cannot resolve exact Sep20.")],
        "author_channel_context": [channels["C10"]],
        "important_limit": "C10 ends18Sep2026 and upper boundary79423 lies below80092.3. Do not project that dated channel forward or call Sep20 inside it from proximity. The old80267.8 PN parent is not an author-selected line.",
        "remaining_question": "Is the fresh Low20Sep2026 /80092.3 itself a sufficient working stop/rejection near the already explained79423 boundary, despite its technical LP1 relation to an old80267.8 parent? Later confirmations beyond the saved cutoff cannot be assumed.",
    },
    "88539.9": {
        "related_direct_records": [journal_record(53, "Exact historical opposite endpoint High2Apr2025 /88560.1 was hidden in inflection review for being inside a channel; this is not exact High20Dec2025 /88539.9."), journal_record(191, "Same Nov19 calendar bar but different endpoint/line92950, not low-side target mirror contact. No whole-bar negative label.")],
        "author_channel_context": [channels["C06"]],
        "important_limit": "An old endpoint's rejected working inflection can remain a historical wick; a new later mirror is a separate identity. Existing manual85211/90025 holding is known context, not an automatic blacklist for every internal mirror.",
        "remaining_question": "Does the later High20Dec2025 /88539.9 create a useful working mirror despite the previously rejected Apr2 endpoint, or is it still local within the known85211–90025 range? Evaluate the new origin rather than asking again whether Apr2 was weak.",
    },
    "100688": {
        "related_direct_records": [journal_record(52, "Different Low5Jun2025 /100350, rejected as inside channel; no transfer to Low12May2025 /100688.")],
        "author_channel_context": [channels["C03"]],
        "important_limit": "The own May12 origin is technically LP1 of historical High19Dec2024 /102742.4. The primary long-tail exception prevents treating that role alone as a universal origin prohibition, but does not establish working strength. A later Jun21 contact is a separate candidate confirmation needing its own scope.",
        "remaining_question": "Is Low12May2025 /100688 a sufficiently strong working level after considering its long LP tail and Jun21 contact, or only a local line inside the already identified May–June boundaries?",
    },
    "104203.9": {
        "related_direct_records": [journal_record(197, "104167 /6Nov2025 was explicitly weak/local; distinct May15 origin104203.9 and later mirror evidence are not automatically rejected."), journal_record(238, "Different Low16May2025 /103042.2, explicitly rejected; not May15 high."), journal_record(239, "Different High11May2025 /104936.7, explicitly weak reaction; not May15 high.")],
        "author_channel_context": [channels["C03"]],
        "important_limit": "104211.6 /10Nov appears in the rejected104167 record's automatic alternative-price list, not as its own author rejection. Old files named author_reviewed_selection are machine selector outputs. Later Jun14/Nov7/Nov13 contacts are not automatically approvals or negatives for May15.",
        "remaining_question": "Does High15May2025 /104203.9 gain sufficient working strength from the later Jun14 and November mirror/holding evidence, or remain local? The already answered104167 /Nov6 is context, not the question being repeated.",
    },
}

for key, finding in findings.items():
    t = scan["targets"][key]
    exact = [i for i, r in enumerate(rows, 1) if r.get("symbol") == "BTCUSDT" and r.get("price") == t["price"]]
    same_date = [i for i, r in enumerate(rows, 1) if r.get("symbol") == "BTCUSDT" and str((r.get("bsu") or {}).get("time", ""))[:10] == t["date"]]
    finding.update({"identity": {"symbol": "BTCUSDT", "interval": "1d", "price": t["price"], "date_UTC": t["date"], "kind": t["kind"]},
                    "prior_exact_origin_author_decision_found": False, "prior_exact_price_only_author_decision_found": False,
                    "current_journal_exact_price_rows": exact, "current_journal_same_origin_date_rows": same_date,
                    "author_working_label": None, "author_existence_label": None,
                    "status": "unknown_pending_author_reply" if key in {"100688", "104203.9"} else "unknown_not_asked_this_stage",
                    "question_status_basis": "Root reported questions sent this turn forMay12 andMay15; no answer inferred.",
                    "saved_technical_event_context": old_by_price[t["price"]]["experiment_historical_context"],
                    "technical_context_is_author_label": False})

parent_findings = []
for name, t in scan["historical_parent_identities_checked_separately"].items():
    parent_findings.append({"identity": t, "direct_author_choice_or_refusal_found": False,
                            "author_working_label": None, "author_existence_label": None,
                            "evidence_scope": "No direct price/origin match in the224-file source corpus or either historical journal version.92620 occurs in prior computed full-PN provenance for the Nov13 observer; that is not an author working selection.",
                            "implication": "retained_PN_subset membership proves only the engineering context used. Neither absence of author selection nor technical retention makes a universal cross-level strength veto valid."})

checks = {
    "all_192_previous_paths_included": scan["seed_paths"] == 192 and all(p in hashes for p in read(T / "weak_local_selection_20261019/source_review.json")["Apr5_author_search"]["search_file_sha256_at_capture"]),
    "scan_has_no_missing_or_parse_errors": not scan["errors"],
    "v16_in_scan": rel(T / "confirmed_limit_strength_20261019/source_preferences_v16.json") in hashes,
    "all_five_exact_current_journal_prices_and_dates_absent": all(not f["current_journal_exact_price_rows"] and not f["current_journal_same_origin_date_rows"] for f in findings.values()),
    "no_target_labels_invented": all(f["author_working_label"] is None and f["author_existence_label"] is None for f in findings.values()),
    "no_parent_labels_invented": all(p["author_working_label"] is None and p["author_existence_label"] is None for p in parent_findings),
    "all_related_negatives_explicitly_nontransferable": all(not r["transfer_label_to_target"] for f in findings.values() for r in f["related_direct_records"]),
    "both_long_tail_numeric_contexts_retained_without_new_threshold": len([x for x in primary if "long" in x["supports"].lower()]) == 2,
    "all_bound_files_current": all((ROOT / p).is_file() and digest(ROOT / p) == h for p, h in hashes.items()),
}

report = {
    "schema": "collateral_level_source_review_v1", "review_date": "2026-10-19",
    "outcome": "No prior exact author approval/rejection was found for any of the five origins. Important neighboring and historical-endpoint decisions were found and retained without transferring their labels. Five technical removals remain unvalidated as a general working-strength rule.",
    "scope": {"corpus_paths_actually_read": sorted(scan["source_hashes"]), "files_read": scan["files_read"], "unique_contents": scan["distinct_file_contents"], "previous_source_paths": 192,
              "historical_journal_versions": scan["git_journal_versions"], "source_scan": rel(OUT / "source_scan.json"),
              "additional_reads": [x["path"] for x in primary] + [rel(ROOT / "_knowledge_base/manual_reviews/user_corrections_20260924/comparison.json"), rel(T / "confirmed_limit_strength_20261019/additional_removals.json")],
              "claim_limit": "All discovered currently available original/source-like correction files and saved registries were searched; listed primary passages were read in context. This is not a claim to have reconstructed unavailable conversations, every historical Git version of every non-journal file, or all primary lectures. No PN graph/discovery/selector rerun.",
              "instruction_snapshot": "Live AGENTS was read for current scope; deliberately not bound as an immutable publication input."},
    "findings": findings, "historical_parent_author_scope": parent_findings, "primary_contexts": primary,
    "source_precedence_and_limits": [
        "Exact direct author records outrank machine selection and approximate price mapping. A top-level decision does not attach to nested events, automatic alternatives, the opposite endpoint of the same bar, or every nearby line.",
        "The explicit Sept23 clarification says a false breakout does not confirm or strengthen its own level. Its broad invariant list is a saved implementation interpretation, not a second exact user quote resolving every foreign-line/long-tail case.",
        "The later direct Sep18 example permits an ordinary held contact at its own established line despite LP relative to another line. This rejects a universal foreign-LP veto, without authorizing every LP/chop/LP2 case.",
        "Primary sources permit a former LP tail after later confirmation and describe a separate long-tail exception. Neither is an unconditional guarantee of strong working selection. Retain temporal role identity, own versus foreign line, ordinary confirmation, origin existence, and current working selection separately.",
        "The direct June16/Aug29 comparison says two matching bars without a strong beginning do not outrank the strong move in that case. It is not a universal prohibition of mirrors or a new numerical formula.",
        "The new Apr5/Apr6/Dec1 answers and pendingApr13 are not re-opened or transferred to these five targets. v16 stays unchanged.",
    ],
    "questions": {"already_sent_this_turn": ["104203.9", "100688"], "remaining_unasked_unknowns": ["68839", "80092.3", "88539.9"], "send_or_ask_actions_performed_by_this_script": False},
    "checks": checks, "all_checks_passed": all(checks.values()),
    "candidate_promotion_allowed": False, "new_author_labels_created": False,
    "mutations": "Only new-stage review_sources.py/source_scan.json/assemble_source_review.py/source_review.json. No old stage, candidate, runtime, root instructions, or state writes.",
    "source_hashes": hashes,
}
(OUT / "source_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"checks": checks, "source_hashes": len(hashes), "source_review_sha256": digest(OUT / "source_review.json")}, ensure_ascii=False))
