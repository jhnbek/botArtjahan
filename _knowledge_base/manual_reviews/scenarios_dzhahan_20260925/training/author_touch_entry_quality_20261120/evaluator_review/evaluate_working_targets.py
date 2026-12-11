"""Stage-local combined evaluator with strict JSON Pointer array support.

All legacy evaluation and supplemental selection logic is imported unchanged.
Only source-quote pointer traversal is adapted; no trading code is involved.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
T = OUT.parent
ROOT = next(p for p in OUT.parents if (p / "knowledge_bot").is_dir())
PREV = T / "own_reaction_quality_20261120/public_result"
FROZEN = T / "remaining_strength_review_20261020"
LEGACY = T / "confirmed_limit_strength_20261019/evaluate_working_targets.py"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_json_pointer(document, pointer):
    """Resolve RFC 6901 tokens, failing closed on invalid array references."""
    if not isinstance(pointer, str):
        raise ValueError("source_pointer_must_be_string")
    if pointer == "":
        return document
    if not pointer.startswith("/"):
        raise ValueError("source_pointer_requires_leading_slash")
    value = document
    for token in pointer[1:].split("/"):
        if re.search(r"~(?:[^01]|$)", token):
            raise ValueError("source_pointer_invalid_escape")
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            if key not in value:
                raise ValueError("source_pointer_missing_key")
            value = value[key]
        elif isinstance(value, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", key):
                raise ValueError("source_pointer_invalid_array_index")
            # Bound before conversion, including adversarial huge integer tokens.
            limit = str(len(value) - 1)
            if not value or len(key) > len(limit) or (len(key) == len(limit) and key > limit):
                raise ValueError("source_pointer_array_index_out_of_bounds")
            value = value[int(key)]
        else:
            raise ValueError("source_pointer_scalar_traversal")
    return value


def patched_supplemental():
    module = load_module("_v41_frozen_selection_overrides", FROZEN / "evaluate_selection_overrides.py")

    def verify_override_source(preferences, label):
        source = preferences["sources"][label["source_id"]]
        # Preserve the frozen reader: hash validation precedes quote validation.
        actual = module.read(source["path"], source["sha256"])
        if "json_pointer" in source and "quote" in source:
            if resolve_json_pointer(actual, source["json_pointer"]) != source["quote"]:
                raise ValueError("source_quote_mismatch")
        for key in ("question", "answer"):
            if key in source and (not isinstance(actual, dict) or actual.get(key) != source[key]):
                raise ValueError("source_" + key + "_mismatch")
        return source

    module.verify_override_source = verify_override_source
    return module


legacy = load_module("_v41_frozen_working_constraints", LEGACY)


def evaluate_paths(*, preferences, preselection, snapshot, working_selection,
                   symbol, interval, preselection_offset=152):
    sources = legacy.Sources(ROOT)
    prefs, raw, snap, working = [sources.read(Path(p)) for p in (
        preferences, preselection, snapshot, working_selection)]
    prior = legacy.evaluate(prefs, raw, snap, working, sources, offset=preselection_offset)
    supplemental = patched_supplemental()
    extra = supplemental.evaluate(prefs, snap, working, symbol=symbol, interval=interval)
    bindings = dict(sources.bindings)
    bindings.update(supplemental.HASHES)
    for path in (Path(__file__), Path(supplemental.__file__),
                 FROZEN / "evaluate_working_targets.py", FROZEN / "prepare.py",
                 LEGACY, legacy.PARENT_PATH, legacy.parent.LEGACY_PATH):
        bindings[rel(path)] = sha(path)
    return dict(
        schema="combined_author_working_and_selection_overrides_v1",
        legacy_evaluation=prior, selection_overrides_evaluation=extra,
        passes_all_author_constraints=bool(prior["passes_all_author_constraints"] and extra["passes"]),
        objective_complete=False, role_strength_annotations_evaluated=False,
        source_hashes=bindings, runtime_or_preferences_changed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preferences", type=Path, default=OUT / "source_preferences_v41.json")
    parser.add_argument("--preselection", type=Path, default=PREV / "preselection.json")
    parser.add_argument("--snapshot", type=Path, default=PREV / "snapshot.json")
    parser.add_argument("--working-selection", type=Path, default=PREV / "working_selection.json")
    parser.add_argument("--preselection-offset", type=int, default=152)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--interval", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    kwargs = vars(args).copy()
    output = kwargs.pop("output")
    result = evaluate_paths(**kwargs)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prior = result["legacy_evaluation"]
    extra = result["selection_overrides_evaluation"]
    print(json.dumps(dict(working=extra["working_count"],
        passes_all_author_constraints=result["passes_all_author_constraints"],
        legacy_failed_unary_ids=prior["failed_unary_ids"],
        failed_selection_override_ids=extra["failed_selection_override_ids"])))
    return 0 if result["passes_all_author_constraints"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
