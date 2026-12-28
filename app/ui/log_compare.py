"""Side-by-side comparison from the Log Bank."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QVBoxLayout

from ..core import logbank, texts
from ..core.analysis import Analysis, fmt_t
from ..core.knowledge import mode_name
from ..core.loader import load
from .common import button, label, run_bg
from .i18n import lang, t


COPY = {
    'compare': ('Uçuşları karşılaştır', 'Compare flights', 'قارن الرحلات'),
    'pick': ('Karşılaştırılacak kaydı seçin', 'Choose the flight to compare', 'اختر الرحلة للمقارنة'),
    'none': ('Bu araç için karşı sınıfta kayıt yok.', 'No opposite-outcome record for this vehicle.', 'لا يوجد سجل بنتيجة مقابلة لهذه المركبة.'),
    'same_airframe': ('Aynı uçak doğrulandı', 'Same airframe confirmed', 'تم التحقق من أنها الطائرة نفسها'),
    'same_thread': ('Aynı konu · uçak eşleşmesi doğrulanmadı', 'Same thread · airframe match unverified', 'نفس الموضوع · لم يثبت تطابق الطائرة'),
    'same_vehicle': ('Aynı araç türü', 'Same vehicle type', 'نفس نوع المركبة'),
    'start': ('Kayıt başlangıcı', 'Recording start', 'بداية التسجيل'),
    'takeoff': ('Kalkış', 'Takeoff', 'الإقلاع'),
    'drive': ('Hareket başlangıcı', 'Drive start', 'بداية الحركة'),
    'alignment': ('İki kayıtta aynı olayı seçin. Seçtiğiniz an her iki grafikte 0 saniyedir.',
                  'Choose the same event in both logs. Each selected event is at 0 seconds.',
                  'اختر الحدث نفسه في السجلين. يظهر كل حدث مختار عند الثانية صفر.'),
    'focus': ('Seçili ana yaklaş', 'Zoom to selected event', 'قرّب الحدث المختار'),
    'full': ('Tüm süre', 'Full duration', 'المدة الكاملة'),
    'seconds': ('Seçilen ana göre süre (sn)', 'Time relative to selected event (s)', 'الزمن بالنسبة للحدث المختار (ث)'),
    'empty': ('Bu kayıtta veri yok', 'No data in this log', 'لا توجد بيانات في هذا السجل'),
    'alt': ('Bağıl irtifa (m)', 'Relative altitude (m)', 'الارتفاع النسبي (م)'),
    'speed': ('GPS yer hızı (m/s)', 'GPS ground speed (m/s)', 'سرعة الأرض عبر GPS (م/ث)'),
    'roll': ('Yatış (°)', 'Roll (°)', 'الميل الجانبي (°)'),
    'pitch': ('Yunuslama (°)', 'Pitch (°)', 'الميل الطولي (°)'),
}


def tt(key):
    return COPY[key][{'tr': 0, 'en': 1, 'ar': 2}[lang()]]


def anchors(log, flights, vehicle):
    points = [('start', '', 0.0)]
    points.extend(('drive' if vehicle == 'Rover' else 'takeoff', str(i), float(start))
                  for i, (start, _) in enumerate(flights, 1) if math.isfinite(start) and start >= 0)
    previous = None
    for when, number, name, _ in sorted(log.modes):
        if not math.isfinite(when) or when < 0 or number == previous:
            continue
        points.append(('mode', name or mode_name(vehicle, number), float(when)))
        previous = number
    return [points[0], *sorted(points[1:], key=lambda point: point[2])]


def _series(series, field):
    if series is None or 't' not in series or field not in series:
        return None
    time, values = np.asarray(series['t']), np.asarray(series[field])
    if len(time) != len(values):
        return None
    valid = np.isfinite(time) & np.isfinite(values)
    return (time[valid], values[valid]) if valid.any() else None


def _load_pair(rows):
    results = []
    for row in rows:
        log = load(logbank.get_log(row))
        previous_vehicle = texts.vehicle()
        try:
            analysis = Analysis(log, extras=False)
        finally:
            texts.set_vehicle(previous_vehicle)
        vehicle = analysis.vehicle
        results.append((anchors(log, analysis.flights, vehicle), {
            'alt': _series(analysis.track, 'rel'), 'speed': _series(log.s('GPS'), 'Spd'),
            'roll': _series(log.s('ATT'), 'Roll'), 'pitch': _series(log.s('ATT'), 'Pitch'),
        }))
    return results


class LogCompareDialog(QDialog):
    def __init__(self, parent, selected, candidates):
        super().__init__(parent)
        self.selected = selected
        self.candidates = candidates
        self.results = None
        self.setWindowTitle(tt('compare'))
        self.resize(1060, 730)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
        from matplotlib.figure import Figure

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(label(tt('pick')))
        self.pair = QComboBox()
        self.pair.setMinimumContentsLength(30)
        self.pair.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for row, same_airframe, same_thread in candidates:
            match = tt('same_airframe' if same_airframe else 'same_thread' if same_thread else 'same_vehicle')
            self.pair.addItem(f"{row['name']}  ·  {match}")
        top.addWidget(self.pair, 1)
        self.compare = button(tt('compare'), self._start, primary=True)
        top.addWidget(self.compare)
        layout.addLayout(top)
        self.status = label('', 'muted', wrap=True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        controls = QHBoxLayout()
        self.anchor_boxes = []
        for _ in range(2):
            combo = QComboBox()
            combo.currentIndexChanged.connect(self._plot)
            controls.addWidget(combo, 1)
            self.anchor_boxes.append(combo)
        layout.addLayout(controls)
        self.fig = Figure(layout='constrained')
        self.canvas = FigureCanvasQTAgg(self.fig)
        layout.addWidget(NavigationToolbar2QT(self.canvas, self))
        layout.addWidget(self.canvas, 1)
        bottom = QHBoxLayout()
        bottom.addWidget(button(tt('focus'), self._focus))
        bottom.addWidget(button(tt('full'), self._full))
        bottom.addStretch(1)
        bottom.addWidget(button(t('close'), self.reject))
        layout.addLayout(bottom)
        if candidates[0][0].get('where') == selected.get('where') == 'local':
            QTimer.singleShot(0, self, self._start)

    def _start(self):
        self.compare.setEnabled(False)
        self.status.setText(t('loading'))
        self.results = None
        self.fig.clear()
        self.canvas.draw_idle()
        other = self.candidates[self.pair.currentIndex()][0]
        rows = (self.selected, other) if self.selected['cls'] == 'normal' else (other, self.selected)
        for combo in self.anchor_boxes:
            combo.clear()
            combo.setEnabled(False)
        run_bg(_load_pair, rows, on_done=lambda result: self._ready(rows, result), on_fail=self._failed)

    def _failed(self, message):
        if self.isVisible():
            self.status.setText(message)
            self.compare.setEnabled(True)

    def _ready(self, rows, results):
        if not self.isVisible():
            return
        self.results = results
        self.rows = rows
        self.status.setText(tt('alignment'))
        self.compare.setEnabled(True)
        for combo, (points, _) in zip(self.anchor_boxes, results):
            combo.blockSignals(True)
            for kind, name, when in points:
                title = name if kind == 'mode' else f'{tt(kind)} {name}'.strip()
                combo.addItem(f'{title}  ·  {fmt_t(when)}', when)
            combo.setEnabled(True)
            combo.blockSignals(False)
        motion = ('takeoff', 'drive')
        starts = [next((i for i, point in enumerate(points) if point[0] in motion), None) for points, _ in results]
        if all(index is not None for index in starts):
            for combo, index in zip(self.anchor_boxes, starts):
                combo.setCurrentIndex(index)
        self._plot()

    def _plot(self, *_):
        if self.results is None:
            return
        self.fig.clear()
        axes = self.fig.subplots(4, 2, sharex=True, sharey='row')
        for col, ((_, signals), combo, row) in enumerate(zip(self.results, self.anchor_boxes, self.rows)):
            origin = combo.currentData() or 0
            for line, (key, samples) in enumerate(signals.items()):
                ax = axes[line, col]
                if samples is None:
                    ax.text(.5, .5, tt('empty'), transform=ax.transAxes, ha='center', color='#64748B')
                else:
                    time, values = samples
                    ax.plot(time - origin, values, color=('#087E68', '#B45309')[col], linewidth=.8)
                ax.axvline(0, color='#64748B', linestyle='--', linewidth=.8)
                ax.grid(alpha=.22)
                if col == 0:
                    ax.set_ylabel(tt(key))
            for line, samples in enumerate(signals.values()):
                if samples is not None:
                    times,values = samples
                    peak = int(np.argmax(np.abs(values)))
                    axes[line,col].set_xlabel(f'En büyük mutlak değer {values[peak]:.1f} · hizalamaya göre {times[peak]-origin:+.1f} s',fontsize=7)
            axes[0, col].set_title(f"{t('lb_cls_' + row['cls'])}\n{row['name']}", fontsize=9, wrap=True)
            axes[-1, col].set_xlabel(axes[-1,col].get_xlabel()+'  ·  '+tt('seconds'))
        self.axis = axes[0, 0]
        self._focus()

    def _focus(self):
        if self.results is not None:
            self.axis.set_xlim(-15, 30)
            self.canvas.draw_idle()

    def _full(self):
        if self.results is not None:
            self.axis.autoscale(enable=True, axis='x')
            self.canvas.draw_idle()
