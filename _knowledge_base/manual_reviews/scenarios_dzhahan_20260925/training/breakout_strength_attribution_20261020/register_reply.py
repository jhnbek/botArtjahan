"""Bind both answered reaction questions without introducing numeric rules."""
from copy import deepcopy
from datetime import datetime, timezone
from prepare import OUT, T, ROOT, BASE, RAW, read, write, sha, rel


def main():
    author_path = OUT/"author_reply.json"
    author = read(author_path)
    parent_path = T/"causal_strength_resume_20261020/source_preferences_v23.json"
    parent = read(parent_path)
    prefs = deepcopy(parent)
    source_id = "A20261020_BREAKOUT_NOT_LOWER_WICK_STRENGTH"
    prefs["sources"][source_id] = dict(path=rel(author_path), sha256=sha(author_path),
                                     source_type="direct_user_reply", verified_verbatim_chat=True)
    market = read(RAW)
    snapshot = read(BASE/"result/snapshot.json")
    bars = [b for b in market["bars"] if b["open_time_ms"]+86400000 <= snapshot["as_of_ms"]]
    bound = []
    for day, price, upper in [("2025-04-20", 83774.3, 85211.0), ("2025-05-07", 95700.1, None)]:
        i, b = next((i,b) for i,b in enumerate(bars) if b["open_time"][:10] == day)
        a = next(a for a in snapshot["selection_audit"] if a["price"] == price)
        ep = next(e for e in a["reaction_episodes"] if e["best"]["index"] == i)
        bound.append(dict(
            id=f"{source_id}_{day}", symbol="BTCUSDT", interval="1d",
            reviewed_level=dict(price=price, origin_date_UTC=a["bsu_time"][:10]),
            contact_date_UTC=day, contact_index_global=i, contact_kind="L",
            source_id=source_id,
            observation=dict(
                source_path=rel(RAW), source_sha256=sha(RAW), json_pointer=f"/bars/{i}",
                OHLC={k:b[k] for k in ["open","high","low","close"]},
                actual_close_time_ms=b["open_time_ms"]+86400000,
                low_underreach_price=b["low"]-price,
                close_distance_from_reviewed_level=b["close"]-price,
                baseline_episode=ep),
            author_assessment=dict(
                later_growth_is_not_sufficient_strength_at_reviewed_low=True,
                alternate_upper_level_display_price=upper,
                exact_alternate_BSU_assigned=False,
                close_near_upper_breakout_explicitly_named=upper is not None,
                numeric_proximity_rule=None, blanket_low_to_long_veto=False),
            runtime_manual_override_authorized=False,
            candidate_prices_or_dates_must_not_be_detector_conditions=True))
        if upper is not None:
            bound[-1]["observation"].update(
                close_minus_author_upper=b["close"]-upper,
                absolute_close_gap_to_author_upper_percent=100*abs(b["close"]-upper)/upper)
    prefs["author_directional_reaction_attribution_reviews"] = bound
    prefs["parent_binding"] = dict(path=rel(parent_path), sha256=sha(parent_path))
    prefs["version_note"] = "v24 preserves v23 working decisions and binds two author-corrected breakout-versus-wick attributions."
    prefs["v24_extension"] = dict(
        author_source=rel(author_path), two_previous_questions_answered=True,
        manual_upper_price_does_not_reanchor_native_BSU=True,
        alternate_upper_price_for_May7_unknown=True,
        numeric_rule_added=False, raw_existence_or_working_labels_changed=False)
    changed = {"sources","parent_binding","version_note"}
    assert all(prefs[k] == v for k,v in parent.items() if k not in changed)
    assert all(prefs["sources"][k] == v for k,v in parent["sources"].items())
    write("source_preferences_v24.json", prefs)
    write("author_geometry.json", dict(
        source=rel(author_path), source_sha256=sha(author_path),
        examples=bound, closed_rows=len(bars), old_atr_used=False,
        author_supplied_upper_quote_is_not_runtime_input=True))
    questions = read(T/"causal_strength_resume_20261020/questions.json")
    assert len(questions["pending"]) == 2
    for q in questions["pending"]:
        q.update(status="answered_breakout_not_lower_wick_strength",
                 answer=author["verbatim"], answer_source=rel(author_path),
                 answer_source_relative_to="repository_root")
        questions["resolved"].append(q)
    questions["pending"] = [dict(
        id="BTC_May7_breakout_upper_boundary_identity",
        status="asked_awaiting_author_reply",
        scope="Only the identity of an alternative upper boundary; the rejection of lower-wick growth attribution is already answered.",
        exact_question="По BTC 7 мая 2025 уточню только верхний уровень: бар закрылся по 96\u202f988,1. Какую линию возле этого закрытия вы считаете уровнем на пробой вверх? Для 20 апреля вы указали 85\u202f211; для 7 мая цена другой линии пока не названа. Либо здесь достаточно убрать ошибочное усиление 95\u202f700,1, не выбирая взамен другой уровень.",
        answer=None, independent_work_can_continue=True)]
    questions.update(updated_utc=datetime.now(timezone.utc).isoformat(),
                     current_pending_count=1, new_questions_sent=1, new_questions_answered=2)
    write("questions.json", questions)
    print({"preferences":"v24", "attributions_registered":2, "pending":1,
           "upper_May7_not_invented":True, "previous_labels_preserved":True})


if __name__ == "__main__":
    main()
