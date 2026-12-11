"""Freeze active research inputs and the next unanswered bar question."""
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
T = ROOT / "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training"
BASE = T / "weak_68839_continuation_20261020"
PREFS = BASE / "source_preferences_v27.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    paths = [PREFS]
    for folder in ("candidate", "result"):
        paths.extend(p for p in (BASE / folder).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts)
    active = {rel(p): sha(p) for p in paths}
    runtime = read(BASE / "runtime_before.json")
    assert len(runtime) == 191 and all(sha(ROOT / p) == h for p, h in runtime.items())
    for name, data in (("active_inputs_before.json", active), ("runtime_before.json", runtime)):
        target = OUT / name
        if target.exists():
            assert read(target) == data, name
        else:
            write(target, data)
    for path in (ROOT / "AGENTS.md", ROOT / "TRAINING_HANDOFF.md",
                 T / "TRAINING_STATE.json", T / "NEXT_MODEL_TASKS.json"):
        target = OUT / "source_checkpoint" / path.name
        if target.exists():
            assert target.read_bytes() == path.read_bytes(), path
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
    question = dict(
        id="BTC_80092_Sep20_2026_working_origin",
        status="asked_awaiting_author", author_label="unknown",
        question="BTC, минимум 20 сентября 2026 — 80 092,3. Робот оставляет этот уровень "
                 "из-за касания 20 сентября и роста 21 сентября. Вы считаете его самостоятельным "
                 "рабочим уровнем? Если нет, почему этот бар не подходит?",
        chart="collateral_level_review_20261019/charts/BTC_80092.png",
        context="Пунктиром показана другая опора алгоритма — 80 267,8; "
                "авторского подтверждения её выбора пока нет.",
        exact_price=80092.3, origin_date_utc="2026-09-20",
        level_usage_change_allowed=False,
        note="No negative label, foreign-LP veto or neighboring-price rejection inferred.")
    write(OUT / "questions.json", dict(pending=[question], resolved=[]))
    print(json.dumps(dict(active_files=len(active), runtime_files=len(runtime),
                          pending_question=question["id"])))


if __name__ == "__main__":
    main()
