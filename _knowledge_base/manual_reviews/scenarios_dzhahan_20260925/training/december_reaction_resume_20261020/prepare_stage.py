"""Freeze active inputs; keep the new author question separate from labels."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

OUT = Path(__file__).resolve().parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    for name in ("active_inputs_before.json", "runtime_before.json"):
        source = read(T / "post_PN_continuation_20261020" / name)
        assert all(sha(ROOT / p) == h for p, h in source.items())
        if name == "active_inputs_before.json":
            prefs = T / "post_PN_continuation_20261020/source_preferences_v26.json"
            source[prefs.relative_to(ROOT).as_posix()] = sha(prefs)
        write(OUT / name, source)
    archive = OUT / "source_checkpoint"
    archive.mkdir(exist_ok=True)
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md",
                 T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"):
        if not (archive / path.name).exists():
            shutil.copyfile(path, archive / path.name)
    question = {
        "id": "BTC_68839_Feb8_working_boundary_or_local",
        "status": "sent_waiting_author",
        "question": (
            "BTC, дневные бары 2026 года: робот оставляет уровень 68\u202f839 от минимума "
            "8 февраля. Его почти точно подтверждает максимум 26 февраля — 68\u202f841,7; "
            "основной балл силы робот получает за рост от касания 20 августа. Считаете "
            "эту линию пригодной для торговли или здесь робот выделяет слабый уровень? "
            "Какой бар или участок для вас решающий?"
        ),
        "chart": "collateral_level_review_20261019/charts/BTC_68839.png",
        "chart_relative_to": "training",
        "source_review": "collateral_level_review_20261019/source_review.json",
        "no_exact_author_working_label_found": True,
        "unknown_is_not_negative": True,
        "sent_in_current_chat_via_request_user_input_async": True,
    }
    write(OUT / "questions.json", {
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "pending": [question], "resolved": [],
        "prior_resolved_questions": "post_PN_continuation_20261020/questions.json",
    })
    print("Active inputs frozen; one new question saved; labels unchanged.")


if __name__ == "__main__":
    main()
