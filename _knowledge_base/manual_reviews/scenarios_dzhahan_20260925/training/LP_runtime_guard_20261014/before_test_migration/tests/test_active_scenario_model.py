from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from knowledge_bot import active_scenario_model as active
from knowledge_bot.unified_setup_pipeline import AUTHOR_ATR_SCHEMA, SCHEMA, schema_feature_names


def encoded(value):
    return (json.dumps(value, ensure_ascii=False) + "\n").encode("utf8")


def valid_model():
    names = list(schema_feature_names(AUTHOR_ATR_SCHEMA))
    return dict(feature_schema=AUTHOR_ATR_SCHEMA, feature_names=names,
                classes=["wait", "short", "long"], mean=[0.0]*len(names),
                scale=[1.0]*len(names), weights=[[0.0]*3 for _ in names],
                bias=[0.0]*3, research_only=True, automatic_order_execution_allowed=False)


class ActiveModelBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="active_model_test_", dir=active.ROOT / "tests")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.model_path = self.directory / "model.json"
        self.manifest_path = self.directory / "active.json"
        self.model = valid_model()
        self.write_model(self.model)

    def write_model(self, model):
        self.model_path.write_bytes(encoded(model))
        self.manifest = dict(schema=active.MANIFEST_SCHEMA,
            model_path=self.model_path.relative_to(active.ROOT).as_posix(),
            model_sha256=hashlib.sha256(self.model_path.read_bytes()).hexdigest(),
            feature_schema=AUTHOR_ATR_SCHEMA, automatic_order_execution_allowed=False)
        self.write_manifest()

    def write_manifest(self):
        self.manifest_path.write_bytes(encoded(self.manifest))

    def test_valid_binding_and_default_pointer(self):
        with patch.object(active, "DEFAULT_MANIFEST_PATH", self.manifest_path):
            self.assertEqual(active.load_active_model(), self.model)
        self.assertEqual(active.load_active_model(self.manifest_path), self.model)

    def test_missing_or_changed_model_fails_without_executor_fallback(self):
        self.model_path.write_bytes(self.model_path.read_bytes() + b" ")
        with patch.object(active, "predict_with_author_daily_atr") as executor:
            with self.assertRaisesRegex(ValueError, "SHA256_mismatch"):
                active.predict_active_scenario([], [], 100.0, 0, 0,
                                                manifest_path=self.manifest_path)
            executor.assert_not_called()
        self.model_path.unlink()
        with self.assertRaises(FileNotFoundError):
            active.load_active_model(self.manifest_path)
        with self.assertRaises(FileNotFoundError):
            active.load_active_model(self.directory / "absent.json")

    def test_legacy_schema_is_rejected_even_with_correct_hash(self):
        self.model["feature_schema"] = SCHEMA
        self.write_model(self.model)
        with self.assertRaisesRegex(ValueError, "requires_author_ATR_feature_schema"):
            active.load_active_model(self.manifest_path)
        self.manifest["feature_schema"] = SCHEMA
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "manifest_requires_author_ATR"):
            active.load_active_model(self.manifest_path)

    def test_rejects_external_absolute_and_parent_model_paths(self):
        for path in (str(self.model_path), "../model.json", "C:model.json", "/tmp/model.json"):
            with self.subTest(path=path):
                self.manifest["model_path"] = path
                self.write_manifest()
                with self.assertRaisesRegex(ValueError, "repository_relative"):
                    active.load_active_model(self.manifest_path)
        with tempfile.TemporaryDirectory() as external:
            outside = Path(external) / "active.json"
            outside.write_bytes(encoded(self.manifest))
            with self.assertRaisesRegex(ValueError, "manifest_outside_repository"):
                active.load_active_model(outside)

    def test_manifest_flags_and_digest_are_strict(self):
        for key, value in (("automatic_order_execution_allowed", 0),
                           ("automatic_order_execution_allowed", True),
                           ("schema", "old"), ("model_sha256", "not-a-digest")):
            with self.subTest(key=key, value=value):
                self.write_model(self.model)
                self.manifest[key] = value
                self.write_manifest()
                with self.assertRaises(ValueError):
                    active.load_active_model(self.manifest_path)

    def test_malformed_json_and_ambiguous_keys_fail_closed(self):
        self.manifest_path.write_text('{"schema": 1, "schema": 2}', encoding="utf8")
        with self.assertRaisesRegex(ValueError, "duplicate_json_key"):
            active.load_active_model(self.manifest_path)
        self.manifest_path.write_text("[]", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "must_be_object"):
            active.load_active_model(self.manifest_path)
        self.manifest_path.write_text("{", encoding="utf8")
        with self.assertRaises(ValueError):
            active.load_active_model(self.manifest_path)

    def test_model_shape_flags_and_nonfinite_parameters_fail_closed(self):
        for change in (lambda m: m.update(scale=[0.0]*185),
                       lambda m: m.update(weights=[[0.0]]*185),
                       lambda m: m.update(automatic_order_execution_allowed=True),
                       lambda m: m.update(bias=[float("nan"), 0.0, 0.0])):
            with self.subTest(change=change):
                model = valid_model()
                change(model)
                self.write_model(model)
                with self.assertRaises(ValueError):
                    active.load_active_model(self.manifest_path)

    def test_prediction_preserves_reviews_and_lifetime_and_adds_provenance(self):
        review = {"source_ref": "fixture", "known_at_ms": 123}
        event = {"price": 101.0, "observed_at_ms": 456}
        base = dict(research_only=True, automatic_order_execution_allowed=False,
                    action="wait", execution_signal=False,
                    setup_expiry={"lifetime_ms": 30*3600000, "deadline_ms": 999},
                    setup_cycle="unchanged", reason="fixture")
        kwargs = dict(manifest_path=self.manifest_path, daily_direction_review=review,
                      confirmation_zone_review=review, no_reaction_review=review,
                      direction_prerequisite_review=review, intraday_accumulation_review=review,
                      h1_false_breakout_review=review, reverse_lp_atr_review=review,
                      entry_family_review=review, hourly_direction_review=review,
                      market_symbol="TESTUSDT", market_category="linear", price_event=event,
                      level_bounds=[99.0, 101.0], entry_policy="fixture_policy")
        with patch.object(active, "predict_with_author_daily_atr", return_value=deepcopy(base)) as executor:
            result = active.predict_active_scenario([], [], 100.0, 456, 123, **kwargs)
        self.assertEqual(executor.call_args.args[-1], self.model)
        self.assertEqual(executor.call_args.kwargs, {k: v for k, v in kwargs.items() if k != "manifest_path"})
        self.assertEqual({k: v for k, v in result.items() if k != "active_model"}, base)
        self.assertEqual(result["active_model"]["model_sha256"], self.manifest["model_sha256"])
        self.assertFalse(result["active_model"]["legacy_fallback_used"])

    def test_no_model_or_scale_override_and_no_order_enablement(self):
        for override in (dict(model=self.model), dict(feature_schema=SCHEMA),
                         dict(daily_scale_method="legacy_prior_TR14")):
            with self.assertRaises(TypeError):
                active.predict_active_scenario([], [], 100.0, 0, 0,
                    manifest_path=self.manifest_path, **override)
        with patch.object(active, "predict_with_author_daily_atr", return_value={
                "research_only": True, "automatic_order_execution_allowed": True}):
            with self.assertRaisesRegex(ValueError, "must_remain_research_only"):
                active.predict_active_scenario([], [], 100.0, 0, 0,
                                                manifest_path=self.manifest_path)


class ActualAuthorModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from knowledge_bot.align_scenario_market import COLLECTION
        from tests.corpus_fixture import load_prepared_cases
        from knowledge_bot.evaluate_market_scenario_pipeline import load_case_history
        cls.training = COLLECTION / "training"
        cls.model_path = cls.training / "d1_tie260_quarantine_20261008/model.json"
        if not cls.model_path.exists():
            raise unittest.SkipTest("Versioned author-ATR training artifact not available")
        cls.model = json.loads(cls.model_path.read_text(encoding="utf8"))
        cases, _, _ = load_prepared_cases(COLLECTION)
        cls.case = next(row for row in cases if row["scenario_id"] == 215)
        cls.daily = load_case_history(COLLECTION, cls.case, "daily")
        cls.hourly = load_case_history(COLLECTION, cls.case, "hourly")
        state = json.loads((cls.training / "TRAINING_STATE.json").read_text(encoding="utf8"))
        cls.reviews = {key: json.loads((cls.training / path).read_text(encoding="utf8")).get("215")
                       for key, path in state["current_context_review_inputs"].items()}
        rows = (cls.training / "d1_tie260_quarantine_20261008/training_states.jsonl").read_bytes().splitlines()
        example = next(json.loads(line) for line in rows if json.loads(line)["scenario_id"] == 215)
        cls.bounds = example["snapshot"]["sides"]["long"]["confirmation"]["level_bounds"]

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="active_author_actual_", dir=active.ROOT / "tests")
        self.addCleanup(self.temp.cleanup)
        self.manifest = Path(self.temp.name) / "active.json"
        self.manifest.write_bytes(encoded(dict(schema=active.MANIFEST_SCHEMA,
            model_path=self.model_path.relative_to(active.ROOT).as_posix(),
            model_sha256=hashlib.sha256(self.model_path.read_bytes()).hexdigest(),
            feature_schema=AUTHOR_ATR_SCHEMA, automatic_order_execution_allowed=False)))
        self.known = self.case["signal_d1_open_time_ms"] + 86400000
        self.cutoff = self.known + 9*3600000
        self.kwargs = dict(level_bounds=self.bounds, market_symbol=self.case["market_symbol"],
                           market_category=self.case["market_category"], **self.reviews)

    def predict(self, daily=None, hourly=None, cutoff=None):
        return active.predict_active_scenario(
            self.daily if daily is None else daily, self.hourly if hourly is None else hourly,
            self.case["level"], self.cutoff if cutoff is None else cutoff,
            self.case["signal_d1_open_time_ms"], manifest_path=self.manifest, **self.kwargs)

    def test_actual215_parity_and_future_bars_do_not_change_decision(self):
        from knowledge_bot.scenario_author_daily_atr import predict_with_author_daily_atr
        direct = predict_with_author_daily_atr(self.daily, self.hourly, self.case["level"],
            self.cutoff, self.case["signal_d1_open_time_ms"], self.model, **self.kwargs)
        loaded = self.predict()
        self.assertEqual({k: v for k, v in loaded.items() if k != "active_model"}, direct)
        self.assertEqual(loaded["action"], "wait")
        altered_d, altered_h = deepcopy(self.daily), deepcopy(self.hourly)
        for bars, cutoff in ((altered_d, self.known), (altered_h, self.cutoff)):
            for bar in bars:
                if bar["close_time_ms"] > cutoff:
                    for key in ("open", "high", "low", "close"):
                        bar[key] *= 3.0
        self.assertEqual(self.predict(altered_d, altered_h), loaded)
        self.assertEqual(loaded["active_model"]["feature_schema"], AUTHOR_ATR_SCHEMA)

    def test_original30h_deadline_preserved_with_actual_model(self):
        result = self.predict(cutoff=self.known + 30*3600000)
        self.assertFalse(result["execution_signal"])
        self.assertEqual(result["action"], "wait")
        self.assertEqual(result["setup_expiry"]["deadline_ms"], self.known + 30*3600000)
        self.assertTrue(result["setup_expiry"]["expired"])
        self.assertFalse(result["automatic_order_execution_allowed"])


if __name__ == "__main__":
    unittest.main()
