import time
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QLabel, QPushButton, QSpinBox)
from serial.tools import list_ports

from ..core.telemetry import Capture
from .i18n import t


class TelemetryDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(t('tel_title'))
        self.capture = None
        self.path = None
        layout = QFormLayout(self)
        self.profile = QComboBox()
        self.profile.addItems([t('tel_radio'), 'RFD', 'USB'])
        self.port = QComboBox()
        self.refresh = QPushButton(t('tel_refresh'))
        self.baud = QSpinBox()
        self.baud.setRange(300, 3000000)
        self.baud.setValue(57600)
        self.profile.currentIndexChanged.connect(lambda i: self.baud.setValue(115200 if i == 2 else 57600))
        self.start = QPushButton(t('tel_connect'))
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.finish = QPushButton(t('tel_analyze'))
        self.finish.setEnabled(False)
        layout.addRow(t('tel_link'), self.profile)
        layout.addRow(t('tel_port'), self.port)
        layout.addRow(self.refresh)
        layout.addRow('Baud', self.baud)
        layout.addRow(self.start)
        layout.addRow(self.status)
        layout.addRow(self.finish)
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.poll)
        self.refresh.clicked.connect(self.list_ports)
        self.start.clicked.connect(self.connect_port)
        self.finish.clicked.connect(self.accept)
        self.list_ports()

    def list_ports(self):
        previous = self.port.currentData()
        self.port.clear()
        for item in sorted(list_ports.comports()):
            self.port.addItem(f'{item.device} · {item.description}', item.device)
        if previous and self.port.findData(previous) >= 0:
            self.port.setCurrentIndex(self.port.findData(previous))
        self.start.setEnabled(self.port.count() > 0)
        self.status.setText('' if self.port.count() else t('tel_empty'))

    def connect_port(self):
        directory = Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)) / 'Pixhawk' / 'Telemetry'
        try:
            self.capture = Capture(self.port.currentData(), self.baud.value(), directory)
        except (OSError, ValueError) as exc:
            self.status.setText(t('tel_error', error=str(exc)))
            return
        for widget in (self.profile, self.refresh, self.port, self.baud, self.start):
            widget.setEnabled(False)
        self.status.setText(t('tel_wait'))
        self.timer.start()

    def poll(self):
        capture = self.capture
        try:
            capture.poll()
        except OSError as exc:
            self.stop()
            self.status.setText(t('tel_error', error=str(exc)))
            for widget in (self.profile, self.refresh, self.port, self.baud, self.start):
                widget.setEnabled(self.path is None)
            return
        self.path = capture.path
        self.finish.setEnabled(bool(capture.count))
        now = time.monotonic()
        if capture.heartbeat is None:
            state = 'tel_wait' if now - capture.started < 8 else 'tel_check'
        else:
            state = 'tel_ok' if now - capture.heartbeat < 5 else 'tel_lost'
        self.status.setText(t(state) + '\n' + t('tel_count', n=capture.count))

    def stop(self):
        self.timer.stop()
        if self.capture:
            self.path = self.capture.path
            self.finish.setEnabled(bool(self.capture.count))
            self.capture.close()
            self.capture = None

    def done(self, result):
        self.stop()
        super().done(result)
