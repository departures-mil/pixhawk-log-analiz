"""Uçuş bilgileri formu (log incelemeden önce) ve Ayarlar > Log soruları düzenleyicisi."""
from __future__ import annotations
from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QStandardItemModel, QStandardItem, QFont, QFontMetrics, QColor
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox, QLineEdit, QCompleter, QToolButton,
                               QCheckBox, QScrollArea, QWidget, QListWidget, QListWidgetItem, QGroupBox, QInputDialog,
                               QSizePolicy, QFrame)
from .i18n import t, lang
from .common import button, label, run_bg, error
from ..core import flightinfo as FI

BADGE = {'log': '🔎', 'inferred': '≈', 'ai': '🤖', 'prev': '↺'}
BLANK = '—'


class ChoiceBox(QComboBox):
    """Açılır liste: seçenekler başlıklar altında gruplu (gövde tipi, otopilot, GPS); en üstte '—' (boş) seçeneği.
    Yazılabilir sorularda kutuya yazılır, yazdıkça içinde geçen seçenekler süzülür; listede olmayan değer de kabul edilir.
    Açılan liste en uzun seçeneğe göre genişler, hiçbir metin kesilmez."""
    def __init__(self, groups, editable=False, on_change=None, parent=None):
        super().__init__(parent)
        self.setEditable(editable); self.setMaxVisibleItems(22); self.setInsertPolicy(QComboBox.NoInsert)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); self.setMinimumContentsLength(22)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); self.setMinimumWidth(300); self.setMaximumWidth(520)
        m = QStandardItemModel(self); self.setModel(m)
        b = QStandardItem(BLANK); b.setData('', Qt.UserRole); m.appendRow(b)
        hf = QFont(self.font()); hf.setBold(True)
        try:
            from fccore import style
            acc = QColor(style.tok('accent'))
        except Exception:
            acc = None
        fm = QFontMetrics(hf); wide = 0
        for title, items in groups:
            if title:
                h = QStandardItem(title); h.setFlags(Qt.NoItemFlags); h.setFont(hf); h.setData(None, Qt.UserRole)
                if acc is not None and acc.isValid(): h.setForeground(acc)
                m.appendRow(h); wide = max(wide, fm.horizontalAdvance(title))
            for k, txt in items:
                it = QStandardItem(txt); it.setData(k, Qt.UserRole); m.appendRow(it); wide = max(wide, fm.horizontalAdvance(txt))
        self.view().setMinimumWidth(wide + 60)
        if editable:
            self.lineEdit().setPlaceholderText(t('fi_pick_type'))
            c = self.completer(); c.setFilterMode(Qt.MatchContains); c.setCaseSensitivity(Qt.CaseInsensitive)
            c.setCompletionMode(QCompleter.PopupCompletion)
        self.setCurrentIndex(0)
        if on_change:
            self.currentIndexChanged.connect(lambda *_: on_change())
            if editable: self.editTextChanged.connect(lambda *_: on_change())

    def _find(self, txt):
        m = self.model()
        for i in range(1, m.rowCount()):
            it = m.item(i)
            if it.isEnabled() and it.text().casefold() == txt.casefold(): return i
        return -1

    def value(self):
        if self.isEditable():
            txt = self.currentText().strip()
            if not txt or txt == BLANK: return ''
            i = self._find(txt)
            return self.itemData(i, Qt.UserRole) if i >= 0 else txt
        return self.currentData(Qt.UserRole) or ''

    def set_value(self, val):
        if val in (None, ''):
            self.setCurrentIndex(0)
            if self.isEditable():
                self.clearEditText()
            return
        m = self.model()
        for i in range(1, m.rowCount()):
            if m.item(i).isEnabled() and m.item(i).data(Qt.UserRole) == val: self.setCurrentIndex(i); return
        if self.isEditable():
            self.setCurrentIndex(-1); self.setEditText(str(val)); return
        it = QStandardItem(str(val)); it.setData(val, Qt.UserRole); m.appendRow(it)   # listede olmayan eski cevap
        self.setCurrentIndex(m.rowCount() - 1)


class Section(QFrame):
    """Katlanabilir bölüm kartı: başlığa tıklayınca açılır/kapanır; sağda 'cevaplanan / toplam'."""
    def __init__(self, sid, icon, title, on_toggle=None):
        super().__init__(); self.setObjectName('card'); self.sid = sid
        v = QVBoxLayout(self); v.setContentsMargins(12, 6, 12, 8); v.setSpacing(4)
        hh = QHBoxLayout(); hh.setContentsMargins(0, 0, 0, 0)
        self.head = QToolButton(); self.head.setCheckable(True); self.head.setChecked(True)
        self.head.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); self.head.setAutoRaise(True)
        self.head.setText(f'{icon}  {title}'); self.head.setCursor(Qt.PointingHandCursor)
        f = QFont(self.head.font()); f.setBold(True)
        if f.pointSizeF() > 0: f.setPointSizeF(f.pointSizeF() * 1.08)
        elif f.pixelSize() > 0: f.setPixelSize(round(f.pixelSize() * 1.08))
        self.head.setFont(f)
        self.head.setStyleSheet('QToolButton { border: 0; background: transparent; padding: 2px 0; }')
        self.count = QLabel(''); self.count.setObjectName('muted')
        hh.addWidget(self.head); hh.addStretch(1); hh.addWidget(self.count); v.addLayout(hh)
        self.body = QWidget(); self.body.setObjectName('root'); self.grid = QGridLayout(self.body)
        self.grid.setContentsMargins(4, 0, 0, 2); self.grid.setHorizontalSpacing(10); self.grid.setVerticalSpacing(3)
        self.grid.setColumnMinimumWidth(0, 230); self.grid.setColumnMinimumWidth(1, 22); self.grid.setColumnStretch(3, 1)
        v.addWidget(self.body)
        self.head.toggled.connect(self._tog); self._cb = on_toggle; self._arrow()

    def _arrow(self):
        self.head.setArrowType(Qt.DownArrow if self.head.isChecked() else (Qt.LeftArrow if self.layoutDirection() == Qt.RightToLeft else Qt.RightArrow))

    def _tog(self, on):
        self.body.setVisible(on); self._arrow()
        if self._cb: self._cb()

    def is_open(self): return self.head.isChecked()

    def set_open(self, on): self.head.setChecked(bool(on))


class FlightInfoDialog(QDialog):
    def __init__(self, win, info, src, parent=None, L=None, detected=None):
        super().__init__(parent or win)
        self.win = win; self.s = win.settings; self.L = L; self.src = dict(src or {})
        self.detected = detected
        self._confirmed_power = ''
        self._ai_request = None
        lg = lang(); self.setWindowTitle(t('fi_title')); self.setMinimumSize(860, 680)
        if lg == 'ar': self.setLayoutDirection(Qt.RightToLeft)
        v = QVBoxLayout(self)
        v.addWidget(label(t('fi_intro'), 'muted', wrap=True))
        tools = QHBoxLayout()
        tools.addWidget(label(t('fi_badges'), 'muted', wrap=True), 1)
        self.b_clear = button(t('fi_clear_all'), self._clear_all, tip=t('fi_clear_all_tip'))
        self.b_clear.setAutoDefault(False)
        tools.addWidget(self.b_clear)
        self.b_all = button('', self._toggle_all); tools.addWidget(self.b_all)
        v.addLayout(tools)
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); sa.setFrameShape(QFrame.NoFrame)
        body = QWidget(); body.setObjectName('root'); bv = QVBoxLayout(body); bv.setContentsMargins(0, 0, 6, 0); bv.setSpacing(8)
        sa.setWidget(body); v.addWidget(sa, 1)
        self.w = {}; self.rows = {}; self.secs = {}; self.sec_of = {}
        shut = set(FI.conf(self.s).get('closed') or [])
        for sid, icon, title, ids in FI.sections(self.s, lg):
            sec = Section(sid, icon, title, on_toggle=self._sec_toggled); self.secs[sid] = sec; bv.addWidget(sec)
            for r, qid in enumerate(ids):
                q = FI.QBYID[qid]
                lab = QLabel(f"{q.get('icon', '')}  {FI.label(qid, lg)}"); lab.setWordWrap(True)
                if qid == 'crashed': f = QFont(lab.font()); f.setBold(True); lab.setFont(f)
                badge = QLabel(''); badge.setObjectName('muted'); badge.setAlignment(Qt.AlignCenter)
                if q['kind'] in ('choice', 'edit'):
                    wid = ChoiceBox(FI.grouped(qid, self.s, lg), editable=q['kind'] == 'edit', on_change=self._dep)
                    if qid == 'power':
                        wid.activated.connect(lambda _, box=wid: self._confirm_power(box.value()))
                    self.w[qid] = ('combo', wid)
                else:
                    wid = QLineEdit(); wid.setPlaceholderText(q.get('ph', '')); wid.setMinimumWidth(300)
                    wid.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed); wid.setMaximumWidth(520 if qid != 'notes' else 16777215)
                    wid.textChanged.connect(lambda *_: self._count()); self.w[qid] = ('line', wid)
                sec.grid.addWidget(lab, r, 0, Qt.AlignVCenter); sec.grid.addWidget(badge, r, 1)
                sec.grid.addWidget(wid, r, 2, 1, 2 if qid == 'notes' else 1)
                self.rows[qid] = (lab, wid, badge); self.sec_of[qid] = sid
            sec.set_open(sid not in shut)
        bv.addStretch(1)
        self.set_values(info)
        bot = QHBoxLayout()
        self.ask = QCheckBox(t('fi_ask')); self.ask.setChecked(FI.conf(self.s)['ask']); bot.addWidget(self.ask)
        bot.addStretch(1)
        from ..core import ai as AI
        self.b_ai = button('🤖 ' + t('fi_ai'), self._ai); self.b_ai.setEnabled(AI.available(self.s) and L is not None)
        if not AI.available(self.s): self.b_ai.setToolTip(t('fi_ai_off'))
        bot.addWidget(self.b_ai)
        self.b_auto = button(t('fi_auto_analyze'), self._auto_analyze, tip=t('fi_auto_analyze_tip'))
        self.b_auto.setAutoDefault(False)
        self.b_auto.setEnabled(L is not None)
        bot.addWidget(self.b_auto)
        bot.addWidget(button(t('fi_skip'), self._skip))
        bot.addWidget(button('✔ ' + t('fi_ok'), self.accept, primary=True))
        v.addLayout(bot)
        self.skipped = False
        self._sec_toggled()

    # ------------------------------------------------------------ bölümler
    def _sec_toggled(self):
        if not hasattr(self, 'b_all'): return
        any_open = any(s.is_open() for s in self.secs.values())
        self.b_all.setText(('▴ ' + t('fi_collapse_all')) if any_open else ('▾ ' + t('fi_expand_all')))

    def _toggle_all(self):
        on = not any(s.is_open() for s in self.secs.values())
        for s in self.secs.values(): s.set_open(on)

    def _count(self):
        vals = self.values()
        for sid, sec in self.secs.items():
            vis = [q for q, s in self.sec_of.items() if s == sid and self.rows[q][1].isVisibleTo(sec)]
            done = sum(1 for q in vis if vals.get(q) not in (None, '', 'unknown'))
            sec.count.setText(f'{done} / {len(vis)}')

    # ------------------------------------------------------------ değerler
    def set_values(self, info):
        self._confirmed_power = (info or {}).get('power_confirmed', '')
        for qid, (kind, w) in self.w.items():
            val = (info or {}).get(qid)
            with QSignalBlocker(w):
                if kind == 'combo': w.set_value(val)
                else: w.setText(str(val or ''))
            b = self.src.get(qid) if val not in (None, '') else None
            self.rows[qid][2].setText(BADGE.get(b, ''))
            self.rows[qid][2].setToolTip(t('fi_badges') if b else '')
        self._dep()

    def _confirm_power(self, power):
        self._confirmed_power = power

    def _clear_all(self):
        self._reset_ai_request()
        self.src.clear()
        self.set_values({})

    def _auto_analyze(self):
        if self.L is None:
            return
        self._reset_ai_request()
        values, sources = self.detected if self.detected is not None else FI.detect(self.L)
        self.src = dict(sources)
        self.set_values(values)
        self.accept()

    def values(self):
        out = {}
        for qid, (kind, w) in self.w.items():
            v = w.value() if kind == 'combo' else w.text().strip()
            if v not in (None, ''): out[qid] = v
        if self._confirmed_power and self._confirmed_power == out.get('power'):
            out['power_confirmed'] = self._confirmed_power
        return out

    def _dep(self):
        if not hasattr(self, 'rows'): return
        vals = self.values()
        for qid, (lab, wid, badge) in self.rows.items():
            si = FI.QBYID[qid].get('show_if')
            on = (not si) or vals.get(si[0]) in si[1]
            for x in (lab, wid, badge): x.setVisible(on)
        self._count()

    # ------------------------------------------------------------ YZ
    def _reset_ai_request(self):
        if self._ai_request is not None:
            self._ai_request = None
            self.b_ai.setText('🤖 ' + t('fi_ai'))
            self.b_ai.setEnabled(True)

    def _ai(self):
        initial = self.values()
        request = self._ai_request = object()
        self.b_ai.setEnabled(False); self.b_ai.setText('🤖 …')
        def job():
            return FI.ai_fill(self.L, self.s, self.win.usage, initial)
        def ok(d):
            if self._ai_request is not request:
                return
            self._reset_ai_request()
            if not d: return error(self, t('fi_ai_none'))
            current = self.values()
            additions = {k: v for k, v in d.items() if current.get(k) in (None, '', 'unknown')}
            self.src.update(dict.fromkeys(additions, 'ai'))
            self.set_values({**current, **additions})
        def fail(e):
            if self._ai_request is request:
                self._reset_ai_request()
                error(self, e)
        run_bg(job, on_done=ok, on_fail=fail)

    def _skip(self):
        self.skipped = True; self.accept()

    def done(self, r):
        self._reset_ai_request()
        c = FI.conf(self.s); c['ask'] = self.ask.isChecked()
        c['closed'] = [k for k, sec in self.secs.items() if not sec.is_open()]; self.s['fi'] = c
        try: self.win.settings.save()
        except Exception: pass
        super().done(r)


# ------------------------------------------------------------------ Ayarlar
class QuestionEditor(QGroupBox):
    """Ayarlar > Log soruları: soruları aç/kapat, seçenek ekle/çıkar."""
    def __init__(self, win):
        super().__init__(t('fi_set_title'))
        self.win = win; lg = lang()
        v = QVBoxLayout(self)
        v.addWidget(label(t('fi_set_desc'), 'muted', wrap=True))
        c = FI.conf(win.settings)
        top = QHBoxLayout()
        self.ask = QCheckBox(t('fi_ask')); self.ask.setChecked(c['ask']); self.ask.toggled.connect(self._save); top.addWidget(self.ask)
        self.aif = QCheckBox(t('fi_ai_auto')); self.aif.setChecked(c['ai_fill']); self.aif.toggled.connect(self._save); top.addWidget(self.aif)
        top.addStretch(1); v.addLayout(top)
        h = QHBoxLayout()
        self.qs = QListWidget(); self.qs.setMaximumWidth(300)
        for q in FI.QUESTIONS:
            it = QListWidgetItem(f"{q.get('icon', '')} {FI.label(q['id'], lg)}"); it.setData(Qt.UserRole, q['id'])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable); it.setCheckState(Qt.Unchecked if q['id'] in c['off'] else Qt.Checked)
            self.qs.addItem(it)
        self.qs.itemChanged.connect(lambda *_: self._save()); self.qs.currentItemChanged.connect(lambda *_: self._fill())
        h.addWidget(self.qs)
        rv = QVBoxLayout()
        self.opts = QListWidget(); rv.addWidget(self.opts, 1)
        bh = QHBoxLayout()
        bh.addWidget(button('＋ ' + t('fi_add'), self._add)); bh.addWidget(button('－ ' + t('fi_del'), self._del))
        bh.addWidget(button('↺ ' + t('fi_reset'), self._reset)); bh.addStretch(1)
        rv.addLayout(bh); h.addLayout(rv, 1); v.addLayout(h)
        self.qs.setCurrentRow(0)

    def _qid(self):
        it = self.qs.currentItem(); return it.data(Qt.UserRole) if it else None

    def _fill(self):
        self.opts.clear(); qid = self._qid()
        if not qid: return
        has = FI.QBYID[qid].get('opts') is not None
        for k, txt in FI.options(qid, self.win.settings, lang()):
            it = QListWidgetItem(txt); it.setData(Qt.UserRole, k); self.opts.addItem(it)
        self.opts.setEnabled(has)

    def _save(self):
        c = FI.conf(self.win.settings)
        c['ask'] = self.ask.isChecked(); c['ai_fill'] = self.aif.isChecked()
        c['off'] = [self.qs.item(i).data(Qt.UserRole) for i in range(self.qs.count()) if self.qs.item(i).checkState() != Qt.Checked]
        self.win.settings['fi'] = c
        try: self.win.settings.save()
        except Exception: pass

    def _add(self):
        qid = self._qid()
        if not qid or FI.QBYID[qid].get('opts') is None: return
        txt, ok = QInputDialog.getText(self, t('fi_add'), FI.label(qid, lang()))
        txt = (txt or '').strip()
        if not ok or not txt: return
        c = FI.conf(self.win.settings)
        c['add'].setdefault(qid, [])
        if txt not in c['add'][qid]: c['add'][qid].append(txt)
        if txt in c['del'].get(qid, []): c['del'][qid].remove(txt)
        self.win.settings['fi'] = c; self._save(); self._fill()

    def _del(self):
        qid = self._qid(); it = self.opts.currentItem()
        if not qid or not it: return
        k = it.data(Qt.UserRole); c = FI.conf(self.win.settings)
        if k in c['add'].get(qid, []): c['add'][qid].remove(k)
        else: c['del'].setdefault(qid, []).append(k)
        self.win.settings['fi'] = c; self._save(); self._fill()

    def _reset(self):
        qid = self._qid()
        if not qid: return
        c = FI.conf(self.win.settings); c['add'].pop(qid, None); c['del'].pop(qid, None)
        self.win.settings['fi'] = c; self._save(); self._fill()
