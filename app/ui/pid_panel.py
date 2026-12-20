"""PID health view embedded in the Log Browser."""
from html import escape

from PySide6.QtWidgets import QComboBox, QTextBrowser, QVBoxLayout, QWidget

from .i18n import lang
from ..core.analysis import fmt_t
from ..core import logbrowse


TEXT = {
    'title': ('PID sağlığı', 'PID health', 'سلامة التحكم PID'),
    'empty': ('Bu modlarda hedef ve gerçek değeri birlikte içeren yeterli kayıt yok. Mesaj ağacında PID, RATE veya THR alanlarına bakın.',
              'There are too few paired samples in the recorded modes. Check the PID, RATE or THR messages in the tree.',
              'العينات المتقابلة في الأوضاع المسجلة غير كافية. افحص رسائل PID أو RATE أو THR.'),
    'consistent': ('İncelenen değişimde uyumlu', 'Tracked the observed demand change', 'تابع التغير المطلوب'),
    'insufficient': ('Karar için veri sınırlı', 'Limited evidence', 'الأدلة محدودة'),
    'tracking': ('Hedef ile gerçek değer uzun süre ayrıştı', 'Persistent tracking error', 'خطأ تتبع مستمر'),
    'oscillation': ('Hedef sabitken tekrarlayan salınım', 'Repeated oscillation near a steady target', 'تذبذب متكرر حول هدف ثابت'),
    'limited': ('Takip hatası sürerken PID sınırı etkin', 'PID limiting during tracking error', 'تقييد PID أثناء خطأ التتبع'),
    'head': ('Aynı grafikte hedef ve gerçek değer', 'Target and actual on one chart', 'الهدف والقيمة الفعلية على رسم واحد'),
    'check': ('Aynı saniyede kontrol edilecek alanlar', 'Fields to review at the same time', 'حقول للفحص في اللحظة نفسها'),
    'gains': ('Logda kayıtlı ayarlar', 'Settings recorded in the log', 'الإعدادات المسجلة'),
    'limited_hint': ('Çıkışın sınıra dayanıp dayanmadığını kontrol et.', 'Check whether an actuator output reached its limit.', 'تحقق هل بلغ خرج المشغل حده.'),
    'tracking_hint': ('Çıkış, hava hızı veya yer hızı ve mod kaydını aynı anda incele.', 'Inspect output, airspeed or ground speed, and mode at the same time.', 'افحص الخرج والسرعة الجوية أو الأرضية والوضع في اللحظة نفسها.'),
    'oscillation_hint': ('PID katkılarını titreşim ve çıkışla karşılaştır.', 'Compare PID contributions with vibration and output.', 'قارن مساهمات PID مع الاهتزاز والخرج.'),
    'consistent_hint': ('Bu sonuç seçilen zaman aralığı içindir.', 'This result applies to the selected interval.', 'تنطبق النتيجة على الفترة المحددة.'),
    'insufficient_hint': ('Bu aralıkta yeterince belirgin hedef değişimi veya sürekli hata görülmedi.', 'The window has little demand change or sustained error.', 'تغير الهدف أو الخطأ المستمر محدود في هذه الفترة.'),
    'roll': ('Yatış', 'Roll', 'الميل الجانبي'), 'pitch': ('Yunuslama', 'Pitch', 'الميل الطولي'),
    'yaw': ('Sapma', 'Yaw', 'الانعراج'), 'speed': ('Yer hızı', 'Ground speed', 'السرعة الأرضية'),
    'steer': ('Dönüş hızı', 'Turn rate', 'معدل الانعطاف'),
}


def text(key):
    return TEXT[key][{'tr': 0, 'en': 1, 'ar': 2}[lang()]]


def axis_name(axis):
    return ('VTOL · ' if axis.startswith('vtol_') else '') + text(axis.removeprefix('vtol_'))


class PIDPanel(QWidget):
    def __init__(self, show_graph):
        super().__init__()
        self.show_graph = show_graph
        self.analysis = None
        self.rows = []
        layout = QVBoxLayout(self)
        self.picker = QComboBox()
        self.picker.currentIndexChanged.connect(self.selected)
        self.picker.setAccessibleName(text('title'))
        layout.addWidget(self.picker)
        self.detail = QTextBrowser()
        layout.addWidget(self.detail, 1)

    def set_analysis(self, analysis):
        self.analysis = analysis
        self.rows = analysis.pid_health
        self.picker.blockSignals(True)
        self.picker.clear()
        for row in self.rows:
            self.picker.addItem(f'{row.mode} · {axis_name(row.loop.axis)} · {fmt_t(row.moment)} · {text(row.status)}')
        self.picker.setEnabled(bool(self.rows))
        self.picker.blockSignals(False)
        if self.rows:
            self.selected(0, draw=False)
        else:
            self.detail.setPlainText(text('empty'))

    def selected(self, i, draw=True):
        if not 0 <= i < len(self.rows):
            return
        row = self.rows[i]
        analysis, loop = self.analysis, row.loop
        choices = ['VIBE.VibeX', 'VIBE.VibeY', 'VIBE.VibeZ', 'ARSP.Airspeed']
        choices.extend(f'{loop.message}.{name}' for name in ('Err', 'P', 'I', 'D', 'FF', 'Flags', 'Limit'))
        axis = loop.axis.removeprefix('vtol_')
        if axis in ('roll', 'pitch', 'yaw'):
            att = axis.title()
            choices.extend((f'ATT.Des{att}', f'ATT.{att}'))
            choices.extend(logbrowse.resolve(analysis, 'RCOU@motor' if analysis.vehicle != 'Plane' or loop.axis.startswith('vtol_')
                                           else f'RCOU@{att[0]}'))
        else:
            choices.extend(('STER.SteerOut', 'THR.ThrOut'))
        related = [key for key in dict.fromkeys(choices) if logbrowse.series(analysis.L, key) is not None]
        gains = [f'{key} = {analysis.L.params[key]:g}' for suffix in ('P', 'I', 'D', 'FF')
                 if (key := loop.gains + suffix) in analysis.L.params]
        heading = f'{row.mode} · {axis_name(loop.axis)} · {fmt_t(row.moment)}'
        lines = [f'<b>{escape(heading)}</b>', f'{escape(text(row.status))}. {escape(text(row.status + "_hint"))}',
                 f'{fmt_t(row.start)}–{fmt_t(row.end)}',
                 f'{escape(text("head"))} · <code>{escape(" + ".join(loop.fields))}</code>']
        if related:
            lines.append(f'{escape(text("check"))} · <code>{escape(" · ".join(related))}</code>')
        if gains:
            lines.append(f'{escape(text("gains"))} · <code>{escape(" · ".join(gains))}</code>')
        self.detail.setHtml('<br>'.join(lines))
        if draw:
            self.show_graph(row)
