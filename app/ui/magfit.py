"""Local-only compass workbench."""
from pathlib import Path
from datetime import datetime, timezone
from html import escape
import numpy as np
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
    QDoubleSpinBox,QTabWidget,QTextBrowser,QFileDialog,QScrollArea)
from ..core import magfit as mf
from .common import run_bg

def result_card(deviation, motor, protection):
    rows = [('Pusula sapması ve zamanı', deviation), ('Motorun etkisi', motor),
            ('Manyetik koruma değişimi', protection)]
    return '<br>'.join(f'<b>{title}</b> — {escape(value)}' for title,value in rows)


def motor_summary(data):
    source = data['source']
    model = data['model']
    unknown = ('Bu uçuşta motorun pusulayı etkilediği doğrulanamadı.', 'Belirlenemedi', '')
    if model is None or source.startswith('VIBE') or model[2] <= 0 or model[3] >= .8*model[2]:
        return unknown
    field = np.linalg.norm(data['ref'],axis=1)
    valid = np.isfinite(data['x']) & np.isfinite(field) & (field > 0) & np.isfinite(data['residual'])
    if valid.sum() < 150:
        return unknown
    low, high = np.percentile(data['x'][valid],[20,80])
    ratio = (high-low)*np.linalg.norm(model[1])/np.median(field[valid])
    if not np.isfinite(ratio) or high<=low:
        return unknown
    degree = 'Az' if ratio < .10 else 'Orta' if ratio < .30 else 'Çok'
    return ('Motor yükü değişirken pusula ölçümü de değişti.',degree,
            f'Modelin tahmin ettiği değişim yerel manyetik alanın %{100*ratio:.1f} kadarıdır. '
            'Gösterim ölçeği: %10 altı az, %10–30 arası orta, %30 ve üzeri çok. Bu sınırlar uygulamanın tarama ölçeğidir.')


def peak_description(data, log):
    residual = data['residual']
    valid = np.flatnonzero(np.isfinite(residual))
    if not valid.size:
        return 'Referansla karşılaştırılabilir pusula ölçümü bulunmuyor.'
    index = valid[np.argmax(residual[valid])]
    elapsed = float(data['t'][index])
    milliseconds = round(elapsed * 1000)
    minutes, rest = divmod(milliseconds, 60000)
    seconds, fraction = divmod(rest, 1000)
    stamp = log.unix_at(elapsed)
    clock = 'GPS saati kaydedilmemiş'
    if stamp is not None and np.isfinite(stamp):
        try:
            clock = datetime.fromtimestamp(stamp,timezone.utc).isoformat(sep=' ',timespec='milliseconds').replace('+00:00',' UTC')
        except (OverflowError, OSError, ValueError):
            pass
    return f'En büyük fark {residual[index]:.1f} mG · logda {minutes} dk {seconds:02d},{fraction:03d} sn · {clock}'


GUIDE = """
<h2>1 · Ölçümü doğrula</h2>
<p>Önceden kaydedilmiş, normal pusula kalibrasyonu yapılmış bir uçuş seç. Birkaç dakikalık, farklı yönlerde tam dönüşler ve değişken güç içeren bölümü incele. Yerde taşımayı, çarpmayı ve veri kopmalarını dışarıda bırak. Başlangıç ve bitiş log başından itibaren saniyedir.</p>
<p>Her MAG sensörünü ayrı seç. MAG[0] her zaman etkin pusula olmayabilir. XKF4.PI etkin EKF hattını, o hattaki XKFS.MI kullanılan pusulayı gösterir. Sensörleri aynı zaman aralığında karşılaştır.</p>
<p>Durum kartı seçilen aralıkta vektör farkını beklenen alana böler. Uygulamanın tarama ölçütünde fark %30’u aşıyorsa bu örnek işaretlenir. İşaretli örnek oranı %25 ve üzeriyse belirgin sapma, %5 ve üzeriyse inceleme önerilir. Tek örnekte %60 üzeri fark da inceleme gerektirir. Bunlar uçuşa elverişlilik sınırı değildir.</p><p><b>Manyetik koruma kararı</b> seçili pusula, ölçülen akım ve seçili aralık için bakım ön değerlendirmesidir. En az iki ayrı yük artışı aranır. Güçlü ilişki için uygulama, yük aralığında alanın en az %15’i kadar değişim ve ayrı kontrol bölümünde hatada en az %20 azalma arar. Bunlar uygulamanın tarama ölçütleridir. Log koruyucunun fiziksel durumunu ölçmez. Değişim kararı için bağımsız uçuş ve fiziksel bakım kontrolü gerekir.</p><h2>2 · Kaynağı ayır</h2>
<p><b>Elektrikli araç</b> • İtki hattını gerçekten ölçen BAT.Curr kanalını seç. Akım artarken beklenen alanla fark tekrar tekrar büyüyorsa pusulayı, ESC ve akım taşıyan kabloları, artı ve eksi hatların güzergâhını kontrol et. Fiziksel yerleşimi düzeltip yeniden değerlendir.</p>
<p><b>Benzinli araç</b> • CTUN.ThO gaz çıkışını, RPM devri, VIBE gövde titreşimini gösterir. Ayrı CDI bataryası ana akım sensöründe görünmeyebilir. Ateşleme ünitesi, buji kablosu, alternatör ve pusula montajını incele. Yalnız gaz ilişkisi mekanik ve manyetik nedenleri ayıramaz.</p>
<p><b>VTOL</b> • Dikey uçuş ile sabit kanat seyir bölümlerini ayrı seç. Aynı toplam akımda farklı motorlar çalışabilir. Tek katsayı iki bölümü de açıklamayabilir.</p>
<h2>3 · Grafiği oku</h2>
<p>mG miligauss birimidir. Dönüşte X, Y, Z değişir. Alan uzunluğu √(X²+Y²+Z²) yaklaşık sabit kalsa bile yön hatası olabilir. Kesikli çizgi seçimin ortanca GPS konumundaki çevrimdışı pymavlink alan modelinin ATT ile gövdeye döndürülmüş tahminidir. ATT.Yaw pusuladan etkilenebilir. GPS, tutum, zamanlama ve model yılı hataları da farka yansır.</p>
<p>r −1 ile +1 arasındadır. Sıfıra yakın değer doğrusal ilişki zayıf demektir. İlk üçte ikide her eksene sabit ve yüke bağlı düzeltme uydurulur. Son üçte birde sadece sabit düzeltme ile karşılaştırılır. En az 150 eşleşme ve sekiz yön diliminden altısı aranır. Bunlar uygulamanın tarama koşullarıdır. Sonucu başka uçuşta tekrarla. Bu değerler CompassMot yüzdesi veya uçuş onayı olarak kullanılamaz.</p>
<h2>4 · Normal pusula kalibrasyonu</h2>
<p>Önce parametreleri yedekle. Motorlar çalışamayacak durumda, pervaneler sökülmüş ve araç disarm iken dışarıda metal yapılardan, araçlardan ve güç hatlarından uzaklaş. Mission Planner → SETUP → Mandatory Hardware → Compass → Onboard Mag Calibration bölümünü aç. Sensör yönü ve önceliğini doğrula. Start ile başlat. Her yüzü sırayla yere çevirip farklı eksenlerde yavaşça tam döndür. Tüm etkin pusulalarda başarı mesajını bekle. İstenirse kaydet ve yeniden başlat. Büyük aracı güvenle çeviremiyorsan zorlamadan üretici prosedürünü kullan.</p>
<p>Farklı bilinen yönlerde baş açısını ve pusulalar arası uyumu kontrol et. Sapma sürüyorsa uçuşa geçmeden montaj, yön ve kablolamayı düzelt. ArduPlane 4.7.3 için Copter CompassMot motorlu testini uygulama. Bu ekran motor çalıştırmaz veya karta ayar yazmaz.</p>
<h2>5 · Parametreleri yorumla</h2>
<p><b>COMPASS_DEV_ID / PRIO1_ID</b> sensör kimliği ve önceliği. <b>ORIENT / EXTERNAL</b> yön ve harici montaj. <b>OFS</b> sabit sapma, <b>DIA / ODI</b> ölçek ve eksenler arası düzeltmedir. Otomatik kalibrasyon sonuçlarını başka pusulaya kopyalama.</p>
<p><b>COMPASS_MOTCT</b> 0 kapalı, 1 gaz tabanlı, 2 akım tabanlı. <b>MOT_X/Y/Z</b> gövde eksenlerinde telafi katsayılarıdır. Akım için mG/A, gaz için tam gazdaki mG kullanılır. Mevcut telafi logdaki ölçüme zaten yansımış olabilir. Bu sekmedeki kalan farkları parametre olarak girme. Desteklenen yöntemle kalibre et ve bağımsız logda doğrula.</p>
<p>Kaynaklar • ArduPilot Plane / MagFit ve Onboard Compass Calibration • AP_Compass / MOTCT</p>
"""

class MagFitPage(QWidget):
    def __init__(self, main=None):
        super().__init__()
        self.log = None
        self.serial = 0
        self.canvas = None
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        btn = QPushButton('BIN aç')
        btn.clicked.connect(self.pick)
        row.addWidget(btn)
        self.name = QLabel('Çevrimdışı • Log aç veya kalibrasyon rehberine geç')
        self.name.setWordWrap(True)
        row.addWidget(self.name,1)
        root.addLayout(row)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.tabs.addTab(scroll,'Analiz')
        box = QWidget()
        scroll.setWidget(box)
        body = QVBoxLayout(box)
        self.mag,self.source = QComboBox(),QComboBox()
        self.start,self.end = QDoubleSpinBox(),QDoubleSpinBox()
        for spin in (self.start,self.end):
            spin.setSuffix(' s')
            spin.setRange(0,1e8)
            spin.setKeyboardTracking(False)
        for items in [(('Pusula',self.mag),('Kaynak',self.source)),(('Başlangıç',self.start),('Bitiş',self.end))]:
            row = QHBoxLayout()
            for title,w in items:
                row.addWidget(QLabel(title))
                row.addWidget(w,1)
            body.addLayout(row)
        row = QHBoxLayout()
        for title,fn in [('Aralığı incele',self.refresh),('Tüm kayıt',self.reset)]:
            b = QPushButton(title)
            b.clicked.connect(fn)
            row.addWidget(b)
        body.addLayout(row)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.hide()
        body.addWidget(self.summary)
        self.result = QLabel('Pusula ve motor verileri bu bilgisayarda işlenir.')
        self.result.setWordWrap(True)
        self.result.setStyleSheet("padding: 8px; border-left: 3px solid #0799b3; background: rgba(0,155,183,0.07)")
        body.addWidget(self.result)
        actions = QHBoxLayout()
        self.why = QPushButton('Neden?')
        self.why.setCheckable(True)
        self.why.toggled.connect(self.result.setVisible)
        self.peak_btn = QPushButton('Grafikte göster')
        self.peak_btn.clicked.connect(self.focus_peak)
        for button in (self.why,self.peak_btn):
            actions.addWidget(button)
            button.hide()
        body.addLayout(actions)
        self.chart = QVBoxLayout()
        body.addLayout(self.chart,1)
        self.params = QTextBrowser()
        self.tabs.addTab(self.params,'Parametreler')
        guide = QTextBrowser()
        guide.setHtml(GUIDE)
        self.tabs.addTab(guide,'Kalibrasyon')
        for w in (self.mag,self.source):
            w.activated.connect(self.refresh)
        for w in (self.start,self.end):
            w.valueChanged.connect(self.invalidate)

    def focus_peak(self):
        time, first, last = self.peak_window
        self.bar.push_current()
        self.canvas.figure.axes[0].set_xlim(max(first,time-5),min(last,time+5))
        self.peak_mark.set_visible(True)
        self.canvas.draw_idle()

    def invalidate(self,*args):
        self.why.setChecked(False)
        self.why.hide()
        self.peak_btn.hide()
        self.summary.hide()
        self.serial += 1
        self.result.show()
        self.result.setText('Aralığı incele ile yeniden hesaplayın.')
        if self.canvas:
            self.canvas.hide()
            self.bar.hide()

    def pick(self):
        path,_ = QFileDialog.getOpenFileName(self,'DataFlash kaydı','','DataFlash (*.bin *.BIN *.log)')
        if not path:
            return
        from ..core.loader import load
        self.invalidate()
        self.log = None
        self.params.clear()
        self.mag.clear()
        self.source.clear()
        self.tabs.setCurrentIndex(0)
        self.name.setText(Path(path).name)
        self.result.setText('Yerel kayıt okunuyor…')
        token = self.serial
        run_bg(lambda:load(path,use_cache=False),
               on_done=lambda log:self.bind(log) if token==self.serial else None,
               on_fail=lambda e:self.result.setText(str(e)) if token==self.serial else None)

    def on_analysis(self,A):
        self.pending = A.L
        if self.isVisible():
            self.on_show()

    def on_show(self):
        if getattr(self,'pending',None) is not None:
            self.bind(self.pending)
            self.pending = None

    def bind(self,log):
        self.log = log
        self.name.setText('Çevrimdışı • '+Path(log.path).name)
        self.mag.clear()
        self.source.clear()
        self.mag.addItems(mf.instances(log,'MAG'))
        self.source.addItems([mf.AUTO_SOURCE,*mf.sources(log)])
        self.params.setPlainText('Kayıttaki değerler • Salt okunur\n\n'+
            ('\n'.join(f'{k}    {v}' for k,v in sorted(log.params.items()) if k.startswith(('COMPASS_','EK3_SRC','BATT_MONITOR'))) or 'Parametre kaydı bulunamadı.'))
        self.reset()

    def reset(self):
        if self.log:
            self.start.setValue(0)
            self.end.setValue(np.ceil(self.log.duration*100)/100)
            self.refresh()

    def refresh(self,*args):
        if self.log is None:
            return
        self.invalidate()
        if not self.mag.count():
            self.show_unavailable('Bu logda üç eksenli pusula ölçümü bulunmuyor.')
            return
        if self.start.value()>=self.end.value():
            self.result.setText('Bitiş başlangıçtan sonra olmalı.')
            return
        token = self.serial
        args = (self.log,self.mag.currentText(),self.source.currentText(),self.start.value(),self.end.value())
        self.result.setText('Alan ve yük ilişkisi hesaplanıyor…')
        run_bg(lambda:mf.analyze_selection(*args),
               on_done=lambda data:self.render_data(data) if token==self.serial else None,
               on_fail=lambda e:self.show_unavailable(e) if token==self.serial else None)

    def show_unavailable(self, reason):
        self.result.hide()
        self.summary.setStyleSheet('background:#435267;color:white;padding:10px;font-size:11pt')
        self.summary.setText(result_card(str(reason), 'Motor etkisi ölçülemedi.',
                                         'Değişim gerekliliği belirlenemedi.'))
        self.summary.show()

    def render_data(self,data):
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg,NavigationToolbar2QT
        from matplotlib.figure import Figure
        from matplotlib.widgets import SpanSelector
        if not self.canvas:
            self.canvas = FigureCanvasQTAgg(Figure(layout='constrained'))
            self.canvas.setMinimumSize(420,570)
            self.bar = NavigationToolbar2QT(self.canvas,self,coordinates=False)
            self.chart.addWidget(self.bar)
            self.chart.addWidget(self.canvas,1)
        self.result.hide()
        from ..core.chart_status import compass_status, protection_assessment
        source = data['source']
        status, _, _, captions = compass_status(data,source)
        protection, _ = data.get('decision') or protection_assessment(data,source)
        if protection == 'KARAR İÇİN VERİ YETERSİZ':
            protection = 'Değişim gerekliliği bu kayıttan belirlenemedi.'
        motor, degree, basis = motor_summary(data)
        calibration = ('Pusula kalibrasyonunun kontrol edilmesi iyi olur.' if status=='BELİRGİN SAPMA'
                       else 'Bu ölçümler kalibrasyon gerekliliğini göstermiyor.' if status=='İYİ UYUM'
                       else 'Bu kayıttan kalibrasyon gerekliliği belirlenemedi.')
        peak = peak_description(data,self.log)
        self.result.setText('\n'.join(filter(None,[f'Kaynak: {source}' if source else '',peak,basis,*data['notes']])))
        self.why.show()
        color = {'İYİ UYUM':'#126448','İNCELEYİN':'#824a08','BELİRGİN SAPMA':'#932d36'}.get(status,'#435267')
        self.summary.setStyleSheet(f'background:{color}; color:white; padding:10px; font-size:11pt; font-weight:600')
        self.summary.setText(f'<b>{escape(motor)}</b><br>Etki derecesi: {degree} (tahmini)<br>'
                             f'Kalibrasyon: {escape(calibration)}<br>Manyetik koruma: {escape(protection)}<br>'
                             f'Pusula sapması: {escape(peak)}')
        self.summary.show()
        fig = self.canvas.figure
        for selector in getattr(self,'spans',[]):
            selector.disconnect_events()
        fig.clear()
        self.bar.update()
        axes = fig.subplots(4,1,sharex=True)
        t = data['t']
        self.spans = []
        def select(a,b):
            if b-a>.1:
                self.start.setValue(a)
                self.end.setValue(b)
                self.refresh()
        for ax in axes:
            ax.grid(alpha=.22)
            ax.tick_params(labelsize=8)
            self.spans.append(SpanSelector(ax,select,'horizontal',useblit=True))
        for k,col in enumerate(['#c44232','#198653','#225fc3']):
            axes[0].plot(t,data['xyz'][:,k],color=col,lw=.8,label='XYZ'[k])
            axes[0].plot(t,data['ref'][:,k],color=col,lw=1,ls='--')
        axes[0].legend(ncol=3,fontsize=8,loc='upper right')
        axes[0].set_title('Ölçüm ve referans (kesikli) • mG',fontsize=10,loc='left')
        axes[1].plot(t,data['norm'],color='#067b90',lw=.9)
        axes[1].plot(t,np.linalg.norm(data['ref'],axis=1),'k--',lw=1)
        axes[1].set_title('Toplam alan • mG',fontsize=10,loc='left')
        axes[2].plot(t,data['x'],color='#7850a8')
        src = data['source']
        unit = 'A' if src.endswith('.Curr') else 'm/s²' if src.startswith('VIBE') else 'dev/dk' if src.startswith('RPM') else 'log ölçeği'
        axes[2].set_title((src+' • '+unit) if src else 'Yük kaydı yok',fontsize=10,loc='left')
        axes[3].plot(t,data['residual'],color='#cc571a')
        axes[3].set_title('Vektör farkı • mG' if np.isfinite(data['residual']).any() else 'Referans hesaplanamadı',fontsize=10,loc='left')
        if data['model'] is not None:
            axes[3].plot(t,data['preview'],color='#006994',lw=1)
            axes[3].set_title('Vektör farkı • mG   |   Turuncu ölçüm · Mavi model denemesi',fontsize=9,loc='left')
        axes[3].set_xlabel('Log başlangıcından itibaren saniye',fontsize=9)
        for ax,caption in zip(axes,captions):
            ax.set_title(ax.get_title(loc='left')+'  |  '+caption,loc='left',fontsize=8,wrap=True)
        if t.max()>t.min():
            axes[0].set_xlim(t.min(),t.max())
        valid = np.flatnonzero(np.isfinite(data['residual']))
        if valid.size and t.max()>t.min():
            peak_time = t[valid[np.argmax(data['residual'][valid])]]
            self.peak_window = (peak_time,t.min(),t.max())
            self.peak_mark = axes[-1].axvline(peak_time,color='#a52a2a',ls='--',visible=False)
            self.peak_btn.show()
        self.canvas.show()
        self.bar.show()
        self.canvas.draw_idle()
