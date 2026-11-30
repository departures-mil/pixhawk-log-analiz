import hashlib, json, os, zlib, http.server, threading
from app.core import logbank as LB


def _mk(root):
    for v, c, n in (('Plane', 'kirim', 'a.bin'), ('Copter', 'normal', 'b.bin'), ('Rover', 'kirim_tehlikesi', 'c.bin')):
        d = os.path.join(root, v, c); os.makedirs(d); open(os.path.join(d, n), 'wb').write(b'\xa3\x95' + n.encode() * 50)
    os.makedirs(os.path.join(root, '_arac')); os.makedirs(os.path.join(root, 'Plane', '_incelenecek'))
    open(os.path.join(root, 'LISTE.csv'), 'w', encoding='utf-8-sig').write('Dosya,Kaynak,Yazar,Lisans\na.bin,https://x/y,Ali,CC-BY\n')


def test_scan_local(tmp_path):
    _mk(str(tmp_path)); rows = LB.scan_local(str(tmp_path))
    assert len(rows) == 3
    a = [x for x in rows if x['name'] == 'a.bin'][0]
    assert a['source'] == 'https://x/y' and a['author'] == 'Ali' and a['license'] == 'CC-BY' and a['cls'] == 'kirim'
    c = LB.counts(rows); assert c['Plane']['kirim'] == 1 and c['Copter']['normal'] == 1 and c['Rover']['kirim_tehlikesi'] == 1


def test_remote_range(tmp_path, monkeypatch):
    monkeypatch.setattr(LB, 'data_dir', lambda: str(tmp_path))
    raw = b'\xa3\x95' + os.urandom(5000); co = zlib.compressobj(wbits=-15); z = co.compress(raw) + co.flush()
    blob = b'JUNK' * 10 + z + b'TAIL'; off = 40

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            a, b = self.headers['Range'][6:].split('-'); d = blob[int(a):int(b) + 1]
            self.send_response(206); self.send_header('Content-Length', str(len(d))); self.end_headers(); self.wfile.write(d)
    srv = http.server.HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    x = {'id': 'Plane/kirim/r.bin', 'name': 'r.bin', 'asset': f'http://127.0.0.1:{srv.server_port}/v.zip', 'off': off, 'clen': len(z),
         'comp': 'deflate', 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    seen = []
    p = LB.get_log(x, progress=lambda *a: seen.append(a)); assert open(p, 'rb').read() == raw and seen
    x2 = dict(x, id='z', sha256='0' * 64)
    import pytest
    with pytest.raises(RuntimeError): LB.get_log(x2)
    srv.shutdown()


def test_page(win, tmp_path, monkeypatch):
    _mk(str(tmp_path)); win.settings['logbank_dir'] = str(tmp_path)
    monkeypatch.setattr(LB, 'fetch_index', lambda *a, **k: [{'id': 'Rover/normal/q.bin', 'vehicle': 'Rover', 'cls': 'normal', 'name': 'q.bin', 'size': 10, 'where': 'remote'}])
    from app.ui.pages_l import LogBankPage
    p = LogBankPage(win); rows, _ = LB.load(win.settings); p._loaded((rows, [])); assert len(p.rows) == 4
    p.f_cls.setCurrentIndex(p.f_cls.findData('normal')); assert len(p.rows) == 2
    for lg in ('tr', 'en', 'ar'):
        from app.ui import i18n; assert i18n.U['lb_sum'][['tr', 'en', 'ar'].index(lg)]
