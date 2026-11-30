"""Gerçek kırım logları test seti: discuss.ardupilot.org'daki kamuya açık konulardan DataFlash (.bin) logları toplar,
programın teşhisini konu başlığından çıkan etiketle karşılaştırır ve doğruluk tablosu yazar.

Adımlar (GitHub Actions'ta):
  python tools_data/crashbench.py harvest   -> /tmp/bench/*.bin + manifest.json
  python tools_data/crashbench.py run       -> tools_data/crashbench/results.json, docs/kirim_test_sonuclari.md, app/data/crashlib.json

Etiket kuralı: başlıkta crash/crashed/fell/flip/fly-away/lost control... geçen konu = 'crash';
first flight/maiden/tuning/review geçip kaza kelimesi geçmeyen = 'normal'. Kök neden ipucu başlık ve ilk mesajdan alınır.
Bu etiketler kesin değildir (forum başlığı); tablo her logu kaynağıyla listeler ki insan gözden geçirebilsin.
"""
from __future__ import annotations
import html, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORUM = 'https://discuss.ardupilot.org'
BENCH = os.environ.get('BENCH_DIR', '/tmp/bench')
MAX_MB = float(os.environ.get('BENCH_MAX_MB', '160'))
TOTAL_MB = float(os.environ.get('BENCH_TOTAL_MB', '3500'))
N_CRASH = int(os.environ.get('BENCH_N_CRASH', '45')); N_NORMAL = int(os.environ.get('BENCH_N_NORMAL', '20'))
UA = {'User-Agent': 'Mozilla/5.0 (pixhawk-log-analiz crash benchmark; GitHub Actions)', 'Accept': 'application/json'}

CRASH_Q = ['crash log', 'crashed', 'crash analysis', 'crash help log', 'fell from sky', 'fell out of the sky', 'sudden crash',
           'flipped on takeoff', 'fly away', 'flyaway', 'lost control crash', 'crash bin', 'quadplane crash', 'plane crash log',
           'rover crash', 'crash after takeoff', 'crash in auto', 'crash loiter', 'crash rtl', 'motor failure crash',
           'vibration crash', 'gps glitch crash', 'ekf failsafe crash', 'battery failsafe crash', 'compass crash', 'stall crash',
           'crash', 'crash help', 'crash report', 'crash analysis log', 'helicopter crash', 'heli crash', 'vtol crash', 'esc failure',
           'motor stopped mid air', 'dropped from the sky', 'flipped over', 'crash during autotune', 'crash during landing',
           'crash poshold', 'crash althold', 'crash stabilize', 'crash guided', 'crashed log attached', 'tailsitter crash']
NORMAL_Q = ['first flight log review', 'maiden flight log', 'please review my log', 'log review tuning', 'autotune log',
            'tuning log review', 'hover log review', 'check my log first flight', 'quadplane first flight log', 'plane tuning log',
            'log review', 'please check my log', 'vibration log review', 'tuning help log', 'notch filter log', 'autotune results',
            'althold log', 'loiter log', 'quadplane transition log', 'plane autotune', 'first hover', 'maiden quadplane',
            'harmonic notch setup log', 'quicktune', 'review my tune', 'log analysis help', 'flight log check', 'maiden flight']
CRASH_RX = re.compile(r'\b(crash(?:ed|es|ing)?|fell|falls?|fall(?:en|ing)|flip(?:ped|s)?|fly ?away|flew away|lost control|loss of control|'
                      r'went down|dropped (?:out|from)|destroyed|death roll|nose ?dive[ds]?)\b', re.I)
NORMAL_RX = re.compile(r'\b(first (?:flight|drive|run|mission)|maiden|tun(?:e|ing)|autotune|review|check(?:ing)? my log|hover(?:ing)?|log analysis)\b', re.I)
CAUSES = [('vibration', r'vibrat|clipping|vibe'), ('gps', r'\bgps\b|glitch|satellite'), ('ekf', r'\bekf\b|variance'),
          ('battery', r'batter|voltage|brownout|power loss'), ('compass', r'compass|mag(?:netometer)?\b|toilet ?bowl|yaw'),
          ('radio', r'radio failsafe|rc failsafe|signal loss|lost signal|rc loss'), ('motor', r'motor|esc|prop(?:eller)?|desync'),
          ('stall', r'\bstall'), ('control', r'oscillat|tuning|pid')]


def get(url, binary=False, timeout=60, limit_mb=None):
    """429/5xx (forum hız sınırı, geçici hata) alınca bekleyip en çok 5 kez yeniden dener."""
    for i in range(5):
        try:
            return _get(url, binary, timeout, limit_mb)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 4: raise
            ra = e.headers.get('Retry-After') if e.headers else None
            time.sleep(min(120, float(ra) if ra and str(ra).isdigit() else 15 * (i + 1)))


def _get(url, binary=False, timeout=60, limit_mb=None):
    req = urllib.request.Request(url, headers=UA if not binary else {'User-Agent': UA['User-Agent']})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if not binary: return json.loads(r.read().decode('utf-8', 'replace'))
        out = io.BytesIO(); lim = (limit_mb or MAX_MB) * 1e6
        while True:
            b = r.read(1 << 20)
            if not b: break
            out.write(b)
            if out.tell() > lim: raise RuntimeError('too big')
        return out.getvalue(), r.geturl()


ROVER_BAD_RX = re.compile(r'\b(crash(?:ed|es|ing)?|flip(?:ped|s)?|roll(?:ed)? ?over|tipped over|capsiz\w*|sank|sunk|ran away|run ?away|'
                          r'drove (?:off|away|into)|hit (?:a |the )?(?:wall|tree|fence|pole|car|curb|obstacle|rock)|collid\w*|lost control|'
                          r'loss of control|out of control|went (?:crazy|wild|off course)|erratic|circl(?:ing|es) (?:endlessly|around)|'
                          r'spinning in circles|destroyed|death wobble|fly ?away)\b', re.I)
VEH = os.environ.get('BENCH_VEH', 'plane')


def label(title, text=''):
    t = title or ''
    if CRASH_RX.search(t): return 'crash'
    if VEH == 'rover' and ROVER_BAD_RX.search(t): return 'crash'
    if NORMAL_RX.search(t) and not CRASH_RX.search(text[:600]) and not (VEH == 'rover' and ROVER_BAD_RX.search(text[:600])): return 'normal'
    return None


def cause_hint(title, text):
    blob = (title + ' ' + text[:1500]).lower()
    for c, rx in CAUSES:
        if re.search(rx, blob): return c
    return None


LINK = re.compile(r'href="([^"]+)"', re.I)


def links(cooked):
    out = []
    for u in LINK.findall(cooked or ''):
        u = html.unescape(u)
        if u.startswith('/'): u = FORUM + u
        lu = u.lower()
        if re.search(r'\.(bin|zip)(\?|$)', lu) and ('/uploads/' in lu or 'dropbox' in lu): out.append(u)
        elif 'drive.google.com' in lu and ('/file/d/' in lu or 'id=' in lu or '/folders/' in lu): out.append(u)
        elif 'dropbox.com' in lu and re.search(r'\.(bin|zip)', lu): out.append(u)
    return out


def direct(u):
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([A-Za-z0-9_-]{20,})', u)
    if m: return f'https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t'
    if 'dropbox.com' in u:
        u = re.sub(r'([?&])dl=0', r'\1dl=1', u)
        if 'dl=1' not in u: u += ('&' if '?' in u else '?') + 'dl=1'
    if re.search(r'1drv\.ms|onedrive\.live\.com', u) and 'download=1' not in u:
        u += ('&' if '?' in u else '?') + 'download=1'
    return u


DL_MAX_MB = float(os.environ.get('BENCH_DL_MAX_MB', '0') or 0)     # kurtarma turunda büyük dosya sınırı (0 = MAX_MB)


def _drive_ids(u):
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^"\s]*&)?id=)([A-Za-z0-9_-]{20,})', u)
    rk = re.search(r'resourcekey=([A-Za-z0-9_-]+)', u)
    return (m.group(1) if m else None), (rk.group(1) if rk else None)


def _fail_log(u, why):
    try:
        with open(os.path.join(BENCH, 'failed.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'url': u, 'why': str(why)[:120]}) + '\n')
    except Exception:
        pass


def dl(u, timeout=180, limit_mb=None):
    """Log bağlantısını indir → (bayt, son adres). v1.1.25 kurtarma yolları:
    Google Drive: resourcekey korunur; usercontent → uc?export=download (+ virüs taraması onay formu, uuid) sırasıyla denenir.
    Drive klasörü: embeddedfolderview listesindeki .bin/.zip dosyaları (en büyüğü). Diğer adresler 404/410 ise Wayback Machine kopyası."""
    lim = max(limit_mb or MAX_MB, DL_MAX_MB)
    fid, rk = _drive_ids(u)
    errs = []
    if fid:
        q = f'&resourcekey={rk}' if rk else ''
        for cand in (f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t{q}',
                     f'https://drive.google.com/uc?export=download&id={fid}&confirm=t{q}'):
            try:
                b, fin = get(cand, binary=True, timeout=timeout, limit_mb=lim)
                if b[:2] in (b'\xa3\x95', b'PK'): return b, fin
                h = b[:200000].decode('utf-8', 'replace')
                uu = re.search(r'name="uuid" value="([^"]+)"', h); cf = re.search(r'name="confirm" value="([^"]+)"', h)
                if uu or cf:
                    b, fin = get(f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm={cf.group(1) if cf else "t"}'
                                 f'{"&uuid=" + uu.group(1) if uu else ""}{q}', binary=True, timeout=timeout, limit_mb=lim)
                    if b[:2] in (b'\xa3\x95', b'PK'): return b, fin
                errs.append('html')
            except Exception as e:
                errs.append(str(e)[:60])
                if 'too big' in str(e): break
        _fail_log(u, ' / '.join(errs)); raise RuntimeError(' / '.join(errs))
    fm = re.search(r'drive\.google\.com/drive/(?:u/\d+/)?folders/([A-Za-z0-9_-]{20,})', u)
    if fm:
        try:
            b, _ = get(f'https://drive.google.com/embeddedfolderview?id={fm.group(1)}', binary=True, timeout=60, limit_mb=20)
            h = b.decode('utf-8', 'replace')
            items = re.findall(r'href="https://drive\.google\.com/file/d/([A-Za-z0-9_-]{20,})/[^"]*"[^>]*>.*?flip-entry-title">([^<]+)<', h, re.S)
            items = [(i, n) for i, n in items if re.search(r'\.(bin|zip)$', n.strip(), re.I)]
            for i, n in items[:3]:
                try: return dl(f'https://drive.google.com/file/d/{i}/view', timeout, limit_mb)
                except Exception as e: errs.append(str(e)[:40])
            errs.append(f'folder {len(items)} files')
        except Exception as e:
            errs.append(str(e)[:60])
        _fail_log(u, ' / '.join(errs)); raise RuntimeError(' / '.join(errs))
    try:
        return get(direct(u), binary=True, timeout=timeout, limit_mb=lim)
    except urllib.error.HTTPError as e:
        if e.code not in (403, 404, 410): _fail_log(u, e); raise
        try:
            a = get('https://archive.org/wayback/available?url=' + urllib.parse.quote(u, safe=''), timeout=30)
            snap = ((a.get('archived_snapshots') or {}).get('closest') or {}).get('url')
            if snap:
                raw = re.sub(r'/web/(\d+)/', r'/web/\1id_/', snap)
                return get(raw, binary=True, timeout=timeout, limit_mb=lim)
        except Exception as e2:
            _fail_log(u, f'{e} / wayback {e2}'); raise e
        _fail_log(u, f'{e} / wayback yok'); raise
    except Exception as e:
        _fail_log(u, e); raise


def to_bin(b):
    if b[:2] == b'\xa3\x95': return b
    if b[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(b))
        for n in sorted(z.namelist(), key=lambda n: -z.getinfo(n).file_size):
            if n.lower().endswith('.bin'):
                d = z.read(n)
                if d[:2] == b'\xa3\x95': return d
    return None


def harvest():
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json')
    man = json.load(open(mf)) if os.path.exists(mf) else {}
    tf = os.path.join(BENCH, 'tried.json')
    seen = set(man) | (set(json.load(open(tf))) if os.path.exists(tf) else set())
    if os.environ.get('BENCH_SKIP_KNOWN'):      # ayrı (dokunulmamış) test seti: geliştirme setindeki konular alınmaz
        seen |= set(labels())
        try:
            import gzip
            seen |= set(json.load(gzip.open(os.path.join(ROOT, 'tools_data', 'crashbench', 'threads.json.gz'), 'rt', encoding='utf-8')))
        except Exception:
            pass
        for extra in ('holdout_threads.json.gz', 'more_threads.json.gz'):   # önceki ek taramalar da tekrar alınmaz
            try: seen |= set(json.load(gzip.open(os.path.join(ROOT, 'tools_data', 'crashbench', extra), 'rt', encoding='utf-8')))
            except Exception: pass
    total = sum(x.get('mb', 0) for x in man.values())
    need = {'crash': N_CRASH - sum(1 for x in man.values() if x['label'] == 'crash'),
            'normal': N_NORMAL - sum(1 for x in man.values() if x['label'] == 'normal')}
    for kind, qs in (('crash', CRASH_Q), ('normal', NORMAL_Q)):
        for q in qs:
            if need[kind] <= 0 or total > TOTAL_MB: break
            for page in range(1, int(os.environ.get('BENCH_PAGES', '3')) + 1):
                if need[kind] <= 0: break
                try:
                    d = get(f'{FORUM}/search.json?q={urllib.parse.quote(q)}&page={page}'); time.sleep(3.0 if VEH in ('rover', 'copter') else 1.2)
                except Exception as e:
                    print('search fail', q, e); time.sleep(5); continue
                tops = d.get('topics') or []
                if not tops: break
                for tp in tops:
                    tid = str(tp['id'])
                    if tid in seen or need[kind] <= 0: continue
                    seen.add(tid)
                    lb = label(tp.get('title', ''))
                    if lb != kind: continue
                    try:
                        T = get(f'{FORUM}/t/{tid}.json'); time.sleep(1.2)
                    except Exception as e:
                        print('topic fail', tid, e); continue
                    posts = (T.get('post_stream') or {}).get('posts') or []
                    first = re.sub('<[^>]+>', ' ', posts[0].get('cooked', '')) if posts else ''
                    lb = label(T.get('title', ''), first)
                    if lb != kind: continue
                    cand = []
                    for p in posts[:6]:
                        if p.get('post_number', 1) == 1 or p.get('username') == (posts[0].get('username') if posts else None):
                            cand += links(p.get('cooked', ''))
                    for u in cand[:3]:
                        try:
                            b, final = dl(u, timeout=180)
                            data = to_bin(b)
                        except Exception as e:
                            print('  dl fail', u[:90], e); continue
                        if not data or len(data) < 200_000: continue
                        path = os.path.join(BENCH, f'{tid}.bin'); open(path, 'wb').write(data)
                        mb = len(data) / 1e6; total += mb; need[kind] -= 1
                        man[tid] = {'id': tid, 'title': T.get('title'), 'url': f"{FORUM}/t/{T.get('slug', '')}/{tid}", 'log_url': u,
                                    'label': kind, 'cause_hint': cause_hint(T.get('title', ''), first), 'mb': round(mb, 1),
                                    'category_id': T.get('category_id'), 'created': (T.get('created_at') or '')[:10]}
                        print(f'+ {kind:6s} {mb:6.1f} MB  {T.get("title")[:80]}', flush=True)
                        json.dump(man, open(mf, 'w'), indent=1)
                        break
    json.dump(sorted(seen), open(os.path.join(BENCH, 'tried.json'), 'w'))
    json.dump(man, open(mf, 'w'), indent=1)
    print('logs:', len(man), 'total MB', round(total))


PLANE_RX = re.compile(r'plane|quad ?plane|vtol|tail ?sitter|tilt ?rotor|fixed ?wing|glider|flying ?wing', re.I)
PLANE_Q = ['plane crash', 'arduplane crash', 'fixed wing crash', 'quadplane crash log', 'vtol crash log', 'tailsitter crash',
           'tiltrotor crash', 'plane stall crash', 'plane spiral dive', 'plane nose dive', 'plane crashed auto', 'plane crashed rtl',
           'plane crash takeoff', 'hand launch crash', 'catapult launch crash', 'plane crash landing', 'quadplane transition crash',
           'quadplane fell', 'vtol motor failure', 'qassist crash', 'plane lost control', 'flying wing crash', 'glider crash',
           'plane fbwa crash', 'tecs crash', 'airspeed sensor crash', 'plane death spiral', 'plane flyaway', 'plane servo crash',
           'plane first flight log', 'plane autotune log', 'quadplane maiden', 'vtol first flight log', 'plane tuning log review',
           'quadplane tuning log', 'tecs tuning log', 'plane log review', 'quadplane log review', 'tailsitter tuning']


ROVER_RX = re.compile(r'rover|ardurover|\bboat|\bvessel|\bski[dp] ?steer|ackermann|\bcar\b|\btruck|\btank\b|tracked|crawler|'
                      r'mower|lawn|tractor|\bugv\b|\busv\b|sail ?boat|balance ?bot|kayak|catamaran|pontoon|hull|\bwheel|motor ?boat|'
                      r'jet ?ski|survey boat|bathymetr|echosound|omni', re.I)
ROVER_Q = ['rover crash', 'rover crashed', 'rover hit wall', 'rover collided', 'rover flipped', 'rover rolled over', 'rover lost control',
           'rover runaway', 'rover ran away', 'rover drove off', 'rover circling', 'rover erratic', 'rover spinning', 'rover oscillat',
           'rover weaving', 'rover zigzag', 'rover not following path', 'rover overshoot waypoint', 'rover auto mode problem',
           'rover rtl problem', 'rover gps glitch', 'rover ekf failsafe', 'rover ekf yaw', 'rover compass problem', 'rover heading wrong',
           'rover yaw drift', 'rover gsf yaw', 'rover throttle problem', 'rover motor stopped', 'rover esc problem', 'rover brushed motor',
           'rover failsafe', 'rover radio failsafe', 'rover battery failsafe', 'rover brownout', 'rover reboot', 'rover log',
           'rover log analysis', 'rover log review', 'rover steering problem', 'rover steering oscillation', 'skid steer problem',
           'skid steering log', 'ackermann steering log', 'rover pivot turn', 'rover l1', 'rover navigation problem', 'rover speed problem',
           'rover cruise speed', 'rover throttle tuning', 'rover steering tuning', 'rover speed controller', 'rover turn rate',
           'boat crash', 'boat log', 'boat lost', 'boat circling', 'boat heading', 'boat failsafe', 'boat motor', 'boat compass',
           'boat gps', 'boat auto mission', 'boat oscillat', 'boat drift', 'sailboat log', 'sailboat problem', 'usv log', 'ugv log',
           'mower log', 'lawn mower ardurover', 'rtk rover log', 'moving baseline rover', 'gps yaw rover', 'balance bot log',
           'rover loiter', 'boat loiter', 'rover dock', 'rover object avoidance', 'rover proximity', 'rover lidar avoidance',
           'rover wheel encoder', 'rover pivot', 'tracked vehicle ardurover', 'tank rover', 'rover 4.', 'ardurover log', 'ardurover crash',
           'ardurover problem', 'ardurover help', 'rover crash log', 'rover accident', 'rover vibration', 'rover gps lost']
RN_Q = ['rover first drive log', 'rover tuning log', 'rover autotune', 'rover steering tuning log', 'rover throttle tuning log',
        'rover speed tuning log', 'rover log review', 'please review my log rover', 'check my log rover', 'rover mission log',
        'rover auto log', 'boat tuning log', 'boat mission log', 'boat log review', 'sailboat log', 'mower log', 'skid steer tuning',
        'ackermann tuning', 'rover navigation tuning', 'rover l1 tuning', 'rover pivot tuning', 'rover acro tuning', 'rover log analysis',
        'ardurover log', 'rover flight log', 'boat survey log', 'rtk rover', 'rover moving baseline', 'rover gps yaw', 'rover loiter tuning',
        'boat loiter', 'rover battery log', 'rover hold', 'rover rc log', 'rover first test', 'rover maiden', 'rover setup log']
REL_Q = ['Plane beta', 'Plane stable release', 'ArduPlane beta', 'Plane 4.0', 'Plane 4.1', 'Plane 4.2', 'Plane 4.3', 'Plane 4.4',
         'Plane 4.5', 'Plane 4.6', 'Plane 4.7', 'Plane 3.9', 'Plane 3.8', 'plane release candidate']
GH_QS = ['crash log', 'crashed', 'plane crash', 'quadplane crash', 'fell', 'lost control', 'flipped', 'log attached crash', 'vtol crash']
if VEH == 'rover':
    PLANE_RX = ROVER_RX; PLANE_Q = ROVER_Q
    REL_Q = ['Rover beta', 'Rover stable release', 'ArduRover beta', 'Rover-4.0', 'Rover 4.0', 'Rover 4.1', 'Rover 4.2', 'Rover 4.3',
             'Rover 4.4', 'Rover 4.5', 'Rover 4.6', 'Rover 4.7', 'Rover 3.5', 'Rover 3.4', 'rover release candidate', 'Rover-4.1',
             'Rover-4.2', 'Rover-4.3', 'Rover-4.4', 'Rover-4.5', 'Rover-4.6']
    GH_QS = ['rover crash', 'rover', 'rover log', 'boat', 'rover lost control', 'rover steering', 'rover ekf', 'rover gps',
             'rover throttle', 'skid steering', 'sailboat', 'rover failsafe', 'rover compass', 'rover navigation', 'rover mission']

COPTER_RX = re.compile(r'copter|multi ?rotor|\bheli|tri ?copter|\bhexa|\bocto|\by6\b|\bquad(?!plane)\b|\bdrone\b|\bx8\b|coax|\bfpv\b', re.I)
COPTER_Q = ['copter crash', 'arducopter crash', 'quadcopter crash', 'hexacopter crash', 'octocopter crash', 'multirotor crash', 'drone crash log',
            'copter fell from sky', 'copter flipped on takeoff', 'copter flyaway', 'copter fly away toilet bowl', 'copter lost control',
            'copter crashed auto', 'copter crashed rtl', 'copter crashed loiter', 'copter crashed althold', 'copter crashed stabilize',
            'copter crash poshold', 'copter crash guided', 'copter crash landing', 'copter crash takeoff', 'copter motor failure crash',
            'copter motor stopped', 'copter esc desync', 'copter esc failure', 'copter vibration crash', 'copter vibration clipping',
            'copter gps glitch crash', 'copter ekf failsafe crash', 'copter compass crash', 'copter compass interference', 'copter battery crash',
            'copter brownout', 'copter reboot in flight', 'copter thrust loss', 'copter loss of thrust', 'copter yaw spin crash',
            'copter yaw imbalance', 'copter oscillation crash', 'copter tuning crash', 'copter autotune crash', 'copter flip', 'copter death spiral',
            'helicopter crash', 'heli crash log', 'traditional heli crash', 'heli tail rotor crash', 'heli governor problem', 'heli rpm loss',
            'tricopter crash', 'y6 crash', 'coaxial copter crash', 'x8 octo crash', 'copter propeller crash', 'copter prop fell off',
            'copter frame broke', 'copter arms broke', 'copter landing gear crash', 'copter tipped over', 'copter bounce on landing',
            'copter ground effect crash', 'copter wind crash', 'copter low battery crash', 'copter rc failsafe crash', 'copter radio loss',
            'copter geofence crash', 'copter terrain crash', 'copter rangefinder crash', 'copter optical flow crash', 'copter precision landing crash',
            'copter crash log analysis', 'copter crash help', 'copter crash please help log', 'copter dataflash log crash', 'arducopter crash log',
            'drone fell out of sky log', 'drone sudden drop', 'copter altitude loss', 'copter descend uncontrolled', 'copter uncommanded',
            'copter erratic', 'copter drift crash', 'copter toilet bowling', 'copter position hold crash', 'copter smartrtl crash', 'copter land mode crash']
CN_Q = ['copter first flight log', 'copter maiden flight log', 'copter autotune log', 'copter tuning log review', 'copter log review',
        'please review my log copter', 'check my log copter', 'copter pid tuning log', 'copter notch filter log', 'copter harmonic notch log',
        'copter quicktune log', 'copter vibration log review', 'copter hover log', 'copter loiter log', 'copter althold log',
        'copter poshold log', 'copter auto mission log', 'copter survey mission log', 'copter flight log analysis', 'copter log analysis help',
        'hexacopter log review', 'octocopter log review', 'heli tuning log', 'heli log review', 'heli autotune log', 'tricopter log',
        'copter 4.5 log', 'copter 4.6 log', 'copter beta log', 'copter ekf3 log', 'copter gps log', 'copter battery log', 'copter motor log',
        'copter mot_thst_hover log', 'copter rtl log', 'copter smart rtl log', 'copter follow me log', 'copter precision landing log']
COPTER_REL = ['Copter beta', 'Copter stable release', 'ArduCopter beta', 'Copter 3.2', 'Copter 3.3', 'Copter 3.4', 'Copter 3.5', 'Copter 3.6',
              'Copter 4.0', 'Copter 4.1', 'Copter 4.2', 'Copter 4.3', 'Copter 4.4', 'Copter 4.5', 'Copter 4.6', 'Copter 4.7',
              'copter release candidate', 'Copter-4.0', 'Copter-4.1', 'Copter-4.2', 'Copter-4.3', 'Copter-4.4', 'Copter-4.5']
COPTER_GH = ['copter crash', 'copter crashed', 'copter fell', 'copter lost control', 'copter flip', 'copter motor', 'copter ekf', 'copter vibration',
             'copter log', 'arducopter log', 'heli crash', 'copter failsafe', 'copter compass', 'copter gps glitch', 'copter reboot', 'copter yaw']
if VEH == 'copter':
    PLANE_RX = COPTER_RX; PLANE_Q = COPTER_Q; REL_Q = COPTER_REL; GH_QS = COPTER_GH
    ROVER_RX = COPTER_RX     # harvest_gh: kırım/normal başlığı olmayan Copter kayıtları 'unknown' olarak alınır


def _topic_ok(tid, title, need, seen, unknown_ok):
    """Başlıktan etiket: crash/normal; Plane kategorisinde başlık bir şey söylemiyorsa 'unknown' (uzman yanıtları karar verir)."""
    if tid in seen: return None
    lb = label(title or '')
    if lb and need.get(lb, 0) > 0: return lb
    if lb is None and unknown_ok and need.get('unknown', 0) > 0 and re.search(r'\b(log|help|problem|issue|why|what happened|analy[sz])', title or '', re.I):
        return 'unknown'
    return None


def _grab(tid, kind, man, mf, need, tot):
    """Konuyu açar, ilk 6 mesajdaki (konu sahibinin) log bağlantılarından ilk geçerli .bin'i indirir. → eklenen MB ya da 0"""
    try:
        T = get(f'{FORUM}/t/{tid}.json'); time.sleep(1.2)
    except Exception as e:
        print('topic fail', tid, e); return 0
    posts = (T.get('post_stream') or {}).get('posts') or []
    first = re.sub('<[^>]+>', ' ', posts[0].get('cooked', '')) if posts else ''
    if kind != 'unknown':
        lb = label(T.get('title', ''), first)
        if lb != kind: return 0
    cand = []
    for p in posts[:6]:
        if p.get('post_number', 1) == 1 or p.get('username') == (posts[0].get('username') if posts else None):
            cand += links(p.get('cooked', ''))
    for u in cand[:3]:
        try:
            b, final = dl(u, timeout=180)
            data = to_bin(b)
        except Exception as e:
            print('  dl fail', u[:90], e); continue
        if not data or len(data) < 200_000: continue
        open(os.path.join(BENCH, f'{tid}.bin'), 'wb').write(data)
        mb = len(data) / 1e6; need[kind] -= 1
        man[tid] = {'id': tid, 'title': T.get('title'), 'url': f"{FORUM}/t/{T.get('slug', '')}/{tid}", 'log_url': u,
                    'label': kind, 'cause_hint': cause_hint(T.get('title', ''), first), 'mb': round(mb, 1),
                    'category_id': T.get('category_id'), 'created': (T.get('created_at') or '')[:10]}
        print(f'+ {kind:7s} {mb:6.1f} MB  {T.get("title")[:80]}', flush=True)
        json.dump(man, open(mf, 'w'), indent=1)
        return mb
    return 0


def _known():
    import gzip
    seen = set(labels())
    ex = ('threads.json.gz', 'holdout_threads.json.gz', 'more_threads.json.gz', 'plane_threads.json.gz', 'pn_threads.json.gz',
          'bp_threads.json.gz', 'bpn_threads.json.gz', 'bs_threads.json.gz', 'bs2_threads.json.gz',
          'cp_threads.json.gz', 'cpn_threads.json.gz', 'cs_threads.json.gz')
    if VEH != 'rover': ex += ('rover_threads.json.gz', 'rn_threads.json.gz')   # Rover yeniden taramasında loglar tekrar indirilir
    if VEH == 'rover' and os.environ.get('BENCH_SKIP_MANIFEST') == '1':   # büyük log turu: önceki turlarda log alınan konular atlanır
        for mf in ('rover_manifest.json', 'rn_manifest.json', 'rb_manifest.json', 'rbn_manifest.json'):
            try: seen |= set(json.load(open(os.path.join(ROOT, 'tools_data', 'crashbench', mf), encoding='utf-8')))
            except Exception: pass
    for extra in ex:
        try: seen |= set(json.load(gzip.open(os.path.join(ROOT, 'tools_data', 'crashbench', extra), 'rt', encoding='utf-8')))
        except Exception: pass
    return seen


def harvest_plane():
    """Uçak ağırlıklı geniş tarama: Plane/QuadPlane/VTOL kategorilerinin TÜM sayfaları (en eskiye kadar) + uçak aramaları.
    Kategori listesi başlıkları verdiği için yalnız uygun başlıklı konular açılır. Önceki setlerdeki konular alınmaz."""
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json')
    man = json.load(open(mf)) if os.path.exists(mf) else {}
    seen = set(man) | _known()
    total = sum(x.get('mb', 0) for x in man.values())
    need = {'crash': int(os.environ.get('BENCH_N_CRASH', '400')), 'normal': int(os.environ.get('BENCH_N_NORMAL', '150')),
            'unknown': int(os.environ.get('BENCH_N_UNK', '150'))}
    for x in man.values(): need[x['label']] = need.get(x['label'], 0) - 1
    deadline = time.time() + float(os.environ.get('BENCH_MINUTES', '250')) * 60
    cats = []
    try:
        C = get(f'{FORUM}/categories.json?include_subcategories=true'); time.sleep(1.2)
        def walk(cs, parent=''):
            for c in cs:
                nm = (parent + ' / ' + (c.get('name') or '')).strip(' /')
                if PLANE_RX.search(nm) or PLANE_RX.search(c.get('slug') or ''): cats.append((c['id'], c.get('slug'), nm))
                walk(c.get('subcategory_list') or [], nm)
        walk((C.get('category_list') or {}).get('categories') or [])
        for c in list(cats):          # alt kategoriler ayrıca listelenmemişse
            try:
                S = get(f'{FORUM}/c/{c[0]}/show.json'); time.sleep(1.2)
                for sid in (S.get('category') or {}).get('subcategory_ids') or []:
                    if sid not in {x[0] for x in cats}: cats.append((sid, '', c[2] + ' / sub'))
            except Exception: pass
    except Exception as e:
        print('categories fail', e)
    print('plane categories:', cats, flush=True)
    full = lambda: total > TOTAL_MB or time.time() > deadline or all(v <= 0 for v in need.values())
    # 1) uçak aramaları (alaka sırası)
    for q in PLANE_Q:
        if full(): break
        for page in range(1, int(os.environ.get('BENCH_PAGES', '10')) + 1):
            if full(): break
            try:
                d = get(f'{FORUM}/search.json?q={urllib.parse.quote(q)}&page={page}'); time.sleep(3.0 if VEH in ('rover', 'copter') else 1.2)
            except Exception as e:
                print('search fail', q, e); time.sleep(5); continue
            tops = d.get('topics') or []
            if not tops: break
            for tp in tops:
                tid = str(tp['id']); kind = _topic_ok(tid, tp.get('title'), need, seen, VEH in ('rover', 'copter'))
                seen.add(tid)
                if kind: total += _grab(tid, kind, man, mf, need, total)
    # 2) kategorilerin bütün sayfaları
    for cid, slug, nm in cats:
        page = 0
        while not full():
            try:
                L = get(f'{FORUM}/c/{slug}/{cid}.json?page={page}' if slug else f'{FORUM}/c/{cid}.json?page={page}'); time.sleep(1.2)
            except Exception as e:
                print('cat fail', cid, page, e); break
            tops = (L.get('topic_list') or {}).get('topics') or []
            if not tops: break
            for tp in tops:
                if full(): break
                tid = str(tp['id']); kind = _topic_ok(tid, tp.get('title'), need, seen, True)
                seen.add(tid)
                if kind: total += _grab(tid, kind, man, mf, need, total)
            page += 1
            if page % 20 == 0: print(f'  cat {nm} page {page}  logs={len(man)} MB={round(total)}', flush=True)
    json.dump(man, open(mf, 'w'), indent=1)
    print('logs:', len(man), 'total MB', round(total), 'need left', need)


PN_Q = ['plane first flight log', 'maiden flight log plane', 'plane autotune log', 'plane autotune results', 'quadplane autotune',
        'qautotune log', 'quicktune quadplane', 'tecs tuning', 'tecs tuning log', 'plane log review', 'please review my log plane',
        'check my log plane', 'quadplane log review', 'vtol log review', 'vtol transition log', 'transition tuning quadplane',
        'tailsitter tuning log', 'tiltrotor tuning log', 'flying wing tuning log', 'plane tuning advice log', 'plane pid tuning log',
        'airspeed calibration log', 'plane waypoint mission log', 'auto landing log plane', 'plane loiter tuning', 'l1 tuning',
        'npfg tuning', 'plane vibration log', 'quadplane hover vibration', 'plane oscillation log', 'quadplane hover tuning log',
        'plane long range flight log', 'fpv wing log', 'glider log', 'plane battery consumption log', 'plane log analysis help',
        'arduplane log', 'quadplane log', 'vtol flight log', 'plane flight log']
PN_REL = re.compile(r'\brover\b.*\b\d\.\d+(\.\d+)?\b.*\b(beta|release|stable|rc\d?)\b|\b(beta|release)\b.*\brover\b.*\d\.\d|rover-\d\.\d', re.I) if VEH == 'rover' else re.compile(r'\bcopter\b.*\b\d\.\d+(\.\d+)?\b.*\b(beta|release|stable|rc\d?)\b|\b(beta|release)\b.*\bcopter\b.*\d\.\d|copter-\d\.\d', re.I) if VEH == 'copter' else re.compile(r'\bplane\b.*\b\d\.\d+(\.\d+)?\b.*\b(beta|release|stable|rc\d?)\b|\b(beta|release)\b.*\bplane\b.*\d\.\d', re.I)
PN_BAD = re.compile(r'\b(crash(?:ed|es|ing)?|fell|flip(?:ped)?|fly ?away|lost control|loss of control|destroyed|nose ?dived?|'
                    r'spiral(?:led)?|death roll|went down|dropped out of|hit the ground|broke)\b', re.I)


def harvest_planenormal():
    """Plane NORMAL uçuş taraması. (1) Plane sürüm/beta konuları: test pilotlarının her yazısındaki log ayrı örnek
    ('r<konu>_<yazı>'), bağlamı = o yazı + ona verilen cevaplar; (2) ayar/ilk uçuş/log inceleme aramaları (başlık ve ilk yazıda
    kırım sözcüğü olmayanlar). Konu metinleri doğrudan BENCH_THREADS_OUT'a yazılır (etiketleme için)."""
    import gzip
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json'); man = json.load(open(mf)) if os.path.exists(mf) else {}
    out_p = os.path.join(ROOT, 'tools_data', 'crashbench', os.environ.get('BENCH_THREADS_OUT', 'pn_threads.json.gz'))
    th = json.load(gzip.open(out_p, 'rt', encoding='utf-8')) if os.path.exists(out_p) else {}
    seen = set(man) | _known()
    total = sum(x.get('mb', 0) for x in man.values()); n_max = int(os.environ.get('BENCH_N_NORMAL', '400'))
    deadline = time.time() + float(os.environ.get('BENCH_MINUTES', '280')) * 60
    full = lambda: total > TOTAL_MB or time.time() > deadline or len(man) >= n_max
    def save():
        json.dump(man, open(mf, 'w'), indent=1)
        with gzip.open(out_p, 'wt', encoding='utf-8') as f: json.dump(th, f, ensure_ascii=False)
    def row(p):
        likes = sum(a.get('count', 0) for a in (p.get('actions_summary') or []) if a.get('id') == 2)
        return {'n': p.get('post_number'), 'u': p.get('username'), 'tl': p.get('trust_level'), 'r': p.get('reply_to_post_number'),
                'staff': bool(p.get('staff') or p.get('moderator') or p.get('admin')), 'likes': likes,
                'acc': bool(p.get('accepted_answer')), 'd': (p.get('created_at') or '')[:10], 'x': _plain(p.get('cooked'))[:3500]}
    def all_posts(tid, cap=1500):
        T = get(f'{FORUM}/t/{tid}.json'); time.sleep(1.2)
        posts = list((T.get('post_stream') or {}).get('posts') or [])
        ids = [i for i in ((T.get('post_stream') or {}).get('stream') or []) if i not in {p['id'] for p in posts}][:cap]
        for k in range(0, len(ids), 20):
            if time.time() > deadline: break
            q = '&'.join(f'post_ids[]={i}' for i in ids[k:k + 20])
            try:
                more = get(f'{FORUM}/t/{tid}/posts.json?{q}'); time.sleep(1.2)
                posts += (more.get('post_stream') or {}).get('posts') or []
            except Exception as e:
                print('  more fail', tid, e)
        return T, sorted(posts, key=lambda p: p.get('post_number', 0))
    def fetch(u):
        try:
            b, _ = dl(u, timeout=180, limit_mb=MAX_MB)
            d = to_bin(b)
            return d if d and len(d) >= 200_000 else None
        except Exception as e:
            print('  dl fail', u[:90], e); return None
    def add(key, d, title, url, u, src, extra=None):
        nonlocal total
        open(os.path.join(BENCH, f'{key}.bin'), 'wb').write(d); mb = len(d) / 1e6; total += mb
        man[key] = {'id': key, 'title': title, 'url': url, 'log_url': u, 'label': 'unknown', 'src': src, 'mb': round(mb, 1), **(extra or {})}
        print(f'+ {src:4s} {mb:6.1f} MB  {title[:70]}', flush=True)
    # 1) sürüm / beta konuları
    rel = {}
    for q in REL_Q:
        for page in (1, 2, 3):
            try:
                d = get(f'{FORUM}/search.json?q={urllib.parse.quote(q + " in:title")}&page={page}'); time.sleep(3.0 if VEH in ('rover', 'copter') else 1.2)
            except Exception as e:
                print('search fail', q, e); break
            tops = d.get('topics') or []
            if not tops: break
            for tp in tops:
                if PN_REL.search(tp.get('title') or ''): rel[str(tp['id'])] = tp.get('title')
    print('release topics:', len(rel), flush=True)
    for tid, title in sorted(rel.items(), key=lambda x: -int(x[0])):
        if full(): break
        try: T, posts = all_posts(tid)
        except Exception as e: print('rel fail', tid, e); continue
        url = f"{FORUM}/t/{T.get('slug', '')}/{tid}"
        for i, p in enumerate(posts):
            if full(): break
            n = p.get('post_number'); key = f'r{tid}_{n}'
            if n == 1 or key in seen: continue
            txt = _plain(p.get('cooked'))
            if PN_BAD.search(txt[:1500]): continue
            ls = links(p.get('cooked', ''))
            if not ls: continue
            seen.add(key)
            d = next((x for x in (fetch(u) for u in ls[:2]) if x), None)
            if not d: continue
            ctx = [row(p)] + [row(q) for q in posts[i + 1:i + 40] if q.get('reply_to_post_number') == n or
                              (q.get('username') == p.get('username'))][:10]
            add(key, d, f'{title} #{n}', f'{url}/{n}', ls[0], 'rel')
            th[key] = {'title': f'{title} #{n}', 'url': f'{url}/{n}', 'posts': ctx}
            save()
    # 2) ayar / ilk uçuş / log inceleme aramaları
    for q in (RN_Q if VEH == 'rover' else CN_Q if VEH == 'copter' else PN_Q):
        if full(): break
        for page in range(1, int(os.environ.get('BENCH_PAGES', '8')) + 1):
            if full(): break
            try:
                d = get(f'{FORUM}/search.json?q={urllib.parse.quote(q)}&page={page}'); time.sleep(3.0 if VEH in ('rover', 'copter') else 1.2)
            except Exception as e:
                print('search fail', q, e); time.sleep(5); continue
            tops = d.get('topics') or []
            if not tops: break
            for tp in tops:
                if full(): break
                tid = str(tp['id']); title = tp.get('title') or ''
                if tid in seen or PN_BAD.search(title): seen.add(tid); continue
                seen.add(tid)
                try: T, posts = all_posts(tid, cap=60)
                except Exception as e: print('topic fail', tid, e); continue
                if not posts: continue
                if PN_BAD.search(_plain(posts[0].get('cooked'))[:1500]): continue
                if not PLANE_RX.search(title + ' ' + _plain(posts[0].get('cooked'))[:1500] + ' ' + str(T.get('category_id'))): continue
                op = posts[0].get('username'); cand = []
                for p in posts[:6]:
                    if p.get('post_number') == 1 or p.get('username') == op: cand += links(p.get('cooked', ''))
                d = next((x for x in (fetch(u) for u in cand[:3]) if x), None)
                if not d: continue
                url = f"{FORUM}/t/{T.get('slug', '')}/{tid}"
                add(tid, d, title, url, cand[0], 'srch', {'category_id': T.get('category_id'), 'created': (T.get('created_at') or '')[:10]})
                th[tid] = {'title': title, 'url': url, 'posts': [row(p) for p in posts[:80]]}
                save()
    save()
    print('logs:', len(man), 'MB', round(total))


def refetch():
    """Bir tarama manifestindeki logları (log_url) yeniden indirir: BENCH_MANIFEST=tools_data/crashbench/pn_manifest.json."""
    os.makedirs(BENCH, exist_ok=True)
    src = os.path.join(ROOT, os.environ.get('BENCH_MANIFEST', 'tools_data/crashbench/pn_manifest.json'))
    man = json.load(open(src)); ok = {}
    for k, m in man.items():
        p = os.path.join(BENCH, f'{k}.bin')
        if os.path.exists(p): ok[k] = m; continue
        try:
            b, _ = dl(m['log_url'], timeout=180)
            d = to_bin(b)
        except Exception as e:
            print('  dl fail', k, e); continue
        if not d: print('  not bin', k); continue
        open(p, 'wb').write(d); ok[k] = m
        print(f'+ {k} {len(d) / 1e6:.1f} MB', flush=True)
        time.sleep(0.5)
    json.dump(ok, open(os.path.join(BENCH, 'manifest.json'), 'w'), indent=1)
    print('refetched', len(ok), 'of', len(man))


def harvest_gh():
    """ArduPilot GitHub hata kayıtları: gövdesinde .bin/.zip log bağlantısı olan kırım/uçuş sorunları + geliştirici yorumları.
    Kimlik 'gh<numara>'. Uzman yanıtları doğrudan plane_threads dosyasına eklenir (BENCH_THREADS_OUT)."""
    import gzip
    tok = os.environ.get('GH_TOKEN', '')
    H = {'User-Agent': UA['User-Agent'], 'Accept': 'application/vnd.github+json', **({'Authorization': f'Bearer {tok}'} if tok else {})}
    def gj(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60) as r: return json.loads(r.read())
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json'); man = json.load(open(mf)) if os.path.exists(mf) else {}
    out_p = os.path.join(ROOT, 'tools_data', 'crashbench', os.environ.get('BENCH_THREADS_OUT', 'plane_threads.json.gz'))
    th = json.load(gzip.open(out_p, 'rt', encoding='utf-8')) if os.path.exists(out_p) else {}
    seen = set(man) | _known(); n_max = int(os.environ.get('BENCH_N_GH', '120')); got = 0
    QS = GH_QS
    for q in QS:
        for page in range(1, 11):
            if got >= n_max: break
            try:
                d = gj('https://api.github.com/search/issues?per_page=50&page=%d&q=%s' % (page, urllib.parse.quote(f'repo:ArduPilot/ardupilot is:issue {q}')))
                time.sleep(2.5)
            except Exception as e:
                print('gh search fail', q, e); time.sleep(20); break
            items = d.get('items') or []
            if not items: break
            for it in items:
                tid = 'gh%d' % it['number']
                if tid in seen: continue
                seen.add(tid)
                body = it.get('body') or ''
                lb = label(it.get('title') or '', body)
                if lb not in ('crash', 'normal'):
                    if not (VEH in ('rover', 'copter') and ROVER_RX.search((it.get('title') or '') + ' ' + body[:800])): continue
                    lb = 'unknown'
                urls = re.findall(r'https?://[^\s)\]"\'<>]+', body)
                cand = [u for u in urls if re.search(r'\.(bin|zip)(\?|$)', u.lower()) or 'drive.google.com' in u or
                        ('github.com/user-attachments/files' in u)]
                for u in cand[:3]:
                    try:
                        b, _ = dl(u, timeout=180); data = to_bin(b)
                    except Exception as e:
                        print('  dl fail', u[:90], e); continue
                    if not data or len(data) < 200_000: continue
                    open(os.path.join(BENCH, f'{tid}.bin'), 'wb').write(data); mb = len(data) / 1e6; got += 1
                    man[tid] = {'id': tid, 'title': it.get('title'), 'url': it.get('html_url'), 'log_url': u, 'label': lb,
                                'cause_hint': cause_hint(it.get('title') or '', body), 'mb': round(mb, 1), 'category_id': 'github',
                                'created': (it.get('created_at') or '')[:10]}
                    rows = [{'n': 1, 'u': (it.get('user') or {}).get('login'), 'tl': 1, 'staff': False, 'likes': 0, 'acc': False,
                             'd': (it.get('created_at') or '')[:10], 'x': body[:3500]}]
                    try:
                        cm = gj(it['comments_url'] + '?per_page=60'); time.sleep(1)
                        for i, c in enumerate(cm, 2):
                            aa = c.get('author_association') or ''
                            rows.append({'n': i, 'u': (c.get('user') or {}).get('login'), 'tl': 3 if aa in ('MEMBER', 'OWNER', 'COLLABORATOR') else 1,
                                         'staff': aa in ('MEMBER', 'OWNER'), 'likes': (c.get('reactions') or {}).get('+1', 0), 'acc': False,
                                         'd': (c.get('created_at') or '')[:10], 'x': (c.get('body') or '')[:3500]})
                    except Exception as e:
                        print('  comments fail', tid, e)
                    th[tid] = {'title': it.get('title'), 'url': it.get('html_url'), 'posts': rows}
                    print(f'+ gh {lb:6s} {mb:6.1f} MB  {it.get("title", "")[:80]}', flush=True)
                    json.dump(man, open(mf, 'w'), indent=1)
                    break
    with gzip.open(out_p, 'wt', encoding='utf-8') as f: json.dump(th, f, ensure_ascii=False)
    json.dump(man, open(mf, 'w'), indent=1)
    print('github logs:', got)


def harvest_repos():
    """Forum dışı kaynaklar: GitHub depolarındaki .bin DataFlash logları (araştırma/proje depoları) ve Zenodo veri setleri.
    Kimlik 'gr<n>' / 'zn<n>'; bağlam (README / açıklama) BENCH_THREADS_OUT'a yazılır. Etiket 'unknown' (log + açıklama karar verir)."""
    import gzip, hashlib
    tok = os.environ.get('GH_TOKEN', '')
    H = {'User-Agent': UA['User-Agent'], 'Accept': 'application/vnd.github+json', **({'Authorization': f'Bearer {tok}'} if tok else {})}
    def gj(url, h=H):
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r: return json.loads(r.read())
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json'); man = json.load(open(mf)) if os.path.exists(mf) else {}
    out_p = os.path.join(ROOT, 'tools_data', 'crashbench', os.environ.get('BENCH_THREADS_OUT', 'rover_threads.json.gz'))
    th = json.load(gzip.open(out_p, 'rt', encoding='utf-8')) if os.path.exists(out_p) else {}
    n_max = int(os.environ.get('BENCH_N_REPO', '150')); per_repo = int(os.environ.get('BENCH_PER_REPO', '4')); got = 0
    hashes = set()
    for f in os.listdir(BENCH):
        if f.endswith('.bin'): hashes.add(hashlib.sha1(open(os.path.join(BENCH, f), 'rb').read(2_000_000)).hexdigest())
    def save():
        json.dump(man, open(mf, 'w'), indent=1)
        with gzip.open(out_p, 'wt', encoding='utf-8') as f: json.dump(th, f, ensure_ascii=False)
    def keep(key, data, title, url, u, ctx):
        nonlocal got
        h = hashlib.sha1(data[:2_000_000]).hexdigest()
        if h in hashes: return False
        hashes.add(h); got += 1
        open(os.path.join(BENCH, f'{key}.bin'), 'wb').write(data)
        man[key] = {'id': key, 'title': title, 'url': url, 'log_url': u, 'label': 'unknown', 'src': key[:2], 'mb': round(len(data) / 1e6, 1)}
        th[key] = {'title': title, 'url': url, 'posts': [{'n': 1, 'u': '', 'tl': 1, 'staff': False, 'likes': 0, 'acc': False, 'd': '', 'x': ctx[:3500]}]}
        print(f'+ {key} {len(data) / 1e6:6.1f} MB  {title[:80]}', flush=True); save(); return True
    RQ = ['ardurover log', 'ardurover logs', 'ardupilot rover log', 'rover dataflash', 'ardupilot rover', 'ardurover', 'ardupilot boat',
          'ardupilot usv', 'ardupilot ugv', 'pixhawk rover', 'pixhawk boat', 'ardupilot mower', 'ardupilot sailboat', 'rover bin log',
          'ardupilot logs dataset', 'dataflash logs', 'ardupilot flight logs', 'pixhawk logs', 'autonomous boat pixhawk', 'usv pixhawk']
    repos = {}
    for q in RQ:
        for page in (1, 2, 3):
            try:
                d = gj('https://api.github.com/search/repositories?per_page=50&page=%d&q=%s' % (page, urllib.parse.quote(q))); time.sleep(2.5)
            except Exception as e:
                print('repo search fail', q, e); time.sleep(20); break
            for it in d.get('items') or []: repos[it['full_name']] = it
            if len(d.get('items') or []) < 50: break
    print('repos:', len(repos), flush=True)
    for name, it in repos.items():
        if got >= n_max: break
        try:
            tr = gj(f"https://api.github.com/repos/{name}/git/trees/{it.get('default_branch') or 'master'}?recursive=1"); time.sleep(1)
        except Exception as e:
            print('tree fail', name, e); continue
        bins = [x for x in tr.get('tree') or [] if x.get('type') == 'blob' and re.search(r'\.(bin|BIN)$', x['path'])
                and 200_000 <= (x.get('size') or 0) <= MAX_MB * 1e6]
        if not bins: continue
        try:
            rd = urllib.request.urlopen(urllib.request.Request(f'https://raw.githubusercontent.com/{name}/HEAD/README.md',
                                        headers={'User-Agent': UA['User-Agent']}), timeout=30).read().decode('utf-8', 'replace')
        except Exception: rd = ''
        ctx = f"{it.get('description') or ''}\n{rd}"
        k = 0
        for b in sorted(bins, key=lambda x: x['path'])[:40]:
            if k >= per_repo or got >= n_max: break
            u = f"https://raw.githubusercontent.com/{name}/HEAD/{urllib.parse.quote(b['path'])}"
            try: data, _ = get(u, binary=True, timeout=180)
            except Exception as e: print('  dl fail', u[:90], e); continue
            if data[:2] != b'\xa3\x95': continue
            key = 'gr' + hashlib.sha1((name + b['path']).encode()).hexdigest()[:10]
            if keep(key, data, f"{name}: {b['path']}", f"https://github.com/{name}/blob/HEAD/{b['path']}", u, f"path: {b['path']}\n{ctx}"): k += 1
    # Zenodo
    for q in ['ardurover', 'ardupilot rover', 'ardupilot boat', 'ardupilot usv', 'pixhawk rover', 'ardupilot dataflash', 'ardupilot log']:
        try: d = gj('https://zenodo.org/api/records?size=50&q=' + urllib.parse.quote(q), {'User-Agent': UA['User-Agent']}); time.sleep(2)
        except Exception as e: print('zenodo fail', q, e); continue
        for r in (d.get('hits') or {}).get('hits') or []:
            if got >= n_max: break
            meta = r.get('metadata') or {}
            for f in (r.get('files') or [])[:30]:
                nm = f.get('key') or ''; sz = f.get('size') or 0
                if not re.search(r'\.(bin|zip)$', nm, re.I) or sz > MAX_MB * 1e6 or sz < 200_000: continue
                u = (f.get('links') or {}).get('self') or ''
                try: data = to_bin(get(u, binary=True, timeout=300)[0])
                except Exception as e: print('  dl fail', u[:90], e); continue
                if not data: continue
                key = 'zn%s_%s' % (r.get('id'), hashlib.sha1(nm.encode()).hexdigest()[:6])
                keep(key, data, f"Zenodo: {meta.get('title', '')}: {nm}", r.get('links', {}).get('html') or '', u,
                     _plain(meta.get('description') or ''))
    save(); print('repo logs:', got)


def _plain(cooked):
    t = re.sub(r'<aside class="quote.*?</aside>', ' ', cooked or '', flags=re.S)   # alıntıları at
    t = re.sub(r'<(br|p|li|div)[^>]*>', '\n', t); t = re.sub('<[^>]+>', ' ', t)
    return re.sub(r'[ \t]+', ' ', html.unescape(t)).strip()


def threads():
    """Etiket temizliği için her konunun TÜM yanıtlarını (uzman cevapları dahil) indirir →
    tools_data/crashbench/threads.json.gz. Etiketler bu metinlerden elle çıkarılıp labels.json'a yazılır."""
    import gzip
    man = json.load(open(os.path.join(BENCH, 'manifest.json')))
    out_p = os.path.join(ROOT, 'tools_data', 'crashbench', os.environ.get('BENCH_THREADS_OUT', 'threads.json.gz'))
    out = {}
    if os.path.exists(out_p):
        try: out = json.load(gzip.open(out_p, 'rt', encoding='utf-8'))
        except Exception: out = {}
    for tid in sorted(man):
        if (tid in out and out[tid].get('posts')) or tid.startswith('gh'): continue
        try:
            T = get(f'{FORUM}/t/{tid}.json'); time.sleep(1.2)
            posts = list((T.get('post_stream') or {}).get('posts') or [])
            ids = [i for i in ((T.get('post_stream') or {}).get('stream') or []) if i not in {p['id'] for p in posts}][:60]
            for k in range(0, len(ids), 20):
                q = '&'.join(f'post_ids[]={i}' for i in ids[k:k + 20])
                try:
                    more = get(f'{FORUM}/t/{tid}/posts.json?{q}'); time.sleep(1.2)
                    posts += (more.get('post_stream') or {}).get('posts') or []
                except Exception as e:
                    print('  more fail', tid, e)
            rows = []
            for p in sorted(posts, key=lambda p: p.get('post_number', 0))[:80]:
                likes = sum(a.get('count', 0) for a in (p.get('actions_summary') or []) if a.get('id') == 2)
                rows.append({'n': p.get('post_number'), 'u': p.get('username'), 'tl': p.get('trust_level'),
                             'staff': bool(p.get('staff') or p.get('moderator') or p.get('admin')), 'likes': likes,
                             'acc': bool(p.get('accepted_answer')), 'd': (p.get('created_at') or '')[:10], 'x': _plain(p.get('cooked'))[:3500]})
            out[tid] = {'title': T.get('title'), 'url': man[tid]['url'], 'posts': rows}
            print(f'{tid}: {len(rows)} posts  {T.get("title", "")[:70]}', flush=True)
        except Exception as e:
            print('thread fail', tid, e)
    os.makedirs(os.path.dirname(out_p), exist_ok=True)
    with gzip.open(out_p, 'wt', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False)
    print('threads:', len(out))


def _one(tid, m):
    p = os.path.join(BENCH, f'{tid}.bin'); out = os.path.join(BENCH, f'{tid}.json')
    if not os.path.exists(p): return None
    t0 = time.time()
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, 'run.py'), '--analyze', p, '--json', out], timeout=900, check=True,
                       capture_output=True)
        d = json.load(open(out, encoding='utf-8'))
        v = d.get('verdict') or {}; r = d.get('root') or {}
        m = dict(m)
        if m['label'] == 'normal' and any(e.get('k') == 'cr_msg' and 'crash: disarming' in str((e.get('a') or {}).get('msg', '')).lower()
                                          for e in v.get('evidence', [])):
            m['label'] = 'crash'; m['label_src'] = 'autopilot'   # otopilot kırımı kendisi kaydetmiş: forum etiketi yanlış
        return {**m, 'vehicle': d.get('vehicle'), 'got': v.get('kind'), 'got_cause': r.get('cause'), 'others': r.get('others'),
                'overall': d.get('overall'), 'dur': round(d.get('duration') or 0), 'sec': round(time.time() - t0, 1),
                'verdict': v, 'facts': {k: x for k, x in (d.get('facts') or {}).items() if not isinstance(x, (list, dict))},
                'health': d.get('health'), 'events': [e for e in d.get('events', []) if e.get('sev', 0) >= 2][:25]}
    except Exception as e:
        return {**m, 'got': 'error', 'err': str(e)[:300]}


def labels():
    """Elle temizlenmiş etiketler (uzman yanıtlarından): {id: {label, cause, alt, src, note}}"""
    p = os.path.join(ROOT, 'tools_data', 'crashbench', 'labels.json')
    if not os.path.exists(p): return {}
    d = json.load(open(p, encoding='utf-8'))
    return d.get('labels', d) if isinstance(d, dict) else {}


def run():
    from concurrent.futures import ThreadPoolExecutor
    man = json.load(open(os.path.join(BENCH, 'manifest.json')))
    lab = labels()
    for tid, l in lab.items():
        if tid in man:
            man[tid] = {**man[tid], 'label_forum': man[tid]['label'], 'hint_forum': man[tid].get('cause_hint'),
                        'label': l.get('label', man[tid]['label']), 'cause_hint': l.get('cause'), 'cause_alt': l.get('alt') or [],
                        'label_src': 'expert', 'exclude': l.get('exclude', False), 'note': l.get('note', '')}
    jobs = int(os.environ.get('BENCH_JOBS', '2'))
    res = []
    with ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda kv: _one(*kv), sorted(man.items())):
            if r is None: continue
            res.append(r)
            print(f"{r['id']}: label={r['label']} got={r.get('got')} cause={r.get('got_cause')} hint={r.get('cause_hint')}", flush=True)
    write(res)


def score(res):
    ok = [r for r in res if r.get('got') not in (None, 'error') and not r.get('exclude')]
    def pos(r): return r['got'] == 'crash' or (r['got'] == 'incident' and (r.get('verdict') or {}).get('severity') != 'minor')
    tp = sum(1 for r in ok if r['label'] == 'crash' and pos(r)); fn = sum(1 for r in ok if r['label'] == 'crash' and not pos(r))
    fp = sum(1 for r in ok if r['label'] == 'normal' and pos(r)); tn = sum(1 for r in ok if r['label'] == 'normal' and not pos(r))
    ch = [r for r in ok if r['label'] == 'crash' and r.get('cause_hint')]
    def hit(r):
        want = {r['cause_hint'], *(r.get('cause_alt') or [])}
        return r.get('got_cause') in want
    cm = sum(1 for r in ch if hit(r))
    cm2 = sum(1 for r in ch if hit(r) or any(c in (r.get('others') or []) for c in {r['cause_hint'], *(r.get('cause_alt') or [])}))
    hard = sum(1 for r in ok if r['label'] == 'crash' and r['got'] == 'crash')
    fcr = sum(1 for r in ok if r['label'] == 'normal' and r['got'] == 'crash')
    return {'n': len(ok), 'errors': len(res) - len(ok), 'tp': tp, 'fn': fn, 'fp': fp, 'tn': tn,
            'crash_verdict': hard, 'false_crash': fcr,
            'accuracy': round((tp + tn) / max(len(ok), 1), 3), 'recall_crash': round(tp / max(tp + fn, 1), 3),
            'specificity': round(tn / max(tn + fp, 1), 3), 'cause_n': len(ch), 'cause_match': cm, 'cause_acc': round(cm / max(len(ch), 1), 3),
            'cause_any': cm2, 'cause_any_acc': round(cm2 / max(len(ch), 1), 3),
            'labels': 'expert' if any(r.get('label_src') == 'expert' for r in ok) else 'forum-title'}


def write(res):
    s = score(res)
    os.makedirs(os.path.join(ROOT, 'tools_data', 'crashbench'), exist_ok=True)
    prev = os.path.join(ROOT, 'tools_data', 'crashbench', 'results.json')
    hist = []
    if os.path.exists(prev):
        try: hist = json.load(open(prev, encoding='utf-8')).get('history', [])
        except Exception: pass
    hist = [h for h in hist if h.get('tag') not in ('dev', '')]          # geliştirme ara ölçümleri geçmişe yazılmaz
    tag = os.environ.get('BENCH_TAG', '') or 'dev'
    hist.append({'date': time.strftime('%Y-%m-%d %H:%M'), 'tag': tag, **s})
    json.dump({'score': s, 'history': hist[-20:], 'results': res}, open(prev, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    lib = [{k: r.get(k) for k in ('id', 'title', 'url', 'log_url', 'label', 'cause_hint', 'mb', 'vehicle', 'got', 'got_cause', 'dur', 'created')}
           for r in res if r.get('got') not in (None, 'error')]
    json.dump({'score': s, 'date': hist[-1]['date'], 'cases': lib}, open(os.path.join(ROOT, 'app', 'data', 'crashlib.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    L = ['# Gerçek kırım logları ile teşhis doğruluğu', '',
         f"Kaynak: discuss.ardupilot.org kamuya açık konular · Tarih: {hist[-1]['date']} · Log sayısı: {s['n']} (+{s['errors']} okunamayan)", '',
         ("Etiket kaynağı: **uzman etiketleri** — her konudaki deneyimli/ekip üyelerinin yanıtları elle okunarak "
          "kırım/normal ve kök neden belirlendi (tools_data/crashbench/labels.json). Kök neden puanı yalnız uzmanların "
          "bir nedende birleştiği kırımlar üzerinden hesaplanır." if s.get('labels') == 'expert' else
          "Etiket kaynağı: forum başlığı (gürültülü)."), '',
         '| Ölçüt | Değer |', '|---|---|',
         f"| Genel doğruluk (kırım/olay ↔ normal) | %{s['accuracy']*100:.0f} |",
         f"| Kırımı yakalama oranı (duyarlılık) | %{s['recall_crash']*100:.0f} ({s['tp']}/{s['tp']+s['fn']}) |",
         f"| Normal uçuşu doğru tanıma (özgüllük) | %{s['specificity']*100:.0f} ({s['tn']}/{s['tn']+s['fp']}) |",
         f"| Kesin 'kırım' kararı verilen kırım logları | {s.get('crash_verdict', '-')}/{s['tp']+s['fn']} |",
         f"| Normal logda yanlış 'kırım' kararı | {s.get('false_crash', '-')} |",
         f"| Kök neden uyumu (ana neden) | %{s['cause_acc']*100:.0f} ({s['cause_match']}/{s['cause_n']}) |",
         f"| Kök neden uyumu (ana veya ikincil nedenlerde) | %{s.get('cause_any_acc', 0)*100:.0f} ({s.get('cause_any', '-')}/{s['cause_n']}) |", '',
         '## Sürüm geçmişi', '', '| Tarih | Sürüm / etiket | Log | Doğruluk | Duyarlılık | Özgüllük | Kök neden |', '|---|---|---|---|---|---|---|']
    for h in hist[-10:]:
        L.append(f"| {h['date']} | {h.get('tag') or h.get('labels') or '-'} | {h['n']} | %{h['accuracy']*100:.0f} | %{h['recall_crash']*100:.0f} | "
                 f"%{h['specificity']*100:.0f} | %{h['cause_acc']*100:.0f} |")
    try:
        cv = json.load(open(os.path.join(ROOT, 'app', 'data', 'ml_model.json'), encoding='utf-8'))
        c = cv['cv']
        L += ['', '## Öğrenen ikinci görüş (ML)', '',
              f"Aynı uzman etiketli {cv['n']} log üzerinde, her log dışarıda bırakılarak (leave-one-out) eğitilip ölçüldü. "
              f"Model {'**kullanımda**' if cv.get('use') else 'henüz kullanılmıyor'}: yalnız sınırdaki kararları düzeltir "
              "(kanıtsız 'sorunlu' → normal, model çok eminse normal → sorunlu); kesin kırım kanıtına dokunmaz.", '',
              '| | Doğruluk | Duyarlılık | Özgüllük |', '|---|---|---|---|',
              f"| Yalnız kurallar | %{c['rule_acc']*100:.0f} | %{c['rule_recall']*100:.0f} | %{c['rule_spec']*100:.0f} |",
              f"| Kurallar + model | %{c['combined_acc']*100:.0f} | %{c['combined_recall']*100:.0f} | %{c['combined_spec']*100:.0f} |"]
    except Exception:
        pass
    L += ['', '## Log listesi', '', '| Konu | Araç | Etiket | Program | Kök neden (program) | Kök neden (uzman) | Süre |', '|---|---|---|---|---|---|---|']
    for r in sorted(res, key=lambda r: (r['label'], r.get('got') or '')):
        ps = r.get('got') == 'crash' or (r.get('got') == 'incident' and (r.get('verdict') or {}).get('severity') != 'minor')
        mark = '✅' if ps == (r['label'] == 'crash') else '❌'
        ttl = (r.get('title') or '').replace('|', '/')[:70]
        L.append(f"| [{ttl}]({r['url']}) | {r.get('vehicle') or '-'} | {r['label']} | {mark} {r.get('got')} | {r.get('got_cause') or '-'} | "
                 f"{r.get('cause_hint') or '-'} | {r.get('dur') or '-'} sn |")
    open(os.path.join(ROOT, 'docs', 'kirim_test_sonuclari.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(json.dumps(s, indent=1))


# ------------------------------------------------------------------ v1.1.28 derin kaynak taraması (Plane + Rover)
def bins_in(b, n=40):
    """Arşivdeki bütün DataFlash logları (zip / tar / tar.gz / gz) → [(ad, bayt)]; tek .bin ise [('', b)]."""
    import tarfile, gzip as _gz
    out = []
    if b[:2] == b'\xa3\x95': return [('', b)]
    try:
        if b[:2] == b'PK':
            z = zipfile.ZipFile(io.BytesIO(b))
            for nm in sorted(z.namelist(), key=lambda x: -z.getinfo(x).file_size):
                if len(out) >= n: break
                if nm.lower().endswith('.bin') and z.getinfo(nm).file_size >= 200_000:
                    d = z.read(nm)
                    if d[:2] == b'\xa3\x95': out.append((nm, d))
                elif nm.lower().endswith(('.zip', '.tar', '.tgz', '.gz')) and z.getinfo(nm).file_size < 3e9:
                    out += [(nm + '/' + a, d) for a, d in bins_in(z.read(nm), n - len(out))]
            return out
        if b[:2] == b'\x1f\x8b':
            raw = _gz.decompress(b)
            if raw[:2] == b'\xa3\x95': return [('', raw)]
            b = raw
        t = tarfile.open(fileobj=io.BytesIO(b))
        for m in t.getmembers():
            if len(out) >= n: break
            if m.isfile() and m.name.lower().endswith('.bin') and m.size >= 200_000:
                d = t.extractfile(m).read()
                if d[:2] == b'\xa3\x95': out.append((m.name, d))
    except Exception as e:
        print('  archive fail', e)
    return out


SRC_Q = {
    'plane': ['arduplane', 'ardupilot plane', 'ardupilot fixed wing', 'quadplane', 'ardupilot vtol', 'pixhawk fixed wing',
              'fixed wing uav flight log', 'uav flight logs dataset', 'ardupilot dataflash', 'ardupilot flight log', 'ardupilot logs',
              'pixhawk flight logs', 'uav fault detection dataset', 'uav anomaly detection dataset', 'ALFA dataset uav failure',
              'airlab failure anomaly', 'fixed-wing uav crash', 'tailsitter ardupilot', 'flying wing pixhawk', 'glider ardupilot'],
    'copter': ['arducopter', 'ardupilot copter', 'ardupilot multirotor', 'ardupilot quadcopter', 'ardupilot hexacopter', 'ardupilot heli',
               'ardupilot drone logs', 'quadcopter flight logs', 'multirotor flight log dataset', 'uav fault detection dataset',
               'drone crash dataset', 'drone anomaly detection dataset', 'pixhawk quadcopter', 'pixhawk drone log', 'ardupilot dataflash',
               'ardupilot flight log', 'ardupilot logs', 'pixhawk flight logs', 'copter vibration dataset', 'drone motor fault dataset',
               'uav sensor fault injection ardupilot', 'drone gps spoofing dataset ardupilot', 'ardupilot sitl logs'],
    'rover': ['ardurover', 'ardupilot rover', 'ardupilot boat', 'ardupilot usv', 'ardupilot ugv', 'pixhawk rover', 'pixhawk boat',
              'autonomous surface vehicle pixhawk', 'ardupilot sailboat', 'ardupilot mower', 'ugv flight controller logs'],
}


def harvest_sources():
    """Forum dışı her kaynak: GitHub depoları (+ LFS), ArduPilot dışı GitHub hata kayıtları ve ArduPilot PR'larındaki test logları,
    Zenodo, Figshare (CMU KiltHub/ALFA dahil), Hugging Face, Harvard Dataverse, Dryad, OSF, Reddit, RCGroups. İndirilen her log
    'unknown' etiketlidir (araç türü ve olay logdan + bağlamdan belirlenir). Bulunan bütün aday dosyalar sources_report.json'a yazılır."""
    import gzip, hashlib
    tok = os.environ.get('GH_TOKEN', '')
    H = {'User-Agent': UA['User-Agent'], 'Accept': 'application/vnd.github+json', **({'Authorization': f'Bearer {tok}'} if tok else {})}
    UH = {'User-Agent': UA['User-Agent'], 'Accept': 'application/json'}

    def gj(url, h=H, data=None):
        for i in range(4):
            rq = urllib.request.Request(url, headers=h, data=json.dumps(data).encode() if data is not None else None)
            if data is not None: rq.add_header('Content-Type', 'application/json')
            try:
                with urllib.request.urlopen(rq, timeout=60) as r: return json.loads(r.read())
            except urllib.error.HTTPError as e:      # GitHub hız sınırı: sıfırlanana kadar bekle
                hd = e.headers or {}
                if e.code in (403, 429) and 'github.com' in url and i < 3:
                    rst = hd.get('X-RateLimit-Reset'); ra = hd.get('Retry-After')
                    w = int(ra) if ra and ra.isdigit() else (max(5, int(rst) - int(time.time()) + 3) if rst and hd.get('X-RateLimit-Remaining') == '0' else 60)
                    print(f'  rate limit, {min(w, 3700)} s', flush=True); time.sleep(min(w, 3700)); continue
                raise
    os.makedirs(BENCH, exist_ok=True)
    mf = os.path.join(BENCH, 'manifest.json'); man = json.load(open(mf)) if os.path.exists(mf) else {}
    out_p = os.path.join(ROOT, 'tools_data', 'crashbench', os.environ.get('BENCH_THREADS_OUT', 'src_threads.json.gz'))
    th = json.load(gzip.open(out_p, 'rt', encoding='utf-8')) if os.path.exists(out_p) else {}
    rep_p = os.path.join(BENCH, 'sources_report.json')
    rep = json.load(open(rep_p)) if os.path.exists(rep_p) else {'probe': {}, 'files': []}
    n_max = int(os.environ.get('BENCH_N_SRC', '600')); per = int(os.environ.get('BENCH_PER_REPO', '12'))
    total = sum(x.get('mb', 0) for x in man.values())
    deadline = time.time() + float(os.environ.get('BENCH_MINUTES', '300')) * 60
    hashes = {x.get('h') for x in man.values()}
    for mfn in ('bs_manifest.json', 'bs2_manifest.json'):        # önceki turda alınan loglar tekrar indirilmesin
        try: hashes |= {x.get('h') for x in json.load(open(os.path.join(ROOT, 'tools_data', 'crashbench', mfn), encoding='utf-8')).values()}
        except Exception: pass
    seen = _known() | set(man)
    st = {'got': len(man)}

    def full(): return st['got'] >= n_max or total > TOTAL_MB or time.time() > deadline

    def save():
        json.dump(man, open(mf, 'w'), indent=1); json.dump(rep, open(rep_p, 'w'), indent=1)
        with gzip.open(out_p, 'wt', encoding='utf-8') as f: json.dump(th, f, ensure_ascii=False)

    def note(src, title, url, name, size, why=''):
        rep['files'].append({'src': src, 'title': (title or '')[:200], 'url': url, 'name': name, 'size': size, 'why': why})

    def keep(key, data, title, url, u, ctx, src, lab='unknown'):
        nonlocal total
        h = hashlib.sha1(data[:2_000_000]).hexdigest()
        if h in hashes or key in man: return False
        hashes.add(h); st['got'] += 1; total += len(data) / 1e6
        open(os.path.join(BENCH, f'{key}.bin'), 'wb').write(data)
        man[key] = {'id': key, 'title': title[:300], 'url': url, 'log_url': u, 'label': lab, 'src': src, 'mb': round(len(data) / 1e6, 1), 'h': h}
        th[key] = {'title': title[:300], 'url': url, 'posts': [{'n': 1, 'u': '', 'tl': 1, 'staff': False, 'likes': 0, 'acc': False, 'd': '', 'x': ctx[:6000]}]}
        print(f'+ {src:8s} {key} {len(data) / 1e6:7.1f} MB  {title[:80]}', flush=True); save(); return True

    def take(prefix, src, title, url, u, ctx, lab='unknown', timeout=600):
        try: b, _ = dl(u, timeout=timeout)
        except Exception as e:
            print('  dl fail', u[:100], str(e)[:80]); return 0
        k = 0
        for nm, d in bins_in(b):
            if full(): break
            key = prefix + hashlib.sha1((u + nm).encode()).hexdigest()[:10]
            if keep(key, d, f'{title}' + (f': {nm}' if nm else ''), url, u, ctx, src, lab): k += 1
        return k

    def probe(name, url, h=UH):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
                rep['probe'][name] = f'{r.status} {len(r.read(200000))}B'
        except Exception as e:
            rep['probe'][name] = str(e)[:120]
        print('probe', name, rep['probe'][name], flush=True)
    for n_, u_ in [('zenodo', 'https://zenodo.org/api/records?q=ardupilot&size=1'), ('figshare', 'https://api.figshare.com/v2/articles?page_size=1'),
                   ('huggingface', 'https://huggingface.co/api/datasets?search=ardupilot&limit=5'),
                   ('dataverse', 'https://dataverse.harvard.edu/api/search?q=ardupilot&per_page=1'),
                   ('dryad', 'https://datadryad.org/api/v2/search?q=ardupilot&per_page=1'), ('osf', 'https://api.osf.io/v2/nodes/?filter[title]=ardupilot'),
                   ('reddit', 'https://www.reddit.com/r/ArduPilot/search.json?q=log&restrict_sr=1&limit=5'),
                   ('rcgroups', 'https://www.rcgroups.com/forums/forumdisplay.php?f=4029'), ('kaggle', 'https://www.kaggle.com/api/v1/datasets/list?search=ardupilot'),
                   ('mendeley', 'https://data.mendeley.com/api/research-data/search?search=ardupilot'),
                   ('ieee', 'https://ieee-dataport.org/search/node?keys=ardupilot')]:
        probe(n_, u_)
    save()
    allq = SRC_Q['copter'] if VEH == 'copter' else SRC_Q['plane'] + SRC_Q['rover']
    # 1) Zenodo
    for q in allq:
        if full(): break
        for page in (1, 2, 3):
            try: d = gj('https://zenodo.org/api/records?size=25&page=%d&q=%s' % (page, urllib.parse.quote(q)), UH); time.sleep(2)
            except Exception as e: print('zenodo fail', q, e); break
            hits = (d.get('hits') or {}).get('hits') or []
            for r in hits:
                meta = r.get('metadata') or {}; ttl = meta.get('title', '')
                for f in (r.get('files') or [])[:200]:
                    nm = f.get('key') or ''; sz = f.get('size') or 0; u = (f.get('links') or {}).get('self') or ''
                    note('zenodo', ttl, r.get('links', {}).get('html'), nm, sz)
                    if full() or not re.search(r'\.(bin|zip|tar|tgz|tar\.gz|gz)$', nm, re.I) or sz < 200_000 or sz > DL_MAX_MB * 1e6: continue
                    if not re.search(r'\.bin$', nm, re.I) and not re.search(r'ardu|pixhawk|px4|uav|drone|flight|log|plane|rover|boat|vtol|fault|fail|anomal', ttl + nm, re.I): continue
                    take('zn', 'zenodo', f'Zenodo: {ttl}', r.get('links', {}).get('html') or '', u, _plain(meta.get('description') or ''))
            if len(hits) < 25: break
    # 2) Figshare (CMU KiltHub dahil)
    for q in allq:
        if full(): break
        try: arts = gj('https://api.figshare.com/v2/articles/search', UH, {'search_for': q, 'page_size': 50}); time.sleep(1.5)
        except Exception as e: print('figshare fail', q, e); continue
        for a in arts:
            if full(): break
            try: A = gj(f"https://api.figshare.com/v2/articles/{a['id']}", UH); time.sleep(1)
            except Exception as e: print('  fs art fail', e); continue
            for f in A.get('files') or []:
                nm = f.get('name') or ''; sz = f.get('size') or 0
                note('figshare', A.get('title'), A.get('url_public_html'), nm, sz)
                if full() or not re.search(r'\.(bin|zip|tar|tgz|gz)$', nm, re.I) or sz < 200_000 or sz > DL_MAX_MB * 1e6: continue
                take('fs', 'figshare', f"Figshare: {A.get('title')}", A.get('url_public_html') or '', f.get('download_url'),
                     _plain(A.get('description') or ''))
    # 3) Hugging Face
    for q in ['ardupilot', 'arduplane', 'ardurover', 'pixhawk', 'dataflash', 'uav flight log', 'drone flight log', 'uav telemetry', 'quadplane']:
        if full(): break
        try: ds = gj('https://huggingface.co/api/datasets?limit=100&search=' + urllib.parse.quote(q), UH); time.sleep(1)
        except Exception as e: print('hf fail', q, e); continue
        for D in ds:
            if full(): break
            did = D.get('id')
            try: tr = gj(f'https://huggingface.co/api/datasets/{did}/tree/main?recursive=true', UH); time.sleep(1)
            except Exception as e: print('  hf tree fail', did, e); continue
            for f in tr:
                nm = f.get('path') or ''; sz = f.get('size') or 0
                if f.get('type') != 'file' or not re.search(r'\.(bin|zip|tar|tgz|gz)$', nm, re.I): continue
                note('huggingface', did, f'https://huggingface.co/datasets/{did}', nm, sz)
                if sz < 200_000 or sz > DL_MAX_MB * 1e6 or full(): continue
                take('hf', 'hf', f'HuggingFace: {did}', f'https://huggingface.co/datasets/{did}',
                     f'https://huggingface.co/datasets/{did}/resolve/main/{urllib.parse.quote(nm)}', D.get('description') or did)
    # 4) Harvard Dataverse + Dryad (dosya düzeyi arama)
    for q in allq[:12]:
        if full(): break
        try:
            d = gj('https://dataverse.harvard.edu/api/search?type=file&per_page=50&q=' + urllib.parse.quote(q), UH); time.sleep(1)
            for it in (d.get('data') or {}).get('items') or []:
                nm = it.get('name') or ''; sz = it.get('size_in_bytes') or 0
                note('dataverse', it.get('dataset_name'), it.get('url'), nm, sz)
                if re.search(r'\.(bin|zip)$', nm, re.I) and 200_000 <= sz <= DL_MAX_MB * 1e6 and not full():
                    take('dv', 'dataverse', f"Dataverse: {it.get('dataset_name')}", it.get('dataset_persistent_id') or '',
                         f"https://dataverse.harvard.edu/api/access/datafile/{it.get('file_id')}", it.get('description') or '')
        except Exception as e: print('dataverse fail', q, e)
    # 5) GitHub depoları (+ topic'ler, LFS)
    repos = {}
    for q in allq + ['topic:ardupilot', 'topic:arduplane', 'topic:ardurover', 'topic:quadplane', 'topic:pixhawk', 'flight logs bin ardupilot',
                     'ardupilot log analysis', 'dataflash log', 'ardupilot crash', 'uav crash logs', 'arduplane logs']:
        for page in (1, 2, 3, 4):
            try:
                d = gj('https://api.github.com/search/repositories?per_page=100&page=%d&q=%s' % (page, urllib.parse.quote(q))); time.sleep(2.2)
            except Exception as e:
                print('repo search fail', q, e); time.sleep(30); break
            for it in d.get('items') or []: repos[it['full_name']] = it
            if len(d.get('items') or []) < 100: break
    print('repos:', len(repos), flush=True)
    rel = re.compile(r'log|flight|data|dataset|crash|bin|test|sitl|analy', re.I)
    order = sorted(repos.items(), key=lambda kv: (not rel.search(kv[0] + ' ' + (kv[1].get('description') or '')), -(kv[1].get('size') or 0)))
    for name, it in order:
        if full(): break
        if (it.get('size') or 0) < 300: continue          # 300 KB'tan küçük depoda log olamaz
        try:
            tr = gj(f"https://api.github.com/repos/{name}/git/trees/{it.get('default_branch') or 'master'}?recursive=1"); time.sleep(0.8)
        except Exception as e:
            print('tree fail', name, str(e)[:60]); continue
        blobs = [x for x in tr.get('tree') or [] if x.get('type') == 'blob' and re.search(r'\.(bin|zip)$', x['path'], re.I)]
        bins = [x for x in blobs if x['path'].lower().endswith('.bin') and (x.get('size') or 0) >= 200_000]
        lfs = [x for x in blobs if x['path'].lower().endswith('.bin') and 100 <= (x.get('size') or 0) <= 200]
        zips = [x for x in blobs if x['path'].lower().endswith('.zip') and re.search(r'log|flight|bin|ardu|data', x['path'], re.I)
                and 200_000 <= (x.get('size') or 0) <= DL_MAX_MB * 1e6]
        if not (bins or lfs or zips): continue
        for x in bins + lfs + zips: note('github', name, it.get('html_url'), x['path'], x.get('size'))
        try:
            rd = urllib.request.urlopen(urllib.request.Request(f'https://raw.githubusercontent.com/{name}/HEAD/README.md',
                                        headers={'User-Agent': UA['User-Agent']}), timeout=30).read().decode('utf-8', 'replace')
        except Exception: rd = ''
        ctx = f"{it.get('description') or ''}\n{rd}"
        k = 0
        for b in sorted(bins, key=lambda x: x['path'])[:60] + lfs[:20] + zips[:6]:
            if k >= per or full(): break
            base = 'media.githubusercontent.com/media' if b in lfs else 'raw.githubusercontent.com'
            u = f"https://{base}/{name}/HEAD/{urllib.parse.quote(b['path'])}"
            k += take('gr', 'github', f"{name}: {b['path']}", f"https://github.com/{name}/blob/HEAD/{b['path']}", u, f"path: {b['path']}\n{ctx}")
    # 6) GitHub hata kayıtları / PR'lar (ArduPilot PR test logları, MissionPlanner, diğer depolar)
    GQ = [('repo:ArduPilot/ardupilot is:pr plane log', 'normal'), ('repo:ArduPilot/ardupilot is:pr quadplane flight test', 'normal'),
          ('repo:ArduPilot/ardupilot is:pr rover log', 'normal'), ('repo:ArduPilot/ardupilot is:pr "tested on" plane', 'normal'),
          ('repo:ArduPilot/ardupilot is:pr "real flight" plane', 'normal'), ('repo:ArduPilot/ardupilot is:pr boat log', 'normal'),
          ('repo:ArduPilot/ardupilot is:issue plane', None), ('repo:ArduPilot/ardupilot is:issue quadplane', None),
          ('repo:ArduPilot/ardupilot is:issue rover', None), ('repo:ArduPilot/ardupilot is:issue boat', None),
          ('repo:ArduPilot/MissionPlanner log plane', None), ('repo:ArduPilot/MissionPlanner log rover', None),
          ('arduplane log -repo:ArduPilot/ardupilot', None), ('ardurover log -repo:ArduPilot/ardupilot', None),
          ('quadplane crash log -repo:ArduPilot/ardupilot', None), ('"dataflash" log bin crash', None)]
    for q, lab0 in GQ:
        for page in range(1, 11):
            if full(): break
            try:
                d = gj('https://api.github.com/search/issues?per_page=100&page=%d&q=%s' % (page, urllib.parse.quote(q))); time.sleep(2.5)
            except Exception as e:
                print('gh search fail', q, str(e)[:60]); time.sleep(30); break
            items = d.get('items') or []
            if not items: break
            for it in items:
                tid = 'gh%d' % it['number'] if 'ArduPilot/ardupilot' in it.get('repository_url', '') else \
                      'gx' + hashlib.sha1(it['html_url'].encode()).hexdigest()[:10]
                if tid in seen: continue
                body = it.get('body') or ''
                urls = re.findall(r'https?://[^\s)\]"\'<>]+', body)
                cand = [u for u in urls if re.search(r'\.(bin|zip)(\?|$)', u.lower()) or 'drive.google.com' in u or 'user-attachments/files' in u
                        or re.search(r'dropbox\.com|1drv\.ms|onedrive|mega\.nz|we\.tl|wetransfer', u)]
                if not cand: continue
                seen.add(tid)
                lb = label(it.get('title') or '', body) or lab0 or 'unknown'
                if lab0 == 'normal' and lb == 'crash': lb = 'unknown'
                rows = [{'n': 1, 'u': (it.get('user') or {}).get('login'), 'tl': 1, 'staff': False, 'likes': 0, 'acc': False,
                         'd': (it.get('created_at') or '')[:10], 'x': body[:3500]}]
                try:
                    cm = gj(it['comments_url'] + '?per_page=60'); time.sleep(1)
                    for i, c in enumerate(cm, 2):
                        aa = c.get('author_association') or ''
                        rows.append({'n': i, 'u': (c.get('user') or {}).get('login'), 'tl': 3 if aa in ('MEMBER', 'OWNER', 'COLLABORATOR') else 1,
                                     'staff': aa in ('MEMBER', 'OWNER'), 'likes': 0, 'acc': False, 'd': (c.get('created_at') or '')[:10],
                                     'x': (c.get('body') or '')[:3500]})
                except Exception: pass
                ctx = '\n\n'.join(r['x'] for r in rows)
                for j, u in enumerate(cand[:4]):
                    note('gh-issue', it.get('title'), it.get('html_url'), u, 0)
                    if full(): break
                    n0 = st['got']
                    take(tid[:2] + tid[2:] + '_', 'gh', it.get('title') or '', it.get('html_url'), u, ctx, lb)
                    if st['got'] > n0:
                        for kk in list(man)[-(st['got'] - n0):]: th[kk]['posts'] = rows
                        save()
    # 7) Reddit (erişilirse)
    if 'reddit' in rep['probe'] and rep['probe']['reddit'].startswith('200'):
        for sub in ('ArduPilot', 'diydrones', 'Multicopter', 'fpv', 'rccars', 'RCPlanes'):
            for q in ('ardupilot log bin', 'arduplane crash log', 'ardurover log', 'pixhawk log crash'):
                if full(): break
                try: d = gj(f'https://www.reddit.com/r/{sub}/search.json?restrict_sr=1&limit=100&q=' + urllib.parse.quote(q), UH); time.sleep(3)
                except Exception as e: print('reddit fail', e); continue
                for c in (d.get('data') or {}).get('children') or []:
                    P = c.get('data') or {}
                    txt = (P.get('selftext') or '') + ' ' + (P.get('url') or '')
                    for u in re.findall(r'https?://[^\s)\]"\'<>]+', txt):
                        if re.search(r'\.(bin|zip)(\?|$)', u.lower()) or 'drive.google.com' in u or 'dropbox.com' in u:
                            note('reddit', P.get('title'), 'https://www.reddit.com' + (P.get('permalink') or ''), u, 0)
                            take('rd', 'reddit', P.get('title') or '', 'https://www.reddit.com' + (P.get('permalink') or ''), u,
                                 P.get('selftext') or '', label(P.get('title') or '', P.get('selftext') or '') or 'unknown')
    save()
    print('sources logs:', st['got'], 'MB', round(total), 'report files', len(rep['files']))


if __name__ == '__main__':
    {'harvest': harvest, 'run': run, 'threads': threads, 'plane': harvest_plane, 'github': harvest_gh, 'planenormal': harvest_planenormal, 'rover': harvest_plane, 'repos': harvest_repos, 'rovernormal': harvest_planenormal, 'refetch': refetch, 'sources': harvest_sources}[sys.argv[1]]()
