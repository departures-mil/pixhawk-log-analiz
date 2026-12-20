"""The read-only companion for Mission Planner Review a Log."""
from datetime import datetime
from concurrent.futures import CancelledError
from math import ceil
from pathlib import Path
import json
import os
from threading import Lock
from time import monotonic

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QLineEdit, QPlainTextEdit, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from .common import button, label, run_bg
from .flight_guide import FlightGuide, text as phase_text
from .i18n import lang, t
from .pages_a import Page
from ..core import flight_sequence, mpassistant, mpreview, response_time
from ..core.advisor import LogTools
from ..core.analysis import fmt_t


TEXT = {
    'sync': ('Açık logu eşleştir', 'Sync open log', 'زامن السجل المفتوح'),
    'side': ('Yan yana yerleştir', 'Arrange side by side', 'رتّب جنبًا إلى جنب'),
    'choose': ('Log seç', 'Choose log', 'اختر سجلًا'),
    'wait': ('Mission Planner → Review a Log içinde bir kayıt aç.', 'Open a file in Mission Planner → Review a Log.', 'افتح ملفًا في Review a Log في Mission Planner.'),
    'manual': ('Dosya yolu doğrulanamadı. Log seç ile aynı dosyayı açabilirsin.', 'File path could not be confirmed. Select the same file with Choose log.', 'تعذّر التحقق من مسار الملف. اختر الملف نفسه.'),
    'loaded': ('Eşleşen kayıt', 'Matched log', 'السجل المطابق'),
    'loading': ('Log okunuyor…', 'Reading log…', 'تجري قراءة السجل…'),
    'chat': ('Log asistanı', 'Log assistant', 'مساعد السجل'),
    'phase': ('Kalkış ve iniş ne zaman?', 'When did takeoff and landing happen?', 'متى كان الإقلاع والهبوط؟'),
    'pid': ('PID grafikleri', 'PID charts', 'رسوم PID'),
    'handoff': ('ChatGPT için bağlamı kopyala', 'Copy context for ChatGPT', 'انسخ السياق لـ ChatGPT'),
    'copied': ('Bağlam panoda. Açık ChatGPT sohbetine yapıştırabilirsin.', 'Context copied. Paste it into your open ChatGPT conversation.', 'نُسخ السياق. ألصقه في محادثة ChatGPT.'),
    'built': ('Yerleşik log analizi', 'Built-in log analysis', 'تحليل السجل المدمج'),
    'cancelled': ('Yanıt iptal edildi. Yeni bir soru sorabilirsin.', 'Response cancelled. You can ask a new question.', 'أُلغي الرد. يمكنك طرح سؤال جديد.'),
    'elapsed': ('Geçen', 'Elapsed', 'المنقضي'),
    'initial': ('İlk tahmin', 'Initial estimate', 'تقدير أولي'),
    'samples': ('{count} yanıta göre', 'Based on {count} replies', 'بناءً على {count} إجابات'),
    'remaining': ('Tahmini kalan', 'Estimated remaining', 'المتبقي المتوقع'),
    'over': ('Tahmin aşıldı, yanıt bekleniyor', 'Taking longer than estimated, still waiting', 'تجاوز الوقت التقدير، ما زلنا ننتظر الرد'),
    'takeoff_count': ('Logda belirlenen kalkış sayısı · {count}', 'Takeoffs identified in the log · {count}', 'عدد مرات الإقلاع المحددة في السجل · {count}'),
    'no_clock': ('GPS saat bilgisi yok', 'GPS clock unavailable', 'وقت GPS غير متاح'),
    'table_field': ('Log alanı', 'Log field', 'حقل السجل'),
    'table_mean': ('Ortalama', 'Average', 'المتوسط'),
    'no_fields': ('Bu soru için çizilecek log alanı bulunamadı.', 'No chart fields found for this question.', 'لم يُعثر على حقول لرسمها لهذا السؤال.'),
    'no_touch': ('Bu uçuş için normal iniş doğrulanamadı.', 'A normal landing could not be confirmed for this flight.', 'تعذّر تأكيد هبوط طبيعي لهذه الرحلة.'),
    'plot_ok': ('Mission Planner grafiğinde açık', 'Open on the Mission Planner chart', 'معروض في رسم Mission Planner'),
    'plot_missing': ('Review a Log ağacında açılamayan alanlar', 'Fields unavailable in Review a Log', 'الحقول غير المتاحة في Review a Log'),
    'plot_wait': ('Mission Planner grafiği hazırlanıyor…', 'Preparing the Mission Planner chart…', 'يجري تجهيز رسم Mission Planner…'),
    'plot_failed': ('Grafiği açmak için aynı dosya Mission Planner → Review a Log’da açık olmalı.', 'To plot these fields, open the same file in Mission Planner → Review a Log.', 'لعرض الرسم، افتح الملف نفسه في Review a Log.'),
}


_AI_LOCK = Lock()
_AI_PROGRESS = {
    'queued': ('Önceki LM Studio isteğinin bitmesi bekleniyor', 'Waiting for the previous LM Studio request', 'بانتظار انتهاء طلب LM Studio السابق'),
    'checking': ('LM Studio bağlantısı denetleniyor', 'Checking the LM Studio connection', 'يجري التحقق من اتصال LM Studio'),
    'starting': ('LM Studio açılıyor', 'Starting LM Studio', 'يجري تشغيل LM Studio'),
    'loading': ('Model yükleniyor veya sunucudan yanıt bekleniyor', 'Waiting for model loading or a server response', 'بانتظار تحميل النموذج أو استجابة الخادم'),
    'reloading': ('Model bellekten çıkarıldı (HTTP 400), bir kez daha deneniyor', 'Model unloaded (HTTP 400), retrying once', 'أُزيل النموذج من الذاكرة (HTTP 400)، تجري إعادة المحاولة مرة واحدة'),
    'waiting': ('Modelden yanıt bekleniyor', 'Waiting for the model to answer', 'بانتظار إجابة النموذج'),
}
_AI_ISSUES = {
    'disabled': ('LM Studio ayarlarda kapalı', 'LM Studio is disabled in settings', 'LM Studio معطّل في الإعدادات'),
    'invalid_endpoint': ('LM Studio yerel bağlantı adresi geçersiz', 'The local LM Studio address is invalid', 'عنوان LM Studio المحلي غير صالح'),
    'timeout': ('Yanıt süresi doldu', 'The request timed out', 'انتهت مهلة الطلب'),
    'connection': ('LM Studio bağlantısı kurulamadı veya kesildi', 'LM Studio could not be reached or disconnected', 'تعذّر الاتصال بـ LM Studio أو انقطع الاتصال'),
    'http_error': ('LM Studio sunucu hatası (HTTP {detail})', 'LM Studio server error (HTTP {detail})', 'خطأ في خادم LM Studio ‏(HTTP {detail})'),
    'invalid': ('LM Studio geçersiz yanıt döndürdü', 'LM Studio returned an invalid response', 'أعاد LM Studio استجابة غير صالحة'),
    'empty': ('Model görüntülenebilir bir metin döndürmedi', 'The model returned no displayable text', 'لم يُرجع النموذج نصًا قابلاً للعرض'),
    'no_model': ('Uygun sohbet modeli bulunamadı', 'No suitable chat model was available', 'لم يتوفر نموذج محادثة مناسب'),
    'unexpected': ('LM Studio isteği tamamlanamadı', 'The LM Studio request could not be completed', 'تعذّر إكمال طلب LM Studio'),
}

def text(key):
    return TEXT[key][{'tr': 0, 'en': 1, 'ar': 2}.get(lang(), 1)]


class MissionCompanionPage(Page):
    ai_progress = Signal(int, str, str, str, object)

    def __init__(self, win):
        super().__init__(win)
        self.A = None
        self.history = []
        self.current = None
        self.pending = None
        self.scanning = False
        self.following = True
        self.failed = None
        self.hwnd = 0
        self.arrange_on_match = False
        self.plotting = False
        self.next_plot = None
        self.last_question = ''
        self._ai_turn = 0
        self._ai_start = None
        self._control = None
        self._estimate = None
        self._ai_stage = ''
        self._ai_timer = QTimer(self, interval=1000)
        self._ai_timer.timeout.connect(self._draw_ai_progress)
        self.ai_progress.connect(self._ai_update)
        self.timer = QTimer(self, interval=2500)
        self.timer.timeout.connect(self.scan)
        root = QVBoxLayout(self)
        controls = QHBoxLayout()
        controls.addWidget(button(text('sync'), self.sync))
        controls.addWidget(button(text('side'), self.side_by_side))
        controls.addWidget(button(text('choose'), self.choose))
        controls.addStretch()
        root.addLayout(controls)
        self.status = label(text('wait'), 'muted', wrap=True, sel=True)
        root.addWidget(self.status)

        tabs = QTabWidget()
        page = QWidget()
        layout = QVBoxLayout(page)
        self.output = QPlainTextEdit(readOnly=True)
        self.output.setPlaceholderText(text('wait'))
        layout.addWidget(self.output, 1)
        self.evidence = QTableWidget(0, 4, editTriggers=QTableWidget.EditTrigger.NoEditTriggers)
        self.evidence.setHorizontalHeaderLabels([text('table_field'), 'Min · T+s', 'Max · T+s', text('table_mean')])
        self.evidence.verticalHeader().setVisible(False)
        self.evidence.horizontalHeader().setStretchLastSection(True)
        self.evidence.setMaximumHeight(200)
        self.evidence.hide()
        layout.addWidget(self.evidence)
        quick = QHBoxLayout()
        quick.addWidget(button(text('phase'), lambda: self.ask(text('phase'))))
        quick.addWidget(button(text('pid'), self.pid))
        quick.addWidget(button(text('handoff'), self.copy_context))
        layout.addLayout(quick)
        entry = QHBoxLayout()
        self.question = QLineEdit(placeholderText=t('ask'))
        self.question.returnPressed.connect(lambda: self.ask(self.question.text()))
        self.send = button(t('send'), lambda: self.ask(self.question.text()), primary=True)
        self.cancel_button = button(t('cancel'), self.cancel_answer, primary=True)
        self.cancel_button.hide()
        entry.addWidget(self.question, 1)
        entry.addWidget(self.send)
        entry.addWidget(self.cancel_button)
        layout.addLayout(entry)
        self.provider = label(text('built'), 'muted', wrap=True)
        layout.addWidget(self.provider)
        self.timing = label('', 'muted', wrap=True)
        self.timing.hide()
        layout.addWidget(self.timing)
        self.ai_issues = label('', 'muted', wrap=True, sel=True)
        self.ai_issues.hide()
        layout.addWidget(self.ai_issues)
        self.plot_status = label('', 'muted', wrap=True, sel=True)
        layout.addWidget(self.plot_status)
        tabs.addTab(page, text('chat'))
        self.guide = FlightGuide(win, self.show_phase)
        tabs.addTab(self.guide, phase_text('title'))
        root.addWidget(tabs, 1)

    def on_show(self):
        if not self.timer.isActive():
            self.timer.start()
        self.scan()

    def on_analysis(self, A):
        if self.current is None:
            self.set_analysis(A)

    def set_analysis(self, A):
        self.A = A
        self.history = []
        self.last_question = ''
        self._reset_ai_status()
        self.evidence.setRowCount(0)
        self.evidence.hide()
        self.provider.setText(text('built'))
        self.plot_status.clear()
        self.output.clear()
        self.guide.set_analysis(A)

    def sync(self):
        self.failed = None
        self.following = True
        self.scan()

    def scan(self):
        if not self.following or self.scanning or self.pending:
            return
        self.scanning = True

        def found(match):
            self.scanning = False
            if not self.following:
                return
            if not match:
                self.status.setText(text('wait'))
                return
            self.hwnd, name, path = match
            if self.arrange_on_match:
                self.arrange_on_match = False
                self.side_by_side()
            if not path:
                self.status.setText(f'{name}\n{text("manual")}')
                return
            self.load(path)

        def scan_failed(_):
            self.scanning = False
            self.status.setText(text('manual'))

        run_bg(mpreview.active_log, self.hwnd, on_done=found, on_fail=scan_failed)

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, text('choose'), '', 'DataFlash (*.bin *.BIN *.log);;MAVLink (*.tlog)')
        if path:
            self.following = False
            self.failed = None
            self.load(path)

    def load(self, path):
        try:
            stat = os.stat(path)
        except OSError:
            return
        stamp = (os.path.normcase(path), stat.st_size, stat.st_mtime_ns)
        if stamp == self.current or stamp == self.failed or self.pending:
            return
        self.pending = stamp
        self.status.setText(f'{text("loading")} {Path(path).name}')

        def job():
            from ..core import analysis, flightinfo, loader
            loaded = loader.load(path)
            detected, _ = flightinfo.detect(loaded)
            return analysis.Analysis(loaded, info=detected)

        def ready(A):
            self.pending = None
            self.current = stamp
            self.set_analysis(A)
            self.status.setText(f'{text("loaded")} · {Path(path).name}\n{A.vehicle} · {A.L.version}')
            self.reply(text('built'), self.phase_answer(['takeoff', 'landing'], include_all=True))

        def fail(message):
            self.pending = None
            self.failed = stamp
            self.status.setText(f'{Path(path).name}\n{message}')

        run_bg(job, on_done=ready, on_fail=fail)

    def side_by_side(self):
        if self.hwnd:
            self.win.showNormal()
            if mpreview.arrange(self.hwnd, int(self.win.winId())):
                self.win.topbar.set_paired(True)
        else:
            self.arrange_on_match = True
            self.scan()

    def _bind_graph(self):
        if self.A is None:
            return False
        browser = self.win.pages['logbrowser']
        self.win.goto('logbrowser')
        if browser.A is not self.A:
            browser.on_analysis(self.A)
        return True

    def pid(self):
        if self.A and getattr(self.A, 'pid_health', ()):
            self.plot(list(self.A.pid_health[0].loop.fields))
        if self._bind_graph():
            self.win.pages['logbrowser'].show_pid_health()

    def show_phase(self, row, detail):
        keys = [item['key'] for item in flight_sequence.graph_fields(self.A, row['kind'])]
        self.plot(keys)
        if self._bind_graph():
            self.win.pages['logbrowser'].show_flight_phase(row, detail)

    def plot(self, keys, replace=False):
        if (not keys and not replace) or self.A is None:
            return
        A = self.A
        if self.plotting:
            self.next_plot = (A, keys, replace)
            return
        self.plotting = True
        self.plot_status.setText(text('plot_wait'))

        def complete(added=None):
            self.plotting = False
            if self.A is A:
                if added is None:
                    self.plot_status.setText(text('plot_failed'))
                else:
                    missing = [key for key in keys if key not in added]
                    lines = []
                    if added:
                        lines.append(text('plot_ok') + ' · ' + ', '.join(added))
                    if missing:
                        lines.append(text('plot_missing') + ' · ' + ', '.join(missing))
                    self.plot_status.setText('\n'.join(lines) or text('no_fields'))
            pending, self.next_plot = self.next_plot, None
            if pending and pending[0] is self.A:
                self.plot(pending[1], replace=pending[2])

        run_bg(mpreview.plot_fields, A.L.path, self.hwnd, keys, replace, on_done=complete, on_fail=lambda _: complete())

    def phase_answer(self, requested, include_all=False):
        rows = flight_sequence.sequence(self.A)
        if include_all:
            requested = ['arm', 'motor', 'takeoff', 'flight', 'landing', 'flight_end', 'disarm']
        output = []
        for row in rows:
            kind, start, end = row['kind'], row['start'], row['end']
            if kind not in requested and not (kind == 'flight_end' and 'landing' in requested):
                continue
            evidence = phase_text(row['evidence'])
            when = '—'
            if start is not None:
                when = fmt_t(start)
                if end > start:
                    when += ' – ' + fmt_t(end)
                unix = self.A.L.unix_at(start)
                if unix is not None:
                    when += ' · ' + datetime.fromtimestamp(unix).strftime('%H:%M:%S')
            source = f' · {row["source"]}' if row['source'] else ''
            output.append(f'{phase_text(kind)} · {when} · {evidence}{source}')
            if kind == 'flight_end':
                output.append(text('no_touch'))
        return '\n'.join(output)

    def show_evidence(self, fields):
        self.evidence.setRowCount(0)
        tools = LogTools(self.A)
        for key in fields:
            msg, field = key.split('.', 1)
            try:
                stats = tools.field_stats(msg, field)
            except KeyError:
                continue
            if 'min' not in stats:
                continue
            values = (key, f'{stats["min"]:.4g} · {stats["t_min"]:.2f}',
                      f'{stats["max"]:.4g} · {stats["t_max"]:.2f}', f'{stats["mean"]:.4g}')
            row = self.evidence.rowCount()
            self.evidence.insertRow(row)
            for column, value in enumerate(values):
                self.evidence.setItem(row, column, QTableWidgetItem(value))
        self.evidence.resizeColumnsToContents()
        self.evidence.setVisible(self.evidence.rowCount() > 0)

    def takeoff_count_answer(self):
        takeoffs = [row for row in flight_sequence.sequence(self.A)
                    if row['kind'] == 'takeoff' and row['start'] is not None]
        lines = [text('takeoff_count').format(count=len(takeoffs))]
        for index, row in enumerate(takeoffs, 1):
            start = row['start']
            unix = self.A.L.unix_at(start)
            clock = (datetime.fromtimestamp(unix).strftime('%H:%M:%S.%f')[:-3]
                     if unix is not None else text('no_clock'))
            evidence = phase_text(row['evidence'])
            source = ' · ' + row['source'] if row['source'] else ''
            lines.append(f'{index}. {clock} · {fmt_t(start)} (T+{start:.2f} s) · {evidence}{source}')
        return '\n'.join(lines)

    def reply(self, provider, answer):
        self.provider.setText(provider)
        self.output.appendPlainText(f'{provider}\n{answer}\n')
        if self.last_question:
            self.history.append((self.last_question, answer[:2000]))

    def _reset_ai_status(self):
        self._ai_turn += 1
        if self._control is not None:
            self._control.cancel()
        self._finish_ai_status()
        self.ai_issues.clear()
        self.ai_issues.hide()

    def cancel_answer(self):
        if self._control is None:
            return
        self._reset_ai_status()
        self.provider.setText(text('cancelled'))
        self.question.setFocus()

    def _finish_ai_status(self):
        self._ai_timer.stop()
        self._ai_start = None
        self._control = None
        self._estimate = None
        self.timing.clear()
        self.timing.hide()
        self.cancel_button.hide()
        self.send.show()
        self.send.setEnabled(True)

    def _draw_ai_progress(self):
        if self._ai_start is not None:
            now = monotonic()
            elapsed = int(now - self._ai_start)
            self.provider.setText(self._ai_stage)
            line = f'{text("elapsed")} {elapsed // 60:02d}:{elapsed % 60:02d}'
            if self._estimate:
                deadline, count = self._estimate
                left = ceil(deadline - now)
                if left > 0:
                    source = text('samples').format(count=count) if count else text('initial')
                    line += f' · {text("remaining")} {left // 60:02d}:{left % 60:02d} · {source}'
                else:
                    line += ' · ' + text('over')
            self.timing.setText(line)
            self.timing.show()

    def _ai_update(self, turn, status, model='', detail='', attempt=None):
        if turn != self._ai_turn or self._ai_start is None:
            return
        i = {'tr': 0, 'en': 1, 'ar': 2}.get(lang(), 1)
        if status in _AI_PROGRESS:
            self._estimate = None
            if attempt and status in ('waiting', 'loading', 'reloading'):
                name, warm, size, start = attempt
                seconds, count = response_time.estimate(name, warm, size)
                self._estimate = (start + seconds, count)
            message = _AI_PROGRESS[status][i]
            self._ai_stage = f'{model} · {message}' if model else message
            self._draw_ai_progress()
        else:
            message = _AI_ISSUES[status][i].format(detail=detail)
            line = f'{model} · {message}' if model else message
            previous = self.ai_issues.text()
            self.ai_issues.setText(f'{previous}\n{line}' if previous else line)
            self.ai_issues.show()

    def ask(self, question):
        question = question.strip()
        if not question or self.A is None or not self.send.isEnabled():
            return
        self._reset_ai_status()
        self.last_question = question
        self.question.clear()
        self.output.setPlainText(f'{t("you")}\n{question}\n')
        fields = mpassistant.graph_fields(self.A, question)
        self.show_evidence(fields)
        self.plot(fields, replace=True)
        if mpassistant.is_gps_status(question):
            self.reply(text('built'), mpassistant.gps_status(self.A, lang()))
            return
        if mpassistant.is_takeoff_count(question):
            self.reply(text('built'), self.takeoff_count_answer())
            return
        if mpassistant.is_field_stat(question):
            self.reply(text('built'), mpassistant.built_in(self.A, question, lang()))
            return
        phases = mpassistant.phase_query(question)
        timing_words = ('ne zaman', 'kaçta', ' anı', 'saniyesi', 'when', 'متى')
        if phases and (question == text('phase') or any(word in ' ' + question.casefold() for word in timing_words)):
            self.reply(text('built'), self.phase_answer(phases))
            return
        A, lg, history = self.A, lang(), tuple(self.history)
        fallback_question = question
        if fields and any(word in question.casefold() for word in ('göster', 'çiz', 'grafik', 'aç', 'plot', 'show', 'اعرض')):
            fallback_question = ' '.join(fields)
        self.send.setEnabled(False)
        self.send.hide()
        self.cancel_button.show()
        self._control = control = mpassistant.RequestControl()
        turn = self._ai_turn
        self._ai_start = monotonic()
        self._ai_update(turn, 'checking')
        self._ai_timer.start()

        def report(status, model='', detail=''):
            self.ai_progress.emit(turn, status, model, detail, control.attempt)

        def job():
            if not _AI_LOCK.acquire(blocking=False):
                report('queued')
                while not _AI_LOCK.acquire(timeout=.1):
                    if control.cancelled.is_set():
                        return
            try:
                control.check()
                answer, model = mpassistant.local_answer(A, question, lg, history, report=report, control=control)
                control.check()
                answer, suggested = mpassistant.unpack_model_answer(A, answer)
                if answer:
                    sample = None
                    if control.attempt:
                        name, warm, size, start = control.attempt
                        sample = (name, warm, size, monotonic() - start)
                    return f'LM Studio · {model}', answer, suggested, sample
            except CancelledError:
                return
            except (ValueError, OSError, RuntimeError, KeyError, IndexError):
                report('unexpected')
            finally:
                _AI_LOCK.release()
            if not control.cancelled.is_set():
                return text('built'), mpassistant.built_in(A, fallback_question, lg), [], None

        def ready(result):
            if self.A is A and turn == self._ai_turn and result:
                self._finish_ai_status()
                provider, answer, suggested, sample = result
                if sample:
                    response_time.record(*sample)
                self.reply(provider, answer)
                if suggested and not fields:
                    self.show_evidence(suggested)
                    self.plot(suggested, replace=True)

        def fail(message):
            if self.A is A and turn == self._ai_turn:
                self._ai_update(turn, 'unexpected')
                self._finish_ai_status()
                self.provider.setText(text('built'))

        run_bg(job, on_done=ready, on_fail=fail)

    def copy_context(self):
        if self.A is None:
            return
        q = self.question.text().strip() or self.last_question or text('phase')
        facts = mpassistant.context(self.A, q)
        facts.pop('available_fields', None)
        facts.pop('events', None)
        QApplication.clipboard().setText(q + '\n\n' + json.dumps(facts, ensure_ascii=False, indent=2))
        self.provider.setText(text('copied'))
