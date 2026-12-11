"""Read-only source audit; writes only source_scan.json beside this script.

No detector, selector, PN graph, labels, or historical artifacts are modified.
The mechanical scan is discovery evidence, not an automatic author-label extractor.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "AGENTS.md").is_file())
TRAIN = OUT.parent
MANUAL = ROOT / "_knowledge_base/manual_reviews"
SEED = TRAIN / "weak_local_selection_20261019/source_review.json"
TARGETS = {
    "68839": {"price": 68839.0, "kind": "L", "date": "2026-02-08", "aliases": ["68839", "68841.7"], "dates": ["2026-02-08", "8 февраля 2026", "2026-03-11", "2026-03-24", "2026-08-20"]},
    "80092.3": {"price": 80092.3, "kind": "L", "date": "2026-09-20", "aliases": ["80092.3", "80092"], "dates": ["2026-09-20", "20 сентября 2026"]},
    "88539.9": {"price": 88539.9, "kind": "H", "date": "2025-12-20", "aliases": ["88539.9", "88539", "88540"], "dates": ["2025-12-20", "20 декабря 2025", "2025-11-19", "2025-04-02"]},
    "100688": {"price": 100688.0, "kind": "L", "date": "2025-05-12", "aliases": ["100688"], "dates": ["2025-05-12", "12 мая 2025", "2025-06-21", "21 июня 2025"]},
    "104203.9": {"price": 104203.9, "kind": "H", "date": "2025-05-15", "aliases": ["104203.9", "104203", "104204", "104211.6", "104211", "104167"], "dates": ["2025-05-15", "15 мая 2025", "2025-06-14", "14 июня 2025", "2025-11-07", "7 ноября 2025", "2025-11-06", "2025-11-10"]},
}
PARENTS = {
    "parent_69256.7": {"price": 69256.7, "date": "2024-11-06", "aliases": ["69256.7", "69256", "69257"], "dates": ["2024-11-06", "6 ноября 2024"]},
    "parent_80267.8": {"price": 80267.8, "date": "2024-11-11", "aliases": ["80267.8", "80267", "80268"], "dates": ["2024-11-11", "11 ноября 2024"]},
    "parent_92620": {"price": 92620.0, "date": "2024-11-25", "aliases": ["92620"], "dates": ["2024-11-25", "25 ноября 2024"]},
    "parent_102742.4": {"price": 102742.4, "kind": "H", "date": "2024-12-19", "aliases": ["102742.4", "102742"], "dates": ["2024-12-19", "19 декабря 2024"]},
    "parent_105815.8": {"price": 105815.8, "date": "2025-01-17", "aliases": ["105815.8", "105815", "105816"], "dates": ["2025-01-17", "17 января 2025"]},
}
SEARCH_IDENTITIES = {**TARGETS, **PARENTS}

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()

def normalized(value) -> str:
    return str(value).replace(" ", "").replace("\u00a0", "").replace("\u202f", "").replace(",", ".").lower()

def price_matches(value):
    s = normalized(value)
    return [k for k, t in SEARCH_IDENTITIES.items() if any(re.search(r"(?<![\d.])" + re.escape(a) + r"(?!\d)", s) for a in t["aliases"])]

def date_matches(value):
    s = normalized(value)
    return [k for k, t in SEARCH_IDENTITIES.items() if any(normalized(a) in s or (not a[:4].isdigit() and normalized(a.rsplit(" ", 1)[0]) in s) for a in t["dates"])]

def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))

# Keep all 192 previously searched paths, then extend to source-like files even
# when ignored by git. Derived files in that seed remain explicitly non-author.
seed = load(SEED)["Apr5_author_search"]["search_file_sha256_at_capture"]
paths = {ROOT / x for x in seed}
extras = set()
for p in MANUAL.rglob("*"):
    if not p.is_file() or p.suffix not in (".json", ".jsonl", ".md"):
        continue
    if OUT in p.parents:
        continue
    parts = set(p.relative_to(MANUAL).parts)
    if parts & {"candidate", "result", "source_checkpoint", "charts", "autonomous_candidate", "__pycache__"}:
        continue
    n = p.name.lower()
    source_like = (
        n.startswith(("author_", "source_preferences", "feedback", "user_"))
        or n in {"review.json", "rule_clarification.json", "manual_line_mapping.json", "rejected_robot_levels.json", "structured_corrections.json", "journal_corrections.json", "correction_registry.json", "historical_author_journal_coverage.json", "all_author_records.json"}
        or (p.parent.parent == MANUAL and n == "README.md")
    )
    if source_like:
        extras.add(p)
paths |= extras
paths.add(ROOT / "_knowledge_base/user_level_feedback.jsonl")

SKIP_NESTED = {"events", "chart_markers", "candles", "bars", "candles_d1", "ohlc", "ohlcv", "raw_bars"}
TEXT_KEYS = {"note", "statement", "quote", "exact_quote", "exact_user_answer", "user_answer", "answer", "instruction", "request", "rule", "text", "user_text", "source_text", "previous_statement", "rationale", "reason", "reason_label"}

def brief(obj):
    if not isinstance(obj, dict):
        return obj
    return {k: v for k, v in obj.items() if (isinstance(v, (str, int, float, bool)) or v is None or k in {"bsu", "reason_codes", "explicit_types"}) and len(str(v)) < 5000}

def scan_obj(x, pointer="", parent=None):
    hits = []
    if isinstance(x, dict):
        for k, v in x.items():
            loc = pointer + "/" + k
            if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                prices = price_matches(v)
                dates = date_matches(v)
                if prices or dates:
                    hits.append({"pointer": loc, "value": v, "price_targets": prices, "date_targets": dates, "parent_brief": brief(x), "text_field": k in TEXT_KEYS or "quote" in k or "statement" in k})
            elif isinstance(v, (dict, list)) and k not in SKIP_NESTED:
                hits.extend(scan_obj(v, loc, x))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            if isinstance(v, (dict, list)):
                hits.extend(scan_obj(v, pointer + "/" + str(i), parent))
            elif isinstance(v, str) and (price_matches(v) or date_matches(v)):
                hits.append({"pointer": pointer + "/" + str(i), "value": v, "price_targets": price_matches(v), "date_targets": date_matches(v), "parent_brief": brief(parent), "text_field": True})
    return hits

manifest, matches, errors = {}, {}, []
for p in sorted(paths):
    if not p.exists():
        errors.append({"path": rel(p), "error": "missing"})
        continue
    raw = p.read_bytes()
    manifest[rel(p)] = sha(raw)
    try:
        if p.suffix == ".jsonl":
            hs = []
            for ln, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
                if not line.strip():
                    continue
                obj = json.loads(line)
                # A level decision is attached to the top-level price/origin.
                # Skip evidence/candle arrays while separately searching notes.
                selected = {k: v for k, v in obj.items() if k not in {"structure", "inflection_check", "events", "chart_markers", "movement", "snapshot", "level", "structural_context"}}
                hs.extend(scan_obj(selected, f"/line/{ln}"))
        elif p.suffix == ".md":
            hs = [{"line": ln, "value": line, "price_targets": price_matches(line), "date_targets": date_matches(line), "text_field": True} for ln, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1) if price_matches(line) or date_matches(line)]
        else:
            hs = scan_obj(json.loads(raw.decode("utf-8-sig")))
        if hs:
            matches[rel(p)] = hs
    except (ValueError, UnicodeError) as exc:
        errors.append({"path": rel(p), "error": str(exc)})

# Re-read every locally available historical version of the original feedback
# journal, rather than trusting the older aggregate coverage assertion.
journal = "_knowledge_base/user_level_feedback.jsonl"
commits = subprocess.check_output(["git", "log", "--all", "--format=%H", "--", journal], cwd=ROOT, text=True).splitlines()
git_versions = []
for commit in commits:
    proc = subprocess.run(["git", "show", f"{commit}:{journal}"], cwd=ROOT, capture_output=True)
    if proc.returncode:
        git_versions.append({"commit": commit, "available": False})
        continue
    rows = [json.loads(x) for x in proc.stdout.decode("utf-8-sig").splitlines() if x.strip()]
    direct = []
    dates = []
    for ln, row in enumerate(rows, 1):
        if row.get("symbol") not in {None, "BTCUSDT"}:
            continue
        if price_matches(row.get("price", "")):
            direct.append({"line": ln, "record": brief(row)})
        origin = (row.get("bsu") or {}).get("time", "")
        if any(t["date"] == str(origin)[:10] for t in SEARCH_IDENTITIES.values()):
            dates.append({"line": ln, "record": brief(row)})
    git_versions.append({"commit": commit, "available": True, "sha256": sha(proc.stdout), "rows": len(rows), "target_or_explicit_neighbor_price_hits": direct, "target_origin_date_hits": dates})

result = {
    "schema": "collateral_source_scan_v1",
    "scope": "Local saved source-like manual review/author/feedback files, all 192 previous paths, and all locally available Git versions of the original journal. Mechanical source discovery only; no unavailable conversation or untracked deleted files can be searched.",
    "targets": TARGETS,
    "historical_parent_identities_checked_separately": PARENTS,
    "seed_paths": len(seed),
    "files_read": len(manifest),
    "distinct_file_contents": len(set(manifest.values())),
    "source_hashes": manifest,
    "extra_paths_beyond_seed": sorted(rel(p) for p in paths if rel(p) not in seed),
    "nested_fields_excluded_from_label_scan": sorted(SKIP_NESTED),
    "hits": matches,
    "git_journal_versions": git_versions,
    "errors": errors,
    "script_sha256": sha(Path(__file__).read_bytes()),
    "no_runtime_candidate_or_label_mutation": True,
}
(OUT / "source_scan.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"files_read": len(manifest), "matching_files": len(matches), "git_versions": len(git_versions), "errors": errors}, ensure_ascii=False))
