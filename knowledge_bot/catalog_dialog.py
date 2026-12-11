"""An offline, read-only review of a saved formation catalog."""
from __future__ import annotations

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from catalog_data import load_catalog_review, utc_label


def price_label(value):
    return f'{value:,.2f}'.rstrip('0').rstrip('.').replace(',', ' ').replace('.', ',')


class CatalogLoadWorker(QtCore.QThread):
    loaded = QtCore.Signal(dict)
    failed = QtCore.Signal(str)

    def run(self):
        try:
            payload = load_catalog_review()
            if not self.isInterruptionRequested():
                self.loaded.emit(payload)
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.failed.emit(str(exc))


class _Dates(pg.AxisItem):
    def __init__(self, bars):
        super().__init__('bottom')
        self.bars = bars

    def tickStrings(self, values, scale, spacing):
        return [utc_label(self.bars[round(v)]['open_time_ms'], True)
                if 0 <= round(v) < len(self.bars) else '' for v in values]


class CatalogDialog(QtWidgets.QDialog):
    def __init__(self, payload, *, bar_item_type, parent=None):
        super().__init__(parent)
        self.payload = payload
        self.rows, self.bars = payload['rows'], payload['bars']
        self.setWindowTitle('Каталог обучения — сохранённый разбор уровней')
        self.resize(1360, 840)
        outer = QtWidgets.QVBoxLayout(self)
        scope = payload['scope']
        title = QtWidgets.QLabel(f"{scope['symbol']} · D1 · {scope['exchange'].title()}")
        title.setStyleSheet('font-size:20px; font-weight:600; padding:5px;')
        outer.addWidget(title)
        self.archive_label = QtWidgets.QLabel(
            f"Архивный расчёт на {payload['as_of_label']}. Статусы относятся к этой дате.")
        self.archive_label.setStyleSheet('background:#fff3cf; color:#634500; padding:8px;')
        self.archive_label.setWordWrap(True)
        outer.addWidget(self.archive_label)
        split = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        outer.addWidget(split, 1)
        left = QtWidgets.QWidget()
        left_layout = QtWidgets.QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        self.table = QtWidgets.QTableWidget(len(self.rows), 2)
        self.table.setHorizontalHeaderLabels(['Уровень', 'Основание'])
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        for i, row in enumerate(self.rows):
            for j, value in enumerate((price_label(row['price']), row['group_label'])):
                item = QtWidgets.QTableWidgetItem(value)
                item.setToolTip(row['readiness']['label_ru'])
                self.table.setItem(i, j, item)
        left_layout.addWidget(self.table, 1)
        self.detail = QtWidgets.QLabel()
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(QtCore.Qt.PlainText)
        self.detail.setStyleSheet('padding:8px; background:#eef3f9; color:#142738;')
        left_layout.addWidget(self.detail)
        note = QtWidgets.QLabel(
            f"Каталог пока частичный. Неподтверждённых кандидатов: {payload['pending_candidate_count']}.\n"
            'Наличие уровня само по себе не является точкой входа.')
        note.setWordWrap(True)
        left_layout.addWidget(note)
        split.addWidget(left)
        right = QtWidgets.QWidget()
        right_layout = QtWidgets.QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel('Период:'))
        self.range_combo = QtWidgets.QComboBox()
        for label, key in [('Последние 90 дней', 'recent'), ('Касания уровня', 'contacts'),
                           ('Вся история', 'all')]:
            self.range_combo.addItem(label, key)
        controls.addWidget(self.range_combo)
        self.show_working = QtWidgets.QCheckBox('Другие рабочие уровни')
        controls.addWidget(self.show_working)
        controls.addStretch()
        right_layout.addLayout(controls)
        self.plot = pg.PlotWidget(axisItems={'bottom': _Dates(self.bars)}, background='#fbfcfe')
        self.plot.showGrid(x=True, y=True, alpha=0.16)
        self.plot.setLabel('left', 'Цена, USDT')
        self.plot.setLabel('bottom', 'Дневные бары · UTC')
        self.plot.getPlotItem().setMenuEnabled(False)
        data = [(i, b['open'], b['high'], b['low'], b['close']) for i, b in enumerate(self.bars)]
        self.bar_item = bar_item_type(data)
        self.plot.addItem(self.bar_item)
        self.other_lines = []
        for row in self.rows:
            if row['group'] == 'working':
                line = pg.InfiniteLine(row['price'], angle=0, movable=False,
                    pen=pg.mkPen('#b2bcc8', width=1, style=QtCore.Qt.DashLine))
                self.plot.addItem(line)
                line.hide()
                self.other_lines.append(line)
        self.selected_line = pg.InfiniteLine(angle=0, movable=False,
                                            pen=pg.mkPen('#2364d2', width=2))
        self.plot.addItem(self.selected_line)
        self.markers = pg.ScatterPlotItem(size=11, symbol='o', pen=pg.mkPen('#2364d2', width=2),
                                         brush=pg.mkBrush(255, 255, 255, 190))
        self.plot.addItem(self.markers)
        right_layout.addWidget(self.plot, 1)
        self.cursor_label = QtWidgets.QLabel('Наведите курсор на бар: дата и цены появятся здесь.')
        self.cursor_label.setMinimumHeight(24)
        right_layout.addWidget(self.cursor_label)
        split.addWidget(right)
        split.setSizes([340, 980])
        self.table.currentCellChanged.connect(self._select)
        self.range_combo.currentIndexChanged.connect(self._set_range)
        self.show_working.toggled.connect(self._toggle_working)
        self._mouse_proxy = pg.SignalProxy(self.plot.scene().sigMouseMoved, rateLimit=25,
                                           slot=self._mouse_moved)
        default = next((i for i, row in enumerate(self.rows) if row['group'] == 'formation'), 0)
        self.table.selectRow(default)

    def _select(self, row, *_):
        if not 0 <= row < len(self.rows):
            return
        record = self.rows[row]
        self.selected_line.setPos(record['price'])
        self.markers.setData(x=[c['index'] for c in record['contacts']],
                             y=[c['price'] for c in record['contacts']])
        dates = ', '.join(utc_label(self.bars[c['index']]['open_time_ms'], True)
                          for c in record['contacts'])
        text = f"{price_label(record['price'])}\n{record['readiness']['label_ru']}\n\n"
        text += ('Касания группы: ' if record['group'] == 'formation' else 'Опора рабочего уровня: ') + dates
        if record['known_at_ms'] is not None:
            text += f"\nГруппа подтверждена после закрытия баров: {utc_label(record['known_at_ms'])}"
        text += '\n\nДля ТВХ нужна отдельная проверка сценария.'
        self.detail.setText(text)
        self._set_range()

    def _set_range(self, *_):
        i = self.table.currentRow()
        if not 0 <= i < len(self.rows):
            return
        record = self.rows[i]
        mode = self.range_combo.currentData()
        lo, hi = 0, len(self.bars) - 1
        if mode == 'recent':
            lo = max(0, hi - 89)
        elif mode == 'contacts':
            indices = [c['index'] for c in record['contacts']]
            lo, hi = max(0, min(indices) - 12), min(hi, max(indices) + 15)
        selected = self.bars[lo:hi+1]
        ymin = min(record['price'], min(b['low'] for b in selected))
        ymax = max(record['price'], max(b['high'] for b in selected))
        margin = max((ymax - ymin) * .06, ymax * .001)
        self.plot.setXRange(lo - 1, hi + 1, padding=0)
        self.plot.setYRange(ymin - margin, ymax + margin, padding=0)

    def _toggle_working(self, visible):
        for line in self.other_lines:
            line.setVisible(visible)

    def _mouse_moved(self, event):
        pos = event[0]
        if not self.plot.sceneBoundingRect().contains(pos):
            return
        index = round(self.plot.getViewBox().mapSceneToView(pos).x())
        if 0 <= index < len(self.bars):
            bar = self.bars[index]
            self.cursor_label.setText(
                f"{utc_label(bar['open_time_ms'], True)}   " + '   '.join(
                    f'{title}: {price_label(bar[key])}' for title, key in
                    [('Откр.', 'open'), ('Макс.', 'high'), ('Мин.', 'low'), ('Закр.', 'close')]))
