"""Chart help shared by the first-use prompt and Settings."""
from PySide6.QtWidgets import QGroupBox, QVBoxLayout

from .common import label
from .i18n import lang
from ..core.viz import tx

TEXT = {
    'title': ('İpuçları ve Püf Noktaları', 'Tips and Tricks', 'نصائح وحيل'),
    'range': ('Aralık seç', 'Select range', 'حدد نطاقاً'),
    'reset': ('Tüm aralık', 'Full range', 'النطاق الكامل'),
    'learn': ('Aralık seç’e basın ve grafikte başlangıçtan sona sürükleyin. Seçilen süre görünümü doldurur. Tüm aralık ile geri dönün.',
              'Click Select range and drag from start to end on the chart. The selection fills the view. Click Full range to return.',
              'اضغط حدد نطاقاً واسحب من البداية إلى النهاية على الرسم. يملأ التحديد العرض. اضغط النطاق الكامل للعودة.'),
    'keyboard': ('Esc aralık seçimini iptal eder. Tıklama imleci taşır, Shift ile iki tıklama süreyi ölçer.',
                 'Esc cancels range selection. Click to move the cursor, or Shift-click twice to measure elapsed time.',
                 'يلغي Esc تحديد النطاق. انقر لنقل المؤشر أو انقر مرتين مع Shift لقياس المدة.'),
    'cut': ('Aralık seç yalnızca grafik görünümünü değiştirir. Analizi de kısaltmak için üst çubuktaki Kes düğmesini kullanın.',
            'Select range changes the chart view. Use Cut in the top bar to shorten the analysis as well.',
            'يغيّر تحديد النطاق عرض الرسم. استعمل قص في الشريط العلوي لتقصير التحليل أيضاً.'),
    'phases': ('Olay Zaman Çizelgesi’nde bir aşama seçin. Kanıtı, ilgili parametreleri ve o ana ait grafiği birlikte inceleyin.',
               'Select a phase in Event Timeline to inspect the evidence, related parameters and chart for that moment.',
               'اختر مرحلة في الخط الزمني للأحداث لفحص الأدلة والمعاملات المرتبطة والرسم عند تلك اللحظة.'),
    'ok': ('Anladım', 'Got it', 'فهمت'),
}


def tip(key):
    return tx(TEXT[key], lang())


def card():
    group = QGroupBox(tip('title'))
    layout = QVBoxLayout(group)
    for key in ('learn', 'keyboard', 'cut', 'phases'):
        layout.addWidget(label(tip(key), wrap=True))
    return group
