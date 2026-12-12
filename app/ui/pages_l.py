"""Log Bankası (v1.1.29): herkese açık gerçek loglar — araç × sınıf süzgeci, kaynak/yazar atfı, uzman yorumu, tek ya da toplu indirme,
çevrimdışı yerel klasör ve kaldırma talebi."""
from __future__ import annotations
import html, os, shutil
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextBrowser, QComboBox, QLineEdit, QSplitter, QFileDialog)
from .i18n import t, lang
from .common import label, button, run_bg, error, info, open_path
from .pages_a import Page
from .pages_p import _tbl, _it
from .log_compare import LogCompareDialog, tt as compare_text
from ..core import logbank as LB

E = html.escape
CLS_COL = {'kirim': '#F87171', 'kirim_tehlikesi': '#FBBF24', 'normal': '#34D399'}


def _mb(n):
    return f'{(n or 0) / 1e6:.1f}'


class LogBankPage(Page):
    def __init__(self, win):
        super().__init__(win)
        self.all, self.rows = [], []
        v = QVBoxLayout(self); v.setContentsMargins(16, 12, 16, 12)
        v.addWidget(label('🏦 ' + t('nav_logbank'), 'h1'))
        v.addWidget(label(t('lb_help'), 'muted', wrap=True))
        self.sum = label('', 'h2', wrap=True); v.addWidget(self.sum)
        bar = QHBoxLayout()
        self.b_open = button('⬇ ' + t('lb_open'), self.open_one, primary=True); bar.addWidget(self.b_open)
        self.b_compare = button(compare_text('compare'), self.compare_flights); bar.addWidget(self.b_compare)
        self.b_compare.setEnabled(False)
        bar.addWidget(button('🌐 ' + t('lb_src'), self.open_src))
        bar.addWidget(button('📦 ' + t('lb_pack'), self.save_pack))
        bar.addWidget(button('🗑 ' + t('lb_remove'), self.remove_req))
        bar.addWidget(button('🔄 ' + t('lb_refresh'), self.reload))
        bar.addWidget(button('📁 ' + t('lb_folder'), self.pick_folder))
        bar.addStretch(1); self.st = label('', 'muted'); bar.addWidget(self.st)
        v.addLayout(bar)
        fb = QHBoxLayout()
        self.f_veh = QComboBox(); self.f_veh.addItem(t('clf_all_veh'), None)
        for x in LB.VEHICLES: self.f_veh.addItem(x, x)
        self.f_cls = QComboBox(); self.f_cls.addItem(t('lb_all_cls'), None)
        for k in LB.CLASSES: self.f_cls.addItem(t('lb_cls_' + k), k)
        self.q = QLineEdit(); self.q.setPlaceholderText(t('search'))
        for w_ in (self.f_veh, self.f_cls): w_.currentIndexChanged.connect(self.fill); fb.addWidget(w_)
        self.q.textChanged.connect(self.fill); fb.addWidget(self.q, 1)
        v.addLayout(fb)
        sp = QSplitter(Qt.Horizontal)
        self.tb = _tbl([t('lb_c_name'), t('lb_c_veh'), t('lb_c_cls'), 'MB', t('lb_c_src'), t('lb_c_where')], 0)
        self.tb.cellDoubleClicked.connect(lambda *_: self.open_one())
        self.tb.currentCellChanged.connect(lambda *_: self.show_one())
        sp.addWidget(self.tb)
        self.det = QTextBrowser(); self.det.setOpenExternalLinks(True); sp.addWidget(self.det)
        sp.setStretchFactor(0, 5); sp.setStretchFactor(1, 2); sp.setSizes([1000, 420])
        v.addWidget(sp, 1)
        v.addWidget(label(t('lb_privacy'), 'muted', wrap=True))
        self.loaded = False

    def on_show(self):
        if not self.loaded: self.reload()

    # ------------------------------------------------------------------ veri
    def reload(self):
        self.loaded = True; self.st.setText(t('lb_loading'))
        s = self.win.settings
        w = run_bg(lambda: LB.load(s), on_done=self._loaded, on_fail=lambda e: (self.st.setText(''), error(self, str(e))))
        self._w = w

    def _loaded(self, res):
        self.all, notes = res; self.st.setText('')
        c = LB.counts(self.all)
        self.sum.setText(t('lb_sum', n=len(self.all), **{f'{v[0].lower()}{sfx}': c[v][k] for v in LB.VEHICLES for k, sfx in zip(LB.CLASSES, ('k', 'k2', 'n'))})
                         + (f"  ·  {t('lb_local')}: {LB.local_root(self.win.settings)}" if LB.local_root(self.win.settings) else f"  ·  {t('lb_online_only')}"))
        self.fill()

    def fill(self, *_):
        veh, cls, q = self.f_veh.currentData(), self.f_cls.currentData(), self.q.text().strip().lower()
        self.rows = [x for x in self.all if (not veh or x['vehicle'] == veh) and (not cls or x['cls'] == cls)
                     and (not q or q in x['name'].lower() or q in (x.get('source') or '').lower() or q in (x.get('author') or '').lower()
                          or q in (x.get('comment') or '').lower())]
        self.tb.setRowCount(len(self.rows))
        for i, x in enumerate(self.rows):
            self.tb.setItem(i, 0, _it(x['name'])); self.tb.setItem(i, 1, _it(x['vehicle']))
            self.tb.setItem(i, 2, _it(t('lb_cls_' + x['cls']), CLS_COL.get(x['cls'])))
            self.tb.setItem(i, 3, _it(_mb(x.get('size')))); self.tb.setItem(i, 4, _it(x.get('author') or x.get('source') or ''))
            self.tb.setItem(i, 5, _it('💾 ' + t('lb_local') if x.get('where') == 'local' else '☁ ' + t('lb_online')))
        self.tb.resizeColumnsToContents(); self.tb.setColumnWidth(0, min(380, self.tb.columnWidth(0)))
        if self.rows: self.tb.setCurrentCell(0, 0)
        self.show_one()

    def _cur(self):
        r = self.tb.currentRow()
        return self.rows[r] if 0 <= r < len(self.rows) else None

    def show_one(self):
        x = self._cur()
        self.b_compare.setEnabled(bool(x))
        if not x: return self.det.clear()
        d = '<div dir="rtl" style="text-align:right">' if lang() == 'ar' else '<div>'
        h = [d, f"<h3>{E(x['name'])}</h3>",
             f"<p>{E(x['vehicle'])} · <b style=\"color:{CLS_COL.get(x['cls'], '#fff')}\">{E(t('lb_cls_' + x['cls']))}</b> · {_mb(x.get('size'))} MB</p>"]
        if x.get('source'):
            s = E(x['source'])
            h.append(f"<p><b>🌐 {E(t('lb_c_src'))}:</b> " + (f'<a style="color:#60A5FA" href="{s}">{s}</a>' if x['source'].startswith('http') else s) + '</p>')
        if x.get('author'): h.append(f"<p><b>👤 {E(t('lb_author'))}:</b> {E(x['author'])}</p>")
        if x.get('license'): h.append(f"<p><b>📄 {E(t('lb_license'))}:</b> {E(x['license'])}</p>")
        if x.get('comment'): h.append(f"<hr><b>🎓 {E(t('lb_expert'))}</b><p>{E(x['comment'])}</p>")
        h.append(f"<hr><p><i>{E(t('lb_attr'))}</i></p></div>")
        self.det.setHtml(''.join(h))

    # ------------------------------------------------------------------ işlemler
    def compare_flights(self):
        selected = self._cur()
        if not selected:
            return
        candidates = LB.comparison_candidates(selected, self.all)
        if not candidates:
            return info(self, compare_text('none'))
        LogCompareDialog(self, selected, candidates).exec()

    def open_one(self):
        x = self._cur()
        if not x: return
        self.b_open.setEnabled(False)

        def prog(done, total, bps):
            w.progress.emit((done, total, bps))
        w = run_bg(lambda: LB.get_log(x, progress=prog),
                   on_done=lambda p: (self.b_open.setEnabled(True), self.st.setText(''), self.win.open_log(p)),
                   on_fail=lambda e: (self.b_open.setEnabled(True), self.st.setText(''), error(self, str(e))),
                   on_progress=lambda a: self.st.setText(t('lb_dl', p=a[0] * 100 / max(1, a[1]), d=a[0] / 1e6, tt=a[1] / 1e6, r=(a[1] - a[0]) / 1e6, s=a[2] / 1e6)))
        self._w2 = w

    def open_src(self):
        x = self._cur()
        if x and (x.get('source') or '').startswith('http'): QDesktopServices.openUrl(QUrl(x['source']))

    def remove_req(self):
        x = self._cur()
        if x: QDesktopServices.openUrl(QUrl(LB.removal_url(x)))

    def pick_folder(self):
        p = QFileDialog.getExistingDirectory(self, t('lb_folder_pick'), LB.local_root(self.win.settings) or '')
        if p:
            self.win.settings['logbank_dir'] = p; self.reload()

    def save_pack(self):
        """Süzgeçteki bütün logları seçilen klasöre (<Araç>\\<sınıf>\\) kaydeder — çevrimdışı kullanım için."""
        rows = list(self.rows)
        if not rows: return
        dst = QFileDialog.getExistingDirectory(self, t('lb_folder_pick'))
        if not dst: return

        def job():
            n = 0
            for i, x in enumerate(rows):
                out = os.path.join(dst, x['vehicle'], x['cls']); os.makedirs(out, exist_ok=True)
                p = LB.get_log(x)
                o = os.path.join(out, LB.classified_name(x['name'], x['cls']))
                if os.path.normcase(os.path.abspath(p)) == os.path.normcase(os.path.abspath(o)):
                    continue
                digest = None
                if os.path.isfile(o):
                    digest = LB.sha256_file(p)
                    if LB.sha256_file(o) == digest:
                        continue
                    stem, ext = os.path.splitext(o)
                    o = f'{stem}_{digest}{ext}'
                    if os.path.isfile(o):
                        if LB.sha256_file(o) != digest:
                            raise FileExistsError(o)
                        continue
                shutil.copyfile(p, o)
                n += 1
                w.progress.emit((i + 1, len(rows), 0))
            return n, dst

        w = run_bg(job, on_done=lambda r: (self.st.setText(''), info(self, t('lb_pack_done', n=r[0], p=r[1])), open_path(r[1])),
                   on_fail=lambda e: (self.st.setText(''), error(self, str(e))),
                   on_progress=lambda a: self.st.setText(t('lb_pack_prog', i=a[0], n=a[1])))
        self._w3 = w
