"""v1.1.26: paket bütünlüğü (dosya listesi + SHA-256), onarım, klasör taşıma, taşıma paketi, LAN'dan paket alma."""
import hashlib, http.server, io, json, os, socket, threading, zipfile
import pytest
from app.core import paketler as PK, tasima as TS, sync as SY

H = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


class _H(http.server.SimpleHTTPRequestHandler):
    hits = []

    def log_message(self, *a): pass

    def do_GET(self):
        _H.hits.append(self.path)
        data = open(self.translate_path(self.path), 'rb').read()
        rng = self.headers.get('Range')
        if rng:
            a = int(rng.split('=')[1].split('-')[0])
            self.send_response(206); self.send_header('Content-Length', str(len(data) - a)); self.end_headers(); self.wfile.write(data[a:])
        else:
            self.send_response(200); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)


@pytest.fixture
def srv(tmp_path, monkeypatch):
    d = tmp_path / 'srv'; d.mkdir()
    blob = os.urandom(200_000); parts = [blob[:90_000], blob[90_000:]]
    for i, x in enumerate(parts): (d / f'model.bin.p{i}').write_bytes(x)
    (d / 'config.json').write_text('{"a": 1}')
    z = io.BytesIO()
    with zipfile.ZipFile(z, 'w') as zf:
        zf.writestr('Tesseract-OCR/tesseract.exe', b'exe' * 1000); zf.writestr('Tesseract-OCR/tessdata/tur.traineddata', b'tur' * 500)
    (d / 'ocr.zip').write_bytes(z.getvalue())
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), lambda *a, **k: _H(*a, directory=str(d), **k))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    u = f'http://127.0.0.1:{s.server_port}/'
    man = {'packs': {
        'nllb-1.3b': {'version': '1', 'files': [
            {'path': 'model.bin', 'size': len(blob), 'sha256': H(blob),
             'parts': [{'url': u + f'model.bin.p{i}', 'size': len(x), 'sha256': H(x)} for i, x in enumerate(parts)]},
            {'path': 'config.json', 'size': 8, 'sha256': H(b'{"a": 1}'), 'url': u + 'config.json'}]},
        'ocr': {'version': '1', 'files': [{'path': 'ocr.zip', 'size': len(z.getvalue()), 'sha256': H(z.getvalue()),
                                           'url': u + 'ocr.zip', 'unzip': True}]}}}
    monkeypatch.setenv('PX_PACKS_DIR', str(tmp_path / 'packs'))
    _H.hits.clear()
    yield {'man': man, 'blob': blob, 'url': u, 'dir': d}
    s.shutdown()


def test_index_verify_repair(srv):
    man = srv['man']
    d = PK.download('nllb-1.3b', man=man); PK.download('ocr', man=man)
    idx = PK.index('nllb-1.3b')
    assert set(idx) == {'model.bin', 'config.json'} and idx['model.bin'] == [len(srv['blob']), H(srv['blob'])]
    r = PK.verify('nllb-1.3b', deep=True)
    assert r['ok'] == 2 and not r['missing'] and not r['bad']
    # tek dosya eksik + bir dosya bozuk (boyut aynı) → yalnız onlar indirilir
    os.remove(os.path.join(d, 'config.json'))
    with open(os.path.join(d, 'model.bin'), 'r+b') as f: f.seek(10); f.write(b'XXXX')
    assert PK.verify('nllb-1.3b')['missing'] == ['config.json']          # hızlı (boyut) denetim eksikliği görür
    r = PK.verify('nllb-1.3b', deep=True)
    assert r['missing'] == ['config.json'] and r['bad'] == ['model.bin'] and PK.problems([r]) == ['nllb-1.3b']
    _H.hits.clear()
    assert PK.repair('nllb-1.3b', r, man=man) == 2
    assert not PK.problems([PK.verify('nllb-1.3b', deep=True)])
    assert open(os.path.join(d, 'model.bin'), 'rb').read() == srv['blob']
    # zip'ten açılmış pakette tek üye eksik → zip indirilir, yalnız eksik üye açılır
    od = PK.installed('ocr')
    os.remove(os.path.join(od, 'Tesseract-OCR', 'tessdata', 'tur.traineddata'))
    keep = os.path.join(od, 'Tesseract-OCR', 'tesseract.exe'); mt = os.path.getmtime(keep)
    assert PK.repair('ocr', man=man) == 1
    assert not PK.problems(PK.verify_all(deep=True)) and os.path.getmtime(keep) == mt
    # eski kurulum (.files.json yok) → liste bir kez oluşturulur
    os.remove(os.path.join(d, PK.INDEX))
    r = PK.verify('nllb-1.3b'); assert r.get('indexed') and r['ok'] == 2 and PK.index('nllb-1.3b')


def test_export_import_and_location(srv, tmp_path):
    man = srv['man']
    PK.download('nllb-1.3b', man=man); PK.download('ocr', man=man)
    usb = tmp_path / 'usb'
    # yarıda kalmış kopya → kaldığı yerden
    part = usb / 'nllb-1.3b' / 'model.bin.part'; part.parent.mkdir(parents=True); part.write_bytes(srv['blob'][:5000])
    got = PK.export_packs(str(usb))
    assert set(got) == {'nllb-1.3b', 'ocr'} and not part.exists()
    assert (usb / 'nllb-1.3b' / 'model.bin').read_bytes() == srv['blob']
    # USB'de bozuk dosya → yükleme reddedilir, kurulu paket bozulmaz
    PK.remove('nllb-1.3b')
    bad = usb / 'nllb-1.3b' / 'config.json'; good = bad.read_bytes(); bad.write_bytes(b'{"a": 2}')
    with pytest.raises(RuntimeError): PK.import_packs(str(usb))
    assert not PK.installed('nllb-1.3b')
    bad.write_bytes(good)
    assert 'nllb-1.3b' in PK.import_packs(str(usb)) and not PK.problems(PK.verify_all(deep=True))
    assert PK.import_packs(str(usb)) == []                       # aynı ve sağlam: atlanır
    # klasör taşıma (D:\ / harici disk) ve varsayılana dönüş
    new = tmp_path / 'D' / 'paketler'
    PK.set_location(str(new))
    assert PK.base_dir() == str(new) and PK.custom_location() == str(new)
    assert PK.installed('ocr').startswith(str(new)) and not os.path.isdir(os.path.join(PK.default_dir(), 'ocr'))
    assert not PK.problems(PK.verify_all(deep=True))
    PK.set_location(None)
    assert PK.base_dir() == PK.default_dir() and PK.custom_location() is None and PK.installed('nllb-1.3b')


def _mk_user(dd):
    from app.core.archive import Archive
    os.makedirs(os.path.join(dd, 'archive_logs'), exist_ok=True)
    lp = os.path.join(dd, 'archive_logs', 'u1.BIN'); open(lp, 'wb').write(b'LOG' * 100)
    a = Archive(os.path.join(dd, 'archive.db'))
    a._upsert({'uid': 'u1', 'name': 'u1.BIN', 'stored': lp, 'verdict': 'normal', 'updated_at': '2026-11-01T00:00:00'})
    a.rec_put('aircraft', 'TB-1', {'name': 'Bayraktar'})
    return a


def test_bundle_roundtrip(srv, tmp_path, monkeypatch):
    from app.core.settings import Settings
    from app.core.archive import Archive
    PK.download('nllb-1.3b', man=srv['man'])
    old = tmp_path / 'eski' / 'PixhawkLogAnaliz'; monkeypatch.setenv('APPDATA', str(tmp_path / 'eski'))
    s = Settings(); s['gemini_key'] = 'GIZLI'; s['lang'] = 'ar'; s['templates']['Benim'] = {'x': 1}; s.save()
    a = _mk_user(str(old))
    (old / 'ceviri_tm.sqlite').write_bytes(b'')
    setup = tmp_path / 'PixhawkLogAnaliz_Setup_9.9.9.exe'; setup.write_bytes(os.urandom(2_000_000))
    seen = []
    r = TS.make_bundle(str(tmp_path / 'usb'), s, a, lambda d, t: seen.append((d, t)), setup_path=str(setup))
    root = r['path']
    assert os.path.isfile(os.path.join(root, 'bundle.json')) and r['packs'] == ['nllb-1.3b'] and r['setup']
    assert seen[-1][0] == seen[-1][1] == r['size']
    js = json.load(open(os.path.join(root, 'data', 'settings.json'), encoding='utf-8'))
    assert 'gemini_key' not in js                                        # gizli anahtar USB'ye gitmez
    assert 'OKU-BENI' in ' '.join(os.listdir(root))
    v = TS.verify_bundle(root); assert not v['bad'] and not PK.problems(v['packs'])
    # ikinci çağrı aynı hedefe: kaldığı yerden (aynı dosyalar atlanır), sonuç aynı
    assert TS.make_bundle(str(tmp_path / 'usb'), s, a, setup_path=str(setup))['files'] == r['files']
    # yeni bilgisayar: boş veri + boş paket klasörü
    monkeypatch.setenv('APPDATA', str(tmp_path / 'yeni')); monkeypatch.setenv('PX_PACKS_DIR', str(tmp_path / 'yeni_packs'))
    s2 = Settings(); a2 = Archive()
    res = TS.import_bundle(str(tmp_path / 'usb'), s2, a2)
    assert res['packs'] == ['nllb-1.3b'] and PK.installed('nllb-1.3b') and not PK.problems(PK.verify_all(deep=True))
    assert res['added'] >= 1 and a2.get('u1') and a2.rec_get('aircraft', 'TB-1')
    row = a2.get('u1'); nd = os.path.join(str(tmp_path / 'yeni'), 'PixhawkLogAnaliz')
    assert row['stored'] == os.path.join(nd, 'archive_logs', 'u1.BIN') and os.path.isfile(row['stored'])
    assert s2['lang'] == 'ar' and 'Benim' in s2['templates'] and not s2.get('gemini_key')
    assert s2['device_id'] != s['device_id']
    # mevcut veriye tekrar yükleme: hiçbir şey silinmez/ezilmez
    a2.set_notes('u1', 'yeni not')
    (tmp_path / 'yeni' / 'PixhawkLogAnaliz' / 'ceviri_tm.sqlite').write_bytes(b'yerel')
    res = TS.import_bundle(root, s2, a2)
    assert a2.get('u1')['notes'].startswith('yeni not') or 'yeni not' in a2.get('u1')['notes']
    assert (tmp_path / 'yeni' / 'PixhawkLogAnaliz' / 'ceviri_tm.sqlite').read_bytes() == b'yerel'
    assert res['kept'] >= 1 and os.path.isdir(res['keep_dir'])
    # bozuk taşıma paketi reddedilir
    with open(os.path.join(root, 'data', 'archive_logs', 'u1.BIN'), 'ab') as f: f.write(b'!')
    with pytest.raises(RuntimeError): TS.import_bundle(root, s2, a2)


def test_lan_fetch_packs(srv, tmp_path, monkeypatch):
    PK.download('nllb-1.3b', man=srv['man']); PK.download('ocr', man=srv['man'])
    st = {'device_id': 'A', 'device_name': 'PC-A', 'lan_code': 'k1'}
    server = SY.LanServer(st, None)
    ls = socket.socket(); ls.bind(('127.0.0.1', 0)); ls.listen(8)
    calls = {'n': 0}

    def loop():
        while True:
            try: c, _ = ls.accept()
            except OSError: return
            calls['n'] += 1
            threading.Thread(target=server._handle, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    peer = {'ip': '127.0.0.1', 'port': ls.getsockname()[1]}
    assert set(SY.lan_packs_list(st, peer)) == {'nllb-1.3b', 'ocr'}
    src_dir = server.packs_dir = PK.base_dir()
    # alıcı bilgisayar: ayrı paket klasörü + yarıda kalmış dosya
    monkeypatch.setenv('PX_PACKS_DIR', str(tmp_path / 'B'))
    pd = tmp_path / 'B' / 'nllb-1.3b.lan'; pd.mkdir(parents=True)
    (pd / 'model.bin.part').write_bytes(srv['blob'][:70_000])
    # yanlış LAN kodu: yanıt yok
    with pytest.raises(Exception): SY.lan_packs_list(dict(st, lan_code='x'), peer)
    seen = []
    got = SY.lan_fetch_packs(dict(st, device_id='B'), peer, on_progress=lambda d, t: seen.append((d, t)))
    assert set(got) == {'nllb-1.3b', 'ocr'} and seen[-1][0] == seen[-1][1]
    assert not PK.problems(PK.verify_all(deep=True))
    assert (tmp_path / 'B' / 'nllb-1.3b' / 'model.bin').read_bytes() == srv['blob']
    assert json.load(open(tmp_path / 'B' / 'ocr' / '.ok'))['src'] == 'lan'
    assert SY.lan_fetch_packs(dict(st, device_id='B'), peer) == []        # aynı ve sağlam: atlanır
    # listede olmayan yol istenemez (klasör dışına çıkılamaz)
    c = SY._req(st, peer, {'t': 'pack_file', 'pid': 'ocr', 'rel': '../../etc/passwd'})
    assert SY._recv(c).get('err'); c.close()
    ls.close()
    assert src_dir != PK.base_dir()


def test_settings_card_verify(win, qapp, srv):
    import time
    from app.ui.settings_page import SettingsPage
    from app.ui import paketler_ui as PU
    PK.download('nllb-1.3b', man=srv['man'])
    os.remove(os.path.join(PK.installed('nllb-1.3b'), 'config.json'))
    monkey = PK.manifest
    PK.manifest = lambda force=False, url=None: srv['man']
    try:
        page = next(p for p in win.findChildren(SettingsPage))
        card = page.packs_card; card.refresh()
        assert isinstance(card, PU.PacksCard) and PK.base_dir() in card.loc.text()
        card.verify()
        t0 = time.time()
        while card._busy_ui and time.time() - t0 < 20:
            qapp.processEvents(); time.sleep(0.02)
        assert not card._busy_ui
        assert '1' in card.res.text() and not PK.problems(PK.verify_all(deep=True))
        assert win.settings.get('packs_last_deep')
        assert PU.start_watch(win) is None          # testte/geliştirmede arka plan indirmesi başlamaz
    finally:
        PK.manifest = monkey
