"""Read-only source inventory, not targets or an automatic family classifier.

Run from any working directory with Python. Only the sibling inventory is written.
The all-corpus text search deliberately includes weak/ambiguous hits and does not
turn an absent caption into a negative label. Human-reviewed classifications below
are source interpretations, never runtime scenario-ID conditions.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "knowledge_bot").is_dir())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
C = T.parent
OUT = Path(__file__).resolve().parent
SOURCES: dict[str, str] = {}


def source(path: Path) -> dict:
    key = path.relative_to(ROOT).as_posix()
    digest = sha256(path.read_bytes()).hexdigest()
    SOURCES[key] = digest
    return {"path": key, "sha256": digest}


def read(path: Path):
    source(path)
    return json.loads(path.read_text(encoding="utf-8"))


def lines(path: Path):
    source(path)
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s]


def pointer(data, value: str):
    for key in value.lstrip("/").split("/"):
        key = key.replace("~1", "/").replace("~0", "~")
        data = data[int(key)] if isinstance(data, list) else data[key]
    return data


def evidence(path: Path, ptr: str, quote: str | None = None, kind="saved_author_wording"):
    data = read(path)
    value = pointer(data, ptr)
    quote = value if quote is None else quote
    assert isinstance(quote, str) and quote in value, (path, ptr)
    return {**source(path), "json_pointer": ptr, "quote": quote,
            "source_value_substring_offsets": [value.index(quote), value.index(quote) + len(quote)],
            "source_kind": kind}


def utc(value):
    return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat() if value is not None else None


# This is a source-review index only. These are not machine training labels.
# An OR alternative is positive permission; an unmentioned alternative is unknown.
FAMILIES = {
    13: ("immediate_D1_close", "H1 text says no LP reaction, but intended SHORT follows D1 SHORT LP; not an opposite-side LP reversal label."),
    20: ("breakout", "Nearby retest is annotated on H1; the marked D1 is a breakout, not necessarily the LP anchor."),
    35: ("full_H1", "Nearby retest after LP; explicitly defer the first crossing for a full H1."),
    37: ("breakout_or_H1_LP_reentry", "No decline after LP, nearby retest and a separate repeated entry. Multiple episodes must not be collapsed."),
    38: ("full_H1", "Explicit no-LP-reaction context with full-H1 entry. ATR alternative is unmentioned, not forbidden."),
    60: ("breakout", "Nearby retest; 30% caption concerns the initial movement, not ATR or a universal reaction classifier."),
    63: ("repeated_breakout", "No reaction to a local H1 LP; marked D1 is described as a downward breakout."),
    64: ("full_H1", "D1 caption says no reaction to LP and close beyond the line; the LP may precede the marked D1."),
    65: ("breakout", "LP no-reaction plus no pullback after PN; distinct anchors are not interchangeable."),
    71: ("full_H1", "No LP reaction is a contextual premise; the entry caption chooses a full H1."),
    83: ("full_H1", "Nearby retest; caption direction has an internal compression wording ambiguity."),
    91: ("full_H1", "No strong LP reaction; higher lows and rounding accompany full-H1 confirmation."),
    100: ("one_H1_ATR_OR_full_H1", "Nearby retest; preserve the OR, do not make these mutually exclusive labels."),
    110: ("breakout", "LP no-reaction and accumulation; captioned entry is the breakout."),
    113: ("breakout_OR_one_H1_ATR", "A previous whole incoming bar ended chop. Not evidence that unresolved chop always uses ATR."),
    118: ("breakout", "Conditional no LP reaction, nearby retest through LP."),
    123: ("breakout", "Conditional no LP reaction with adhesion; entry at subsequent crossing."),
    125: ("breakout", "Conditional no LP reaction; entry at repeated upward crossing."),
    131: ("one_H1_ATR", "H1 explicitly says no LP reaction both before and after D1 close, then ATR entry."),
    142: ("one_H1_ATR", "Nearby retest / no deep retracement; direct ATR correction exists, but no universal no-reaction criterion."),
    173: ("one_H1_ATR_permitted", "Author distinguishes this from195: one ATR had not yet been passed at D1 close."),
    177: ("full_H1_OR_one_H1_ATR", "LP-following LONG; latest author requires confirmation after a D1 close <=0.3% from level. Not an opposite-LP reversal label."),
    181: ("one_H1_ATR", "Latest explicit author says chop is still in progress and entry after one ATR. D1 LP anchor is earlier than marked retest."),
    185: ("reviewed_chop_one_H1_ATR", "Latest author removes invented03:00 arming; causal chop and an observed quote one H1 ATR are required."),
    190: ("breakout", "Original caption permits immediate upward breakout. An existing runtime full-H1 route is not the author's caption."),
    192: ("one_H1_ATR_OR_full_H1", "Nearby retest after PN approach; initial crossing explicitly deferred."),
    194: ("one_H1_ATR", "Nearby retest refers to a preceding lower LP, not necessarily marked D1."),
    195: ("full_H1_then_0.2_to_0.3_percent_zone", "Prior ATR plus extended approach and chop prevents ATR bypass; subsequent far full-H1 requires zone return."),
    200: ("one_H1_ATR", "No pullback after PN and accumulation; no explicit no-reaction-to-LP label located."),
    201: ("one_H1_ATR", "Explicit absence of reaction to lower LP; SHORT ATR continuation is captioned."),
    202: ("one_H1_ATR_OR_full_H1", "LP no-reaction plus adhesion; both entries explicitly allowed."),
    206: ("one_H1_ATR_OR_full_H1", "Nearby retest and compression; exact LP anchor not selected by wording."),
    216: ("one_H1_ATR", "Nearby retest through LP; original summary explicitly flags unresolved prior-bar anchor."),
    219: ("full_H1", "Post-D1 LP no-reaction/adhesion; original H1 explicitly asks for a bar below the level."),
    235: ("one_H1_ATR", "No LP reaction is annotated on D1, but LP appears earlier than the small marked signal bar."),
    239: ("one_H1_ATR", "Post-D1 no LP reaction and adhesion; repeated crossings accompany ATR entry."),
    247: ("one_H1_ATR", "Author supplied missing entry condition; caption itself is accumulation, not no LP reaction."),
    256: ("one_H1_ATR_OR_full_H1", "Author corrected 'take' to entry. Both alternatives remain permitted."),
    264: ("breakout_after_two_reviewed_closed_H1", "Latest entry correction supersedes original ATR caption; PN withdrawal removes two dependent D1 votes, not the reviewed H1 condition."),
    278: ("one_H1_ATR_OR_full_H1", "Caption explicitly locates LP three D1 bars earlier. Do not assert unique LP on signal D1."),
    282: ("immediate_D1_close", "Nearby retest with strong D1 context; not automatically an ATR wait."),
    300: ("one_H1_ATR", "Conditional D1 no reaction; H1 explicitly nearby retest through LP. Visible pullback is part of the example."),
    307: ("reviewed_chop_one_H1_ATR", "Latest D1 LONG applies across H1 families. Latest chop instruction removes invented06:00 arming; no universal wick ratio supplied."),
    311: ("full_H1", "Author explicitly resolves chop by the sixth full H1 without touching tails, entry at start of seventh."),
    312: ("one_H1_ATR", "Author confirms SHORT ATR; caption is D1 breakout/PN conflict, not explicit LP no-reaction."),
    329: ("full_H1", "No strong pullback and accumulation; no explicit no-reaction-to-LP label. Structural match is not a new caption."),
    332: ("after_chop_criterion_unspecified", "Caption says after chop ends; no exact ATR or complete-H1 criterion is given here."),
    351: ("breakout", "Nearby retest through prior LP and accumulation; hourly daily-close wording is ambiguous."),
    359: ("immediate_D1_close", "H1 chop and full-bar context before D1 permission; do not shift the captioned entry later automatically."),
    363: ("one_H1_ATR", "Prior LP and marked nearby retest have multiple D1 arrows; old D1-only eligibility is false. Do not assume signal-D1 LP."),
    376: ("one_H1_ATR", "Some LONG reaction occurred but was too far in the caption; SHORT after ATR. Does not mean literally zero reaction."),
    387: ("one_H1_ATR", "No pullback after PN is captioned, not an explicit absence-of-LP-reaction label."),
    388: ("pullback_after_D1_close", "D1 chop already ended with a full bar; H1 entry waits for return to line."),
}
CONTEXT_CONTROLS = {177,190,200,247,312,329,387}
BREAKOUT_REACTION_CONTROLS = {5,48,52,66}
PRIOR_LP_ANCHOR = {20,35,37,60,63,64,65,71,83,91,100,110,113,142,181,192,194,206,216,235,256,278,282,332,351,359,363,388}
DIRECT_CURRENT = {173,177,181,185,195,264,307,311}

# Exact strings transcribed during original-image viewing in this review.
# These are captions, not a new user clarification or measurements of ATR.
VIEWED = {
    (131,"1H"): ["1) ОТСУТСТВИЕ РЕАКЦИИ НА ЛП НА ЧАСОВИКЕ", "2) ПОСЛЕ ЗАКРЫТИЯ ДНЕВКИ НЕТУ РЕАКЦИИ НА ЛП", "ТВХ: КАК БУДЕТ ПРОЙДЕН 1 АТР НА ЧАСОВИКЕ"],
    (131,"1D"): ["3) ЛОНГ НА ПРОБОЙ ЕСЛИ ЗАВТРА НЕ БУДЕТ РЕАКЦИИ НА ЛП"],
    (201,"1H"): ["отсутствие реакции на лп", "твх: после того как будет пройден 1 атр на часовике"],
    (235,"1H"): ["твх: после того как будет пройдено 1 атр на часовике"],
    (235,"1D"): ["3) отсутствие реакции на лп"],
    (239,"1H"): ["1) отсутствие реакции на ЛП после закрытия дневки", "2) прилипание к уровню", "3) твх: после того как будет пройден 1 атр на часовике"],
    (300,"1H"): ["ТВХ: после того как будет пройден 1 атр на часовике", "ближний ретест через лп"],
    (300,"1D"): ["3) если не будет реакции на лп, то берем в лонг"],
    (363,"1H"): ["ТВХ: после того как будет пройден 1 атр на часовике"],
    (363,"1D"): ["1) образование ближнего ретеста через лп", "2) отсутствие реакции на лп"],
    (376,"1H"): ["ТВХ: ПОСЛЕ ПРОХОЖДЕНИЯ 1 АТР НА ЧАСОВИКЕ"],
    (311,"1H"): ["ОТСУТСТВИЕ РЕАКЦИИ НА ЛП", "ТВХ: ПОСЛЕ ТОГО КАК ЗАКОНЧИТСЯ РАСПИЛ УРОВНЯ"],
    (190,"1H"): ["ТВХ: СРАЗУ ПОСЛЕ ПРОБИТИЯ УРОВНЯ Т.К. ЗАКРЫЛИСЬ ОЧЕНЬ БЛИЗКО К УРОВНЮ"],
    (329,"1H"): ["после закрытия дневки видим на следующих 2-3 барах, что нету сильного отката.", "твх в шорт: после того как бар закрепится под уровнем"],
    (387,"1H"): ["твх: после как будет пройдено 1 атр на часовике"],
}


def main():
    visual_path=C / "visual_analysis/scenario_analysis.jsonl"
    visual={int(r["scenario_id"]):r for r in lines(visual_path)}
    case_path=T / "market_v2/cases.jsonl"
    cases={int(r["scenario_id"]):r for r in lines(case_path)}
    group_path=T / "author_correction_kb_alignment_20261007/entries/correction_groups.json"
    groups=read(group_path)
    direction_path=T / "author_correction_kb_alignment_20261007/direction/alignment.json"
    directions=read(direction_path)["corrections"]
    index_path=T / "author_correction_kb_alignment_20261007/context_index.json"
    context_index=read(index_path)
    caption_path=T / "policy_supervision_20261002/reviewed_caption_policy_labels.json"
    caption_records={int(r["scenario_id"]):r for r in read(caption_path)["records"]}
    fields=("daily_pattern","hourly_entry","annotations","ambiguity")
    search=re.compile("реак|ретест|распил|пилят|пилит|пилен", re.I)
    matches={sid:{k:r[k] for k in fields if search.search(str(r[k]))} for sid,r in visual.items()}
    matched={sid for sid,v in matches.items() if v}
    included=matched | set(FAMILIES) | {260}
    records=[]
    verified_substring_count=0
    for sid in sorted(included):
        v=visual[sid]; c=cases.get(sid, {})
        raw=[{**source(visual_path),"jsonl_scenario_id":sid,"json_pointer_in_record":"/"+k,
              "quote":v[k],"source_kind":"stored_assistant_visual_transcription_not_chat_verbatim"}
             for k in ("daily_pattern","hourly_entry","annotations")]
        images=[]
        for image_path in v["image_files"]:
            bound=source(C/image_path)
            assert bound["sha256"] == v["image_sha256"][image_path]
            images.append(bound)
        author_chain=[]
        for group in groups:
            if sid not in group.get("scenario_ids",[]):continue
            for s in group["source_evidence"]:
                for f in s.get("author_fields",[]):
                    if sid not in f.get("applicable_group_scenario_ids", f.get("scenario_ids",[])):continue
                    e=evidence(ROOT/s["path"],f["json_pointer"],f["text"],f["authority"])
                    e.update(registry_group=group["id"],source_applies_to_scenarios=f["scenario_ids"],
                             scope="shared_case_comparison_or_instruction" if len(f["scenario_ids"])>1 else "individual_case_instruction")
                    if e not in author_chain:author_chain.append(e);verified_substring_count+=1
        direction_refs=[]
        for d in directions:
            if sid not in d.get("cases",[]):continue
            # Do not paste unrelated adhesion-research quotes into every case.
            if d["id"] not in {"D01","D02","D03","D04","D05","D13","D14","D15","D24","D25"}:continue
            direction_refs.append({"id":d["id"],"exact_meaning":d["exact_meaning"],
                                   "source_registry":source(direction_path),"status":"historical_context_check_later_overrides"})
        latest=[]
        if sid in {185,307}:
            latest.append(evidence(T/"reaction_retest_resume_20261008/author_chop_ATR_instruction.json","/author_answer"))
        if sid==307:
            latest.append(evidence(T/"compression215_resume_20261008/author_307_D1_long_context.json","/author_quote"))
        if sid==264:
            e=evidence(T/"no_reaction_264_20261006/author_instruction.json","/author_text")
            e["scope"]="Entry clause retained; PN premise clauses superseded by later source."
            latest.append(e)
            latest.append(evidence(T/"remove_pn264_20261008/author_instruction.json","/author_text_verbatim"))
        if sid==195:
            latest.append(evidence(T/"author_confirmation_distance_129_195_20261002.json","/author_answer_verbatim"))
            latest.append(evidence(T/"automatic_confirmation_zone_20261007/author_rule.json","/author_answer_verbatim"))
        if sid==181:
            latest.append(evidence(T/"retained_chop_181_20261007/author_instruction.json","/verbatim_reply"))
        if sid==311:
            latest.append(evidence(T/"author_final_entry_corrections_20260929.json","/instructions/6/author_text"))
        if sid==256:
            latest.append(evidence(T/"author_final_entry_corrections_20260929.json","/instructions/5/author_text"))
        if sid==173:
            text=read(T/"author_prior_atr_chop_20261001.json")["verbatim_answer"]
            quote=text.split("\n\n")[-1]
            latest.append(evidence(T/"author_prior_atr_chop_20261001.json","/verbatim_answer",quote))
        if sid==260:
            latest=[evidence(T/"d1_tie260_quarantine_20261008/author_instruction.json",f"/author_quotes/{i}") for i in range(3)]
        viewed=[]
        for (image_sid,tf),quotes in VIEWED.items():
            if image_sid==sid:viewed.append({**source(C/f"images/{tf}_{sid}.jpg"),"timeframe":tf,
                    "quotes":quotes,"source_kind":"original_image_caption_viewed_in_this_review",
                    "transcription_normalization":"linebreaks collapsed; wording retained; casing may be normalized"})
        saved_caption=None
        if sid in caption_records:
            cr=caption_records[sid]
            saved_caption={**source(caption_path),"json_record_scenario_id":sid,
                           "quotes":cr["observed_caption_verbatim"],"source_kind":"prior_original_image_view_transcription",
                           "allowed_alternatives":cr["allowed_alternatives"],
                           "source_image":source(C/cr["source_image"])}
        family,note=FAMILIES.get(sid,(None,"Search hit only; no reviewed family assignment in this inventory."))
        if sid==260:status="excluded_action_supervision_not_negative"
        elif sid in CONTEXT_CONTROLS:status="contrast_other_or_unlabelled_LP_context"
        elif sid in BREAKOUT_REACTION_CONTROLS:status="contrast_reaction_to_breakout_not_proven_reaction_to_LP"
        elif sid in FAMILIES:status="caption_or_author_context_candidate"
        elif set(matches[sid])=={"ambiguity"}:status="ambiguity_only_unknown"
        else:status="generic_retest_or_reaction_search_hit_unknown"
        records.append({"scenario_id":sid,"prepared":sid in cases,"split":c.get("split"),"group":c.get("group"),
                        "direction":c.get("direction",v["direction"]),"direction_source":"prepared case, no new D1 inference",
                        "instrument":v["instrument"],"market_symbol":c.get("market_symbol"),"image_date_label":v["date_label"],
                        "signal_D1_open_UTC":utc(c.get("signal_d1_open_time_ms")),
                        "source_D1_close_UTC":utc(c["signal_d1_open_time_ms"]+86400000) if c else None,
                        "prepared_decision_UTC":utc(c.get("decision_time_ms")),"entry_resolution":c.get("entry_resolution"),
                        "author_exact_execution_hour_verified":c.get("author_exact_execution_hour_verified"),
                        "direction_daily_only_eligible":c.get("direction_daily_only_eligible"),
                        "inventory_status":status,"usable_as_action_supervision":False,
                        "search_matches":matches[sid],"raw_signature_quote":raw,"original_images":images,
                        "original_image_captions_viewed_now":viewed,"prior_viewed_caption_source":saved_caption,
                        "historical_author_corrections":author_chain,"historical_direction_context_refs":direction_refs,
                        "latest_author_override":latest if latest else None,
                        "author_override_scope_note":"Explicit later sources listed here; historical_author_corrections remains applicable except clauses superseded above. Null means no additional late override selected, not that a historical correction is absent.",
                        "latest_interpretation":note,"entry_family":family,
                        "family_status":"latest_direct_author_rule" if sid in DIRECT_CURRENT else ("caption_permission_not_automatic_selector_label" if family else "unknown"),
                        "LP_timeframe_scope":"signal_D1_geometry_not_reverified_here; prior_D1_or_H1_anchor_must_be_resolved" if sid in PRIOR_LP_ANCHOR else "D1/H1 as quoted; numerical signal-D1 LP not inferred from caption alone",
                        "source_ambiguity":v["ambiguity"],
                        "unmentioned_alternatives":"unknown_not_negative", "automatic_family_label":None})
    contrasts={"one_H1_ATR_caption_and_no_LP_reaction":[131,201,235,239,300,363,376],
               "reviewed_chop_one_H1_ATR_latest":[185,307],
               "full_H1_caption_and_no_LP_reaction":[35,38,64,71,91,219,311],
               "ATR_OR_full_H1_not_exclusive":[100,192,202,206,256,278],
               "breakout_no_LP_reaction_or_nearby_retest":[37,60,63,65,110,118,123,125,351],
               "latest_breakout_replaces_original_ATR":[264],
               "prior_ATR_chop_restriction_control":[173,195],
               "explicit_prior_LP_anchor_not_current_signal_D1":[278,363],
               "geometry_matches_without_no_LP_reaction_caption":[190,329,387],
               "excluded_from_all_family_training_and_action_scoring":[260]}
    kb=[]
    primary=[
        ("68b149bb85ef14d2adb891a9a12f82cce9f08c543d98c6abc5d2586d8beec3f4","0001",[(97,109),(211,227)],"Nearby retest is contextual; the30% refers to original movement, not ATR or a fixed reaction gate."),
        ("20dee445cff73c0b6e9820009610618d3d45d6cab70e1e16a40916275c37d52c","0003",[(537,549),(693,701)],"No reaction / no low update / nearby retest with close above; anchor must be declared."),
        ("86d7d1424431851a9554d4ab731f287d9e708c3a8149943e8312192f55cbb1b8","0001",[(399,407),(573,585),(603,617)],"No LP response and shallow pullback are combined contextual observations, not a universal numeric selector."),
    ]
    for lecture,seg,ranges,meaning in primary:
        p=ROOT/f"knowledge/catalog/lectures/{lecture}/transcript_segment-{seg}.md"
        texts=p.read_text(encoding="utf-8").splitlines()
        kb.append({**source(p),"context":[{"lines":[a,b],"quote":"\n".join(texts[a-1:b])} for a,b in ranges],"limited_meaning":meaning})
    all_prepared=set(cases)
    report={"schema":"all_corpus_reaction_retest_context_label_inventory_v1","scope":"read_only_source_inventory_not_training_labels_or_trading_policy",
            "coverage":{"visual_scenarios":len(visual),"prepared_cases":len(cases),"text_search_matched":len(matched),
                        "record_count":len(records),"search_expression":search.pattern,
                        "search_fields":list(fields),"search_matched_ids":sorted(matched),
                        "added_author_or_contrast_ids":sorted(included-matched),
                        "prepared_without_inventory_evidence_ids":sorted(all_prepared-included),
                        "unprepared_visual_ids":sorted(set(visual)-all_prepared),
                        "all_unmatched_cases_are_unknown_not_negative":True},
            "status_counts":dict(Counter(r["inventory_status"] for r in records)),
            "records":records,"contrast_sets":contrasts,"primary_KB_context":kb,
            "verification":{"source_quote_substrings_checked":verified_substring_count,
                            "original_image_hashes_checked":sum(len(r["original_images"]) for r in records),
                            "original_images_viewed_now":len(VIEWED),"all_409_visual_records_scanned":True,
                            "all_404_prepared_records_joined":True,"correction_index_subject_count":len(context_index["subjects"]),
                            "runtime_models_labels_state_modified":False},
            "limits":["Captions are retrospective demonstrations, not blind test labels or proof of exact fills.",
                      "A transcript/search summary is not automatically an exact author quote; each evidence item states its provenance.",
                      "Numerical current-D1 LP classification, candle anchors, chop and ATR crossing must be tested independently with causal history.",
                      "No-reaction wording alone does not select ATR over full-H1, crossing or zone; OR alternatives are not negative labels.",
                      "Latest explicit185/307 rule applies to reviewed contexts; no automatic family generalization is created here.",
                      "A generic retest or a mention only in ambiguity is not a confirmed nearby-retest/LP label.",
                      "Existing split assignments are preserved. Author-reviewed cases are not a blind holdout.",
                      "No profitable-outcome label, new threshold, new direction vote or universal3-bar/30%-ATR gate is inferred."],
            "source_sha256":SOURCES,"reproduction_script_sha256":sha256(Path(__file__).read_bytes()).hexdigest()}
    assert len(cases)==404 and len(visual)==409
    assert next(r for r in records if r["scenario_id"]==260)["inventory_status"]=="excluded_action_supervision_not_negative"
    assert all(r["automatic_family_label"] is None for r in records)
    path=OUT/"context_label_inventory.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"output":path.relative_to(ROOT).as_posix(),"sha256":sha256(path.read_bytes()).hexdigest(),
                      "coverage":{k:v for k,v in report["coverage"].items() if not k.endswith("ids")},
                      "status_counts":report["status_counts"]},ensure_ascii=False))


if __name__=="__main__":
    main()
