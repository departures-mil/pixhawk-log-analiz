"""Log Bankası (v1.1.29): herkese açık gerçek ArduPilot logları — araç (Plane/Copter/Rover) × sınıf (kırım / kırım tehlikesi / normal).

İki kaynak, ikisi de aynı kayıt biçimini verir:
  yerel    <banka>\\<Araç>\\{kirim,kirim_tehlikesi,normal}\\*.bin  (varsayılan D:\\PixhawkLogBankasi; isteğe bağlı LISTE.csv: kaynak/yazar/lisans)
  çevrimiçi  GitHub Releases 'logbank' sürümündeki index.json; her kayıt bir zip biriminin (≤1,9 GB) içindeki konumuyla (off/clen) tutulur,
             böylece tek log HTTP Range ile indirilir, SHA-256 ile doğrulanır; ayrı sunucu yok.
Kullanıcının özel logları bankaya hiç girmez; banka yalnız herkese açık kaynaklardan toplanan loglardan oluşur."""
from __future__ import annotations
import csv, hashlib, json, os, time, urllib.request, zlib
from urllib.parse import urlsplit
from .paths import data_dir

REPO = 'departures-mil/pixhawk-log-analiz'
INDEX_URL = f'https://github.com/{REPO}/releases/download/logbank/index.json'
ISSUES_URL = f'https://github.com/{REPO}/issues/new?title='
VEHICLES = ('Plane', 'Copter', 'Rover')
CLASSES = ('kirim', 'kirim_tehlikesi', 'normal')
CLASS_PREFIX = dict(zip(CLASSES, ('KIRIM_', 'KIRIM_TEHLIKESI_', 'NORMAL_')))
DEFAULT_LOCAL = r'D:\PixhawkLogBankasi'
UA = {'User-Agent': 'PixhawkLogAnaliz'}


def _norm(s):
    return (s or '').strip().lower().replace('ı', 'i').replace('ş', 's').replace('ğ', 'g').replace('ü', 'u').replace('ö', 'o').replace('ç', 'c')


def vehicle_of(name):
    n = _norm(name)
    for v in VEHICLES:
        if n == v.lower(): return v
    return None


def class_of(name):
    n = _norm(name).replace(' ', '_').replace('-', '_')
    return n if n in CLASSES else None


def classified_name(name, cls):
    return CLASS_PREFIX[cls] + bare_name(name)


def bare_name(name):
    for prefix in sorted(CLASS_PREFIX.values(), key=len, reverse=True):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


def sha256_file(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def comparison_candidates(selected, rows):
    """Opposite outcome, same vehicle. A shared thread is a lead for review."""
    def topic(row):
        source = urlsplit(row.get('source') or '')
        if source.hostname == 'discuss.ardupilot.org':
            parts = source.path.split('/')
            return next((part for part in parts[2:] if part.isdigit()), '') if parts[:2] == ['', 't'] else ''
        return ''

    selected_topic = topic(selected)
    pair = selected.get('airframe_pair')
    normal = selected['cls'] == 'normal'
    candidates = [(row, bool(pair and row.get('airframe_pair') == pair), bool(selected_topic and selected_topic == topic(row)))
                  for row in rows if row['vehicle'] == selected['vehicle'] and (row['cls'] == 'normal') != normal
                  and not (selected.get('sha256') and row.get('sha256') == selected['sha256'])]
    return sorted(candidates, key=lambda x: (not x[1], not x[2], x[0].get('where') != 'local', x[0]['name'].casefold()))


def local_root(settings=None):
    """Kullanıcının seçtiği ya da varsayılan yerel banka klasörü (yoksa None)."""
    p = (settings.get('logbank_dir') if settings is not None else '') or DEFAULT_LOCAL
    return p if os.path.isdir(p) else None


def _meta(root):
    """LISTE.csv (isteğe bağlı): dosya adı → {source, author, license, comment}. Sütun adları esnek (TR/EN)."""
    out = {}
    for fn in ('LISTE.csv', 'liste.csv', 'index.csv'):
        p = os.path.join(root, fn)
        if not os.path.isfile(p): continue
        try:
            with open(p, encoding='utf-8-sig', newline='') as f:
                header = f.readline()
                f.seek(0)
                rd = csv.DictReader(f, delimiter=';' if header.count(';') > header.count(',') else ',')
                for r in rd:
                    r = {_norm(k): (v or '').strip() for k, v in r.items() if k}
                    name = r.get('dosya') or r.get('file') or r.get('ad') or r.get('name') or r.get('dosya_adi')
                    if not name: continue
                    out[os.path.basename(name)] = {
                        'source': r.get('kaynak') or r.get('source') or r.get('url') or r.get('baglanti') or '',
                        'author': r.get('yazar') or r.get('author') or r.get('paylasan') or r.get('kullanici') or '',
                        'license': r.get('lisans') or r.get('license') or '',
                        'comment': r.get('yorum') or r.get('comment') or r.get('not') or r.get('uzman') or '',
                        'airframe_pair': r.get('airframe_pair') or '',
                        'sha256': r.get('sha256') or ''}
        except Exception:
            pass
        break
    return out


def scan_local(root):
    """Yerel bankadaki kayıtlar (yalnız .bin; '_' ile başlayan klasörler atlanır)."""
    meta0 = _meta(root); rows = []
    for v in os.listdir(root):
        veh = vehicle_of(v)
        if not veh or not os.path.isdir(os.path.join(root, v)): continue
        for c in os.listdir(os.path.join(root, v)):
            cls = class_of(c); d = os.path.join(root, v, c)
            if not cls or not os.path.isdir(d): continue
            meta = {**_meta(os.path.join(root, v)), **_meta(d), **meta0}
            for fn in sorted(os.listdir(d)):
                if not fn.lower().endswith('.bin'): continue
                p = os.path.join(d, fn); m = meta.get(fn, {})
                rows.append({'id': f'{veh}/{cls}/{fn}', 'vehicle': veh, 'cls': cls, 'name': fn, 'size': os.path.getsize(p), 'path': p,
                             'source': m.get('source', ''), 'author': m.get('author', ''), 'license': m.get('license', ''),
                             'comment': m.get('comment', ''), 'airframe_pair': m.get('airframe_pair', ''),
                             'sha256': m.get('sha256', ''), 'where': 'local'})
    return rows


def fetch_index(url=INDEX_URL, timeout=30):
    """Çevrimiçi dizin: kayıt listesi (hata olursa istisna)."""
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        d = json.loads(r.read().decode('utf-8'))
    rows = d['logs'] if isinstance(d, dict) else d
    for x in rows: x['where'] = 'remote'
    return rows


def load(settings=None, online=True):
    """(kayıtlar, notlar): yerel varsa yerel kayıtlar; çevrimiçi dizinde olup yerelde olmayanlar eklenir. Hatalar notlara yazılır."""
    rows, notes, seen, hashes = [], [], set(), set()
    root = local_root(settings)
    if root:
        try:
            rows = scan_local(root)
            seen = {(x['vehicle'], bare_name(x['name']).casefold()) for x in rows}
            hashes = {x['sha256'] for x in rows if x['sha256']}
        except Exception as e:
            notes.append(str(e))
    if online:
        try:
            for x in fetch_index():
                key = x.get('vehicle'), bare_name(x['name']).casefold()
                digest = x.get('sha256')
                if key not in seen and (not digest or digest not in hashes):
                    rows.append(x)
                    seen.add(key)
                    if digest:
                        hashes.add(digest)
        except Exception as e:
            notes.append(str(e))
    return rows, notes


def counts(rows):
    """{araç: {sınıf: sayı}}"""
    c = {v: {k: 0 for k in CLASSES} for v in VEHICLES}
    for x in rows:
        if x.get('vehicle') in c and x.get('cls') in c[x['vehicle']]: c[x['vehicle']][x['cls']] += 1
    return c


def cache_path(x):
    d = os.path.join(data_dir(), 'logbank'); os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{x.get('sha256') or hashlib.sha1(x['id'].encode()).hexdigest()}.bin")


def get_log(x, progress=None):
    """Logun yerel yolunu verir: yerelse doğrudan; çevrimiçiyse Range ile indirir (önbellekli, SHA-256 doğrulamalı).
    progress(done_bytes, total_bytes, bytes_per_sec)"""
    if x.get('path') and os.path.isfile(x['path']): return x['path']
    dst = cache_path(x)
    if os.path.isfile(dst) and os.path.getsize(dst) == x.get('size') and (
            not x.get('sha256') or sha256_file(dst) == x['sha256']):
        return dst
    off, clen, total = int(x['off']), int(x['clen']), int(x['size'])
    req = urllib.request.Request(x['asset'], headers={**UA, 'Range': f'bytes={off}-{off + clen - 1}'})
    deflate = x.get('comp', 'deflate') == 'deflate'
    dec = zlib.decompressobj(-15) if deflate else None
    h = hashlib.sha256(); got = 0; t0 = time.time(); tmp = dst + '.part'
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, 'wb') as f:
        if r.status == 200 and off:               # sunucu Range'i yok saydı
            raise RuntimeError('Range desteklenmiyor')
        while True:
            b = r.read(1 << 18)
            if not b: break
            got += len(b)
            o = dec.decompress(b) if dec else b
            h.update(o); f.write(o)
            if progress: progress(got, clen, got / max(0.001, time.time() - t0))
        if dec:
            o = dec.flush(); h.update(o); f.write(o)
    if os.path.getsize(tmp) != total or (x.get('sha256') and h.hexdigest() != x['sha256']):
        os.remove(tmp); raise RuntimeError('SHA-256 / boyut doğrulaması başarısız')
    os.replace(tmp, dst)
    return dst


def removal_url(x):
    from urllib.parse import quote
    return ISSUES_URL + quote(f"Log kaldırma talebi: {x.get('id')}")
