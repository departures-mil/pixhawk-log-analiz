"""Çevrimdışı paketler: NLLB-200 çeviri modelleri ve Tesseract OCR (tessdata_best: Türkçe, İngilizce, Arapça).

Paketler GitHub Actions'ta (.github/workflows/packs.yml) üretilip bu deponun 'packs' ön sürümüne yüklenir; program
packs.json bildirimini okur, dosyaları parça parça (kaldığı yerden devam ederek) indirir, her parçayı SHA-256 ile doğrular
ve birleştirir. Konum: %LOCALAPPDATA%\\PixhawkLogAnaliz\\packs (dolaşım profiline girmez, kurulum klasörüne yazılmaz);
v1.1.26'dan beri kullanıcı başka bir klasör seçebilir (packs_location.txt). Her kurulu paketin içinde .files.json = tüm dosyaların
boyutu ve SHA-256'sı; verify()/repair() eksik ya da bozuk TEK dosyayı bile bulup yalnız onu yeniden indirir (kaldığı yerden).
Taşıma: export_packs()/import_packs() (USB, harici disk, taşıma paketi), LAN'dan alma sync.lan_fetch_packs().
"""
from __future__ import annotations
import hashlib, json, os, shutil, time, urllib.request, zipfile

REPO = 'departures-mil/pixhawk-log-analiz'
MANIFEST_URL = f'https://github.com/{REPO}/releases/download/packs/packs.json'
PACKS = {
    # v1.1.28: çeviri modelleri artık bütün programlarla ORTAK (yerelzeka.py: TranslateGemma + NLLB-200 600M). Eski NLLB paketleri
    # yalnız kuruluysa görünür ve yedek olarak kullanılır; yeniden indirilmez.
    'nllb-3.3b': {'name': 'NLLB-200 3.3B', 'kind': 'mt', 'approx_mb': 3400, 'legacy': True},
    'nllb-1.3b': {'name': 'NLLB-200 1.3B', 'kind': 'mt', 'approx_mb': 1400, 'legacy': True},
    'ocr': {'name': 'Tesseract OCR (tessdata_best)', 'kind': 'ocr', 'approx_mb': 120, 'best': True},
}
MT_ORDER = ('nllb-3.3b', 'nllb-1.3b')
_MAN = {'t': 0, 'd': None}


def _local_root():
    b = os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), '.local', 'share')
    return os.path.join(b, 'PixhawkLogAnaliz')


def default_dir():
    return os.environ.get('PX_PACKS_DIR') or os.path.join(_local_root(), 'packs')


def _ptr():
    return os.path.join(os.path.dirname(default_dir()), 'packs_location.txt')


def base_dir():
    """Paket klasörü: kullanıcının seçtiği klasör (packs_location.txt) → varsayılan. Seçilen sürücü takılı değilse varsayılan."""
    d = default_dir()
    try:
        alt = open(_ptr(), encoding='utf-8').read().strip()
        if alt and (os.path.isdir(alt) or os.path.isdir(os.path.dirname(alt.rstrip('\\/')))): d = alt
    except Exception:
        pass
    os.makedirs(d, exist_ok=True)
    return d


def custom_location():
    try: return open(_ptr(), encoding='utf-8').read().strip() or None
    except Exception: return None


def pack_dir(pid):
    return os.path.join(base_dir(), pid)


def installed(pid):
    d = pack_dir(pid)
    return d if os.path.isfile(os.path.join(d, '.ok')) else None


def info(pid):
    d = installed(pid)
    if not d: return None
    try:
        return json.load(open(os.path.join(d, '.ok'), encoding='utf-8'))
    except Exception:
        return {}


def nllb_dir(pref=None):
    for pid in ([pref] if pref in MT_ORDER else []) + list(MT_ORDER):
        d = installed(pid)
        if d: return d
    return None


def nllb_id(d):
    return os.path.basename(os.path.normpath(d)) if os.path.basename(os.path.normpath(d)) in PACKS else 'nllb-3.3b'


def tesseract_exe():
    d = installed('ocr')
    if not d: return None
    for root, _, files in os.walk(d):
        for f in files:
            if f.lower() in ('tesseract.exe', 'tesseract'): return os.path.join(root, f)
    return None


def tessdata_dir():
    exe = tesseract_exe()
    if not exe: return None
    for c in (os.path.join(os.path.dirname(exe), 'tessdata'), os.path.join(installed('ocr'), 'tessdata')):
        if os.path.isdir(c): return c
    return None


def size_on_disk(pid):
    d = installed(pid)
    if not d: return 0
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)


def remove(pid):
    shutil.rmtree(pack_dir(pid), ignore_errors=True)
    shutil.rmtree(pack_dir(pid) + '.part', ignore_errors=True)


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': 'PixhawkLogAnaliz'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def manifest(force=False, url=None):
    if not force and _MAN['d'] and time.time() - _MAN['t'] < 600: return _MAN['d']
    d = json.loads(_get(url or os.environ.get('PX_PACKS_URL') or MANIFEST_URL).decode('utf-8'))
    _MAN.update(t=time.time(), d=d)
    return d


def total_size(entry):
    return sum(sum(p['size'] for p in f['parts']) if f.get('parts') else f['size'] for f in entry['files'])


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


class Cancelled(Exception):
    pass


def _download(url, dst, size, sha, prog, cancel):
    """Kaldığı yerden devam (HTTP Range). prog(eklenen_bayt)."""
    have = os.path.getsize(dst) if os.path.exists(dst) else 0
    if have == size and (not sha or _sha(dst) == sha):
        prog(size); return
    if have > size: os.remove(dst); have = 0
    prog(have)
    for attempt in range(6):
        try:
            hdr = {'User-Agent': 'PixhawkLogAnaliz'}
            if have: hdr['Range'] = f'bytes={have}-'
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=60) as r:
                if have and r.status != 206: have = 0   # sunucu devamı desteklemiyor
                with open(dst, 'ab' if have else 'wb') as f:
                    while True:
                        if cancel and cancel(): raise Cancelled()
                        b = r.read(1 << 18)
                        if not b: break
                        f.write(b); have += len(b); prog(len(b))
            break
        except Cancelled:
            raise
        except Exception:
            if attempt == 5: raise
            time.sleep((2, 4, 8, 15, 30)[attempt])
            have = os.path.getsize(dst) if os.path.exists(dst) else 0
    if sha and _sha(dst) != sha:
        os.remove(dst)
        raise RuntimeError('SHA-256 mismatch: ' + os.path.basename(dst))


def download(pid, on_progress=None, cancel=None, man=None):
    """Paketi indir + doğrula + kur. on_progress(done_bytes, total_bytes). Kurulu klasörü döner."""
    m = (man or manifest())['packs'][pid]
    total = total_size(m)
    tmp = pack_dir(pid) + '.part'; os.makedirs(tmp, exist_ok=True)
    st = {'done': 0}

    def prog(n):
        st['done'] += n
        if on_progress: on_progress(min(st['done'], total), total)
    for f in m['files']:
        out = os.path.join(tmp, f['path']); os.makedirs(os.path.dirname(out), exist_ok=True)
        if f.get('parts'):
            pfs = []
            for i, p in enumerate(f['parts']):
                pf = out + f'.p{i:02d}'
                base = st['done']
                _download(p['url'], pf, p['size'], p.get('sha256'), prog, cancel)
                st['done'] = base + p['size']; pfs.append(pf)
            with open(out + '.join', 'wb') as w:
                for pf in pfs:
                    with open(pf, 'rb') as r: shutil.copyfileobj(r, w, 1 << 22)
            if f.get('sha256') and _sha(out + '.join') != f['sha256']:
                raise RuntimeError('SHA-256 mismatch: ' + f['path'])
            os.replace(out + '.join', out)
            for pf in pfs: os.remove(pf)
        elif not (os.path.exists(out) and f.get('sha256') and os.path.getsize(out) == f['size'] and _sha(out) == f['sha256']):
            base = st['done']
            _download(f['url'], out + '.dl', f['size'], f.get('sha256'), prog, cancel)
            os.replace(out + '.dl', out); st['done'] = base + f['size']
        else:
            prog(f['size'])
        if f.get('unzip'):
            with zipfile.ZipFile(out) as z: z.extractall(tmp)
            os.remove(out)
    with open(os.path.join(tmp, '.ok'), 'w', encoding='utf-8') as w:
        json.dump({'id': pid, 'version': m.get('version', ''), 'ts': time.time(), 'size': total}, w)
    write_index(tmp)
    final = pack_dir(pid)
    shutil.rmtree(final, ignore_errors=True)
    os.replace(tmp, final)
    return final


# ------------------------------------------------------------------ v1.1.26 bütünlük, onarım, taşıma
INDEX = '.files.json'
META = ('.ok', INDEX)


def _walk(d):
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, d).replace('\\', '/')
            if rel in META: continue
            yield rel, p


def write_index(d, prog=None):
    """Paket klasöründeki her dosyanın boyutu + SHA-256'sı → .files.json (indirme doğrulandıktan sonra yazılır)."""
    idx = {}
    for rel, p in sorted(_walk(d)):
        idx[rel] = [os.path.getsize(p), _sha(p)]
        if prog: prog(idx[rel][0])
    with open(os.path.join(d, INDEX + '.tmp'), 'w', encoding='utf-8') as w: json.dump(idx, w, indent=0)
    os.replace(os.path.join(d, INDEX + '.tmp'), os.path.join(d, INDEX))
    return idx


def index(pid=None, d=None):
    d = d or installed(pid)
    if not d: return None
    try: return json.load(open(os.path.join(d, INDEX), encoding='utf-8'))
    except Exception: return None


def verify(pid, deep=False, prog=None, cancel=None, d=None):
    """→ {'pid', 'ok': n, 'missing': [rel], 'bad': [rel], 'extra': [rel], 'total': n}. deep=False yalnız boyut (hızlı, her açılışta),
    deep=True SHA-256 (ayrıntılı). Eski kurulumda (.files.json yok) liste bir kez oluşturulur."""
    d = d or installed(pid)
    r = {'pid': pid, 'ok': 0, 'missing': [], 'bad': [], 'extra': [], 'total': 0, 'installed': bool(d)}
    if not d: return r
    idx = index(d=d)
    if idx is None:
        idx = write_index(d); r['indexed'] = True
    r['total'] = len(idx)
    have = dict(_walk(d))
    for rel, (size, sha) in idx.items():
        if cancel and cancel(): raise Cancelled()
        p = have.get(rel)
        if not p or not os.path.isfile(p): r['missing'].append(rel); continue
        if os.path.getsize(p) != size or (deep and _sha(p) != sha): r['bad'].append(rel)
        else: r['ok'] += 1
        if prog: prog(size)
    r['extra'] = sorted(set(have) - set(idx) - {INDEX + '.tmp'})
    return r


def verify_all(deep=False, prog=None, cancel=None):
    return {pid: verify(pid, deep, prog, cancel) for pid in PACKS if installed(pid)}


def problems(res):
    return [x['pid'] for x in (res.values() if isinstance(res, dict) else res) if x.get('missing') or x.get('bad')]


def repair(pid, res=None, on_progress=None, cancel=None, man=None):
    """Yalnız eksik/bozuk dosyaları yeniden indirir (manifestteki dosya doğrudan kuruluysa o dosya; zip'ten açılmışsa o zip
    indirilir ve yalnız eksik üyeler açılır). Eşleme bulunamazsa paket baştan (kaldığı yerden) indirilir. → onarılan dosya sayısı."""
    d = installed(pid)
    if not d: download(pid, on_progress, cancel, man); return -1
    res = res or verify(pid, deep=True)
    need = list(res['missing']) + list(res['bad'])
    if not need: return 0
    m = (man or manifest())['packs'][pid]
    direct_ = {f['path']: f for f in m['files'] if not f.get('unzip')}
    zips = [f for f in m['files'] if f.get('unzip')]
    idx = index(d=d) or {}
    todo = [direct_[r] for r in need if r in direct_]
    zneed = [r for r in need if r not in direct_]
    tot = sum(f['size'] for f in todo) + (sum(f['size'] for f in zips) if zneed else 0)
    st = {'done': 0}

    def prog(n):
        st['done'] += n
        if on_progress: on_progress(min(st['done'], tot), tot)
    tmp = d + '.fix'; os.makedirs(tmp, exist_ok=True)
    for f in todo:
        out = os.path.join(tmp, f['path']); os.makedirs(os.path.dirname(out), exist_ok=True)
        base = st['done']
        if f.get('parts'):
            pfs = []
            for i, p in enumerate(f['parts']):
                pf = out + f'.p{i:02d}'
                b0 = st['done']; _download(p['url'], pf, p['size'], p.get('sha256'), prog, cancel); st['done'] = b0 + p['size']; pfs.append(pf)
            with open(out + '.join', 'wb') as w:
                for pf in pfs:
                    with open(pf, 'rb') as r_: shutil.copyfileobj(r_, w, 1 << 22)
            for pf in pfs: os.remove(pf)
            os.replace(out + '.join', out)
        else:
            _download(f['url'], out + '.dl', f['size'], f.get('sha256'), prog, cancel); os.replace(out + '.dl', out)
        st['done'] = base + f['size']
        if f.get('sha256') and _sha(out) != f['sha256']: raise RuntimeError('SHA-256 mismatch: ' + f['path'])
        dst = os.path.join(d, f['path']); os.makedirs(os.path.dirname(dst), exist_ok=True); os.replace(out, dst)
    if zneed:
        if not zips: shutil.rmtree(tmp, ignore_errors=True); remove(pid); download(pid, on_progress, cancel, man); return -1
        for f in zips:
            zp = os.path.join(tmp, f['path'])
            base = st['done']; _download(f['url'], zp + '.dl', f['size'], f.get('sha256'), prog, cancel); os.replace(zp + '.dl', zp)
            st['done'] = base + f['size']
            with zipfile.ZipFile(zp) as z:
                names = set(z.namelist())
                for rel in list(zneed):
                    if rel in names:
                        z.extract(rel, d); zneed.remove(rel)
            os.remove(zp)
    shutil.rmtree(tmp, ignore_errors=True)
    if zneed:      # listede olup kaynağı bulunamayan dosya: paketi baştan kur
        remove(pid); download(pid, on_progress, cancel, man); return -1
    after = verify(pid, deep=True)
    if after['missing'] or after['bad']:
        bad = after['missing'] + after['bad']
        # zip'ten gelen dosyanın SHA'sı listeyle uyuşmuyorsa liste eski sürümdendir: paket baştan
        remove(pid); download(pid, on_progress, cancel, man); return -1
    return len(need)


def _copy_resumable(src, dst, size, sha, prog, cancel):
    """Dosya kopyası (USB/ağ diski koparsa kaldığı yerden). Hedef zaten aynıysa atlanır. Son SHA-256 denetimi."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isfile(dst) and os.path.getsize(dst) == size and _sha(dst) == sha:
        prog(size); return
    part = dst + '.part'
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if have > size: os.remove(part); have = 0
    prog(have)
    with open(src, 'rb') as r, open(part, 'ab') as w:
        r.seek(have)
        while True:
            if cancel and cancel(): raise Cancelled()
            b = r.read(1 << 22)
            if not b: break
            w.write(b); prog(len(b))
    if _sha(part) != sha:
        os.remove(part); raise RuntimeError('SHA-256 mismatch: ' + os.path.basename(dst))
    os.replace(part, dst)


def _copy_pack(src, dst, on_progress=None, cancel=None, base=0, total=0):
    idx = index(d=src) or write_index(src)
    st = {'done': base}

    def prog(n):
        st['done'] += n
        if on_progress: on_progress(st['done'], total)
    for rel, (size, sha) in idx.items():
        b0 = st['done']
        _copy_resumable(os.path.join(src, rel), os.path.join(dst, rel), size, sha, prog, cancel)
        st['done'] = b0 + size
    for m in META:
        if os.path.exists(os.path.join(src, m)): shutil.copy2(os.path.join(src, m), os.path.join(dst, m))
    return st['done']


def packs_size(pids=None):
    return sum(sum(v[0] for v in (index(p) or {}).values()) or size_on_disk(p) for p in (pids or PACKS) if installed(p))


def export_packs(dest, pids=None, on_progress=None, cancel=None):
    """Kurulu paketleri dest/<id> altına kopyalar (USB / harici disk / taşıma paketi). Sonunda hedef SHA-256 ile doğrulanır."""
    pids = [p for p in (pids or PACKS) if installed(p)]
    total = packs_size(pids); done = 0
    for pid in pids:
        done = _copy_pack(pack_dir(pid), os.path.join(dest, pid), on_progress, cancel, done, total)
        v = verify(pid, deep=True, d=os.path.join(dest, pid))
        if v['missing'] or v['bad']: raise RuntimeError(f'{pid}: {len(v["missing"]) + len(v["bad"])} file(s) failed verification')
    return pids


def import_packs(src, on_progress=None, cancel=None):
    """src/<id> klasörlerindeki paketleri doğrulayıp bu bilgisayarın paket klasörüne kurar (kaldığı yerden; mevcut sağlam paket atlanır)."""
    found = [p for p in PACKS if os.path.isfile(os.path.join(src, p, '.ok')) and os.path.isfile(os.path.join(src, p, INDEX))]
    total = sum(sum(v[0] for v in json.load(open(os.path.join(src, p, INDEX), encoding='utf-8')).values()) for p in found)
    done = 0; got = []
    for pid in found:
        sidx = json.load(open(os.path.join(src, pid, INDEX), encoding='utf-8'))
        cur = installed(pid)
        if cur and index(d=cur) == sidx and not problems([verify(pid)]):
            done += sum(v[0] for v in sidx.values())
            if on_progress: on_progress(done, total)
            continue
        tmp = pack_dir(pid) + '.imp'
        done = _copy_pack(os.path.join(src, pid), tmp, on_progress, cancel, done, total)
        v = verify(pid, deep=True, d=tmp)
        if v['missing'] or v['bad']: raise RuntimeError(f'{pid}: {len(v["missing"]) + len(v["bad"])} file(s) failed verification')
        shutil.rmtree(pack_dir(pid), ignore_errors=True); os.replace(tmp, pack_dir(pid)); got.append(pid)
    return got


def set_location(new, on_progress=None, cancel=None):
    """Paket klasörünü taşır: kurulu paketler yeni yere kopyalanıp doğrulanır, sonra eski kopya silinir. new=None → varsayılana dön."""
    new = os.path.abspath(new) if new else default_dir()
    old = base_dir()
    if os.path.normcase(os.path.abspath(old)) == os.path.normcase(new): return new
    os.makedirs(new, exist_ok=True)
    pids = [p for p in PACKS if installed(p)]
    export_packs(new, pids, on_progress, cancel)
    os.makedirs(os.path.dirname(_ptr()), exist_ok=True)
    if new == default_dir():
        try: os.remove(_ptr())
        except FileNotFoundError: pass
    else:
        with open(_ptr(), 'w', encoding='utf-8') as w: w.write(new)
    for p in pids: shutil.rmtree(os.path.join(old, p), ignore_errors=True)
    return new


# ---- v1.1.27: bütün programların ortak çevrimdışı paket deposu (ortak-cekirdek fc-paket-deposu.js ile aynı kural) ----
# %APPDATA%\FalconCekirdek\paket-deposu.json → {"kok": "D:\\ClaudeCevrimdisiPaketler"}; yoksa sistem dışı SABİT diskte daha önce kurulmuş
# depo aranır, o da yoksa en çok boş yeri olan (≥30 GB) sistem dışı sabit disk seçilir. Bu program kendi paketlerini <kök>\pixhawk'ta tutar.
DEPO_AD = 'ClaudeCevrimdisiPaketler'


def _isaretci():
    return os.path.join(os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), '.config'), 'FalconCekirdek', 'paket-deposu.json')


def _sabit_diskler():
    if os.name != 'nt': return []
    try:
        import ctypes
        sistem = (os.environ.get('SystemDrive') or 'C:')[0].upper()
        out = []
        for h in 'DEFGHIJKLMNOPQRSTUVWXYZ':
            if h == sistem: continue
            r = h + ':\\'
            if os.path.exists(r) and ctypes.windll.kernel32.GetDriveTypeW(r) == 3: out.append(r)
        return out
    except Exception:
        return []


def ortak_depo():
    """Ortak deponun kökü (yoksa seçip kaydeder) ya da None (sistem dışı disk yok)."""
    try:
        k = json.load(open(_isaretci(), encoding='utf-8')).get('kok')
        if k and os.path.isdir(k): return k
    except Exception:
        pass
    diskler = _sabit_diskler()
    sec = next((os.path.join(d, DEPO_AD) for d in diskler if os.path.isfile(os.path.join(d, DEPO_AD, '.depo'))), None)
    if not sec:
        uygun = sorted(((shutil.disk_usage(d).free, d) for d in diskler), reverse=True)
        if uygun and uygun[0][0] >= 30 * 1024 ** 3: sec = os.path.join(uygun[0][1], DEPO_AD)
    if not sec: return None
    try:
        os.makedirs(sec, exist_ok=True)
        m = os.path.join(sec, '.depo')
        if not os.path.exists(m):
            with open(m, 'w', encoding='utf-8') as w: json.dump({'olusturma': time.strftime('%Y-%m-%dT%H:%M:%S')}, w)
        os.makedirs(os.path.dirname(_isaretci()), exist_ok=True)
        with open(_isaretci(), 'w', encoding='utf-8') as w: json.dump({'kok': sec, 'neden': 'ikinci-disk'}, w)
        return sec
    except Exception:
        return None


def ortak_depoya_al(on_progress=None, cancel=None):
    """Kullanıcı kendisi klasör seçmediyse paketleri ortak depoya (D:\\ClaudeCevrimdisiPaketler\\pixhawk) taşır: kopyala + doğrula + eskiyi sil.
    Hiçbir şey yeniden inmez. Taşındıysa yeni klasörü döndürür."""
    if custom_location(): return None
    kok = ortak_depo()
    if not kok: return None
    return set_location(os.path.join(kok, 'pixhawk'), on_progress, cancel)
