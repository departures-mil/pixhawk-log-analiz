"""fccore.update_ui — Updater'ın Qt köprüsü: arka plan iş parçacığı, ana iş parçacığına durum sinyali, uygulamayı kapatma.
    ctl = UpdateController(Updater(repo='organizer', app='organizer', version=__version__))
    ctl.state_changed.connect(...); ctl.check(); ctl.run()
TopBar'daki Güncelle düğmesi ve açılan Falcon tarzı ilerleme penceresi bunu kullanır."""
import threading

from PySide6.QtCore import QObject, QTimer, Signal, Slot, Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QMainWindow, QToolBar

from . import i18n
from .updater import Updater, error_text


class UpdateController(QObject):
    state_changed = Signal(dict)
    background_finished = Signal()
    restart_requested = Signal()
    _relay = Signal(dict)
    _quit_sig = Signal()

    def __init__(self, updater=None, **kw):
        super().__init__()
        self.u = updater or Updater(**kw)
        if self.u.on_quit is None:
            self.u.on_quit = self._quit_sig.emit
        self._relay.connect(self._on_state, Qt.QueuedConnection)
        self._quit_sig.connect(self._do_quit, Qt.QueuedConnection)
        self.background_finished.connect(self._background_done, Qt.QueuedConnection)
        self._background_run = False
        self.notice_allowed = lambda: True
        self._notice_versions = set()
        self._notice = None
        self._notice_bar = None
        self.u.auto_install = False
        self.state = self.u.snapshot()
        self.u.subscribe(lambda s: self._relay.emit(s))
        app = QApplication.instance()
        if app is not None:   # hazır (arka planda indirilmiş) güncelleme program kapanınca pencere açmadan kurulur
            app.aboutToQuit.connect(lambda: self.u.apply_pending(relaunch=False))

    @Slot(dict)
    def _on_state(self, s):
        self.state = s
        self.state_changed.emit(s)
        if s.get('status') in ('none', 'done', 'restarting') and self._notice_bar:
            self._notice_bar.hide()
        version = (s.get('plan') or {}).get('version')
        if s.get('status') not in ('available', 'ready') or not version or version in self._notice_versions:
            return
        if self._background_run or not self.notice_allowed():
            return
        self._notice_versions.add(version)
        box = QMessageBox(QApplication.activeWindow())
        box.setWindowModality(Qt.ApplicationModal)
        title, action, defer = {
            'en': ('Update available', 'Update now', 'Later'),
            'ar': ('يتوفر تحديث', 'حدّث الآن', 'لاحقًا'),
        }.get(i18n.lang(), ('Güncelleme var', 'Şimdi güncelle', 'Daha sonra'))
        main = next((w for w in QApplication.topLevelWidgets()
                     if isinstance(w, QMainWindow) and w.isVisible()), None)
        if main:
            if self._notice_bar is None:
                self._notice_bar = QToolBar(main)
                self._notice_bar.setMovable(False)
                main.addToolBar(Qt.TopToolBarArea, self._notice_bar)
            self._notice_bar.clear()
            self._notice_bar.addAction(f'{title} · v{version} · {action}', self.run)
            self._notice_bar.show()
        box.setWindowTitle(title)
        box.setText(f'{title} · v{version}')
        apply = box.addButton(action, QMessageBox.AcceptRole)
        later = box.addButton(defer, QMessageBox.RejectRole)
        box.setDefaultButton(later)
        box.buttonClicked.connect(lambda button: self.run() if button == apply else None)
        self._notice = box
        box.show()

    def _bg(self, fn):
        threading.Thread(target=fn, name='fc-update', daemon=True).start()

    def check(self, silent=False):
        self._bg(lambda: self.u.check(silent=silent))

    def run(self, refresh=False, *, background=False):
        if background:
            if self._background_run:
                return
            self._background_run = True

        def w():
            try:
                self.u.run(refresh=refresh)
            except Exception:
                pass
            finally:
                if background:
                    self.background_finished.emit()
        self._bg(w)

    @Slot()
    def _background_done(self):
        self._background_run = False

    def start(self, interval_hours=6, first_delay_ms=6000):
        QTimer.singleShot(first_delay_ms, lambda: self.check(silent=True))
        self._timer = QTimer(self)
        self._timer.timeout.connect(lambda: self.check(silent=True))
        self._timer.start(int(max(1, interval_hours) * 3600 * 1000))
        return self

    def error_text(self, code):
        return error_text(code)

    def _do_quit(self):
        QTimer.singleShot(900, self._restart)

    def _restart(self):
        self.restart_requested.emit()
        QApplication.quit()
