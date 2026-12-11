"""Bounded independent review; writes only independent_review.json beside this file."""
from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
A = OUT.parent
sys.path.insert(0, str(ROOT / "knowledge_bot"))
sys.dont_write_bytecode = True


def relative(path):
    return str(Path(path).relative_to(ROOT)).replace("\\", "/")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evidence(path, start, end):
    path = ROOT / path
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return {"path": relative(path), "sha256": sha(path), "start_line": start,
            "end_line": end, "lines": [{"line": i, "text": lines[i-1]}
                                      for i in range(start, min(end, len(lines)) + 1)]}


def git(*args):
    p = subprocess.run(["git", "-c", f"safe.directory={ROOT.as_posix()}", *args],
                       cwd=ROOT, capture_output=True, check=False)
    if p.returncode not in (0, 1):
        raise RuntimeError(p.stderr.decode("utf-8", errors="replace"))
    return p.stdout.decode("utf-8", errors="replace")


def main():
    from scn002_strict_kb_backtest import Bar
    import trend_direction as legacy
    import scn003_bsu_bpu_m5_backtest as scn
    from level_history import daily_level_history, subtract_calendar_months

    day = 86_400_000
    origin = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    bars = [Bar(origin + i * day, 2, high, 1, 2, 1)
            for i, high in enumerate([3, 5, 3])]
    old = legacy.confirmed_pivots(bars, 1)
    correct = scn.confirmed_pivots(bars, 1)
    old_high = next(p for p in old if p.kind == "H")
    correct_high = next(p for p in correct if p.kind == "H")
    cutoff_during_right_bar = origin + 2 * day + day // 2
    closed_prefix = bars[:2]
    changed = [*bars[:2], dataclasses.replace(bars[2], high=6)]
    assert not legacy.confirmed_pivots(closed_prefix, 1)
    assert old_high.confirm_ms == origin + 2 * day
    assert correct_high.confirm_ms == origin + 3 * day
    assert not any(p.index == 1 and p.kind == "H" for p in legacy.confirmed_pivots(changed, 1))

    # Actual snapshot consumer uses pivot prices/order, not their confirmation timestamp.
    original_helper = legacy.confirmed_pivots
    snapshot_a = legacy.build_trend_context("SYNTHETIC", bars, [], "breakout", "auto", legacy.TrendParams(pivot_wing=1))
    try:
        legacy.confirmed_pivots = lambda b, w: [dataclasses.replace(p, confirm_ms=p.confirm_ms + day)
                                              for p in original_helper(b, w)]
        snapshot_b = legacy.build_trend_context("SYNTHETIC", bars, [], "breakout", "auto", legacy.TrendParams(pivot_wing=1))
    finally:
        legacy.confirmed_pivots = original_helper
    assert snapshot_a == snapshot_b

    refs = []
    roots = [ROOT / "knowledge_bot", ROOT / "tests", ROOT / "_knowledge_base/manual_reviews"]
    for base in roots:
        for path in sorted(base.rglob("*.py")):
            if A in path.parents:
                continue
            text = path.read_text(encoding="utf-8-sig")
            lines = text.splitlines()
            selected = [{"line": n, "text": line} for n, line in enumerate(lines, 1)
                        if "confirm_ms" in line or "from trend_direction" in line
                        or "import trend_direction" in line]
            if selected:
                ast.parse(text)
                refs.append({"path": relative(path), "sha256": sha(path), "hits": selected})
    commits = list(dict.fromkeys(git("rev-list", "--all").splitlines()
                               + git("rev-list", "4d6a2d9e151d64d75a7f4c2645faa56b9fe5bd64").splitlines()))
    history = [{"commit": commit,
                "hits": git("grep", "-n", "-E", "(from trend_direction|import trend_direction|confirm_ms)",
                            commit, "--", "knowledge_bot").splitlines()}
               for commit in commits]

    def ms(d):
        return int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() * 1000)
    daily = [{"open_time": ms(d)} for d in ["2025-03-22", "2025-03-23", "2026-09-23", "2026-09-24"]]
    retained, metadata = daily_level_history(daily, interval="1d", as_of_ms=ms("2026-09-23"))
    other, other_metadata = daily_level_history(daily, interval="1h", as_of_ms=ms("2026-09-23"))
    assert retained == daily[1:3]
    assert other == daily and not other_metadata["applied"]
    assert subtract_calendar_months(date(2026, 8, 31), 18) == date(2025, 2, 28)
    assert subtract_calendar_months(date(2026, 9, 23), 18) == date(2025, 3, 23)

    sources = [
        evidence("AGENTS.md", 1, 43),
        evidence("knowledge/catalog/lectures/44e0b8805b580f9c7690c0397623355cddbcf4bab9a964e030f03bc4846592a8/source_unit-0002.md", 7, 21),
        evidence("knowledge/catalog/lectures/20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c/transcript_segment-0003.md", 399, 423),
        evidence(relative(T / "author_prior_atr_chop_20261001.json"), 1, 30),
        evidence(relative(T / "retained_chop_181_20261007/author_instruction.json"), 1, 19),
        evidence(relative(T / "author_breakout_approach_20260929.json"), 1, 36),
        evidence(relative(T / "author_whole_approach_20260929.json"), 1, 22),
        evidence(relative(T / "author_pullback_and_retouch_20260929.json"), 1, 22),
        evidence("_knowledge_base/manual_reviews/price_consensus_20260923/README.md", 61, 72),
    ]
    code = [
        evidence("knowledge_bot/trend_direction.py", 104, 118),
        evidence("knowledge_bot/trend_direction.py", 134, 150),
        evidence("knowledge_bot/trend_direction.py", 246, 260),
        evidence("knowledge_bot/trend_direction.py", 340, 378),
        evidence("knowledge_bot/approach_context.py", 288, 295),
        evidence("knowledge_bot/entry_context.py", 524, 530),
        evidence("knowledge_bot/entry_context.py", 553, 574),
        evidence("knowledge_bot/scn003_bsu_bpu_m5_backtest.py", 103, 119),
        evidence("knowledge_bot/scn003_bsu_bpu_m5_backtest.py", 152, 175),
        evidence("knowledge_bot/analyze_breakout_by_trend.py", 23, 27),
        evidence("knowledge_bot/analyze_breakout_by_trend.py", 49, 52),
        evidence("knowledge_bot/level_history.py", 1, 20),
        evidence("knowledge_bot/level_history.py", 57, 83),
        evidence("knowledge_bot/level_history.py", 117, 131),
    ]
    audited_reports = [A / p for p in ["entries/README.md", "entries/report.json", "levels/README.md",
                                      "levels/rule_registry.json", "levels/findings.json"]]
    report = {
        "schema": "independent_entry_level_and_legacy_pivot_review_v1",
        "scope": "Independent bounded cross-check of selected audit conclusions against direct primary/author sources and code; not a second full level recalculation or historical trade replay.",
        "blocking_findings": [],
        "checks": [
            {"id": "full_H1_and_ATR_alternatives", "result": "pass_with_stated_limits",
             "conclusion": "The lecture requires a whole bar including both wicks on one side to end chop. It does not itself specify H1 universally. Author H1 examples and later173/181 ATR alternatives have precedence. Entry audit records both and does not justify requiring a full H1 for every case or substituting1ATR for195."},
            {"id": "uninterrupted_1_vs_2_ATR", "result": "interpretation_not_new_universal_authorization",
             "conclusion": "Early explicit minimum1ATR exists; next author clarification calls2/2.2ATR examples; later2ATR message does not explicitly settle whether minimum1 is replaced. Saved convention retains1. Entry audit correctly distinguishes implementation from definitive universal confirmation. General lecture403–417 has no numeric1/2 threshold. The .5–1 interval remains unspecified."},
            {"id": "daily_level_history_horizon", "result": "pass_with_caller_closure_caveat",
             "conclusion": "18 calendar months applies to D1 level discovery, inclusive boundary. Other timeframes are not cut by this helper. This is a saved author instruction, not a lecture quote, and is separate from legacy6–12month global-trend context. Excluding older ATR warmup is implementation. The helper only checks open time; caller/feed must exclude forming bars."},
            {"id": "numeric_level_thresholds", "result": "pass_with_stated_limits",
             "conclusion": "Level audit explicitly separates author1.5%spacing/PN1.6/current18months from inferred lufts,2ATR reaction,10bar windows, weights and channel settings. A source supporting a qualitative idea does not validate those precise constants. No mechanical return to superseded thresholds is authorized."},
            {"id": "legacy_pivot_confirmation", "result": "timestamp_defect_and_conditional_input_hazard_not_proven_trade_lookahead",
             "conclusion": "trend_direction.confirm_ms is one right-wing bar early. Its located direct consumers analyze the supplied terminal snapshot and do not use this timestamp to admit pivots at earlier trade instants. They have no internal as-of/closed-bar filtering, so passing forming/future bars is unsafe. Current inspected historical backtest consumer imports the separate scn003 helper that marks D1 close and slices by confirmation time. No actual affected historical trade is established by this timestamp defect alone."},
        ],
        "synthetic_pivot_proof": {
            "timeframe": "D1", "wing": 1, "bars": [dataclasses.asdict(b) for b in bars],
            "legacy_high_pivot": dataclasses.asdict(old_high),
            "scn003_high_pivot": dataclasses.asdict(correct_high),
            "cutoff_during_right_bar": cutoff_during_right_bar,
            "hypothetical_legacy_timestamp_filter_admits_pivot": old_high.confirm_ms <= cutoff_during_right_bar,
            "scn003_timestamp_filter_admits_pivot": correct_high.confirm_ms <= cutoff_during_right_bar,
            "closed_prefix_legacy_pivots": [],
            "forming_right_bar_high_6_invalidates_pivot": True,
            "actual_build_trend_context_output_unchanged_after_timestamp_shift_to_close": snapshot_a == snapshot_b,
            "caution": "The hypothetical timestamp filter is not a discovered legacy execution consumer. Synthetic forming-bar mutation proves the metadata cannot be a safe known-at instant; it does not prove that archived trades used it.",
        },
        "calendar_proof": {"2026-09-23_minus18months": "2025-03-23", "month_end_clamp": "2026-08-31 -> 2025-02-28",
                           "retained_explicit_D1_open_times": [r["open_time"] for r in retained],
                           "metadata": metadata, "non_D1_unchanged": True,
                           "same_day_open_retained_even_before_its_close": True},
        "primary_and_author_evidence": sources,
        "code_evidence": code,
        "current_static_consumer_search": refs,
        "historical_static_consumer_search": {"commit_count": len(commits), "commits": history,
                                              "limits": "Git grep over knowledge_bot in all11locallyavailablecommits; dynamic/external call sites cannot be disproved."},
        "reviewed_report_sha256": {relative(p): sha(p) for p in audited_reports},
        "source_sha256": {e["path"]: e["sha256"] for e in sources},
        "code_sha256": {e["path"]: e["sha256"] for e in code},
        "reproduction_script_sha256": sha(__file__),
        "limits": ["Original lecture audio was not newly checked; direct catalog transcript/source fragments were inspected.",
                   "No change to old runtime, metadata, frozen model, previous audit reports or thresholds.",
                   "No claim that all API consumers automatically reject forming bars.",
                   "The supplemental result clarifies the previously recorded F-DIR09; it does not replace the frozen direction audit."],
    }
    (OUT / "independent_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(report["checks"]), "blocking_findings": [], "historical_commits": len(commits),
                      "synthetic_proofs": "passed", "report_sha256": sha(OUT / "independent_review.json")}, ensure_ascii=True))


if __name__ == "__main__":
    main()
