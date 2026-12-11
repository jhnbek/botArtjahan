"""Bind case380's original author caption to causal ATR and current routing."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
T = OUT.parent.parent
C = T.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())


def ref(path, **extra):
    return dict(path=path.relative_to(ROOT).as_posix(),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(), **extra)


def main():
    primary = ROOT / "knowledge/catalog/lectures/9377d3ab8d3e5f2af6180dedba667dfacc6f6d7cc8077915c95c579c69ebe277/source_unit-0003.md"
    lines = primary.read_text(encoding="utf8").splitlines()
    alignment_path = T / "author_correction_kb_alignment_20261007/entries/all_409_cases_correction_alignment.json"
    alignment = next(row for row in json.loads(alignment_path.read_text(encoding="utf8"))
                     if row["scenario_id"] == 380)
    source = dict(
        schema="case380_caption_KB_runtime_scope_v1", scenario_id=380,
        original_images=[ref(C / "images" / name, freshly_visually_read=True)
                         for name in ("1D_380.jpg", "1H_380.jpg")],
        original_caption=dict(
            authority="original_author_image_not_new_user_correction",
            D1="30 НОЯБРЯ 2025 XLM / 1) ЗАКРУГЛЕНИЕ СВЕРХУ / 2) ЗАКРЫТИЕ РЯДОМ С УРОВНЕМ / 3) ЗАКРЫТИЕ НА ЛОЯХ / 4) ПРАКТИЧЕСКИ ОТСУТСТВУЕТ ХВОСТ СНИЗУ",
            H1="ЗАКРЫТИЕ ДНЕВКИ / ТВХ: ПОСЛЕ ТОГО КАК БУДЕТ ПРОЙДЕН 1 АТР НА ЧАСОВИКЕ ПОСЛЕ ПРОБИТИЯ УРОВНЯ",
            interpretation="The arrow identifies daily close. Caption requests an H1-ATR distance after a SHORT level breakout; it does not timestamp a trade at00:00.",
        ),
        historical_alignment=ref(alignment_path, record=alignment,
            distinction="Saved visual alignment is an assistant-derived pre-hour proxy, not an exact author execution timestamp."),
        primary_context=ref(primary, context_read_lines=[539,607],
            relevant_lines=[565,571,589], excerpts={str(i):lines[i-1] for i in (565,571,589)},
            interpretation="The unfinished bar joins ATR only after close. Daily movement measured from previous daily close is a different quantity; it does not replace case380's working-level breakout distance. The filter text alone is not the complete Pine formula."),
        full_author_formula=ref(T / "context_and_signal_resume_20261008/author_ATR_Tradingview.txt",
            context_read_lines=[1,100], relevant_lines=[6,7,8,38,60,80],
            interpretation="Use the supplied Pine defaults and the last closed H1; no trigger-hour future range and no TR14 fallback."),
        current_case_candidates=ref(OUT.parent / "learned_wait_candidates.json",
            interpretation="The30h closed-H1 scan found no SHORT. This is a bounded M1 test of an explicitly captioned route, not permission to broaden the separate positive-D1-tie rule."),
        state_checkpoint=ref(OUT.parent / "source_checkpoint/TRAINING_STATE.json"),
        minute_download=ref(OUT / "minute_history.json", symbol="XLMUSDT", category="linear",
            interval="1m", start_ms=1764547200000, end_ms_exclusive=1764655200000,
            bars=1800, coverage_complete=True, source="Bybit public GET /v5/market/kline",
            network_attempt="Ordinary socket denied WinError10013; approved read-only retry succeeded."),
        code_context=[
            ref(ROOT / "knowledge_bot/unified_setup_pipeline.py", lines=[123,206],
                interpretation="At cutoff00:00 the model chooses WAIT and the route returns before a learned entry family. Current intrahour quote is not a new model snapshot."),
            ref(ROOT / "knowledge_bot/scenario_entry_execution.py", lines=[61,95,98,144],
                interpretation="Existing rule-based fullH1-or-ATR continuation requires a D1 body crossing. This case's original D1 close remains above the SHORT level."),
            ref(ROOT / "knowledge_bot/scenario_automatic_chop_atr.py", lines=[136,243],
                interpretation="The independently authorized general chop supplement requires positive equal daily counts; case380 is0LONG:3SHORT. Its rejection is expected and must not be removed merely to reproduce this caption."),
        ],
        diagnosis_before_full_replay=dict(
            first_observed_threshold_UTC="2025-12-01T00:19:00+00:00",
            observed_open=0.24118, level=0.24299120967674065,
            closed_H1_ATR=0.00160200000000002, SHORT_threshold=0.24138920967674063,
            current_action="wait", learned_wait_probability=0.42817690852520596,
            learned_short_probability=0.4147329678220807,
            no_D1_body_cross=True, positive_D1_tie=False,
            meaning="Concrete candidate missing execution route at an observed price; full30h replay remains the result authority."),
        boundaries=[
            "Do not relabel the00:00 proxy as an immediate SHORT: observed price is still above the level.",
            "Do not use M1low as a live price or claim exact tick/fill.",
            "Do not force model readiness, erase prior approach/confirmation restrictions, or change D1votes to manufacture the missing entry.",
            "The original rounding item is source context; this replay does not add a rounding detector or manually count another vote.",
            "No individual later correction of380 was found in the read correction registry. Global later author rules still apply.",
        ],
        runtime_labels_model_state_changed=False,
    )
    with (OUT / "source_review.json").open("x", encoding="utf8") as handle:
        json.dump(source, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(ref(OUT / "source_review.json"))


if __name__ == "__main__":
    main()
