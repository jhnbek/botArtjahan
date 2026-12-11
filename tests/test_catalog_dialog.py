"""The saved catalog must remain offline and independent of the active chart."""
import os
from pathlib import Path
import sys
import threading
import time
import unittest
from contextlib import ExitStack
from copy import deepcopy
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'knowledge_bot'))
import desktop_app as ui
import catalog_dialog as catalog_ui
from catalog_data import load_catalog_review

MANIFEST = ROOT / '_knowledge_base/manual_reviews/scenarios_dzhahan_20260925/training/catalog_consumer_20261030/display_manifest.json'


class CatalogDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = ui.QtWidgets.QApplication.instance() or ui.QtWidgets.QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        cls.payload = load_catalog_review(manifest_path=MANIFEST)

    def setUp(self):
        self.stack = ExitStack()
        for method in ('_refresh_execution_state', '_refresh_scanner_feed'):
            self.stack.enter_context(patch.object(ui.MainWindow, method))
        self.stack.enter_context(patch.object(ui, 'build_level_feedback_statistics'))
        for name in ('feed_get_ohlc', 'build_live_kb_chart_review_packet'):
            self.stack.enter_context(patch.object(ui, name, side_effect=AssertionError(name)))
        for method in ('_on_fetch', '_on_analysis_done', '_on_submit_execution'):
            self.stack.enter_context(patch.object(ui.MainWindow, method, side_effect=AssertionError(method)))
        self.window = ui.MainWindow()
        self.window._timer.stop()

    def tearDown(self):
        self.window.close()
        self.app.processEvents()
        self.window.deleteLater()
        self.stack.close()

    def wait_for(self, condition):
        until = time.monotonic() + 5
        while not condition() and time.monotonic() < until:
            self.app.processEvents()
            time.sleep(.005)
        self.assertTrue(condition(), 'Qt operation did not finish')

    def test_button_opens_offline_and_preserves_chart_and_feedback(self):
        self.window.symbol_combo.setCurrentText('ETHUSDT')
        self.window.interval_combo.setCurrentText('1h')
        self.window._last_chart_packet = {'unchanged': True}
        self.window._review_bars = [{'unchanged': True}]
        self.window._inflection_levels = [{'price': 42}]
        self.window._manual_level_prices = [42]
        self.window._rejected_bsu_marks = {(42, 1)}
        before = deepcopy({k: getattr(self.window, k) for k in (
            '_last_chart_packet', '_review_bars', '_inflection_levels', '_manual_level_prices',
            '_rejected_bsu_marks', '_review_mode', '_active_chart_key')})
        journal = ui.USER_LEVEL_FEEDBACK_PATH
        journal_before = journal.read_bytes() if journal.exists() else None
        with patch.object(catalog_ui, 'load_catalog_review',
                          side_effect=lambda: load_catalog_review(manifest_path=MANIFEST)) as loader:
            self.window.show_catalog_btn.click()
            self.window._open_saved_formation_catalog()  # duplicate while loading
            self.wait_for(lambda: self.window._catalog_worker is None)
            self.assertEqual(loader.call_count, 1)
            dialog = self.window._catalog_dialog
            self.assertTrue(dialog.isVisible())
            self.assertTrue(self.window.show_catalog_btn.isEnabled())
            self.assertEqual(dialog.table.rowCount(), 20)
            self.assertEqual(dialog.selected_line.value(), 79423.5)
            self.assertIn('23.09.2026 06:00 UTC', dialog.archive_label.text())
            self.assertIn('Распил', dialog.detail.text())
            self.window.show_catalog_btn.click()
            self.assertIs(dialog, self.window._catalog_dialog)
            self.assertEqual(loader.call_count, 1)
        self.assertEqual(before, {k: getattr(self.window, k) for k in before})
        self.assertEqual(self.window.symbol_combo.currentText(), 'ETHUSDT')
        self.assertEqual(self.window.interval_combo.currentText(), '1h')
        self.assertEqual(journal_before, journal.read_bytes() if journal.exists() else None)

    def test_error_restores_button_and_retry_loads(self):
        with patch.object(catalog_ui, 'load_catalog_review', side_effect=ValueError('test invalid archive')):
            self.window.show_catalog_btn.click()
            self.wait_for(lambda: self.window._catalog_worker is None)
        self.assertIsNone(self.window._catalog_dialog)
        self.assertTrue(self.window.show_catalog_btn.isEnabled())
        self.assertIn('test invalid archive', self.window.statusBar().currentMessage())
        with patch.object(catalog_ui, 'load_catalog_review', return_value=self.payload):
            self.window.show_catalog_btn.click()
            self.wait_for(lambda: self.window._catalog_worker is None)
        self.assertTrue(self.window._catalog_dialog.isVisible())

    def test_close_during_load_defers_thread_destruction_and_does_not_show_dialog(self):
        started, release = threading.Event(), threading.Event()
        def blocked_load():
            started.set()
            if not release.wait(3):
                raise RuntimeError('Test loader was not released')
            return self.payload
        self.window.show()
        with patch.object(catalog_ui, 'load_catalog_review', side_effect=blocked_load):
            try:
                self.window.show_catalog_btn.click()
                self.wait_for(started.is_set)
                self.window.close()
                self.assertTrue(self.window.isVisible())
                self.assertTrue(self.window._closing_catalog)
            finally:
                release.set()
            self.wait_for(lambda: self.window._catalog_worker is None)
            self.assertFalse(self.window.isVisible())
            self.assertIsNone(self.window._catalog_dialog)

    def test_real_ohlc_markers_ranges_and_selection_do_not_change_payload(self):
        payload = deepcopy(self.payload)
        dialog = catalog_ui.CatalogDialog(payload, bar_item_type=ui.OHLCBarItem)
        try:
            dialog.show()
            self.app.processEvents()
            x, y = dialog.markers.getData()
            self.assertEqual(list(x), [467, 468, 547, 558])
            self.assertEqual(list(y), [79388.5, 79388.0, 79423.5, 79421.0])
            self.assertIn('04.05.2026 00:00 UTC', dialog.detail.text())
            dialog.range_combo.setCurrentIndex(1)
            lo, hi = dialog.plot.viewRange()[0]
            self.assertLess(lo, min(x))
            self.assertGreater(hi, max(x))
            dialog.show_working.setChecked(True)
            self.assertTrue(all(line.isVisible() for line in dialog.other_lines))
            chosen = next(i for i, row in enumerate(dialog.rows) if row['price'] == 88560.1)
            dialog.table.selectRow(chosen)
            self.assertEqual(dialog.selected_line.value(), 88560.1)
            self.assertIn('02.04.2025', dialog.detail.text())
            self.assertIn('Вход по сценарию не проверен', dialog.detail.text())
            dialog.range_combo.setCurrentIndex(2)
            lo, hi = dialog.plot.viewRange()[0]
            self.assertLessEqual(lo, 0)
            self.assertGreaterEqual(hi, 700)
            self.assertEqual(payload, self.payload)
        finally:
            dialog.close()
            dialog.deleteLater()

    def test_close_after_worker_exit_before_queued_callbacks_does_not_open_dialog(self):
        self.window.show()
        with patch.object(catalog_ui, 'load_catalog_review', return_value=self.payload), \
             patch.object(catalog_ui, 'CatalogDialog') as dialog_type:
            self.window.show_catalog_btn.click()
            # Deliberately finish the thread without dispatching its queued Qt signals.
            self.assertTrue(self.window._catalog_worker.wait(3000))
            self.window.close()
            self.assertTrue(self.window._closing_catalog)
            self.wait_for(lambda: self.window._catalog_worker is None)
            dialog_type.assert_not_called()
            self.assertFalse(self.window.isVisible())


if __name__ == '__main__':
    unittest.main()
