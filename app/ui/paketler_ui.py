"""v1.1.26 çevrimdışı paketler arayüzü.

PackWatch   arka plan bekçisi: açılıştan ~20 sn sonra paketleri doğrular (her açılışta hızlı = boyut, haftada bir SHA-256),
            eksik/bozuk dosyayı yalnız onu indirerek onarır, internet varsa eksik en iyi paketleri (NLLB 3.3B, OCR) arka planda
            indirir. İnternet yoksa 10 dakikada bir yeniden dener; bitince sağ altta bildirim.
PacksCard   Ayarlar → Çevrimdışı paketler: klasör seçimi/taşıma, doğrulama ve onarım, taşıma paketi oluştur/yükle, LAN'dan alma.
run_import  `--import-bundle <klasör>` (kurulumdan sonra) ya da karttan taşıma paketi yükleme.
"""
from __future__ import annotations
import os, shutil, sys, threading, time
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import (QGroupBox, QVBoxLayout, QHBoxLayout, QCheckBox, QFileDialog, QDialog, QApplication)
from .i18n import t
from .common import label, button, info, error, open_path
from ..core import paketler as PK, yerelzeka as YZ

LOCK = threading.Lock()          # aynı anda tek paket işi (bekçi + kart)
WEEK = 7 * 86400


def _mb(b):
    from fccore.progress import mb
    return mb(b)


def notify(msg, kind='success'):
    """Sağ altta bildirim: program içi toast + Windows bildirim alanı."""
    try:
        from fccore.widgets import toast
        toast(msg, kind, 9000)
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QSystemTrayIcon
        if not QSystemTrayIcon.isSystemTrayAvailable(): return
        app = QApplication.instance()
        tr = getattr(app, '_px_tray', None)
        if tr is None:
            tr = QSystemTrayIcon(app.windowIcon(), app); app._px_tray = tr
        tr.show(); tr.showMessage(t('pk_title_app'), msg, QSystemTrayIcon.Information, 9000)
    except Exception:
        pass


def _free(path):
    p = os.path.abspath(path)
    while not os.path.exists(p) and os.path.dirname(p) != p: p = os.path.dirname(p)
    try: return shutil.disk_usage(p).free
    except Exception: return 1 << 62


class _Bridge(QObject):
    prog = Signal(object)
    done = Signal(object)
    fail = Signal(str)


def _start(fn, on_prog, on_done, on_fail):
    """fn(prog) arka planda; prog(done, total) ana iş parçacığına sinyalle taşınır."""
    b = _Bridge()
    b.prog.connect(on_prog); b.done.connect(on_done); b.fail.connect(on_fail)

    def run():
        if not LOCK.acquire(blocking=False):
            b.fail.emit('busy'); return
        try:
            r = fn(lambda d, n: b.prog.emit((d, n)))
            b.done.emit(r)
        except PK.Cancelled:
            b.fail.emit('cancelled')
        except Exception as e:
            import traceback; traceback.print_exc()
            b.fail.emit(str(e) or e.__class__.__name__)
        finally:
            LOCK.release()
    _start.keep.add(b)
    b.done.connect(lambda *_: _start.keep.discard(b)); b.fail.connect(lambda *_: _start.keep.discard(b))
    threading.Thread(target=run, daemon=True).start()
    return b


_start.keep = set()


# ------------------------------------------------------------------ v1.1.28 ortak paketler (yerelzeka.py)
def _name(p):
    if p == 'yz:llm': return 'TranslateGemma'
    if p == 'yz:mt': return 'NLLB-200 600M'
    return PK.PACKS[p]['name']


def _shared(out, prog, st, cancel):
    """Eksik ortak çeviri paketlerini (TranslateGemma + NLLB-200) ortak depoya indirir. Öbür programlarda inmişse hiçbir şey inmez;
    başka program o an indiriyorsa bekler (aynı dosya ikinci kez inmez) ve onun ilerlemesini gösterir."""
    try:
        YZ.verify()
        work = YZ.todo()
    except Exception:
        work = None
    if work is None:
        out['offline'] = True; return
    if not work: return
    sz = sum(f['size'] for _, fs, _ in work for f in fs); free = _free(YZ.root())
    if free < sz * 1.15 + 300e6:
        out['disk'] = (sz, free); return

    def ev(e):
        if e.get('phase') != 'indiriliyor': return
        b = e.get('baska')
        st['title'] = t('pk_bg_dl', n=('TranslateGemma / NLLB-200' + (f' ← {b}' if isinstance(b, str) else '')))
        prog(int(e.get('doneMB', 0) * 1048576), int(e.get('totalMB', 0) * 1048576))
    try:
        got = YZ.install([n for n, _, _ in work], ev, cancel)
    except YZ.Cancelled:
        raise PK.Cancelled()
    out['got'] += ['yz:' + n for n in got]


# ------------------------------------------------------------------ arka plan bekçisi
class PackWatch(QObject):
    progress = Signal(object)     # {'title', 'p'} | None (bitti)

    def __init__(self, win, first_delay=20):
        super().__init__(win)
        self.win = win; self.s = win.settings
        self.cancel = False; self.state = None
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.tick)
        self.timer.start(int(first_delay * 1000))

    def later(self, sec):
        self.timer.start(int(sec * 1000))

    def tick(self):
        if LOCK.locked(): return self.later(60)
        deep = time.time() - float(self.s.get('packs_last_deep') or 0) > WEEK
        auto = bool(self.s.get('packs_auto', True))
        from fccore.progress import tracker
        trk = tracker(0); st = {'title': ''}

        def job(prog):
            try:
                st['title'] = t('pk_card')
                PK.ortak_depoya_al(prog, lambda: self.cancel)   # v1.1.27: ortak depo (D:), yeniden indirmeden
            except Exception:
                pass
            res = PK.verify_all(deep=deep, cancel=lambda: self.cancel)
            probs = PK.problems(res)
            need = [p for p in PK.PACKS if PK.PACKS[p].get('best') and not PK.installed(p)] if auto else []
            out = {'res': res, 'deep': deep, 'fixed': 0, 'got': [], 'offline': False, 'left': 0, 'disk': None}
            if auto: _shared(out, prog, st, lambda: self.cancel)      # v1.1.28 bütün programlarla ortak çeviri paketleri
            if not probs and not need: return out
            try:
                man = PK.manifest(force=True)
            except Exception:
                out['offline'] = True
                out['left'] = sum(len(res[p]['missing']) + len(res[p]['bad']) for p in probs)
                return out
            for pid in probs:
                st['title'] = t('pk_repairing', n=PK.PACKS[pid]['name'])
                n = PK.repair(pid, res[pid], prog, lambda: self.cancel, man)
                out['fixed'] += n if n > 0 else len(res[pid]['missing']) + len(res[pid]['bad'])
            for pid in need:
                if pid not in man.get('packs', {}): continue
                sz = PK.total_size(man['packs'][pid]); free = _free(PK.base_dir())
                if free < sz * 1.15 + 300e6:
                    out['disk'] = (sz, free); continue
                st['title'] = t('pk_bg_dl', n=PK.PACKS[pid]['name'])
                PK.download(pid, prog, lambda: self.cancel, man); out['got'].append(pid)
            return out

        def on_prog(x):
            d, n = x; trk.set_total(n)
            self.state = {'title': st['title'], 'p': trk.update(d)}
            self.progress.emit(self.state)

        def on_done(out):
            self.state = None; self.progress.emit(None)
            self.s['packs_last_check'] = time.time()
            if out['deep'] or out['fixed']: self.s['packs_last_deep'] = time.time()
            try: self.s.save()
            except Exception: pass
            msgs = []
            if out['fixed']: msgs.append(t('pk_bg_fixed', n=out['fixed']))
            if out['got']: msgs.append(t('pk_bg_done', n=', '.join(_name(p) for p in out['got'])))
            if msgs: notify('\n'.join(msgs))
            if out['disk'] and not self.s.get('packs_disk_warned'):
                notify(t('pk_bg_disk', need=_mb(out['disk'][0]), free=_mb(out['disk'][1])), 'warn')
                self.s['packs_disk_warned'] = True
            self.later(600 if out['offline'] else 6 * 3600)

        def on_fail(m):
            self.state = None; self.progress.emit(None)
            self.later(60 if m == 'busy' else 600)       # internet koptu vb.: 10 dk sonra kaldığı yerden
        _start(job, on_prog, on_done, on_fail)


def start_watch(win):
    """Kurulu programda (ya da PX_PACKWATCH=1) bekçiyi başlatır; testlerde/geliştirmede kendiliğinden ağ indirmesi yapılmaz."""
    if not (getattr(sys, 'frozen', False) or os.environ.get('PX_PACKWATCH') == '1'): return None
    win.packwatch = PackWatch(win)
    return win.packwatch


# ------------------------------------------------------------------ taşıma paketi yükleme
def run_import(win, path, box=None, after=None):
    from fccore.progress import tracker
    from ..core import tasima as TS
    root = TS.find_bundle(path)
    if not root:
        error(win, t('pk_bundle_bad')); return None
    dlg = None
    if box is None:
        from fccore.widgets import ProgressBox
        dlg = QDialog(win); dlg.setWindowTitle(t('pk_bundle_load').rstrip('…')); dlg.setMinimumWidth(560)
        v = QVBoxLayout(dlg); box = ProgressBox(); v.addWidget(box); dlg.show()
    box.setVisible(True); box.set_title(t('pk_bundle_loading')); box.busy(t('pk_bundle_loading'))
    trk = tracker(0)

    def prog(x):
        d, n = x; trk.set_total(n); box.set(trk.update(d))

    def done(r):
        box.set(trk.update(trk.update(0)['total'] or 1, finished=True))
        if dlg: dlg.close()
        k = t('pk_bundle_kept', n=r['kept'], p=r['keep_dir']) if r.get('kept') else ''
        msg = t('pk_bundle_loaded', np=len(r['packs']), a=r['added'], u=r['updated'], c=r['copied'], k=k)
        notify(msg.split('\n')[0])
        info(win, msg + '\n\n' + t('pk_bundle_restart'))
        if after: after(r)

    def fail(m):
        if dlg: dlg.close()
        else: box.setVisible(False)
        if m != 'cancelled': error(win, m)
    return _start(lambda p: TS.import_bundle(root, win.settings, win.archive, p), prog, done, fail)


# ------------------------------------------------------------------ Ayarlar kartı
class PacksCard(QGroupBox):
    def __init__(self, win):
        super().__init__(t('pk_card'))
        from fccore.widgets import ProgressBox
        from fccore.progress import tracker
        self.win = win; self.s = win.settings; self.cancel = False; self._tracker = tracker
        v = QVBoxLayout(self)
        v.addWidget(label(t('pk_card_help'), 'muted', wrap=True))
        h = QHBoxLayout()
        h.addWidget(label(t('pk_loc') + ':')); self.loc = label('', sel=True, wrap=True); h.addWidget(self.loc, 1)
        h.addWidget(button(t('pk_loc_change'), self.change_loc))
        self.b_reset = button(t('pk_loc_reset'), lambda: self.change_loc(reset=True)); h.addWidget(self.b_reset)
        h.addWidget(button(t('pk_loc_open'), lambda: open_path(PK.base_dir())))
        v.addLayout(h)
        self.auto = QCheckBox(t('pk_auto')); self.auto.setChecked(bool(self.s.get('packs_auto', True)))
        self.auto.toggled.connect(self._auto); v.addWidget(self.auto)
        self.state = label('', 'muted', wrap=True); v.addWidget(self.state)
        h = QHBoxLayout()
        self.b_ver = button('🛡 ' + t('pk_verify'), self.verify, primary=True); h.addWidget(self.b_ver)
        self.b_mk = button('💾 ' + t('pk_bundle_make'), self.make_bundle); h.addWidget(self.b_mk)
        self.b_ld = button('📥 ' + t('pk_bundle_load'), self.load_bundle); h.addWidget(self.b_ld)
        self.b_lan = button('📶 ' + t('pk_lan'), self.lan); h.addWidget(self.b_lan)
        h.addStretch(1)
        self.b_stop = button(t('pk_cancel2'), self._stop); self.b_stop.setVisible(False); h.addWidget(self.b_stop)
        v.addLayout(h)
        v.addWidget(label(t('pk_bundle_help'), 'muted', wrap=True))
        self.res = label('', wrap=True, sel=True); v.addWidget(self.res)
        self.box = ProgressBox(); self.box.setVisible(False); v.addWidget(self.box)
        pw = getattr(win, 'packwatch', None)
        if pw is not None: pw.progress.connect(self._bg)
        self.refresh()

    # --------------------------------------------------------- durum
    def refresh(self):
        c = PK.custom_location()
        self.loc.setText(PK.base_dir() if c else t('pk_loc_def', p=PK.base_dir()))
        self.b_reset.setVisible(bool(c))
        n = sum(1 for p in PK.PACKS if PK.installed(p))
        lc = self.s.get('packs_last_check')
        self.state.setText(t('pk_state', n=n, mb=_mb(PK.packs_size()),
                             t=time.strftime('%Y-%m-%d %H:%M', time.localtime(lc)) if lc else t('pk_never')))

    def _auto(self, x):
        self.s['packs_auto'] = bool(x)
        try: self.s.save()
        except Exception: pass

    def _bg(self, st):
        if self._busy_ui: return
        if st is None:
            self.box.setVisible(False); self.refresh(); return
        self.box.setVisible(True); self.box.set_title(st['title'] or t('pk_verifying')); self.box.set(st['p'])

    _busy_ui = False

    def _begin(self, title):
        self._busy_ui = True; self.cancel = False
        for b in (self.b_ver, self.b_mk, self.b_ld, self.b_lan): b.setEnabled(False)
        self.b_stop.setVisible(True); self.res.setText('')
        self.box.setVisible(True); self.box.set_title(title); self.box.busy(title)
        self.trk = self._tracker(0)

    def _prog(self, x):
        d, n = x; self.trk.set_total(n); self.box.set(self.trk.update(d))

    def _end(self, msg=None, ok=True):
        self._busy_ui = False
        for b in (self.b_ver, self.b_mk, self.b_ld, self.b_lan): b.setEnabled(True)
        self.b_stop.setVisible(False)
        if ok and getattr(self, 'trk', None):
            p = self.trk.update(0); self.box.set(self.trk.update(p['total'] or 1, finished=True))
        else:
            self.box.setVisible(False)
        if msg: self.res.setText(msg)
        self.refresh()

    def _fail(self, m):
        if m == 'busy': m = t('pk_verifying')
        self._end(None if m == 'cancelled' else m, ok=False)

    def _stop(self):
        self.cancel = True

    # --------------------------------------------------------- işlemler
    def verify(self):
        self._begin(t('pk_verifying'))
        cc = lambda: self.cancel  # noqa: E731

        def job(prog):
            tot = PK.packs_size(); st = {'d': 0}

            def vp(n):
                st['d'] += n; prog(min(st['d'], tot), tot)
            res = PK.verify_all(deep=True, prog=vp, cancel=cc)
            out = {'ok': sum(r['ok'] for r in res.values()), 'fix': 0, 'left': 0, 'offline': False}
            probs = PK.problems(res)
            if probs:
                try:
                    man = PK.manifest(force=True)
                except Exception:
                    out['offline'] = True
                    out['left'] = sum(len(res[p]['missing']) + len(res[p]['bad']) for p in probs)
                    return out
                for pid in probs:
                    n = PK.repair(pid, res[pid], prog, cc, man)
                    out['fix'] += n if n > 0 else len(res[pid]['missing']) + len(res[pid]['bad'])
            return out

        def done(o):
            self.s['packs_last_check'] = self.s['packs_last_deep'] = time.time()
            try: self.s.save()
            except Exception: pass
            msg = t('pk_vres', ok=o['ok'], fix=o['fix'], left=o['left'])
            if o['offline']: msg += '\n' + t('pk_vres_off', n=o['left'])
            self._end(msg)
            notify(msg.split('\n')[0], 'success' if not o['left'] else 'warn')
        _start(job, self._prog, done, self._fail)

    def change_loc(self, reset=False):
        new = None
        if not reset:
            new = QFileDialog.getExistingDirectory(self, t('pk_loc_pick'))
            if not new: return
            if os.path.basename(new.rstrip('\\/')).lower() != 'packs':
                new = os.path.join(new, 'PixhawkLogAnaliz', 'packs')
            need = PK.packs_size(); free = _free(new)
            if free < need + 100e6:
                error(self, t('pk_bundle_space', need=_mb(need), free=_mb(free))); return
        self._begin(t('pk_loc_moving'))
        _start(lambda p: PK.set_location(new, p, lambda: self.cancel), self._prog,
               lambda d: (self._end(t('pk_loc_done', p=d)), notify(t('pk_loc_done', p=d))), self._fail)

    def make_bundle(self):
        from ..core import tasima as TS
        from ..core.paths import data_dir
        dest = QFileDialog.getExistingDirectory(self, t('pk_bundle_pick'))
        if not dest: return
        need = PK.packs_size() + sum(os.path.getsize(p) for _, p in TS._data_files(data_dir())) + 250e6
        free = _free(dest)
        if free < need:
            error(self, t('pk_bundle_space', need=_mb(need), free=_mb(free))); return
        self._begin(t('pk_bundle_making'))

        def done(r):
            s = t('pk_bundle_setup') if r['setup'] else t('pk_bundle_nosetup')
            msg = t('pk_bundle_done', p=r['path'], f=r['files'], n=len(r['packs']), s=s)
            self._end(msg); notify(msg.split('\n')[0])
            open_path(r['path'])
        _start(lambda p: TS.make_bundle(dest, self.s, self.win.archive, p, lambda: self.cancel), self._prog, done, self._fail)

    def load_bundle(self):
        src = QFileDialog.getExistingDirectory(self, t('pk_bundle_src'))
        if not src: return
        self._begin(t('pk_bundle_loading'))
        self.box.setVisible(True)

        def after(r):
            self._end(t('pk_bundle_loaded', np=len(r['packs']), a=r['added'], u=r['updated'], c=r['copied'], k=''))
        b = run_import(self.win, src, box=self.box, after=after)
        if b is None: self._end(ok=False)
        else: b.fail.connect(lambda m: self._end(ok=False))

    def lan(self):
        from ..core import sync as SY
        self._begin(t('pk_lan'))

        def job(prog):
            peers = SY.discover(self.s)
            for p in peers:
                try:
                    if SY.lan_packs_list(self.s, p): break
                except Exception:
                    continue
            else:
                return None
            return p['name'], SY.lan_fetch_packs(self.s, p, on_progress=prog, cancel=lambda: self.cancel)

        def done(r):
            if r is None: return self._end(t('pk_lan_none'), ok=False)
            msg = t('pk_lan_done', n=len(r[1])) if r[1] else t('pk_lan_same')
            self._end(msg); notify(msg)
        _start(job, self._prog, done, self._fail)
