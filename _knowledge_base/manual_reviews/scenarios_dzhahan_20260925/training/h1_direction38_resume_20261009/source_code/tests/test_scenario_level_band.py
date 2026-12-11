from copy import deepcopy
import hashlib
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from knowledge_bot.scenario_level_band import level_band_from_alignment
from knowledge_bot.scenario_market_match import price_at_y


class LevelBandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'images').mkdir()
        self.path = self.root / 'images/1H_7.jpg'
        rgb = np.full((64, 80, 3), 220, dtype=np.uint8)
        rgb[20:22, :, :] = (0, 0, 255)
        rgb[40:42, :, :] = (0, 0, 255)
        # Lossless bytes keep these small fixtures independent of JPEG settings.
        Image.fromarray(rgb).save(self.path, format='PNG')
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.row = dict(
            scenario_id=7, accepted=True, symbol='TESTUSDT', category='linear',
            interval_ms=3_600_000, cache_file='training/bybit_history/test.json',
            price_axis_scale='log', price_axis_slope=.01,
            price_axis_intercept=math.log(100),
            fingerprint=dict(source_sha256=digest, width=80, height=64,
                             levels_y=[20.5, 40.5]),
        )
        self.case = dict(
            scenario_id=7, market_symbol='TESTUSDT', market_category='linear',
            level_method='reviewed_existing_blue_level', level_y=40.5,
            level=price_at_y(self.row, 40.5),
            source_hourly_cache=self.row['cache_file'],
            source_images_sha256={'images/1H_7.jpg': digest},
        )

    def test_log_bounds_use_selected_line_cells_not_other_line(self):
        band = level_band_from_alignment(self.root, self.case, self.row)
        self.assertEqual(band['status'], 'supplied_line_pixel_support')
        self.assertEqual(band['source']['blue_rows'], [40, 41])
        self.assertEqual(band['source']['pixel_support_y'], [39.5, 41.5])
        self.assertAlmostEqual(band['lower'], 100 * math.exp(-.415))
        self.assertAlmostEqual(band['upper'], 100 * math.exp(-.395))
        self.assertLess(band['lower'], self.case['level'])
        self.assertGreater(band['upper'], self.case['level'])
        self.assertFalse(band['guaranteed_true_level_interval'])
        self.assertTrue(band['calibration_is_retrospective'])
        self.assertFalse(band['source']['atr_buffer_used'])
        # A low only 0.3 pixels above the center is inside line support.
        near_low = price_at_y(self.row, 40.2)
        self.assertGreater(near_low, self.case['level'])
        self.assertLess(near_low, band['upper'])

    def test_linear_mapping_and_other_selected_line(self):
        self.row.update(price_axis_scale='linear', price_axis_intercept=100.,
                        price_axis_slope=2.)
        self.case.update(level_y=20.5, level=59.)
        band = level_band_from_alignment(self.root, self.case, self.row)
        self.assertEqual((band['lower'], band['upper']), (57., 61.))
        self.assertEqual(band['source']['blue_rows'], [20, 21])

    def test_level_reconstruction_mismatch_rejected(self):
        self.case['level'] *= 1.0001
        with self.assertRaisesRegex(ValueError, 'reconstructed_level_mismatch'):
            level_band_from_alignment(self.root, self.case, self.row)

    def test_changed_image_and_changed_provenance_rejected(self):
        self.case['source_images_sha256']['images/1H_7.jpg'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'image_provenance_mismatch'):
            level_band_from_alignment(self.root, self.case, self.row)
        self.case['source_images_sha256']['images/1H_7.jpg'] = self.row['fingerprint']['source_sha256']
        self.path.write_bytes(self.path.read_bytes() + b'changed')
        with self.assertRaisesRegex(ValueError, 'image_hash_mismatch'):
            level_band_from_alignment(self.root, self.case, self.row)

    def test_identity_and_selected_line_mismatches_rejected(self):
        for key, value, error in (
            ('scenario_id', 8, 'scenario_mismatch'),
            ('symbol', 'OTHERUSDT', 'market_identity_mismatch'),
            ('cache_file', 'different.json', 'market_cache_mismatch'),
        ):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, error):
                    level_band_from_alignment(self.root, self.case, {**self.row, key: value})
        wrong = deepcopy(self.row)
        wrong['fingerprint']['levels_y'] = [20.5]
        with self.assertRaisesRegex(ValueError, 'selected_line_mismatch'):
            level_band_from_alignment(self.root, self.case, wrong)

    def test_fingerprint_line_must_exist_in_same_hashed_image(self):
        self.row['fingerprint']['levels_y'] = [30.5]
        self.case.update(level_y=30.5, level=price_at_y(self.row, 30.5))
        with self.assertRaisesRegex(ValueError, 'selected_image_line_mismatch'):
            level_band_from_alignment(self.root, self.case, self.row)

    def test_unsupported_source_is_explicitly_unavailable(self):
        variants = [
            ({**self.case, 'level_method': 'external_exact_price'}, self.row),
            (self.case, None),
            (self.case, {**self.row, 'accepted': False}),
            (self.case, {**self.row, 'interval_ms': 86_400_000}),
            (self.case, {**self.row, 'price_axis_scale': 'unknown'}),
        ]
        for case, row in variants:
            with self.subTest(case=case['level_method'], row=row):
                band = level_band_from_alignment(self.root, case, row)
                self.assertEqual(band['status'], 'unavailable')
                self.assertIsNone(band['lower'])
                self.assertIsNone(band['upper'])
                self.assertTrue(band['reason'])


if __name__ == '__main__':
    unittest.main()
