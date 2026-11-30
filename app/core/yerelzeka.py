"""v1.1.28 ORTAK çevrimdışı yapay zekâ paketleri (bütün programlarla aynı dosyalar).

Bilgisayardaki öbür programlar (Falcon Ofis, Kitaplık, Sınav, İHA, …) çevrimdışı çeviri modellerini ortak depoya indirir:
<kök>\\yerel-zeka (kök = D:\\ClaudeCevrimdisiPaketler gibi; ortak-cekirdek web/yerel-zeka/fc-paket-deposu.js + fc-yerel-zeka-main.js).
Bu modül AYNI klasörü, AYNI durum dosyasını (durum.json), AYNI kilidi (.kilit-indir) ve AYNI ortak ilerleme dosyasını (.ilerleme.json)
kullanır; böylece bir paket bilgisayarda bir kez iner:
  llm  TranslateGemma (Google, Gemma 3 tabanlı çeviri modeli) GGUF — 16 GB+ bellekte 12B, daha azında 4B
  mt   Meta NLLB-200 600M ONNX (tam duyarlık) — hızlı yedek
Başka program indirirken bu program bekler ve o indirmenin ilerlemesini gösterir; yarım kalan indirme (hangi program başlatmış olursa
olsun) kaldığı yerden sürer (.indirilen/<paket>/<dosya>.part, parçalı dosyalarda .parcalar/NNN). SHA-256 doğrulanır.
"""
from __future__ import annotations
import hashlib, json, os, shutil, tarfile, threading, time, urllib.error, urllib.request

RELEASE = 'https://github.com/departures-mil/ortak-cekirdek/releases/download/yerel-zeka-v1/'
NAMES = ('llm', 'mt')
APPROX_MB = {'llm-12b': 9213, 'llm-4b': 3939, 'mt': 3376}
STALE = 180          # sn: nabızsız kilit bayat sayılır (JS ile aynı)
PROGRAM = 'Pixhawk Log Analiz'


class Cancelled(Exception):
    pass


# ------------------------------------------------------------------ konum
def depo_kok():
    """Ortak deponun kökü: FC_PAKET_DEPOSU > paket-deposu.json / sistem dışı disk (paketler.ortak_depo) > %LOCALAPPDATA%."""
    e = os.environ.get('FC_PAKET_DEPOSU')
    if e:
        os.makedirs(e, exist_ok=True); return e
    try:
        from . import paketler
        k = paketler.ortak_depo()
        if k: return k
    except Exception:
        pass
    b = os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), '.local', 'share')
    d = os.path.join(b, 'ClaudeCevrimdisiPaketler'); os.makedirs(d, exist_ok=True)
    return d


def root():
    d = os.path.join(depo_kok(), 'yerel-zeka'); os.makedirs(d, exist_ok=True)
    return d


def _rj(f, d=None):
    try:
        with open(f, encoding='utf-8') as r: return json.load(r)
    except Exception:
        return d


def _wj(f, o):
    t = f + '.tmp%d' % os.getpid()
    with open(t, 'w', encoding='utf-8') as w: json.dump(o, w, ensure_ascii=False, indent=1)
    os.replace(t, f)


def state():
    s = _rj(os.path.join(root(), 'durum.json'), None) or {}
    s.setdefault('packs', {})
    return s


def _save_state(s):
    _wj(os.path.join(root(), 'durum.json'), s)


def ram_gb():
    try:
        if os.name == 'nt':
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [('l', ctypes.c_ulong), ('m', ctypes.c_ulong), ('t', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong),
                            ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong),
                            ('x', ctypes.c_ulonglong)]
            m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.t / 1073741824
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1073741824
    except Exception:
        return 16


# ------------------------------------------------------------------ paket listesi
_MAN = {'t': 0, 'd': None}


def _get(url, headers=None, timeout=60):
    req = urllib.request.Request(url, headers=dict({'User-Agent': 'fc-yerel-zeka'}, **(headers or {})))
    return urllib.request.urlopen(req, timeout=timeout)


def manifest(force=False):
    """paketler.json (internetten; yoksa son kaydedilen)."""
    if not force and _MAN['d'] and time.time() - _MAN['t'] < 600: return _MAN['d']
    url = os.environ.get('PX_YZ_RELEASE', RELEASE) + 'paketler.json'
    try:
        with _get(url, timeout=30) as r: raw = r.read()
        d = json.loads(raw.decode('utf-8'))
        with open(os.path.join(root(), 'paketler.json'), 'wb') as w: w.write(raw)
    except Exception:
        d = _rj(os.path.join(root(), 'paketler.json'))
    if d: _MAN.update(t=time.time(), d=d)
    return d


def pack_key(m, name):
    if name == 'llm':
        want = (state().get('settings') or {}).get('llmSize') or ('12b' if ram_gb() >= 15 else '4b')
        return 'llm-' + want if m and ('llm-' + want) in m.get('packs', {}) else 'llm-4b'
    return name


def pack_files(m, name):
    p = (m or {}).get('packs', {}).get(pack_key(m, name))
    return p['files'] if p else None


def pack_ver(m, name):
    p = m['packs'][pack_key(m, name)]
    return p.get('version') or ''.join(f.get('sha256', '') for f in p['files'])[:16]


def pack_size(m, name):
    f = pack_files(m, name)
    return sum(x['size'] for x in f) if f else None


def approx_mb(name):
    m = _MAN['d'] or _rj(os.path.join(root(), 'paketler.json'))
    s = pack_size(m, name) if m else None
    if s: return round(s / 1048576)
    return APPROX_MB['llm-12b' if ram_gb() >= 15 else 'llm-4b'] if name == 'llm' else APPROX_MB.get(name, 0)


# ------------------------------------------------------------------ durum
def installed(name):
    d = os.path.join(root(), name)
    return d if state()['packs'].get(name) and os.path.isdir(d) else None


def llm_path():
    d = installed('llm')
    if not d: return None
    for f in sorted(os.listdir(d)):
        if f.lower().endswith('.gguf'): return os.path.join(d, f)
    return None


def mt_dir():
    d = installed('mt')
    if not d: return None
    m = os.path.join(d, 'nllb-200-distilled-600M')
    ok = all(os.path.isfile(os.path.join(m, x)) for x in ('tokenizer.json', 'onnx/encoder_model.onnx', 'onnx/decoder_model_merged.onnx'))
    return m if ok else None


def variant():
    p = llm_path()
    return os.path.basename(p)[:-5] if p else None


def size_on_disk(name):
    d = installed(name)
    if not d: return 0
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)


def boyutlar(d, on=''):
    out = {}
    for a in sorted(os.listdir(d)):
        p = os.path.join(d, a); r = on + '/' + a if on else a
        if os.path.isdir(p): out.update(boyutlar(p, r))
        elif os.path.isfile(p): out[r] = os.path.getsize(p)
    return out


def verify(names=NAMES):
    """Hızlı bütünlük: .dosyalar.json'daki boyutlar. Bozuk paket durumdan düşer (bir sonraki kurulumda yeniden iner). Bozuk ad listesi."""
    bad = []
    for n in names:
        d = installed(n)
        if not d: continue
        lst = _rj(os.path.join(d, '.dosyalar.json'))
        if not lst: continue
        for r, sz in lst.items():
            p = os.path.join(d, *r.split('/'))
            if not os.path.isfile(p) or os.path.getsize(p) != sz:
                bad.append(n); break
    if bad:
        k = _lock('indir')
        if k:
            try:
                s = state()
                for n in bad: s['packs'].pop(n, None)
                _save_state(s)
            finally:
                k.release()
    return bad


def remove(name):
    k = _lock('indir')
    if not k: raise RuntimeError('busy')
    try:
        shutil.rmtree(os.path.join(root(), name), ignore_errors=True)
        s = state(); s['packs'].pop(name, None); _save_state(s)
    finally:
        k.release()


# ------------------------------------------------------------------ kilit (fc-paket-deposu.js ile aynı)
class _Lock:
    def __init__(self, f):
        self.f = f; self.stop = threading.Event()
        threading.Thread(target=self._beat, daemon=True).start()

    def _beat(self):
        while not self.stop.wait(30):
            try: os.utime(self.f, None)
            except Exception: pass

    def release(self):
        self.stop.set()
        try: os.remove(self.f)
        except Exception: pass


def _lock(ad):
    f = os.path.join(root(), '.kilit-' + ad)
    for _ in range(2):
        try:
            fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({'pid': os.getpid(), 'program': PROGRAM, 't': int(time.time() * 1000)}).encode()); os.close(fd)
            return _Lock(f)
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(f) > STALE: os.remove(f); continue
            except Exception:
                pass
            return None
        except Exception:
            return None
    return None


# ------------------------------------------------------------------ ortak ilerleme (.ilerleme.json)
def _ilr():
    return os.path.join(root(), '.ilerleme.json')


def other_progress():
    """Başka program indiriyorsa onun ilerlemesi (dict) ya da None."""
    d = _rj(_ilr())
    if not d or d.get('pid') == os.getpid() or time.time() * 1000 - float(d.get('t') or 0) > 20000: return None
    return d


def _write_progress(ev):
    try:
        t = _ilr() + '.%d' % os.getpid()
        with open(t, 'w', encoding='utf-8') as w:
            json.dump(dict(ev, program=PROGRAM, pid=os.getpid(), t=int(time.time() * 1000)), w)
        os.replace(t, _ilr())
    except Exception:
        pass


def _clear_progress():
    d = _rj(_ilr())
    if d and d.get('pid') == os.getpid():
        try: os.remove(_ilr())
        except Exception: pass


# ------------------------------------------------------------------ indirme
def _sha_file(p, h=None):
    h = h or hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h


def _download(url, dest, size, sha, prog, cancel):
    """Tek dosya: dest.part'a kaldığı yerden (Range), SHA-256, sonra dest. prog(eklenen_bayt)."""
    part = dest + '.part'; os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.isfile(dest) and os.path.getsize(dest) == size:
        prog(size); return
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if have > size: os.remove(part); have = 0
    h = _sha_file(part) if have else hashlib.sha256()
    prog(have)
    tries = 0
    while have < size:
        if cancel and cancel(): raise Cancelled()
        try:
            with _get(url, {'Range': 'bytes=%d-' % have} if have else None) as r:
                if have and r.status == 200:                 # sunucu Range desteklemiyor: baştan
                    prog(-have); have = 0; h = hashlib.sha256(); mode = 'wb'
                else:
                    mode = 'ab' if have else 'wb'
                with open(part, mode) as w:
                    while True:
                        if cancel and cancel(): raise Cancelled()
                        b = r.read(1 << 20)
                        if not b: break
                        w.write(b); h.update(b); have += len(b); prog(len(b))
        except Cancelled:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 416 and have >= size: break
            raise RuntimeError('HTTP %d %s' % (e.code, os.path.basename(dest)))
        except Exception:
            tries += 1
            if tries > 5: raise
            time.sleep(min(30, 3 * tries))
    if sha and h.hexdigest() != sha:
        os.remove(part); raise RuntimeError('SHA-256 mismatch: ' + os.path.basename(dest))
    os.replace(part, dest)


def _download_parts(f, rel, dest, prog, cancel):
    pdir = dest + '.parcalar'
    for i, p in enumerate(f['parts']):
        _download(p.get('url') or rel + p['asset'], os.path.join(pdir, '%03d' % i), p['size'], p.get('sha256'), prog, cancel)
    tmp = dest + '.birlesik'; h = hashlib.sha256()
    with open(tmp, 'wb') as w:
        for i in range(len(f['parts'])):
            with open(os.path.join(pdir, '%03d' % i), 'rb') as r:
                for b in iter(lambda: r.read(8 << 20), b''): h.update(b); w.write(b)
    if f.get('sha256') and h.hexdigest() != f['sha256']:
        shutil.rmtree(pdir, ignore_errors=True); os.remove(tmp)
        raise RuntimeError('SHA-256 mismatch: ' + f['asset'])
    os.replace(tmp, dest); shutil.rmtree(pdir, ignore_errors=True)


def _extract(src, to):
    os.makedirs(to, exist_ok=True)
    base = os.path.realpath(to)
    with tarfile.open(src) as t:
        for m in t.getmembers():
            p = os.path.realpath(os.path.join(to, m.name))
            if not (p == base or p.startswith(base + os.sep)): raise RuntimeError('unsafe path in ' + os.path.basename(src))
            if not (m.isfile() or m.isdir()): continue
            if hasattr(tarfile, 'data_filter'): t.extract(m, to, filter='data')
            else: t.extract(m, to)


def todo(names=NAMES, m=None):
    """Kurulması / güncellenmesi gereken paketler [(ad, dosyalar, sürüm)]."""
    m = m or manifest()
    if not m: return None
    st = state(); out = []
    for n in names:
        files = pack_files(m, n)
        if not files: continue
        v = pack_ver(m, n)
        if st['packs'].get(n, {}).get('version') == v and os.path.isdir(os.path.join(root(), n)): continue
        out.append((n, files, v))
    return out


def install(names=NAMES, on_progress=None, cancel=None, wait=True):
    """Ortak paketleri kurar. on_progress(ev): ev = {'phase', 'pct', 'doneMB', 'totalMB', 'leftMB', 'speed' (MB/sn), 'eta', 'pack', 'baska'}.
    Başka program depoyla çalışıyorsa (kilit) bekler ve onun ilerlemesini bildirir. Kurulan paket adlarını döndürür."""
    emit = on_progress or (lambda ev: None)
    k = _lock('indir'); seen = False
    while not k:
        if not wait: return []
        if cancel and cancel(): raise Cancelled()
        o = other_progress()
        if o: seen = True; emit(dict(o, baska=o.get('program') or True))
        else: emit({'phase': 'bekliyor'})
        time.sleep(2)
        k = _lock('indir')
    if seen: emit({'phase': 'bitti', 'pct': 100, 'baska': True})
    try:
        return _install(names, emit, cancel)
    finally:
        _clear_progress(); k.release()


def _install(names, emit, cancel):
    m = manifest(force=True)
    if not m: raise RuntimeError('paketler.json: no internet')
    rel = os.environ.get('PX_YZ_RELEASE', RELEASE)
    work = todo(names, m)
    if not work: return []
    r = root(); total = sum(f['size'] for _, fs, _ in work for f in fs)
    try:
        free = shutil.disk_usage(r).free
        if free < total * 1.15: raise RuntimeError('Diskte yeterli yer yok: %.1f GB gerekli' % (total * 1.15 / 1073741824))
    except OSError:
        pass
    MB = 1048576.0
    st = {'done': 0, 'lastT': time.time(), 'lastD': 0, 'speed': 0.0, 'emit': 0, 'wr': 0, 'cur': None}

    def prog(n):
        st['done'] += n; now = time.time()
        if now - st['lastT'] >= 0.5:
            inst = (st['done'] - st['lastD']) / (now - st['lastT'])
            st['speed'] = st['speed'] * 0.7 + inst * 0.3 if st['speed'] else inst; st['lastT'] = now; st['lastD'] = st['done']
        if now - st['emit'] >= 0.25 or st['done'] >= total:
            d = st['done']; sp = st['speed']
            ev = {'phase': 'indiriliyor', 'pct': min(100.0, d / total * 100) if total else 0, 'doneMB': d / MB, 'totalMB': total / MB,
                  'leftMB': max(0, total - d) / MB, 'speed': sp / MB, 'eta': round((total - d) / sp) if sp > 0 else None, 'pack': st['cur']}
            if now - st['wr'] >= 1 or d >= total: _write_progress(ev); st['wr'] = now
            st['emit'] = now; emit(ev)
    got = []
    for n, files, ver in work:
        st['cur'] = n
        tmp = os.path.join(r, '.indirilen', n); dest = os.path.join(r, n)
        for f in files:
            out = os.path.join(tmp, f['asset'])
            if f.get('parts'): _download_parts(f, rel, out, prog, cancel)
            else: _download(f.get('url') or rel + f['asset'], out, f['size'], f.get('sha256'), prog, cancel)
        ev = {'phase': 'aciliyor', 'pack': n, 'pct': 100}; emit(ev); _write_progress(ev)
        stage = os.path.join(r, '.kurulan-' + n)
        shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
        for f in files:
            src = os.path.join(tmp, f['asset'])
            if f.get('extract'):
                _extract(src, stage if f['extract'] is True else os.path.join(stage, f['extract']))
            else:
                to = os.path.join(stage, *(f.get('path') or f['asset']).split('/'))
                os.makedirs(os.path.dirname(to), exist_ok=True); os.replace(src, to)
        _release_engines()
        shutil.rmtree(dest, ignore_errors=True); os.replace(stage, dest); shutil.rmtree(tmp, ignore_errors=True)
        try: _wj(os.path.join(dest, '.dosyalar.json'), boyutlar(dest))
        except Exception: pass
        s = state()
        s['packs'][n] = {'version': ver, 'bytes': sum(f['size'] for f in files), 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                         'program': PROGRAM}
        _save_state(s); got.append(n)
    emit({'phase': 'bitti', 'pct': 100})
    return got


_RELEASE_HOOKS = []


def _release_engines():
    """Paket değişmeden önce açık modelleri kapat (Windows'ta açık dosya taşınamaz)."""
    for f in list(_RELEASE_HOOKS):
        try: f()
        except Exception: pass
