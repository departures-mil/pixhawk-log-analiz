"""Taşıma paketi (v1.1.26): yeni bilgisayara internetsiz geçiş.

make_bundle(hedef) → <hedef>/PixhawkTasima/
    PixhawkLogAnaliz_Setup_X.Y.Z.exe   kurulum (önbellekte varsa oradan, yoksa GitHub'dan kaldığı yerden indirilir)
    packs/<id>/...                     çevrimdışı paketler (her dosya SHA-256 ile doğrulanmış)
    data/...                           kullanıcı verisi (%APPDATA%\\PixhawkLogAnaliz: arşiv, ayarlar, antetler, çeviri belleği…)
    bundle.json                        içerik listesi (boyut + SHA-256); EN SON yazılır = paket tamamlandı işareti
    OKU-BENI.txt                       Türkçe / English / العربية kısa kullanım

Yeni bilgisayarda Setup çalıştırılınca kurulum sonunda program `--import-bundle "<klasör>"` ile açılır ve import_bundle()
paketleri + verileri kurar. Hiçbir veri silinmez ya da ezilmez: arşiv kayıtları Archive.merge kuralıyla birleşir, yerelde farklı
olan dosyanın taşıma kopyası data_dir/tasima_<zaman>/ altında saklanır. Gizli anahtarlar (API anahtarı, GitHub belirteci) pakete
KONMAZ (Windows DPAPI ile bu bilgisayara bağlıdırlar ve USB'de taşınmamalıdır).
"""
from __future__ import annotations
import json, os, shutil, sqlite3, time, urllib.request
from . import paketler as PK
from .paths import data_dir
from ..version import VERSION, APP_ID

FOLDER = 'PixhawkTasima'
SKIP_TOP = {'guncelleme', 'staging', 'packs'}           # güncelleme önbelleği ve paketler veri kopyasına girmez
SKIP_EXT = ('.part', '.tmp', '-journal', '-wal', '-shm', '.lock')
SECRET_KEYS = ('api_key', 'gemini_key', 'gh_token')
RESET_KEYS = ('device_id', 'device_name')

README = """Pixhawk Log Analiz — Taşıma paketi / Transfer package / حزمة النقل
=====================================================================

TR  Yeni bilgisayarda bu klasördeki PixhawkLogAnaliz_Setup_*.exe dosyasını çalıştırın. Kurulum bitince program açılır,
    çevrimdışı paketleri ve verilerinizi (arşiv, ayarlar, antetler, çeviri belleği) internet olmadan kendisi yükler;
    hiçbir şey yeniden indirilmez. Program zaten kuruluysa: Ayarlar → Çevrimdışı paketler → "Taşıma paketinden yükle".
    Gizli anahtarlar (Gemini/Claude API anahtarı, GitHub belirteci) güvenlik için pakete konmadı; yeniden girin.

EN  On the new computer run PixhawkLogAnaliz_Setup_*.exe from this folder. When setup finishes the program opens and
    installs the offline packs and your data (archive, settings, letterheads, translation memory) without internet;
    nothing is downloaded again. If the program is already installed: Settings → Offline packs → "Load from transfer package".
    Secret keys (Gemini/Claude API key, GitHub token) are not included for security; enter them again.

AR  على الحاسوب الجديد شغّل الملف PixhawkLogAnaliz_Setup_*.exe الموجود في هذا المجلد. عند انتهاء التثبيت يفتح البرنامج
    ويثبّت الحزم غير المتصلة وبياناتك (الأرشيف، الإعدادات، الترويسات، ذاكرة الترجمة) دون إنترنت، ولا يُعاد تنزيل أي شيء.
    إذا كان البرنامج مثبتًا مسبقًا: الإعدادات ← الحزم غير المتصلة ← "التحميل من حزمة النقل".
    لم تُضمَّن المفاتيح السرية (مفتاح Gemini/Claude، رمز GitHub) حفاظًا على الأمان؛ أدخلها من جديد.
"""


# ------------------------------------------------------------------ yardımcılar
def _data_files(src):
    out = []
    for r, ds, fs in os.walk(src):
        rel_r = os.path.relpath(r, src)
        if rel_r == '.':
            ds[:] = [d for d in ds if d not in SKIP_TOP and not d.startswith('tasima_')]
        for f in fs:
            if f.endswith(SKIP_EXT): continue
            p = os.path.join(r, f)
            out.append((os.path.relpath(p, src).replace('\\', '/'), p))
    return sorted(out)


def _snapshot_db(src, dst):
    """Açık SQLite veritabanının tutarlı kopyası (sqlite backup API)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst): os.remove(dst)
    a = sqlite3.connect(src); b = sqlite3.connect(dst)
    try: a.backup(b)
    finally: b.close(); a.close()


def _setup_name(ver=VERSION):
    return f'PixhawkLogAnaliz_Setup_{ver}.exe'


def _find_cached_setup(ver=VERSION):
    """Güncelleme önbelleğinde ya da program klasörünün yanında aynı sürümün kurulumu var mı."""
    n = _setup_name(ver)
    for d in (os.path.join(data_dir(), 'guncelleme'), os.path.join(PK._local_root(), 'staging'),
              os.path.join(os.path.expanduser('~'), 'Downloads')):
        p = os.path.join(d, n)
        if os.path.isfile(p) and os.path.getsize(p) > 1_000_000: return p
    return None


def _setup_asset(ver=VERSION, api=None):
    """GitHub'daki kurulum dosyası → {'url','size','name'} | None (internet yoksa)."""
    url = api or f'https://api.github.com/repos/{PK.REPO}/releases/tags/v{ver}'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'PixhawkLogAnaliz', 'Accept': 'application/vnd.github+json'})
        with urllib.request.urlopen(req, timeout=20) as r: rel = json.loads(r.read().decode('utf-8'))
    except Exception:
        return None
    for a in rel.get('assets', []):
        if a.get('name') == _setup_name(ver):
            return {'url': a['browser_download_url'], 'size': a['size'], 'name': a['name']}
    return None


def _copy_file(src, dst, prog, cancel):
    size = os.path.getsize(src); sha = PK._sha(src)
    PK._copy_resumable(src, dst, size, sha, prog, cancel)
    return size, sha


# ------------------------------------------------------------------ oluşturma
def make_bundle(dest, settings=None, archive=None, on_progress=None, cancel=None, include_setup=True, pids=None,
                setup_path=None, setup_api=None):
    """Taşıma paketini oluşturur; yarıda kalırsa aynı hedefe tekrar çağrılınca kaldığı yerden devam eder (aynı dosyalar atlanır).
    on_progress(done, total). → {'path', 'files', 'packs', 'setup', 'size'}"""
    root = os.path.join(dest, FOLDER)
    os.makedirs(root, exist_ok=True)
    try: os.remove(os.path.join(root, 'bundle.json'))           # tamamlanma işareti en son yeniden yazılır
    except FileNotFoundError: pass
    if settings is not None:
        try: settings.save()
        except Exception: pass
    src = data_dir()
    work = os.path.join(root, '.hazirlik'); os.makedirs(work, exist_ok=True)
    # tutarlı veritabanı kopyaları + gizli anahtarsız ayarlar
    snaps = {}
    for rel, p in _data_files(src):
        if rel.endswith(('.db', '.sqlite', '.sqlite3')):
            sp = os.path.join(work, rel.replace('/', os.sep)); _snapshot_db(p, sp); snaps[rel] = sp
        elif rel == 'settings.json':
            try: js = json.load(open(p, encoding='utf-8'))
            except Exception: js = {}
            for k in SECRET_KEYS: js.pop(k, None)
            sp = os.path.join(work, 'settings.json')
            with open(sp, 'w', encoding='utf-8') as w: json.dump(js, w, ensure_ascii=False, indent=1)
            snaps[rel] = sp
    files = [(rel, snaps.get(rel, p)) for rel, p in _data_files(src)]
    pids = [p for p in (pids or PK.PACKS) if PK.installed(p)]
    setup = None
    if include_setup:
        sp = setup_path or _find_cached_setup()
        if sp: setup = {'src': sp, 'size': os.path.getsize(sp), 'name': _setup_name()}
        else:
            a = _setup_asset(api=setup_api)
            if a: setup = dict(a, src=None)
    total = sum(os.path.getsize(p) for _, p in files) + PK.packs_size(pids) + (setup['size'] if setup else 0)
    st = {'done': 0}

    def prog(n):
        st['done'] += n
        if on_progress: on_progress(min(st['done'], total), total)
    # 1) kullanıcı verisi
    flist = {}
    for rel, p in files:
        b0 = st['done']
        flist[rel] = list(_copy_file(p, os.path.join(root, 'data', *rel.split('/')), prog, cancel))
        st['done'] = b0 + flist[rel][0]
    # 2) çevrimdışı paketler
    if pids:
        def pprog(d, t):
            if on_progress: on_progress(min(base + d, total), total)
        base = st['done']
        PK.export_packs(os.path.join(root, 'packs'), pids, pprog, cancel)
        st['done'] = base + PK.packs_size(pids)
    # 3) kurulum
    setup_name = None
    if setup:
        dst = os.path.join(root, setup['name'])
        b0 = st['done']
        if setup['src']:
            _copy_file(setup['src'], dst, prog, cancel)
        else:
            PK._download(setup['url'], dst + '.dl', setup['size'], None, prog, cancel)
            os.replace(dst + '.dl', dst)
        st['done'] = b0 + setup['size']; setup_name = setup['name']
        for f in os.listdir(root):                      # eski sürüm kurulumları kalmasın (yanlış sürüm kurulmasın)
            if f.startswith('PixhawkLogAnaliz_Setup_') and f != setup_name and f.endswith('.exe'):
                try: os.remove(os.path.join(root, f))
                except Exception: pass
    shutil.rmtree(work, ignore_errors=True)
    with open(os.path.join(root, 'OKU-BENI.txt'), 'w', encoding='utf-8-sig') as w: w.write(README)
    meta = {'app': APP_ID, 'version': VERSION, 'created': time.time(), 'data_dir': src,
            'device': (settings or {}).get('device_name', ''), 'files': flist, 'packs': pids, 'setup': setup_name,
            'setup_sha': PK._sha(os.path.join(root, setup_name)) if setup_name else None}
    with open(os.path.join(root, 'bundle.json.tmp'), 'w', encoding='utf-8') as w: json.dump(meta, w, ensure_ascii=False, indent=1)
    os.replace(os.path.join(root, 'bundle.json.tmp'), os.path.join(root, 'bundle.json'))
    return {'path': root, 'files': len(flist), 'packs': pids, 'setup': setup_name, 'size': total}


# ------------------------------------------------------------------ yükleme
def find_bundle(path):
    """Kullanıcının seçtiği klasör (PixhawkTasima ya da onu içeren klasör) → paket kökü | None"""
    for p in (path, os.path.join(path, FOLDER)):
        if p and os.path.isfile(os.path.join(p, 'bundle.json')): return p
    return None


def verify_bundle(root, prog=None, cancel=None):
    """→ {'ok': n, 'bad': [rel], 'packs': {pid: verify}}"""
    meta = json.load(open(os.path.join(root, 'bundle.json'), encoding='utf-8'))
    bad = []; ok = 0
    for rel, (size, sha) in meta['files'].items():
        if cancel and cancel(): raise PK.Cancelled()
        p = os.path.join(root, 'data', *rel.split('/'))
        if not os.path.isfile(p) or os.path.getsize(p) != size or PK._sha(p) != sha: bad.append(rel)
        else: ok += 1
        if prog: prog(size)
    packs = {pid: PK.verify(pid, deep=True, d=os.path.join(root, 'packs', pid)) for pid in meta.get('packs', [])}
    return {'ok': ok, 'bad': bad, 'packs': packs, 'meta': meta}


def _rewrite(o, old, new):
    if isinstance(o, str):
        if old and o.lower().startswith(old.lower()): return new + o[len(old):]
        return o
    if isinstance(o, list): return [_rewrite(x, old, new) for x in o]
    if isinstance(o, dict): return {k: _rewrite(v, old, new) for k, v in o.items()}
    return o


def import_bundle(path, settings=None, archive=None, on_progress=None, cancel=None):
    """Taşıma paketini bu bilgisayara yükler: paketler doğrulanıp kurulur, veriler silinmeden/ezilmeden birleştirilir.
    → {'packs': [...], 'added': n, 'updated': n, 'copied': n, 'kept': n, 'keep_dir': yol|None}"""
    root = find_bundle(path)
    if not root: raise FileNotFoundError('bundle.json')
    meta = json.load(open(os.path.join(root, 'bundle.json'), encoding='utf-8'))
    dtot = sum(v[0] for v in meta['files'].values())
    ptot = 0
    for pid in meta.get('packs', []):
        try: ptot += sum(v[0] for v in json.load(open(os.path.join(root, 'packs', pid, PK.INDEX), encoding='utf-8')).values())
        except Exception: pass
    total = dtot * 2 + ptot
    st = {'done': 0}

    def prog(n):
        st['done'] += n
        if on_progress: on_progress(min(st['done'], total), total)
    # 1) bütünlük: veri dosyaları SHA-256
    bad = []
    for rel, (size, sha) in meta['files'].items():
        if cancel and cancel(): raise PK.Cancelled()
        p = os.path.join(root, 'data', *rel.split('/'))
        if not os.path.isfile(p) or os.path.getsize(p) != size or PK._sha(p) != sha: bad.append(rel)
        prog(size)
    if bad: raise RuntimeError(f'{len(bad)} file(s) failed verification: ' + ', '.join(bad[:5]))
    # 2) paketler (kendi içinde doğrulanır, kaldığı yerden)
    got = []
    if meta.get('packs') and os.path.isdir(os.path.join(root, 'packs')):
        base = st['done']

        def pprog(d, t):
            if on_progress: on_progress(min(base + d, total), total)
        got = PK.import_packs(os.path.join(root, 'packs'), pprog, cancel)
        st['done'] = base + ptot
    # 3) veriler
    dd = data_dir(); old = meta.get('data_dir') or ''
    keep = os.path.join(dd, 'tasima_' + time.strftime('%Y%m%d-%H%M%S'))
    res = {'packs': got, 'added': 0, 'updated': 0, 'copied': 0, 'kept': 0, 'keep_dir': None}
    own_db = os.path.normcase(os.path.abspath(archive.path)) if archive is not None else None
    fresh = archive is None or not (archive.list() or archive.export().get('records'))
    last = ('archive.db', 'settings.json')       # önce log kopyaları, sonra arşiv birleştirme (yollar bulunabilsin)
    order = sorted(meta['files'].items(), key=lambda kv: (kv[0] in last, kv[0]))
    for rel, (size, sha) in order:
        if cancel and cancel(): raise PK.Cancelled()
        src = os.path.join(root, 'data', *rel.split('/'))
        dst = os.path.join(dd, *rel.split('/'))
        if rel == 'settings.json':
            _merge_settings(settings, src, old, dd, fresh); prog(size); continue
        if rel == 'archive.db' and archive is not None and os.path.normcase(os.path.abspath(dst)) == own_db:
            _merge_archive(archive, src, old, dd, res); prog(size); continue
        if os.path.isfile(dst):
            if os.path.getsize(dst) == size and PK._sha(dst) == sha: prog(size); continue
            # yerelde farklı: yerel kalır, taşınan kopya saklanır (kaybolmaz)
            k = os.path.join(keep, *rel.split('/'))
            PK._copy_resumable(src, k, size, sha, lambda n: None, cancel); res['kept'] += 1; res['keep_dir'] = keep
            prog(size); continue
        b0 = st['done']
        PK._copy_resumable(src, dst, size, sha, prog, cancel); res['copied'] += 1
        st['done'] = b0 + size
    if settings is not None:
        settings['bundle_imported'] = meta.get('created')
        try: settings.save()
        except Exception: pass
    if on_progress: on_progress(total, total)
    return res


def _merge_settings(settings, src, old, new, fresh):
    if settings is None: return
    try: js = json.load(open(src, encoding='utf-8'))
    except Exception: return
    for k in SECRET_KEYS + RESET_KEYS: js.pop(k, None)
    js = _rewrite(js, old.rstrip('\\/'), new.rstrip('\\/')) if old else js
    for k, v in js.items():
        if k == 'templates' and isinstance(v, dict):
            t = settings.setdefault('templates', {})
            for n, tv in v.items(): t.setdefault(n, tv)              # yerel antet ezilmez
        elif fresh or k not in settings:
            settings[k] = v


def _merge_archive(archive, src, old, new, res):
    from .archive import Archive
    tmp = src + '.read.db'
    shutil.copyfile(src, tmp)
    try:
        other = Archive(tmp)
        data = other.export(); other.db.close()
    finally:
        try: os.remove(tmp)
        except Exception: pass
    a, u = archive.merge(data, source='tasima')
    res['added'] += a; res['updated'] += u
    # arşivlenmiş log kopyalarının yolu yeni bilgisayara göre
    for r in data.get('analyses', []):
        s = r.get('stored') or ''
        if not s: continue
        np = _rewrite(s, old.rstrip('\\/'), new.rstrip('\\/')) if old else s
        np = np.replace('\\', os.sep).replace('/', os.sep) if os.sep == '/' else np
        if not os.path.isfile(np):
            cand = os.path.join(new, 'archive_logs', os.path.basename(s.replace('\\', '/')))
            np = cand if os.path.isfile(cand) else ''
        cur = archive.get(r['uid'])
        if np and cur and not (cur.get('stored') and os.path.isfile(cur['stored'])):
            with archive.lock:                 # updated_at değişmez: eşitlemede bu cihaz yapay olarak "yeni" sayılmasın
                archive.db.execute('UPDATE analyses SET stored=? WHERE uid=?', (np, r['uid'])); archive.db.commit()
