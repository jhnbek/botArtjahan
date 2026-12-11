"""Strict current research entry point; historical models remain explicit inputs.

The manifest, model hash and feature schema are one binding. A missing or
invalid binding fails closed rather than selecting an older model. This API
does not place orders and does not change signal lifetime or review scope.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PureWindowsPath
import re

from .scenario_author_daily_atr import predict_with_author_daily_atr
from .scenario_automatic_confirmation_zone import AUTO_POLICY
from .unified_setup_pipeline import (
    AUTHOR_ATR_SCHEMA, action_probabilities, schema_feature_names,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST_PATH = ROOT / (
    "_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/"
    "ACTIVE_SCENARIO_MODEL.json"
)
MANIFEST_SCHEMA = "active_author_ATR_scenario_model_v1"


def _contained(path, kind):
    resolved = Path(path).resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ValueError(f"active_{kind}_outside_repository")
    return resolved


def _json_object(data, kind):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"active_{kind}_duplicate_json_key")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"active_{kind}_nonfinite_json_constant")

    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs,
                       parse_constant=reject_constant)
    if not isinstance(value, dict):
        raise ValueError(f"active_{kind}_must_be_object")
    return value


def _load_active_bundle(manifest_path=None):
    path = _contained(DEFAULT_MANIFEST_PATH if manifest_path is None else manifest_path,
                      "manifest")
    manifest_bytes = path.read_bytes()
    manifest = _json_object(manifest_bytes, "manifest")
    if (manifest.get("schema") != MANIFEST_SCHEMA
            or manifest.get("feature_schema") != AUTHOR_ATR_SCHEMA
            or manifest.get("automatic_order_execution_allowed") is not False):
        raise ValueError("active_manifest_requires_author_ATR_research_schema")
    relative = manifest.get("model_path")
    digest = manifest.get("model_sha256")
    if (not isinstance(relative, str) or not relative.strip()
            or Path(relative).is_absolute() or PureWindowsPath(relative).drive
            or PureWindowsPath(relative).root
            or ".." in Path(relative.replace("\\", "/")).parts):
        raise ValueError("active_model_path_must_be_repository_relative")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None:
        raise ValueError("active_manifest_invalid_model_SHA256")
    model_path = _contained(ROOT / relative, "model")
    # Read once: the bytes checked here are exactly the bytes deserialized.
    model_bytes = model_path.read_bytes()
    actual = hashlib.sha256(model_bytes).hexdigest()
    if actual != digest.lower():
        raise ValueError("active_model_SHA256_mismatch")
    model = _json_object(model_bytes, "model")
    if model.get("feature_schema") != AUTHOR_ATR_SCHEMA:
        raise ValueError("active_model_requires_author_ATR_feature_schema")
    # Validate names, classes, shapes, finite parameters and research flags
    # before any market observation is used. No fitting occurs in this API.
    action_probabilities({name: 0.0 for name in schema_feature_names(AUTHOR_ATR_SCHEMA)}, model)
    provenance = dict(
        manifest_path=path.relative_to(ROOT).as_posix(),
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        model_path=model_path.relative_to(ROOT).as_posix(),
        model_sha256=actual,
        feature_schema=AUTHOR_ATR_SCHEMA,
        selected_by="explicit_active_research_manifest",
        legacy_fallback_used=False,
        automatic_order_execution_allowed=False,
    )
    return model, provenance


def load_active_model(manifest_path=None):
    """Load only the hash-bound author-ATR model selected by the manifest."""
    model, _ = _load_active_bundle(manifest_path)
    return model


def predict_active_scenario(daily, hourly, level, cutoff, signal_daily_open, *,
        manifest_path=None, entry_policy=AUTO_POLICY, h1_false_breakout_review=None,
        reverse_lp_atr_review=None, level_bounds=None, price_event=None,
        intraday_accumulation_review=None, direction_prerequisite_review=None,
        no_reaction_review=None, market_symbol=None, market_category=None,
        confirmation_zone_review=None, daily_direction_review=None, entry_family_review=None,
        hourly_direction_review=None, intrahour_minutes=(), conditional_local_level=False):
    """Run current research rules with the active model, never caller weights.

    There is deliberately no model, feature-schema or daily-scale override.
    Reviews and price events keep the validation and causal gates of the
    existing author-ATR executor; the original 30-hour lifetime is unchanged.
    Daily chop uses completed D1 bars at both local and working levels.
    During an ordinary breakout the most recently completed D1 supplies the
    context. Its open is signal_daily_open; the current session can still be open.
    """
    model, provenance = _load_active_bundle(manifest_path)
    result = predict_with_author_daily_atr(
        daily, hourly, level, cutoff, signal_daily_open, model,
        entry_policy=entry_policy, h1_false_breakout_review=h1_false_breakout_review,
        reverse_lp_atr_review=reverse_lp_atr_review, level_bounds=level_bounds,
        price_event=price_event, intraday_accumulation_review=intraday_accumulation_review,
        direction_prerequisite_review=direction_prerequisite_review,
        no_reaction_review=no_reaction_review, market_symbol=market_symbol,
        market_category=market_category, confirmation_zone_review=confirmation_zone_review,
        daily_direction_review=daily_direction_review,
        entry_family_review=entry_family_review,
        hourly_direction_review=hourly_direction_review, intrahour_minutes=intrahour_minutes,
        conditional_local_level=conditional_local_level,
    )
    if (not isinstance(result, dict)
            or result.get("automatic_order_execution_allowed") is not False
            or result.get("research_only") is not True):
        raise ValueError("active_executor_must_remain_research_only")
    return {**result, "active_model": provenance}
