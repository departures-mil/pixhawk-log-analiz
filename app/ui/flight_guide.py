"""Flight sequence with links to the supporting log traces."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QGroupBox, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout

from .common import button, label
from .i18n import lang
from ..core import flight_sequence
from ..core.analysis import fmt_t
from ..core.viz import tx

TEXT = {
    'title': ('Uçuş sırası ve kanıtlar', 'Flight sequence and evidence', 'تسلسل الرحلة والأدلة'),
    'time': ('Log zamanı', 'Log time', 'وقت السجل'),
    'stage': ('Aşama', 'Phase', 'المرحلة'),
    'evidence': ('Kanıt', 'Evidence', 'الدليل'),
    'arm': ('ARM · Kuruldu', 'ARM · Armed', 'تم التسليح'),
    'disarm': ('DISARM · Kurma çözüldü', 'DISARM · Disarmed', 'تم إلغاء التسليح'),
    'motor': ('İlk motor testi', 'First motor test', 'أول اختبار للمحرك'),
    'takeoff': ('Kalkış', 'Takeoff', 'الإقلاع'),
    'flight': ('Uçuş', 'Flight', 'الطيران'),
    'landing': ('İniş', 'Landing', 'الهبوط'),
    'flight_end': ('Uçuş izinin sonu', 'End of flight track', 'نهاية مسار الطيران'),
    'record': ('Log kaydı', 'Recorded', 'مسجّل'),
    'estimate': ('Veriden tahmin', 'Estimated from data', 'تقدير من البيانات'),
    'missing': ('Kanıt bulunamadı', 'No evidence found', 'لم يُعثر على دليل'),
    'graph': ('Grafikte göster', 'Show on chart', 'اعرض على الرسم'),
    'params': ('Logdaki ilgili parametreler', 'Related parameters in this log', 'المعاملات المرتبطة في السجل'),
    'arm_help': ('ARM grafiğinde 1 kurulu, 0 çözülmüş demektir. Kurulmanın ardından motor çıkışları ayrıca incelenir.',
                 'On the ARM graph, 1 is armed and 0 is disarmed. Check motor outputs separately after arming.',
                 'في رسم التسليح، ١ يعني مسلّح و٠ يعني غير مسلّح. راجع مخارج المحركات بشكل منفصل بعد التسليح.'),
    'disarm_help': ('ARM değerinin 0’a indiği ana bakın. DISARM, tek başına teker koyma anını vermez.',
                    'Find where ARM drops to 0. Disarming alone does not give the touchdown time.',
                    'ابحث عن لحظة انخفاض التسليح إلى ٠. إلغاء التسليح وحده لا يحدد لحظة ملامسة الأرض.'),
    'motor_help': ('Test kaydını MSG veya MAVLink onayında arayın. SERVOx_FUNCTION çıkışın görevini, RCOU komutu, ESC.RPM ölçülen devri gösterir. PWM artışı tek başına test kanıtı sayılmaz.',
                   'Look for the test in MSG or a MAVLink acknowledgement. SERVOx_FUNCTION identifies the output, RCOU shows the command, and ESC.RPM shows measured speed. A PWM rise alone cannot identify a test.',
                   'ابحث عن الاختبار في MSG أو إقرار MAVLink. يحدد SERVOx_FUNCTION وظيفة المخرج، ويعرض RCOU الأمر، ويعرض ESC.RPM السرعة المقيسة. ارتفاع PWM وحده لا يثبت إجراء اختبار.'),
    'takeoff_help': ('İrtifa artışını yer hızı ve yunuslama ile karşılaştırın. Kalkış parametreleri ayarı gösterir, zaman damgası logdan gelir.',
                     'Compare rising altitude with ground speed and pitch. Takeoff parameters describe the setup, and the log supplies the timestamp.',
                     'قارن ارتفاع الارتفاع بالسرعة الأرضية وميل المقدمة. تبيّن معاملات الإقلاع الإعداد ويحدد السجل الوقت.'),
    'flight_help': ('İrtifa, yer hızı ve varsa hava hızını birlikte okuyun. Olaylar ve mod değişiklikleri aynı zaman ölçeğindedir.',
                    'Read altitude, ground speed and available airspeed together. Events and mode changes share the same time axis.',
                    'اقرأ الارتفاع والسرعة الأرضية والسرعة الجوية المتاحة معاً. الأحداث وتغييرات الوضع على المحور الزمني نفسه.'),
    'landing_help': ('Alçalmayı, ardından yere yakın irtifayı ve yavaşlamayı arayın. LAND_COMPLETE varsa otopilotun iniş kaydını gösterir.',
                     'Look for descent followed by near-ground altitude and slowing. LAND_COMPLETE is the autopilot’s recorded landing event when present.',
                     'ابحث عن الهبوط ثم الارتفاع القريب من الأرض والتباطؤ. يشير LAND_COMPLETE إلى تسجيل الطيار الآلي للهبوط عند توفره.'),
    'flight_end_help': ('Son örneklerde irtifayı ve hızı kontrol edin. Kayıt kesilmiş olabilir veya iniş için yeterli ölçüm bulunmayabilir.',
                        'Check altitude and speed in the last samples. The log may end early or contain too little landing data.',
                        'تحقق من الارتفاع والسرعة في آخر العينات. قد ينتهي السجل مبكراً أو تنقصه قياسات الهبوط.'),
}


def text(key):
    return tx(TEXT[key], lang())


class FlightGuide(QGroupBox):
    def __init__(self, win, open_phase=None):
        super().__init__(text('title'))
        self.win = win
        self.open_phase = open_phase
        self.A = None
        self.rows = []
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([text('time'), text('stage'), text('evidence')])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setMaximumHeight(170)
        self.table.currentCellChanged.connect(self._selected)
        self.table.cellDoubleClicked.connect(lambda *_: self._show_graph())
        layout.addWidget(self.table)
        self.detail = label('', wrap=True)
        self.detail.setTextFormat(Qt.PlainText)
        layout.addWidget(self.detail)
        self.graph = button(text('graph'), self._show_graph)
        layout.addWidget(self.graph, alignment=Qt.AlignLeft)
        self.graph.setEnabled(False)

    def set_analysis(self, A):
        self.A = A
        self.rows = flight_sequence.sequence(A)
        self.table.clearContents()
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            start, end = row['start'], row['end']
            time = '—' if start is None else fmt_t(start)
            if start is not None and end > start:
                time += f' – {fmt_t(end)}'
            for j, val in enumerate((time, text(row['kind']), text(row['evidence']))):
                self.table.setItem(i, j, QTableWidgetItem(val))
        self.table.resizeColumnToContents(0)
        self.table.resizeColumnToContents(1)
        if self.rows:
            self.table.setCurrentCell(0, 0)
            self._selected(0)

    def _selected(self, i, *_):
        if not 0 <= i < len(self.rows):
            self.detail.clear()
            self.graph.setEnabled(False)
            return
        row = self.rows[i]
        detail = [text(row['kind'] + '_help')]
        if row['source']:
            detail.append(row['source'])
        params = flight_sequence.parameters(self.A, row['kind'])
        if params:
            detail.append(text('params') + ' · ' + '   '.join(f'{name}={value:g}' for name, value in params))
        self.detail.setText('\n'.join(detail))
        self.graph.setEnabled(bool(flight_sequence.graph_fields(self.A, row['kind'])))

    def _show_graph(self):
        i = self.table.currentRow()
        if 0 <= i < len(self.rows) and self.graph.isEnabled():
            row = self.rows[i]
            if self.open_phase:
                self.open_phase(row, self.detail.text())
                return
            self.win.goto('logbrowser')
            self.win.pages['logbrowser'].show_flight_phase(row, self.detail.text())
